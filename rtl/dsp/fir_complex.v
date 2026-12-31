`default_nettype none
// fir_complex: y[n] = sum_k h[k] x[n-k] with complex samples and taps, then gain_stage.
// Twin of fixed_fir_conv (offset = -1) and, with ROUND = 2 and an unlimited middle word, of fixed_complex_fir.
// For offset = o >= 0 feed N_TAPS-1-o zeros after the frame and drop as many leading outputs.
//
// PAR lanes with 4 multipliers each (MUL3 = 1: 3 of 25x18, same result) share the taps, so one sample takes T = ceil(N_TAPS / PAR) clocks (T >= 2).
// in_start marks the first sample of a frame: older samples then count as zero. A frame needs at least N_TAPS samples.
// Taps are double buffered: write h[0], h[1], ... into bank coef_bank (coef_addr = 0, 1, ...), and the gain with gain_we;
// in_bank picks the bank for each sample. Do not write the bank in use.
//
// RAMP_F > 0: the taps move in 2**RAMP_F equal steps instead of jumping, without another multiplier. At a sample with in_turn
// the taps of in_bank become the target; every sample with in_step moves all taps one step towards it, from the next sample
// on. After 2**RAMP_F steps they are the target exactly; do not step further. Without in_turn a new in_bank changes the gain
// only, so keep the gain the same while the taps move. Needs T >= 4.
module fir_complex #(
    parameter N_TAPS = 128,
    parameter PAR    = 8,
    parameter X_W    = 16,
    parameter COEF_W = 18,
    parameter ACC_W  = 54,
    parameter MID_W  = 18,
    parameter MULT_W = 18,
    parameter SH2_W  = 5,
    parameter OUT_W  = 16,
    parameter ROUND  = 1,
    parameter SAT    = 1,
    parameter SYM    = 0,
    parameter RAMP_F = 0,
    parameter MUL3   = 0
) (
    input  wire                     clk,
    input  wire                     rst,
    input  wire                     coef_we,
    input  wire        [      15:0] coef_addr,
    output wire                     coef_err,
    input  wire                     coef_bank,
    input  wire signed [COEF_W-1:0] coef_re,
    input  wire signed [COEF_W-1:0] coef_im,
    input  wire                     gain_we,
    input  wire signed [MULT_W-1:0] gain_mult,
    input  wire        [ SH2_W-1:0] gain_sh,
    input  wire                     in_valid,
    output wire                     in_ready,
    input  wire                     in_start,
    input  wire                     in_bank,
    input  wire                     in_turn,
    input  wire                     in_step,
    input  wire signed [   X_W-1:0] in_re,
    input  wire signed [   X_W-1:0] in_im,
    output wire                     out_valid,
    output wire signed [ OUT_W-1:0] out_re,
    output wire signed [ OUT_W-1:0] out_im,
    output wire                     ovf
);
    localparam T = (N_TAPS + PAR - 1) / PAR;
    localparam TW = (T > 1) ? $clog2(T) : 1;
    localparam LW = (PAR > 1) ? $clog2(PAR) : 1;
    localparam L = $clog2(PAR);
    localparam P_W = X_W + COEF_W + 1;
    localparam S_W = P_W + L;
    localparam [TW-1:0] T_LAST = T - 1;
    localparam D_W = 2 * X_W + 1;

    // sample counter: c = 0 accepts a sample, c = 1 .. T-1 reads the older ones
    reg [TW-1:0] c, wp, ra;
    reg ep, bank, turn, step;
    initial ep = 1'b0;
    assign in_ready = (c == 0);
    wire take = in_valid & in_ready;
    wire ep_now = ep ^ in_start;

    always @(posedge clk) begin
        if (rst) begin
            c  <= 0;
            wp <= 0;
            ra <= 0;
        end else begin
            if (take) begin
                c  <= 1;
                wp <= (wp == T_LAST) ? {TW{1'b0}} : wp + 1'b1;
                ra <= (wp == 0) ? T_LAST : wp - 1'b1;
            end else if (c != 0) begin
                c  <= (c == T_LAST) ? {TW{1'b0}} : c + 1'b1;
                ra <= (ra == 0) ? T_LAST : ra - 1'b1;
            end
        end
        if (take) begin
            ep   <= ep_now;
            bank <= in_bank;
            turn <= in_turn;
            step <= in_step;
        end
    end

    // tap loader
    reg [15:0] cl_next;
    initial cl_next = 16'd0;
    wire coef_first = (coef_addr == 0);
    wire cl_we = coef_we & (coef_first | coef_addr == cl_next) & (coef_addr < PAR * T);
    assign coef_err = coef_we & ~cl_we;
    reg [LW-1:0] cl_lane, cl_lane_r;
    reg [TW-1:0] cl_t, cl_t_r;
    always @* begin
        cl_lane = coef_first ? {LW{1'b0}} : cl_lane_r;
        cl_t    = coef_first ? {TW{1'b0}} : cl_t_r;
    end
    always @(posedge clk)
        if (cl_we) begin
            cl_next   <= coef_addr + 1'b1;
            cl_t_r    <= (cl_t == T_LAST) ? {TW{1'b0}} : cl_t + 1'b1;
            cl_lane_r <= (cl_t == T_LAST) ? cl_lane + 1'b1 : cl_lane;
        end

    // zero gain until the first taps arrive: the filter gives zero, not X
    reg signed [MULT_W-1:0] g_mult[0:1];
    reg [SH2_W-1:0] g_sh[0:1];
    initial begin
        g_mult[0] = {MULT_W{1'b0}};
        g_mult[1] = {MULT_W{1'b0}};
        g_sh[0]   = {SH2_W{1'b0}};
        g_sh[1]   = {SH2_W{1'b0}};
    end
    always @(posedge clk)
        if (gain_we) begin
            g_mult[coef_bank] <= gain_mult;
            g_sh[coef_bank]   <= gain_sh;
        end

    // control pipeline: s0 = operands at the RAM outputs, s1 = operand registers, s2 = products, s3 = lane sums
    localparam PIPE = 4 + L;
    reg [PIPE-1:0] p_vld, p_first, p_last, p_bank;
    reg byp;
    wire scan = take | (c != 0);
    always @(posedge clk) begin
        if (rst) p_vld <= 0;
        else p_vld <= {p_vld[PIPE-2:0], scan};
        p_first <= {p_first[PIPE-2:0], take};
        p_last  <= {p_last[PIPE-2:0], (c == T_LAST)};
        p_bank  <= {p_bank[PIPE-2:0], take ? in_bank : bank};
        byp     <= take;
    end

    wire [PAR*P_W-1:0] lane_re, lane_im;
    wire [(PAR+1)*D_W-1:0] chain;
    assign chain[0+:D_W] = {ep_now, in_re, in_im};

    // row of the taps that is at the RAM outputs
    reg r_vld;
    reg [TW-1:0] r_row;
    always @(posedge clk) begin
        r_vld <= scan & ~rst;
        r_row <= c;
    end

    genvar p;
    generate
        for (p = 0; p < PAR; p = p + 1) begin : lane
            wire [D_W-1:0] rd;
            reg [D_W-1:0] fresh;
            wire [D_W-1:0] cur = byp ? fresh : rd;
            wire [2*COEF_W-1:0] h, h_use;
            assign chain[(p+1)*D_W+:D_W] = rd;

            // rd holds the oldest sample of the lane when the next one arrives; it moves on to the next lane
            ram_sdp #(.W(D_W), .DEPTH(T), .AW(TW)) u_x (
                .clk(clk), .we(take), .waddr(wp), .wdata(chain[p*D_W+:D_W]),
                .re(c != 0), .raddr(ra), .rdata(rd)
            );
            ram_sdp #(.W(2 * COEF_W), .DEPTH(2 << TW), .AW(TW + 1)) u_h (
                .clk(clk), .we(cl_we & (cl_lane == p)),
                .waddr({coef_bank, cl_t}), .wdata({coef_re, coef_im}),
                .re(scan), .raddr({take ? in_bank : bank, c}), .rdata(h)
            );

            if (RAMP_F > 0) begin : ramp
                tap_ramp #(.W(COEF_W), .F(RAMP_F), .DEPTH(T), .AW(TW)) u_re (
                    .clk(clk), .re(scan), .raddr(c), .vld(r_vld), .row(r_row), .turn(turn), .step(step),
                    .target(h[COEF_W+:COEF_W]), .tap(h_use[COEF_W+:COEF_W])
                );
                tap_ramp #(.W(COEF_W), .F(RAMP_F), .DEPTH(T), .AW(TW)) u_im (
                    .clk(clk), .re(scan), .raddr(c), .vld(r_vld), .row(r_row), .turn(turn), .step(step),
                    .target(h[0+:COEF_W]), .tap(h_use[0+:COEF_W])
                );
            end else begin : jump
                assign h_use = h;
            end

            reg signed [P_W-1:0] s_re, s_im;
            wire live = (cur[D_W-1] == ep);
            wire signed [X_W-1:0] xr_n = live ? cur[X_W+:X_W] : {X_W{1'b0}};
            wire signed [X_W-1:0] xi_n = live ? cur[0+:X_W] : {X_W{1'b0}};
            wire signed [COEF_W-1:0] hr_n = h_use[COEF_W+:COEF_W];
            wire signed [COEF_W-1:0] hi_n = h_use[0+:COEF_W];
            always @(posedge clk) fresh <= chain[p*D_W+:D_W];
            if (MUL3 != 0) begin : mul3
                reg signed [X_W-1:0] xr, xi;
                reg signed [X_W:0] xs;
                reg signed [COEF_W-1:0] hr;
                reg signed [COEF_W:0] hs, hd;
                reg signed [P_W-1:0] a, b, c;
                always @(posedge clk) begin
                    xr   <= xr_n;
                    xi   <= xi_n;
                    xs   <= xr_n + xi_n;
                    hr   <= hr_n;
                    hs   <= hr_n + hi_n;
                    hd   <= hi_n - hr_n;
                    a    <= xs * hr;
                    b    <= xi * hs;
                    c    <= xr * hd;
                    s_re <= a - b;
                    s_im <= a + c;
                end
            end else begin : mul4
                reg signed [X_W-1:0] xr, xi;
                reg signed [COEF_W-1:0] hr, hi;
                reg signed [X_W+COEF_W-1:0] rr, ii, ri, ir;
                always @(posedge clk) begin
                    xr   <= xr_n;
                    xi   <= xi_n;
                    hr   <= hr_n;
                    hi   <= hi_n;
                    rr   <= xr * hr;
                    ii   <= xi * hi;
                    ri   <= xr * hi;
                    ir   <= xi * hr;
                    s_re <= rr - ii;
                    s_im <= ri + ir;
                end
            end
            assign lane_re[p*P_W+:P_W] = s_re;
            assign lane_im[p*P_W+:P_W] = s_im;
        end
    endgenerate

    wire signed [S_W-1:0] t_re, t_im;
    adder_tree #(.N(PAR), .IN_W(P_W), .OUT_W(S_W)) u_tre (.clk(clk), .x(lane_re), .y(t_re));
    adder_tree #(.N(PAR), .IN_W(P_W), .OUT_W(S_W)) u_tim (.clk(clk), .x(lane_im), .y(t_im));

    reg signed [ACC_W-1:0] acc_re, acc_im;
    reg a_done, a_bank;
    reg [2:0] g_vld;
    wire t_vld = p_vld[PIPE-1];
    always @(posedge clk) begin
        if (t_vld) begin
            acc_re <= (p_first[PIPE-1] ? $signed({ACC_W{1'b0}}) : acc_re) + t_re;
            acc_im <= (p_first[PIPE-1] ? $signed({ACC_W{1'b0}}) : acc_im) + t_im;
        end
        a_bank <= p_bank[PIPE-1];
        if (rst) begin
            a_done <= 1'b0;
            g_vld  <= 3'b0;
        end else begin
            a_done <= t_vld & p_last[PIPE-1];
            g_vld  <= {g_vld[1:0], a_done};
        end
    end

    wire o_re, o_im;
    gain_stage #(
        .ACC_W(ACC_W), .MID_W(MID_W), .MULT_W(MULT_W), .OUT_W(OUT_W), .SH1(COEF_W - 1),
        .SH2_W(SH2_W), .ROUND(ROUND), .SAT(SAT), .SYM(SYM)
    ) u_gre (
        .clk(clk), .acc(acc_re), .mult(g_mult[a_bank]), .sh2(g_sh[a_bank]), .y(out_re), .ovf(o_re)
    );
    gain_stage #(
        .ACC_W(ACC_W), .MID_W(MID_W), .MULT_W(MULT_W), .OUT_W(OUT_W), .SH1(COEF_W - 1),
        .SH2_W(SH2_W), .ROUND(ROUND), .SAT(SAT), .SYM(SYM)
    ) u_gim (
        .clk(clk), .acc(acc_im), .mult(g_mult[a_bank]), .sh2(g_sh[a_bank]), .y(out_im), .ovf(o_im)
    );
    assign out_valid = g_vld[2];
    assign ovf = out_valid & (o_re | o_im);

`ifdef FORMAL
    // nobody writes the taps or the gain of a bank while a sample that uses this bank is in the filter
    integer f;
    always @(posedge clk)
        if (!rst) begin
            if (scan) assert (!((coef_we | gain_we) & coef_bank == (take ? in_bank : bank)));
            for (f = 0; f < PIPE; f = f + 1) if (p_vld[f]) assert (!(gain_we & coef_bank == p_bank[f]));
            if (a_done) assert (!(gain_we & coef_bank == a_bank));
        end
`endif

`ifndef SYNTHESIS
    initial
        if (T < 2) begin
            $display("%m: PAR is too large, every lane needs at least 2 clocks per sample");
            $finish;
        end
`endif
endmodule
