// ofdm_ref_base: shared DVB-T (MODE=0) and DAB+ (MODE=1) symbol-remodulation reference pipeline.
module ofdm_ref_base #(
    parameter MODE = 0, parameter LOG2_N = (MODE == 1) ? 11 : 13, parameter LEVELS = 8,
    parameter UP = (MODE == 1) ? 64 : 32, parameter DOWN = (MODE == 1) ? 625 : 35,
    parameter N_TAPS = 895, parameter PAR_A = 2, parameter PAR_B = 2,
    parameter LAG = (MODE == 1) ? 2048 : 8960, parameter SYM_LEN = (MODE == 1) ? 2552 : 10080,
    parameter BIN = 32, parameter N_SYM = 8, parameter ACC_W = 48, parameter TAG_W = 16,
    parameter RW = LOG2_N - 3, parameter GW = $clog2(SYM_LEN / BIN),
    parameter EXT_MEM = 0, parameter EXT_AW = 24, parameter TELEM = 0
) (
    input wire clk, rst, a_we, b_we, tap_first, input wire signed [17:0] tap, a_mult,
    input wire [4:0] a_sh, input wire signed [17:0] b_mult, input wire [4:0] b_sh,
    input wire tw_we, eq_we, tab_first, input wire [17:0] tab_a, tab_b,
    input wire run, arm, input wire [31:0] start, output reg [31:0] count, output reg running,
    input wire use_new, input wire [31:0] nco, input wire [23:0] null_thresh, input wire [1:0] sp0,
    input wire dc_zero, track_clock, gc_go, output wire gc_done, input wire [GW-1:0] gc_adr,
    output wire signed [ACC_W-1:0] gc_re, gc_im, input wire in_valid, input wire signed [15:0] in_re, in_im,
    output reg out_valid, output reg [31:0] s, r, input wire [3:0] row_first,
    input wire row_auto, row_done, output wire row_valid, output wire [TAG_W-1:0] row_tag,
    input wire [RW-1:0] row_adr, output wire [35:0] row_data, output wire sym_valid,
    output wire [TAG_W-1:0] sym_tag, output wire [31:0] sym_phase, sym_slope,
    output wire [1:0] sym_stretch, output wire sym_tps_neg, output wire [39:0] sym_distance,
    output reg lost, output wire ovf, ext_we, ext_re, output wire [EXT_AW-1:0] ext_waddr, ext_raddr,
    output wire [31:0] ext_wdata, input wire [31:0] ext_rdata,
    output wire sym_word_valid, output wire [29:0] sym_word, output wire [47:0] mer_err_pwr, mer_ref_pwr
);
    localparam DELAY = 2 * SYM_LEN, DEPTH = DELAY + 128, AW = $clog2(DEPTH);
    wire a_rdy, a_vld, a_ovf, a_fd, x_vld, x_late, x_ovf, b_rdy, b_vld, b_ovf, b_fd;
    wire signed [15:0] a_re, a_im, x_re, x_im, b_re, b_im;
    resample_poly #(.UP(UP), .DOWN(DOWN), .N_TAPS(N_TAPS), .PAR(PAR_A), .MID_W(25)) u_a (
        .clk(clk), .rst(rst), .coef_we(a_we), .coef_first(tap_first), .coef(tap), .gain_mult(a_mult), .gain_sh(a_sh),
        .in_valid(in_valid), .in_ready(a_rdy), .in_last(1'b0), .in_re(in_re), .in_im(in_im), .out_valid(a_vld),
        .out_re(a_re), .out_im(a_im), .frame_done(a_fd), .ovf(a_ovf));
    reg armed; reg [31:0] at; wire begin_now = armed & (count == at);
    always @(posedge clk) if (rst) begin count <= 0; armed <= 0; running <= 0; end else begin
        if (a_vld) count <= count + 1'b1; if (arm) begin at <= start; armed <= 1'b1; end
        if (~run) begin armed <= 0; running <= 0; end else if (begin_now) begin armed <= 0; running <= 1'b1; end
    end
    reg q_vld; reg signed [15:0] q_re, q_im;
    always @(posedge clk) begin q_vld <= a_vld & ~rst; q_re <= a_re; q_im <= a_im; end
    generate if (MODE == 1) begin : gen_dab
        dab_remod #(.EXT_MEM(EXT_MEM), .LOG2_N(LOG2_N), .LEVELS(LEVELS), .TAG_W(TAG_W)) u_dec (
            .clk(clk), .rst(rst), .run(running), .nco(nco), .null_thresh(null_thresh), .sp0(sp0), .dc_zero(dc_zero),
            .track_clock(track_clock), .tw_we(tw_we), .tw_first(tab_first), .eq_we(eq_we), .eq_first(tab_first),
            .tab_a(tab_a), .tab_b(tab_b), .in_valid(q_vld), .in_re(q_re), .in_im(q_im), .out_valid(x_vld), .out_re(x_re),
            .out_im(x_im), .row_first(row_first), .row_auto(row_auto), .row_done(row_done), .row_valid(row_valid),
            .row_tag(row_tag), .row_adr(row_adr), .row_data(row_data), .sym_valid(sym_valid), .sym_tag(sym_tag),
            .sym_phase(sym_phase), .sym_slope(sym_slope), .sym_stretch(sym_stretch), .sym_tps_neg(sym_tps_neg),
            .sym_distance(sym_distance), .late(x_late), .ovf(x_ovf), .dqpsk_valid(sym_word_valid),
            .dqpsk_word(sym_word), .mer_err_pwr(mer_err_pwr), .mer_ref_pwr(mer_ref_pwr));
    end else begin : gen_dvbt
        dvbt_remod #(.LOG2_N(LOG2_N), .LEVELS(LEVELS), .TAG_W(TAG_W), .EXT_MEM(EXT_MEM), .TELEM(TELEM)) u_dec (
            .clk(clk), .rst(rst), .run(running), .nco(nco), .sp0(sp0), .dc_zero(dc_zero), .track_clock(track_clock),
            .tw_we(tw_we), .tw_first(tab_first), .eq_we(eq_we), .eq_first(tab_first), .tab_a(tab_a), .tab_b(tab_b),
            .in_valid(q_vld), .in_re(q_re), .in_im(q_im), .out_valid(x_vld), .out_re(x_re), .out_im(x_im),
            .row_first(row_first), .row_auto(row_auto), .row_done(row_done), .row_valid(row_valid), .row_tag(row_tag),
            .row_adr(row_adr), .row_data(row_data), .sym_valid(sym_valid), .sym_tag(sym_tag), .sym_phase(sym_phase),
            .sym_slope(sym_slope), .sym_stretch(sym_stretch), .sym_tps_neg(sym_tps_neg), .sym_distance(sym_distance),
            .late(x_late), .ovf(x_ovf), .qam_valid(sym_word_valid), .qam_word(sym_word),
            .mer_err_pwr(mer_err_pwr), .mer_ref_pwr(mer_ref_pwr));
    end endgenerate
    resample_poly #(.UP(DOWN), .DOWN(UP), .N_TAPS(N_TAPS), .PAR(PAR_B), .MID_W(25)) u_b (
        .clk(clk), .rst(rst), .coef_we(b_we), .coef_first(tap_first), .coef(tap), .gain_mult(b_mult), .gain_sh(b_sh),
        .in_valid(x_vld), .in_ready(b_rdy), .in_last(1'b0), .in_re(x_re), .in_im(x_im), .out_valid(b_vld),
        .out_re(b_re), .out_im(b_im), .frame_done(b_fd), .ovf(b_ovf));
    assign ovf = a_ovf | x_ovf | b_ovf;
    reg [AW-1:0] wp, rp, lp, lead, seen; reg pend, old_req, old_1, new_1, early_1, old_ok_q;
    reg [31:0] z_q, b_q, b_1; wire [31:0] m_q; wire rd_new = pend & ~old_req; wire [AW-1:0] m_wa, m_ra;
    ram_big #(.W(32), .DEPTH(DEPTH), .AW(AW), .EXT_MEM(EXT_MEM)) u_mem (
        .clk(clk), .we(in_valid), .waddr(wp), .wdata({in_re, in_im}), .re(1'b1), .raddr(old_req ? lp : rp), .rdata(m_q),
        .ext_we(ext_we), .ext_waddr(m_wa), .ext_wdata(ext_wdata), .ext_re(ext_re), .ext_raddr(m_ra), .ext_rdata(ext_rdata));
    assign ext_waddr = {{(EXT_AW - AW){1'b0}}, m_wa}; assign ext_raddr = {{(EXT_AW - AW){1'b0}}, m_ra};
    wire early = (lead != DELAY), old_ok = (seen == LAG);
    always @(posedge clk) begin
        if (rst) begin wp <= 0; rp <= 0; lp <= 0; lead <= 0; seen <= 0; pend <= 0; old_req <= 0; old_1 <= 0; new_1 <= 0; lost <= 0; out_valid <= 0; end
        else begin
            old_req <= in_valid; old_1 <= old_req;
            if (in_valid) begin wp <= (wp == DEPTH - 1) ? 0 : wp + 1'b1; if (~old_ok) seen <= seen + 1'b1; end
            if (old_req & old_ok_q) lp <= (lp == DEPTH - 1) ? 0 : lp + 1'b1;
            if (b_vld) pend <= 1'b1; else if (rd_new) pend <= 0;
            if (rd_new) begin if (early) lead <= lead + 1'b1; else rp <= (rp == DEPTH - 1) ? 0 : rp + 1'b1; end
            new_1 <= rd_new; out_valid <= new_1;
            lost <= lost | (in_valid & ~a_rdy) | (x_vld & ~b_rdy) | x_late | (b_vld & pend & ~rd_new);
        end
        if (in_valid) begin z_q <= {in_re, in_im}; old_ok_q <= old_ok; end
        if (b_vld) b_q <= {b_re, b_im}; b_1 <= b_q; early_1 <= early;
        s <= early_1 ? 32'd0 : m_q; r <= use_new ? b_1 : (early_1 ? 32'd0 : m_q);
    end
    guard_corr #(.LAG(LAG), .SYM_LEN(SYM_LEN), .BIN(BIN), .N_SYM(N_SYM), .ACC_W(ACC_W)) u_gc (
        .clk(clk), .rst(rst), .go(gc_go), .done(gc_done), .in_valid(old_1), .in_re(z_q[31:16]), .in_im(z_q[15:0]),
        .old_re(m_q[31:16]), .old_im(m_q[15:0]), .sum_adr(gc_adr), .sum_re(gc_re), .sum_im(gc_im));
endmodule
