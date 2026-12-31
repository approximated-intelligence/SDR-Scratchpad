`default_nettype none
// dvbt2_ref: DVB-T2 receiver on a stream of DOWN/UP * 64/7 = 10 MS/s up to the rebuilt signal: resampler, dvbt2_remod, resampler back, and the
// received signal next to its clean copy (s, r) at the input rate. Stands in the place of dvbt_ref. It does not decode: cells go to the recorder.
//
// The received samples at 64/7 MS/s are counted from reset; run and arm start the receiver at number start, which has to be the first
// sample behind the P1 symbol of a frame: p1_find gives one. The settings are those of dvbt2_remod.
// The clean copy comes delay samples of the input late: delay = (2 * (2**LOG2_N + guard interval) + gap) * DOWN / UP. It is zero during P1.
// COPY = 1 keeps the received signal for that long, with room for guard intervals up to MAX_GUARD / 256. COPY = 0 saves this memory: s is zero
// then, a filter cannot take the signal out of the received one, but sums of the antennas with r still work. The memory can be outside, see ram_big.
module dvbt2_ref #(
    parameter LOG2_N    = 14,
    parameter UP        = 32,
    parameter DOWN      = 35,
    parameter N_TAPS    = 895,
    parameter PAR       = 2,
    parameter TAG_W     = 16,
    parameter EXT_MEM   = 0,
    parameter COPY      = 1,
    parameter MAX_GUARD = 64,
    parameter SLACK     = 128,
    parameter MUL3      = 0,
    parameter DELAY     = (2 * ((1 << LOG2_N) + (MAX_GUARD << (LOG2_N - 8))) + 2048) / UP * DOWN,
    parameter RW        = LOG2_N - 3,
    parameter EW        = $clog2(DELAY + SLACK)
) (
    input  wire                     clk,
    input  wire                     rst,
    input  wire                     a_we,
    input  wire                     b_we,
    input  wire                     tw_we,
    input  wire                     eq_we,
    input  wire                     kind_we,
    input  wire                     pn_we,
    input  wire        [      15:0] tab_addr,
    input  wire        [      17:0] tab_a,
    input  wire        [      17:0] tab_b,
    output wire                     table_err,
    input  wire signed [      17:0] a_mult,
    input  wire        [       4:0] a_sh,
    input  wire signed [      17:0] b_mult,
    input  wire        [       4:0] b_sh,
    input  wire                     run,
    input  wire                     arm,
    input  wire        [      31:0] start,
    output wire        [      31:0] count,
    output wire                     running,
    input  wire                     use_ref,
    input  wire        [      31:0] delay,
    input  wire        [      31:0] nco,
    input  wire        [       1:0] qam,
    input  wire        [       6:0] guard,
    input  wire        [      11:0] frame_len,
    input  wire        [      12:0] gap,
    input  wire        [       3:0] n_p2,
    input  wire                     closing,
    input  wire        [LOG2_N-1:0] half,
    input  wire        [      17:0] recip,
    input  wire        [       4:0] dx,
    input  wire        [       4:0] dy,
    input  wire        [       6:0] m_mid,
    input  wire        [       6:0] m_low,
    input  wire        [      10:0] prbs_mid,
    input  wire        [      10:0] prbs_low,
    input  wire        [      17:0] amp_sp,
    input  wire        [      17:0] amp_cp,
    input  wire                     dc_zero,
    input  wire                     track_clock,
    input  wire                     in_valid,
    input  wire signed [      15:0] in_re,
    input  wire signed [      15:0] in_im,
    output wire                     out_valid,
    output wire        [      31:0] s,
    output wire        [      31:0] r,
    output wire                     cell_valid,
    output wire                     cell_low,
    output wire signed [      17:0] cell_re,
    output wire signed [      17:0] cell_im,
    input  wire        [       6:0] row_first,
    input  wire                     row_auto,
    input  wire                     row_done,
    output wire                     row_valid,
    output wire        [ TAG_W-1:0] row_tag,
    output wire        [      11:0] row_no,
    input  wire        [    RW-1:0] row_adr,
    output wire        [      35:0] row_data,
    output wire                     sym_valid,
    output wire                     sym_parity,
    output wire        [ TAG_W-1:0] sym_tag,
    output wire        [      11:0] sym_no,
    output wire        [      31:0] sym_phase,
    output wire        [      31:0] sym_slope,
    output wire        [       1:0] sym_stretch,
    output wire        [      39:0] sym_distance,
    output wire        [      47:0] mer_err_pwr,
    output wire        [      47:0] mer_ref_pwr,
    input  wire                     p1_go,
    input  wire        [      31:0] p1_span,
    output wire                     p1_done,
    output wire        [      31:0] p1_place,
    output wire signed [      31:0] p1_re,
    output wire signed [      31:0] p1_im,
    output reg                      lost,
    output reg                      ovf,
    output wire                     ext_we,
    output wire        [    EW-1:0] ext_waddr,
    output wire        [      31:0] ext_wdata,
    output wire                     ext_re,
    output wire        [    EW-1:0] ext_raddr,
    input  wire        [      31:0] ext_rdata
);
    localparam N_TW = 256 + (1 << (LOG2_N - 8)), N_EQ = 435 * ((1 << LOG2_N) / 512) + 1;
    wire a_rdy, a_vld, a_ovf, a_err, b_rdy, b_vld, b_ovf, b_err, x_late, x_ovf, al_lost, w_lost;
    wire signed [15:0] a_re, a_im, b_re, b_im, x_re, x_im;
    assign table_err = a_err | b_err | (tw_we & (tab_addr >= N_TW)) | ((eq_we | kind_we) & (tab_addr >= N_EQ)) | (pn_we & (|tab_addr[15:8]));
    resample_poly #(.UP(UP), .DOWN(DOWN), .N_TAPS(N_TAPS), .PAR(PAR), .MID_W(25), .LUT(1)) u_a (
        .clk(clk), .rst(rst), .coef_we(a_we), .coef_addr(tab_addr), .coef_err(a_err), .coef(tab_b), .gain_mult(a_mult), .gain_sh(a_sh),
        .in_valid(in_valid), .in_ready(a_rdy), .in_last(1'b0), .in_re(in_re), .in_im(in_im), .out_valid(a_vld), .out_re(a_re),
        .out_im(a_im), .frame_done(), .ovf(a_ovf)
    );
    start_at u_start (
        .clk(clk), .rst(rst), .in_valid(a_vld), .run(run), .arm(arm), .at(start), .count(count), .running(running)
    );
    p1_find #(.MUL3(MUL3)) u_p1 (
        .clk(clk), .rst(rst), .go(p1_go), .span(p1_span), .done(p1_done), .in_valid(a_vld), .in_re(a_re), .in_im(a_im), .number(count),
        .place(p1_place), .peak_re(p1_re), .peak_im(p1_im)
    );
    // running is one clock late: so are the samples
    reg q_vld;
    reg signed [15:0] q_re, q_im;
    wire tick, tick_on, x_vld, x_end;
    dvbt2_remod #(.LOG2_N(LOG2_N), .TAG_W(TAG_W), .MUL3(MUL3)) u_rx (
        .clk(clk), .rst(rst), .run(running), .nco(nco), .qam(qam), .guard(guard), .frame_len(frame_len), .gap(gap), .n_p2(n_p2),
        .closing(closing), .half(half), .recip(recip), .dx(dx), .dy(dy), .m_mid(m_mid), .m_low(m_low), .prbs_mid(prbs_mid),
        .prbs_low(prbs_low), .amp_sp(amp_sp), .amp_cp(amp_cp), .dc_zero(dc_zero), .track_clock(track_clock), .tw_we(tw_we),
        .tw_addr(tab_addr), .eq_we(eq_we), .eq_addr(tab_addr), .kind_we(kind_we), .pn_we(pn_we), .tab_a(tab_a), .tab_b(tab_b),
        .in_valid(q_vld), .in_re(q_re), .in_im(q_im), .tick(tick), .tick_on(tick_on), .out_valid(x_vld), .out_end(x_end), .out_re(x_re),
        .out_im(x_im), .row_first(row_first), .row_auto(row_auto), .row_done(row_done), .row_valid(row_valid), .row_tag(row_tag), .row_no(row_no),
        .row_adr(row_adr), .row_data(row_data), .sym_valid(sym_valid), .sym_tag(sym_tag), .sym_phase(sym_phase), .sym_slope(sym_slope),
        .sym_stretch(sym_stretch), .sym_no(sym_no), .sym_distance(sym_distance), .late(x_late), .ovf(x_ovf), .cell_valid(cell_valid),
        .cell_low(cell_low), .cell_re(cell_re), .cell_im(cell_im), .sym_parity(sym_parity), .mer_err_pwr(mer_err_pwr),
        .mer_ref_pwr(mer_ref_pwr)
    );

    // One sample out for one in, gap samples later: so the pause behind the last symbol of a frame can be filled with zeros. The buffer is
    // sometimes full and sometimes empty then: first a sample leaves it, if there is one, then the new one goes in.
    reg [12:0] wait_n, pad_n;
    reg w_vld, w_vld_1, y_vld, want;
    reg [32:0] w_word;
    reg [31:0] y;
    wire f_vld;
    wire [32:0] f_word;
    wire step = tick & tick_on;
    wire waiting = (wait_n != gap);
    wire padding = (pad_n != 13'd0);
    wire pop = want & f_vld;
    stream_fifo #(.W(33), .AW(11)) u_wait (
        .clk(clk), .rst(rst | ~running), .in_valid(w_vld_1), .in_ready(), .in_data(w_word), .out_valid(f_vld), .out_ready(pop),
        .out_data(f_word), .count(), .lost(w_lost)
    );
    always @(posedge clk) begin
        q_vld   <= a_vld & ~rst;
        q_re    <= a_re;
        q_im    <= a_im;
        w_vld   <= x_vld;
        w_vld_1 <= w_vld;
        if (x_vld) w_word <= {x_end, x_re, x_im};
        y_vld <= ~rst & (pop | (tick & ~(step & ~waiting & ~padding)));
        y     <= pop ? f_word[31:0] : 32'd0;
        if (rst | ~running) begin
            wait_n <= 13'd0;
            pad_n  <= 13'd0;
            want   <= 1'b0;
        end else begin
            if (step & waiting) wait_n <= wait_n + 1'b1;
            if (pop & f_word[32]) pad_n <= gap;
            else if (step & ~waiting & padding) pad_n <= pad_n - 1'b1;
            if (step & ~waiting & ~padding) want <= 1'b1;
            else if (pop) want <= 1'b0;
        end
        lost <= ~rst & ((in_valid & ~a_rdy) | (y_vld & ~b_rdy) | x_late | al_lost | w_lost | (step & want));
        ovf  <= ~rst & (a_ovf | x_ovf | b_ovf);
    end
    resample_poly #(.UP(DOWN), .DOWN(UP), .N_TAPS(N_TAPS), .PAR(PAR), .MID_W(25), .LUT(1)) u_b (
        .clk(clk), .rst(rst), .coef_we(b_we), .coef_addr(tab_addr), .coef_err(b_err), .coef(tab_b), .gain_mult(b_mult), .gain_sh(b_sh),
        .in_valid(y_vld), .in_ready(b_rdy), .in_last(1'b0), .in_re(y[31:16]), .in_im(y[15:0]), .out_valid(b_vld), .out_re(b_re),
        .out_im(b_im), .frame_done(), .ovf(b_ovf)
    );
    generate
        if (COPY) begin : g_copy
            ref_align #(.DELAY(DELAY), .SLACK(SLACK), .LAG(1), .EXT_MEM(EXT_MEM), .AW(EW)) u_align (
                .clk(clk), .rst(rst), .delay(delay), .use_ref(use_ref), .in_valid(in_valid), .in_word({in_re, in_im}), .ref_valid(b_vld),
                .ref_word({b_re, b_im}), .out_valid(out_valid), .s(s), .r(r), .old_valid(), .new_word(), .old_word(), .lost(al_lost),
                .ext_we(ext_we), .ext_waddr(ext_waddr), .ext_wdata(ext_wdata), .ext_re(ext_re), .ext_raddr(ext_raddr), .ext_rdata(ext_rdata)
            );
        end else begin : g_clean
            assign out_valid = b_vld;
            assign s         = 32'd0;
            assign r         = {b_re, b_im};
            assign al_lost   = 1'b0;
            assign {ext_we, ext_waddr, ext_wdata, ext_re, ext_raddr} = 0;
        end
    endgenerate
endmodule
