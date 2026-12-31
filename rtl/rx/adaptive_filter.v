`default_nettype none
// adaptive_filter: y = sum over k of w[k] x[n-k] follows d, e = d - y is what x does not explain. On an endless stream.
//
// Echo or interference canceller: x = reference, d = received signal, take e. Equaliser: x = received signal, d = known or
// decided signal, take y. Direct signal and clutter: x = reference beam, d = beam to the target, take e.
//
// Every l_blk samples (0: L_BLK) block_xcorr gives the sums R_xx, R_xy. tap_solver or the processor finds the taps from them and
// loads the bank that is not in use; the filter goes on meanwhile. Taps of block b filter block b+2 if this takes less than one
// block, b+3 if less than two; act_tag names the block the taps came from, act_live is low before the first ones.
//
// method, forget, ridge_sh, step_sh: see tap_solver. With method 0 the processor reads word (sum_sig, sum_lag) two clocks after the
// address, frees the set with sum_done, writes the taps in order and one gain word, and raises commit. A set that is not freed in
// time makes the next ones disappear (sum_lost).
// EARLY: d waits this many samples, so the taps reach lags from -EARLY on; e belongs to d of EARLY samples ago.
// WAIT > 0: x and d wait one block and WAIT samples in block RAM in front of the filter, 64 bits a sample, while their sums are formed at once.
// If the solver takes less than WAIT samples, every block is filtered with its own taps instead of the ones from two blocks before. WAIT may
// not be longer than a block, and l_blk may only change in reset. act_tag belongs to the sample that enters the filter.
// late_x is the x that enters the filter with in_valid & in_ready: x itself without waiting.
// RAMP_F > 0: the taps glide to the new ones in 2**RAMP_F steps at the start of a block.
// AT_BORDER = 0: new taps start with the next sample instead of the next block; only with RAMP_F = 0 and WAIT = 0.
// restart: x and d are other signals from now on. The sums of this block are dropped and the average of the solver starts again.
// MUL3 = 1: 9 multipliers of 25x18 per lane instead of 12, for some more logic and with the same result bit by bit.
// A sample takes N_TAPS / PAR clocks, in_ready is low in between.
module adaptive_filter #(
    parameter N_TAPS    = 128,
    parameter L_BLK     = 65536,
    parameter PAR       = 8,
    parameter X_W       = 16,
    parameter ACC_W     = 54,
    parameter TAG_W     = 16,
    parameter RAMP_F    = 0,
    parameter AT_BORDER = 1,
    parameter RAMP_STEP = 16,
    parameter EARLY     = 0,
    parameter WAIT      = 0,
    parameter SOLVER    = 1,
    parameter PAR_SOLVE = 1,
    parameter MUL3      = 0,
    parameter NW        = $clog2(N_TAPS)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire        [     31:0] l_blk,
    input  wire        [      1:0] method,
    input  wire        [      3:0] forget,
    input  wire        [      4:0] ridge_sh,
    input  wire        [      3:0] step_sh,
    input  wire                    restart,
    input  wire                    in_valid,
    output wire                    in_ready,
    input  wire signed [  X_W-1:0] x_re,
    input  wire signed [  X_W-1:0] x_im,
    input  wire signed [  X_W-1:0] d_re,
    input  wire signed [  X_W-1:0] d_im,
    output wire        [2*X_W-1:0] late_x,
    output reg                     out_valid,
    output reg signed  [  X_W-1:0] y_re,
    output reg signed  [  X_W-1:0] y_im,
    output reg signed  [  X_W-1:0] e_re,
    output reg signed  [  X_W-1:0] e_im,
    output reg                     ovf,
    output reg                     sum_valid,
    output reg         [TAG_W-1:0] sum_tag,
    output reg                     sum_lost,
    output wire                    failed,
    input  wire                    sum_done,
    input  wire                    sum_sig,
    input  wire        [   NW-1:0] sum_lag,
    output wire signed [ACC_W-1:0] sum_re,
    output wire signed [ACC_W-1:0] sum_im,
    input  wire                    coef_we,
    input  wire        [     15:0] coef_addr,
    input  wire signed [     17:0] coef_re,
    input  wire signed [     17:0] coef_im,
    input  wire                    gain_we,
    input  wire signed [     17:0] gain_mult,
    input  wire        [      4:0] gain_sh,
    input  wire                    commit,
    input  wire        [TAG_W-1:0] commit_tag,
    output wire                    load_ready,
    output wire                    load_err,
    output wire        [TAG_W-1:0] act_tag,
    output wire                    act_live
);
    localparam T = (N_TAPS + PAR - 1) / PAR;
    localparam TW = $clog2(T);
    localparam LW = (PAR > 1) ? $clog2(PAR) : 1;
    localparam BW = $clog2(L_BLK + 1);
    localparam [TW-1:0] T_LAST = T - 1;

    wire x_ready, f_ready;
    assign in_ready = x_ready & f_ready;
    wire take = in_valid & in_ready;
    wire [2*X_W-1:0] d_in = {d_re, d_im};
    wire signed [X_W-1:0] dd_re, dd_im;
    generate
        if (EARLY > 0) begin : wait_d
            reg [2*X_W*EARLY-1:0] old;
            always @(posedge clk)
                if (rst) old <= {(2 * X_W * EARLY) {1'b0}};
                else if (take) old <= {old, d_in};
            assign {dd_re, dd_im} = old[2*X_W*EARLY-1-:2*X_W];
        end else begin : direct
            assign {dd_re, dd_im} = d_in;
        end
    endgenerate

    // place of the sample accepted now in its block; the length changes with a new block only
    reg [BW-1:0] idx, len;
    reg started;
    wire border = (idx == 0);
    wire [BW-1:0] len_in = (l_blk != 0 && l_blk < L_BLK) ? l_blk[BW-1:0] : L_BLK;
    wire [BW-1:0] len_now = border ? len_in : len;
    // first sample of a block at the filter
    wire turn = (WAIT == 0 || WAIT == len_now) ? border : (idx == WAIT);
    always @(posedge clk)
        if (rst) begin
            idx     <= {BW{1'b0}};
            started <= 1'b0;
        end else if (take) begin
            started <= 1'b1;
            len     <= len_now;
            idx     <= (idx == len_now - 1'b1) ? {BW{1'b0}} : idx + 1'b1;
        end

    wire c_valid;
    wire [TW-1:0] c_t;
    wire [2*PAR*ACC_W-1:0] c_re, c_im;
    wire c_ovf;
    block_xcorr #(.N_LAGS(N_TAPS), .L_BLK(L_BLK), .N_X(2), .PAR(PAR), .X_W(X_W), .ACC_W(ACC_W), .MUL3(MUL3)) u_corr (
        .clk(clk), .rst(rst), .l_blk({{(32 - BW) {1'b0}}, len_now}), .in_valid(take), .in_ready(x_ready), .in_start(~started), .x_re({dd_re, x_re}),
        .x_im({dd_im, x_im}), .r_re(x_re), .r_im(x_im), .out_valid(c_valid), .out_t(c_t), .out_re(c_re), .out_im(c_im), .ovf(c_ovf)
    );

    // a block with samples from both sides of a restart gives no sums
    reg mixed, spoilt, new_next, sum_new;
    always @(posedge clk)
        if (rst) {spoilt, mixed} <= 2'b00;
        else if (take && idx == len_now - 1'b1) begin
            spoilt <= mixed | restart;
            mixed  <= restart;
        end else mixed <= mixed | restart;

    // one set of sums waits; a set that comes meanwhile is dropped as a whole
    reg keep_r;
    reg [TAG_W-1:0] c_blk;
    wire keep = (c_t == 0) ? ~sum_valid & ~spoilt : keep_r;
    wire s_done;
    always @(posedge clk)
        if (rst) begin
            sum_valid <= 1'b0;
            sum_lost  <= 1'b0;
            keep_r    <= 1'b0;
            c_blk     <= {TAG_W{1'b0}};
            sum_tag   <= {TAG_W{1'b0}};
            sum_new   <= 1'b0;
            new_next  <= 1'b0;
        end else begin
            sum_lost <= c_valid & (c_t == 0) & sum_valid;
            if (s_done) sum_valid <= 1'b0;
            if (c_valid) begin
                keep_r <= keep;
                if (c_t == T_LAST) begin
                    c_blk <= c_blk + 1'b1;
                    if (spoilt) new_next <= 1'b1;
                    if (keep) begin
                        sum_valid <= 1'b1;
                        sum_tag   <= c_blk;
                        sum_new   <= new_next;
                        new_next  <= 1'b0;
                    end
                end
            end
        end
    wire r_sig;
    wire [NW-1:0] r_lag;
    wire [2*PAR*ACC_W-1:0] m_re, m_im;
    reg [TW-1:0] sum_t;
    reg [LW:0] lane, sel;
    always @(posedge clk) begin
        sum_t <= r_lag % T;
        lane  <= (r_sig ? PAR : 0) + r_lag / T;
        sel   <= lane;
    end
    ram_sdp #(.W(4 * PAR * ACC_W), .DEPTH(T), .AW(TW)) u_sum (
        .clk(clk), .we(c_valid & keep), .waddr(c_t), .wdata({c_re, c_im}), .re(1'b1), .raddr(sum_t), .rdata({m_re, m_im})
    );
    assign sum_re = m_re[sel*ACC_W+:ACC_W];
    assign sum_im = m_im[sel*ACC_W+:ACC_W];

    // the taps come from the solver or from outside
    wire v_busy, v_done, v_sig, v_we, v_gain, v_commit;
    wire own = (SOLVER != 0) & ((method != 2'd0) | v_busy);
    wire [NW-1:0] v_lag;
    wire [15:0] v_addr;
    wire signed [17:0] v_re, v_im, v_mult;
    wire [4:0] v_sh;
    wire [TAG_W-1:0] v_tag;
    generate
        if (SOLVER != 0) begin : solver
            tap_solver #(.N_TAPS(N_TAPS), .ACC_W(ACC_W), .TAG_W(TAG_W), .FIX_SH((RAMP_F > 0) ? 2 : -1), .QR(SOLVER == 2), .LANES(PAR_SOLVE)) u_solve (
                .clk(clk), .rst(rst), .sum_new(sum_new), .method(method), .forget(forget), .ridge_sh(ridge_sh), .step_sh(step_sh), .sum_valid(sum_valid),
                .sum_tag(sum_tag), .sum_done(v_done), .sum_sig(v_sig), .sum_lag(v_lag), .sum_re(sum_re), .sum_im(sum_im),
                .load_ready(load_ready), .coef_we(v_we), .coef_addr(v_addr), .coef_re(v_re), .coef_im(v_im), .gain_we(v_gain),
                .gain_mult(v_mult), .gain_sh(v_sh), .commit(v_commit), .commit_tag(v_tag), .busy(v_busy), .failed(failed)
            );
        end else begin : no_solver
            assign {v_busy, v_done, v_sig, v_we, v_gain, v_commit} = 6'd0;
            assign failed = 1'b0;
            assign v_lag  = {NW{1'b0}};
            assign v_addr = 16'd0;
            assign v_re   = 18'd0;
            assign v_im   = 18'd0;
            assign v_mult = 18'd0;
            assign v_sh   = 5'd0;
            assign v_tag  = {TAG_W{1'b0}};
        end
    endgenerate
    assign s_done = own ? v_done : sum_done;
    assign r_sig  = own ? v_sig : sum_sig;
    assign r_lag  = own ? v_lag : sum_lag;
    wire t_we = own ? v_we : coef_we;
    wire t_gain = own ? v_gain : gain_we;
    wire [15:0] t_addr = own ? v_addr : coef_addr;
    wire bank, load_bank, coef_en, gain_en;
    tap_bank_ctrl #(.N_TAPS(N_TAPS), .TAG_W(TAG_W), .DRAIN(T + $clog2(PAR) + 8), .AT_BORDER(AT_BORDER)) u_ctrl (
        .clk(clk), .rst(rst), .take(take), .border(turn), .bank(bank), .act_tag(act_tag), .act_live(act_live), .coef_we(t_we),
        .coef_addr(t_addr), .gain_we(t_gain), .commit(own ? v_commit : commit), .commit_tag(own ? v_tag : commit_tag),
        .load_ready(load_ready), .load_bank(load_bank), .coef_en(coef_en), .gain_en(gain_en), .load_err(load_err)
    );

    // x and d on their way to the filter
    wire [2*X_W-1:0] late_d;
    generate
        if (WAIT > 0) begin : wait_block
            localparam DEPTH = L_BLK + WAIT, AW = $clog2(DEPTH);
            reg [AW-1:0] p;
            reg full;
            wire [AW-1:0] p_next = (p == len_now + WAIT - 1) ? {AW{1'b0}} : p + 1'b1;
            wire [4*X_W-1:0] word;
            // the word of the next sample is read while this one is written: samples are never closer than two clocks here
            reg take_q;
            ram_sdp #(.W(4 * X_W), .DEPTH(DEPTH), .AW(AW)) u_ring (
                .clk(clk), .we(take), .waddr(p), .wdata({x_re, x_im, dd_re, dd_im}), .re(take_q), .raddr(p), .rdata(word)
            );
            always @(posedge clk) begin
                take_q <= take | rst;
                if (rst) begin
                    p    <= {AW{1'b0}};
                    full <= 1'b0;
                end else if (take) begin
                    p <= p_next;
                    if (p_next == 0) full <= 1'b1;
                end
            end
            assign {late_x, late_d} = full ? word : {(4 * X_W) {1'b0}};
        end else begin : no_wait
            assign late_x = {x_re, x_im};
            assign late_d = {dd_re, dd_im};
        end
    endgenerate

    // steps of the glide, counted from the border
    localparam SW = $clog2(RAMP_STEP + 1);
    reg [SW-1:0] sc;
    reg [RAMP_F:0] n_step;
    wire [SW-1:0] sc_now = turn ? {SW{1'b0}} : sc;
    wire [RAMP_F:0] n_now = turn ? {(RAMP_F + 1) {1'b0}} : n_step;
    wire step = (sc_now == RAMP_STEP - 1) & ~n_now[RAMP_F];
    always @(posedge clk)
        if (take) begin
            sc     <= (sc_now == RAMP_STEP - 1) ? {SW{1'b0}} : sc_now + 1'b1;
            n_step <= n_now + step;
        end

    wire f_valid, f_ovf;
    wire signed [X_W-1:0] f_re, f_im;
    fir_complex #(.N_TAPS(N_TAPS), .PAR(PAR), .X_W(X_W), .ACC_W(ACC_W), .OUT_W(X_W), .RAMP_F(RAMP_F), .MUL3(MUL3)) u_fir (
        .clk(clk), .rst(rst), .coef_we(coef_en), .coef_addr(t_addr), .coef_err(), .coef_bank(load_bank),
        .coef_re(own ? v_re : coef_re), .coef_im(own ? v_im : coef_im), .gain_we(gain_en), .gain_mult(own ? v_mult : gain_mult),
        .gain_sh(own ? v_sh : gain_sh), .in_valid(take), .in_ready(f_ready), .in_start(~started), .in_bank(bank), .in_turn(turn),
        .in_step(step), .in_re(late_x[X_W+:X_W]), .in_im(late_x[0+:X_W]), .out_valid(f_valid), .out_re(f_re), .out_im(f_im), .ovf(f_ovf)
    );

    // d waits here for its filter output
    wire [2*X_W-1:0] head;
    stream_fifo #(.W(2 * X_W), .AW(4)) u_wait (
        .clk(clk), .rst(rst), .in_valid(take), .in_ready(), .in_data(late_d), .out_valid(), .out_ready(f_valid),
        .out_data(head), .count(), .lost()
    );
    wire signed [X_W-1:0] h_re = head[X_W+:X_W], h_im = head[0+:X_W];
    wire signed [X_W:0] diff_re = h_re - f_re, diff_im = h_im - f_im;
    wire signed [X_W-1:0] q_re, q_im;
    wire o_re, o_im;
    requant #(.IN_W(X_W + 1), .OUT_W(X_W), .SH_W(1)) u_qr (.a(diff_re), .sh(1'b0), .y(q_re), .ovf(o_re));
    requant #(.IN_W(X_W + 1), .OUT_W(X_W), .SH_W(1)) u_qi (.a(diff_im), .sh(1'b0), .y(q_im), .ovf(o_im));
    always @(posedge clk) begin
        out_valid <= f_valid & ~rst;
        ovf       <= f_valid & ~rst & (f_ovf | o_re | o_im);
        y_re      <= f_re;
        y_im      <= f_im;
        e_re      <= q_re;
        e_im      <= q_im;
    end
endmodule
