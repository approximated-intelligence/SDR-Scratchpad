`default_nettype none
// dvbt_ref: DVB-T receiver on a stream of DOWN/UP * 64/7 = 10 MS/s: resampler, dvbt_remod, resampler back, and the received signal next to
// its clean copy (s, r) at the input rate. The cells go to dvbt_decoder.
//
// The received samples at 64/7 MS/s are counted from reset; run and arm start the receiver at number start, which has to be the
// first sample of a guard interval (guard sums: see guard_corr, in samples of the input).
// The long delay memory can be outside, see ram_big.
module dvbt_ref #(
    parameter LOG2_N  = 13,
    parameter UP      = 32,
    parameter DOWN    = 35,
    parameter N_TAPS  = 895,
    parameter PAR     = 2,
    parameter BIN     = 32,
    parameter N_SYM   = 8,
    parameter ACC_W   = 48,
    parameter TAG_W   = 16,
    parameter EXT_MEM = 0,
    parameter LAG     = (1 << LOG2_N) / UP * DOWN,
    parameter SYM_LEN = LAG / 8 * 9,
    parameter SLACK   = 128,
    parameter RW      = LOG2_N - 3,
    parameter GW      = $clog2(SYM_LEN / BIN),
    parameter EW      = $clog2(2 * SYM_LEN + SLACK)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    a_we,
    input  wire                    b_we,
    input  wire                    tw_we,
    input  wire                    eq_we,
    input  wire        [     15:0] tab_addr,
    input  wire        [     17:0] tab_a,
    input  wire        [     17:0] tab_b,
    output wire                    table_err,
    input  wire signed [     17:0] a_mult,
    input  wire        [      4:0] a_sh,
    input  wire signed [     17:0] b_mult,
    input  wire        [      4:0] b_sh,
    input  wire                    run,
    input  wire                    arm,
    input  wire        [     31:0] start,
    output wire        [     31:0] count,
    output wire                    running,
    input  wire                    use_ref,
    input  wire        [     31:0] nco,
    input  wire        [      1:0] qam,
    input  wire        [      1:0] sp0,
    input  wire                    dc_zero,
    input  wire                    track_clock,
    input  wire                    in_valid,
    input  wire signed [     15:0] in_re,
    input  wire signed [     15:0] in_im,
    output wire                    out_valid,
    output wire        [     31:0] s,
    output wire        [     31:0] r,
    output wire                    cell_valid,
    output wire                    cell_low,
    output wire signed [     17:0] cell_re,
    output wire signed [     17:0] cell_im,
    input  wire        [      3:0] row_first,
    input  wire                    row_auto,
    input  wire                    row_done,
    output wire                    row_valid,
    output wire        [TAG_W-1:0] row_tag,
    input  wire        [   RW-1:0] row_adr,
    output wire        [     35:0] row_data,
    output wire                    sym_valid,
    output wire                    sym_parity,
    output wire        [TAG_W-1:0] sym_tag,
    output wire        [     31:0] sym_phase,
    output wire        [     31:0] sym_slope,
    output wire        [      1:0] sym_stretch,
    output wire                    sym_tps_neg,
    output wire        [     39:0] sym_distance,
    output wire        [     47:0] mer_err_pwr,
    output wire        [     47:0] mer_ref_pwr,
    input  wire                    gc_go,
    output wire                    gc_done,
    input  wire        [   GW-1:0] gc_adr,
    output wire signed [ACC_W-1:0] gc_re,
    output wire signed [ACC_W-1:0] gc_im,
    output reg                     lost,
    output reg                     ovf,
    output wire                    ext_we,
    output wire        [   EW-1:0] ext_waddr,
    output wire        [     31:0] ext_wdata,
    output wire                    ext_re,
    output wire        [   EW-1:0] ext_raddr,
    input  wire        [     31:0] ext_rdata
);
    wire a_rdy, a_vld, a_ovf, a_err, b_rdy, b_vld, b_ovf, b_err, x_vld, x_late, x_ovf, al_lost, old_vld;
    wire signed [15:0] a_re, a_im, b_re, b_im, x_re, x_im;
    wire [31:0] new_w, old_w;
    localparam [31:0] TWO_SYM = 2 * SYM_LEN;
    localparam N_TW = 1 << (LOG2_N - 2), N_EQ = 1704 * ((1 << LOG2_N) / 2048) + 1;
    assign table_err = a_err | b_err | (tw_we & (tab_addr >= N_TW)) | (eq_we & (tab_addr >= N_EQ));
    resample_poly #(.UP(UP), .DOWN(DOWN), .N_TAPS(N_TAPS), .PAR(PAR), .MID_W(25)) u_a (
        .clk(clk), .rst(rst), .coef_we(a_we), .coef_addr(tab_addr), .coef_err(a_err), .coef(tab_b), .gain_mult(a_mult), .gain_sh(a_sh),
        .in_valid(in_valid), .in_ready(a_rdy), .in_last(1'b0), .in_re(in_re), .in_im(in_im), .out_valid(a_vld), .out_re(a_re),
        .out_im(a_im), .frame_done(), .ovf(a_ovf)
    );
    start_at u_start (
        .clk(clk), .rst(rst), .in_valid(a_vld), .run(run), .arm(arm), .at(start), .count(count), .running(running)
    );
    // running is one clock late: so are the samples
    reg q_vld;
    reg signed [15:0] q_re, q_im;
    always @(posedge clk) begin
        q_vld <= a_vld & ~rst;
        q_re  <= a_re;
        q_im  <= a_im;
        lost  <= ~rst & ((in_valid & ~a_rdy) | (x_vld & ~b_rdy) | x_late | al_lost);
        ovf   <= ~rst & (a_ovf | x_ovf | b_ovf);
    end
    dvbt_remod #(.LOG2_N(LOG2_N), .TAG_W(TAG_W)) u_rx (
        .clk(clk), .rst(rst), .run(running), .nco(nco), .qam(qam), .sp0(sp0), .dc_zero(dc_zero), .track_clock(track_clock), .tw_we(tw_we),
        .tw_addr(tab_addr), .eq_we(eq_we), .eq_addr(tab_addr), .tab_a(tab_a), .tab_b(tab_b), .in_valid(q_vld), .in_re(q_re), .in_im(q_im),
        .out_valid(x_vld), .out_re(x_re), .out_im(x_im), .row_first(row_first), .row_auto(row_auto), .row_done(row_done),
        .row_valid(row_valid), .row_tag(row_tag), .row_adr(row_adr), .row_data(row_data), .sym_valid(sym_valid), .sym_tag(sym_tag),
        .sym_phase(sym_phase), .sym_slope(sym_slope), .sym_stretch(sym_stretch), .sym_tps_neg(sym_tps_neg),
        .sym_distance(sym_distance), .late(x_late), .ovf(x_ovf), .cell_valid(cell_valid), .cell_low(cell_low), .cell_re(cell_re),
        .cell_im(cell_im), .sym_parity(sym_parity), .mer_err_pwr(mer_err_pwr), .mer_ref_pwr(mer_ref_pwr)
    );
    resample_poly #(.UP(DOWN), .DOWN(UP), .N_TAPS(N_TAPS), .PAR(PAR), .MID_W(25)) u_b (
        .clk(clk), .rst(rst), .coef_we(b_we), .coef_addr(tab_addr), .coef_err(b_err), .coef(tab_b), .gain_mult(b_mult), .gain_sh(b_sh),
        .in_valid(x_vld), .in_ready(b_rdy), .in_last(1'b0), .in_re(x_re), .in_im(x_im), .out_valid(b_vld), .out_re(b_re),
        .out_im(b_im), .frame_done(), .ovf(b_ovf)
    );
    ref_align #(.DELAY(2 * SYM_LEN), .SLACK(SLACK), .LAG(LAG), .EXT_MEM(EXT_MEM), .AW(EW)) u_align (
        .clk(clk), .rst(rst), .delay(TWO_SYM), .use_ref(use_ref), .in_valid(in_valid), .in_word({in_re, in_im}), .ref_valid(b_vld), .ref_word({b_re, b_im}),
        .out_valid(out_valid), .s(s), .r(r), .old_valid(old_vld), .new_word(new_w), .old_word(old_w), .lost(al_lost), .ext_we(ext_we),
        .ext_waddr(ext_waddr), .ext_wdata(ext_wdata), .ext_re(ext_re), .ext_raddr(ext_raddr), .ext_rdata(ext_rdata)
    );
    guard_corr #(.LAG(LAG), .SYM_LEN(SYM_LEN), .BIN(BIN), .N_SYM(N_SYM), .ACC_W(ACC_W)) u_guard (
        .clk(clk), .rst(rst), .go(gc_go), .done(gc_done), .in_valid(old_vld), .in_re(new_w[31:16]), .in_im(new_w[15:0]),
        .old_re(old_w[31:16]), .old_im(old_w[15:0]), .sum_adr(gc_adr), .sum_re(gc_re), .sum_im(gc_im)
    );
endmodule
