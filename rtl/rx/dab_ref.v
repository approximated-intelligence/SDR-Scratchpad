`default_nettype none
// dab_ref: DAB receiver on a stream of 625/128 * 2.048 = 10 MS/s: resampler, search for the null symbol, dab_remod, and the received signal
// next to its clean copy (s, r) at 2.048 MS/s.
//
// run starts it: with find = 1 at the frame after the next null symbol, otherwise at the sample count start after arm.
// guard sums: see guard_corr, bins of 22 samples, 2552 samples per symbol; their angle is the carrier offset for nco.
module dab_ref #(
    parameter UP      = 128,
    parameter DOWN    = 625,
    parameter N_TAPS  = 8191,
    parameter PAR     = 1,
    parameter SYMBOLS = 76,
    parameter N_SYM   = 8,
    parameter ACC_W   = 48
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    tap_we,
    input  wire                    tw_we,
    input  wire                    pr_we,
    input  wire        [     15:0] tab_addr,
    input  wire        [     17:0] tab_a,
    input  wire        [     17:0] tab_b,
    output wire                    table_err,
    input  wire signed [     17:0] gain_mult,
    input  wire        [      4:0] gain_sh,
    input  wire                    run,
    input  wire                    find,
    input  wire                    arm,
    input  wire        [     31:0] start,
    output wire        [     31:0] count,
    output wire                    running,
    output wire                    found,
    output wire        [     31:0] found_at,
    input  wire        [     31:0] nco,
    input  wire                    track_nco,
    input  wire                    track_clock,
    input  wire                    use_ref,
    input  wire                    in_valid,
    input  wire signed [     15:0] in_re,
    input  wire signed [     15:0] in_im,
    output wire                    out_valid,
    output wire        [     31:0] s,
    output wire        [     31:0] r,
    output wire                    soft_valid,
    output wire        [      6:0] soft_sym,
    output wire        [     10:0] soft_n,
    output wire signed [      3:0] soft_re,
    output wire signed [      3:0] soft_im,
    output wire                    sym_valid,
    output wire        [      6:0] sym_no,
    output wire signed [     31:0] sym_freq,
    output wire signed [      7:0] frame_shift,
    output wire        [     47:0] sym_size,
    output wire        [     47:0] sym_apart,
    input  wire                    gc_go,
    output wire                    gc_done,
    input  wire        [      6:0] gc_adr,
    output wire signed [ACC_W-1:0] gc_re,
    output wire signed [ACC_W-1:0] gc_im,
    output reg                     lost,
    output reg                     ovf
);
    localparam [31:0] FRAME = SYMBOLS * 2552 + 2656;
    wire a_rdy, a_vld, a_ovf, a_err, d_err, x_vld, x_late, x_ovf, al_lost, old_vld;
    wire signed [15:0] a_re, a_im, x_re, x_im;
    wire [31:0] new_w, old_w;
    assign table_err = a_err | d_err;
    resample_poly #(.UP(UP), .DOWN(DOWN), .N_TAPS(N_TAPS), .PAR(PAR), .MID_W(25)) u_rate (
        .clk(clk), .rst(rst), .coef_we(tap_we), .coef_addr(tab_addr), .coef_err(a_err), .coef(tab_b), .gain_mult(gain_mult),
        .gain_sh(gain_sh), .in_valid(in_valid), .in_ready(a_rdy), .in_last(1'b0), .in_re(in_re), .in_im(in_im), .out_valid(a_vld),
        .out_re(a_re), .out_im(a_im), .frame_done(), .ovf(a_ovf)
    );
    null_find u_find (
        .clk(clk), .rst(rst), .in_valid(a_vld), .in_re(a_re), .in_im(a_im), .count(count), .found(found), .at(found_at)
    );
    reg found_1;
    always @(posedge clk) found_1 <= found & find & run & ~running;
    start_at u_start (
        .clk(clk), .rst(rst), .in_valid(a_vld), .run(run), .arm(arm | found_1), .at(found_1 ? found_at + FRAME - 32'd160 : start),
        .count(count), .running(running)
    );
    // running is one clock late: so are the samples
    reg q_vld;
    reg signed [15:0] q_re, q_im;
    always @(posedge clk) begin
        q_vld <= a_vld & ~rst;
        q_re  <= a_re;
        q_im  <= a_im;
        lost  <= ~rst & ((in_valid & ~a_rdy) | x_late | al_lost);
        ovf   <= ~rst & (a_ovf | x_ovf);
    end
    dab_remod #(.SYMBOLS(SYMBOLS)) u_rx (
        .clk(clk), .rst(rst), .run(running), .nco(nco), .track_nco(track_nco), .track_clock(track_clock), .tw_we(tw_we), .pr_we(pr_we),
        .tab_addr(tab_addr), .tab_a(tab_a), .tab_b(tab_b), .table_err(d_err), .in_valid(q_vld), .in_re(q_re), .in_im(q_im),
        .out_valid(x_vld), .out_re(x_re), .out_im(x_im), .soft_valid(soft_valid), .soft_sym(soft_sym), .soft_n(soft_n),
        .soft_re(soft_re), .soft_im(soft_im), .sym_valid(sym_valid), .sym_no(sym_no), .sym_freq(sym_freq), .frame_shift(frame_shift),
        .sym_size(sym_size), .sym_apart(sym_apart), .late(x_late), .ovf(x_ovf)
    );
    ref_align #(.DELAY(2 * 2552), .SLACK(300), .LAG(2048)) u_align (
        .clk(clk), .rst(rst), .delay(2 * 2552), .use_ref(use_ref), .in_valid(q_vld), .in_word({q_re, q_im}), .ref_valid(x_vld), .ref_word({x_re, x_im}),
        .out_valid(out_valid), .s(s), .r(r), .old_valid(old_vld), .new_word(new_w), .old_word(old_w), .lost(al_lost),
        .ext_we(), .ext_waddr(), .ext_wdata(), .ext_re(), .ext_raddr(), .ext_rdata(32'd0)
    );
    guard_corr #(.LAG(2048), .SYM_LEN(2552), .BIN(22), .N_SYM(N_SYM), .ACC_W(ACC_W)) u_guard (
        .clk(clk), .rst(rst), .go(gc_go), .done(gc_done), .in_valid(old_vld), .in_re(new_w[31:16]), .in_im(new_w[15:0]),
        .old_re(old_w[31:16]), .old_im(old_w[15:0]), .sum_adr(gc_adr), .sum_re(gc_re), .sum_im(gc_im)
    );
endmodule
