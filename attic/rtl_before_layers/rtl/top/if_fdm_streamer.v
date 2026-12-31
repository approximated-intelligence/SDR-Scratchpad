module if_fdm_streamer #(
    parameter LO_PERIOD = 125, DOWN = 5, N_DDC = 75, PAR_DDC = 5, L_SUM = 80000, REC_AW = 17, DOWN2 = 1, N_DDC2 = 95, PAR_DDC2 = 5
,
    parameter N_ANT      = 3,
    parameter PAR_NULL   = 2,
    parameter BYPASS_BF  = 0,
    parameter OF_EXT_MEM = 0
) (
    input wire adc_clk, input wire [13:0] adc_a, adc_b, adc_c, input wire [2:0] adc_or,
    input wire clk, rst, ft_clk, ft_txe_n, output wire ft_wr_n, output wire [31:0] ft_data,
    input wire [15:0] s_awaddr, s_araddr, input wire s_awvalid, s_wvalid, s_bready, s_arvalid, s_rready,
    input wire [31:0] s_wdata, output wire s_awready, s_wready, s_bvalid, s_arready, s_rvalid,
    output wire [1:0] s_bresp, s_rresp, output wire [31:0] s_rdata, output reg irq
);
    localparam ACC_W = 54;
    wire wr_en, rd_en; wire [15:0] wr_addr, rd_addr; wire [31:0] wd; reg [31:0] rd_data;
    axil_slave #(.AW(16), .RD_LAT(2)) u_regs (.clk(clk), .rst(rst), .s_awaddr(s_awaddr), .s_awvalid(s_awvalid),
        .s_awready(s_awready), .s_wdata(s_wdata), .s_wvalid(s_wvalid), .s_wready(s_wready), .s_bresp(s_bresp),
        .s_bvalid(s_bvalid), .s_bready(s_bready), .s_araddr(s_araddr), .s_arvalid(s_arvalid), .s_arready(s_arready),
        .s_rdata(s_rdata), .s_rresp(s_rresp), .s_rvalid(s_rvalid), .s_rready(s_rready), .wr_en(wr_en),
        .wr_addr(wr_addr), .wr_data(wd), .rd_en(rd_en), .rd_addr(rd_addr), .rd_data(rd_data));
    wire [7:0] pg = wr_addr[15:8]; wire [5:0] wa = wr_addr[7:2];
    `define AT(p, a) (wr_en && (pg == p) && (wa == (a >> 2)))
    reg [1:0] run; reg [3:0] usb_sel; reg dvb_run, dab_run; reg [2:0] irq_en;
    reg [17:0] mult [0:1], mult2 [0:1]; reg [4:0] sh [0:1], sh2 [0:1];
    reg [7:0] lo_per [0:1]; reg [31:0] l_sum_r [0:1], dvb_nco, dab_nco;
    reg [10:0] dvb_ctl; reg [23:0] dab_null_th;
    always @(posedge clk) begin
        if (rst) begin {dab_run, dvb_run, usb_sel, run} <= 8'd0; irq_en <= 3'd0; lo_per[0] <= 0; lo_per[1] <= 0; l_sum_r[0] <= 0; l_sum_r[1] <= 0; dvb_ctl <= 11'd2; dvb_nco <= 0; dab_nco <= 0; dab_null_th <= 0; end
        else begin if (`AT(8'h00, 8'h04)) {dab_run, dvb_run, usb_sel, run} <= wd[7:0]; if (`AT(8'h00, 8'h0C)) irq_en <= wd[2:0]; end
        if (`AT(8'h00, 8'h20)) {sh[0], mult[0]} <= wd[22:0]; if (`AT(8'h01, 8'h20)) {sh[1], mult[1]} <= wd[22:0];
            if (`AT(8'h00, 8'h28)) {sh2[0], mult2[0]} <= wd[22:0];
            if (`AT(8'h01, 8'h28)) {sh2[1], mult2[1]} <= wd[22:0];
        if (`AT(8'h00, 8'h2C)) lo_per[0] <= wd[7:0]; if (`AT(8'h01, 8'h2C)) lo_per[1] <= wd[7:0];
        if (`AT(8'h00, 8'h40)) l_sum_r[0] <= wd; if (`AT(8'h01, 8'h40)) l_sum_r[1] <= wd;
        if (`AT(8'h02, 8'h20)) dvb_ctl <= wd[10:0]; if (`AT(8'h02, 8'h24)) dvb_nco <= wd;
        if (`AT(8'h02, 8'h28)) dab_nco <= wd; if (`AT(8'h02, 8'h2C)) dab_null_th <= wd[23:0];
    end
    wire a_vld, a_lost; wire [44:0] a_word;
    cdc_fifo #(.W(45)) u_adc (.wclk(adc_clk), .wdata({adc_or, adc_c, adc_b, adc_a}), .rclk(clk), .rvalid(a_vld), .rdata(a_word), .lost(a_lost));
    reg started; always @(posedge clk) if (rst) started <= 1'b0; else if (a_vld) started <= 1'b1;
    wire [1:0] b_vld, ps_vld, e_ov, e_of, e_dr; wire signed [15:0] s_re [0:1], s_im [0:1], r_re [0:1], r_im [0:1];
    wire [15:0] ps_tag [0:1]; wire [9*ACC_W-1:0] ps [0:1];
    genvar i;
    generate for (i = 0; i < 2; i = i + 1) begin : sl
        if_fdm_slice #(.LO_PERIOD(LO_PERIOD), .DOWN(DOWN), .N_DDC(N_DDC), .PAR_DDC(PAR_DDC), .DOWN2(DOWN2), .N_DDC2(N_DDC2), .PAR_DDC2(PAR_DDC2), .L_SUM(L_SUM), .N_ANT(N_ANT), .PAR_NULL(PAR_NULL), .BYPASS_BF(BYPASS_BF)) u_sl (
            .clk(clk), .rst(rst), .core_rst(rst | ~run[i]), .lo_period(lo_per[i]), .l_sum_cfg(l_sum_r[i]), .lo_we(`AT(i, 8'h10) | `AT(i, 8'h14)), .lo_first(`AT(i, 8'h10)),
            .lo_word(wd), .coef_we(`AT(i, 8'h18) | `AT(i, 8'h1C)), .coef_first(`AT(i, 8'h18)), .coef(wd[17:0]),
            .gain_mult(mult[i]), .gain_sh(sh[i]), .coef2_we(`AT(i, 8'h24)), .gain2_mult(mult2[i]), .gain2_sh(sh2[i]), .w_we(`AT(i, 8'h30) | `AT(i, 8'h34)), .w_first(`AT(i, 8'h30)),
            .w(wd[17:0]), .commit(`AT(i, 8'h38)), .in_valid(a_vld & ~rst), .in_start(~started), .adc_packed(a_word[41:0]),
            .out_valid(b_vld[i]), .s_re(s_re[i]), .s_im(s_im[i]), .r_re(r_re[i]), .r_im(r_im[i]),
            .sum_valid(ps_vld[i]), .sum_tag(ps_tag[i]), .sum_done(`AT(i, 8'h3C)), .sums(ps[i]),
            .err_over(e_ov[i]), .err_ovf(e_of[i]), .err_drop(e_dr[i]));
    end endgenerate
    // 0x208 marks the next word written to any tap or table port (0x200..0x21C) as word 0
    reg tab_first;
    always @(posedge clk) if (rst) tab_first <= 1'b0; else if (wr_en && pg == 8'h02 && wa < 6'd8) tab_first <= (wa == 6'd2);
    wire dvb_vld, dvb_qam_vld, dab_vld, dab_dq_vld; wire [31:0] dvb_s, dvb_r, dab_s, dab_r; wire [29:0] dvb_qam_w, dab_dq_w; wire [47:0] dvb_mer_err, dvb_mer_ref, dab_mer_err, dab_mer_ref;
    ofdm_ref #(.EXT_MEM(OF_EXT_MEM), .TELEM(1)) u_dvb (.ext_we(), .ext_re(), .ext_waddr(), .ext_raddr(), .ext_wdata(), .ext_rdata(32'd0), .clk(clk), .rst(rst | ~dvb_run), .a_we(`AT(8'h02, 8'h00)), .b_we(`AT(8'h02, 8'h04)), .tap_first(tab_first),
        .tap(wd[17:0]), .a_mult(18'sd32768), .a_sh(5'd15), .b_mult(18'sd32768), .b_sh(5'd15), .tw_we(`AT(8'h02, 8'h0C)), .eq_we(`AT(8'h02, 8'h10)),
        .tab_first(tab_first), .tab_a(18'd0), .tab_b(wd[17:0]), .run(dvb_run), .arm(`AT(8'h02, 8'h30)), .start(wd), .count(), .running(),
        .use_new(dvb_ctl[0]), .nco(dvb_nco), .sp0(dvb_ctl[4:3]), .dc_zero(dvb_ctl[1]), .track_clock(dvb_ctl[2]), .gc_go(1'b0), .gc_done(), .gc_adr(9'd0), .gc_re(), .gc_im(),
        .in_valid(b_vld[0] & run[0]), .in_re(s_re[0]), .in_im(s_im[0]), .out_valid(dvb_vld), .s(dvb_s), .r(dvb_r), .row_first(dvb_ctl[9:6]),
        .row_auto(dvb_ctl[5]), .row_done(1'b0), .row_valid(), .row_tag(), .row_adr(10'd0), .row_data(), .sym_valid(), .sym_tag(), .sym_phase(),
        .sym_slope(), .sym_stretch(), .sym_tps_neg(), .sym_distance(), .lost(), .ovf(), .qam_valid(dvb_qam_vld), .qam_word(dvb_qam_w), .mer_err_pwr(dvb_mer_err), .mer_ref_pwr(dvb_mer_ref));
    dab_ofdm_ref #(.EXT_MEM(OF_EXT_MEM)) u_dab (.clk(clk), .rst(rst | ~dab_run), .a_we(`AT(8'h02, 8'h14)), .b_we(`AT(8'h02, 8'h18)), .tap_first(tab_first),
        .tap(wd[17:0]), .a_mult(18'sd32768), .a_sh(5'd15), .b_mult(18'sd32768), .b_sh(5'd15), .tw_we(`AT(8'h02, 8'h1C)), .eq_we(1'b0),
        .tab_first(tab_first), .tab_a(wd[17:0]), .tab_b(wd[31:14]), .run(dab_run), .arm(`AT(8'h02, 8'h20)), .start(32'd0), .count(), .running(),
        .use_new(1'b1), .nco(dab_nco), .null_thresh(dab_null_th), .sp0(2'd0), .dc_zero(1'b0), .track_clock(1'b0), .gc_go(1'b0), .gc_done(), .gc_adr(7'd0), .gc_re(), .gc_im(),
        .in_valid(b_vld[1] & run[1]), .in_re(s_re[1]), .in_im(s_im[1]), .out_valid(dab_vld), .s(dab_s), .r(dab_r), .row_first(4'd0),
        .row_auto(1'b0), .row_done(1'b0), .row_valid(), .row_tag(), .row_adr(8'd0), .row_data(), .sym_valid(), .sym_tag(), .sym_phase(),
        .sym_slope(), .sym_stretch(), .sym_tps_neg(), .sym_distance(), .lost(), .ovf(), .dqpsk_valid(dab_dq_vld), .dqpsk_word(dab_dq_w), .mer_err_pwr(dab_mer_err), .mer_ref_pwr(dab_mer_ref));
    wire rec_vld = (usb_sel == 3'd0) ? (b_vld[0] & run[0]) : (usb_sel == 3'd1) ? (b_vld[1] & run[1]) : (usb_sel == 3'd2) ? dvb_vld : (usb_sel == 3'd3) ? dvb_qam_vld : dab_dq_vld;
    wire [29:0] rec_w = (usb_sel == 3'd0) ? {s_re[0][15:1], s_im[0][15:1]} : (usb_sel == 3'd1) ? {s_re[1][15:1], s_im[1][15:1]} : (usb_sel == 3'd2) ? {dvb_r[31:17], dvb_r[15:1]} : (usb_sel == 3'd3) ? dvb_qam_w : dab_dq_w;
    sample_recorder #(.AW(REC_AW)) u_rec (.in_clk(clk), .in_valid(rec_vld), .in_word(rec_w), .tx_clk(ft_clk), .tx_txe_n(ft_txe_n), .tx_wr_n(ft_wr_n), .tx_data(ft_data));
    reg [15:0] ra; wire [3:0] pj = ra[7:3] - 4'd8; wire signed [ACC_W-1:0] pw = ra[8] ? ps[1][pj*ACC_W+:ACC_W] : ps[0][pj*ACC_W+:ACC_W]; wire signed [63:0] px = pw;
    always @(posedge clk) begin
        if (rd_en) ra <= rd_addr;
        irq <= |(irq_en & {|{e_ov, e_of, e_dr, a_lost}, ps_vld});
        case (ra[7:2])
            6'h00: rd_data <= (ra[15:8] == 8'h02) ? dvb_mer_err[31:0] : 32'h4946444D; 6'h01: rd_data <= (ra[15:8] == 8'h02) ? {16'd0, dvb_mer_err[47:32]} : {26'd0, dab_run, dvb_run, usb_sel, run};
                    6'h02: rd_data <= (ra[15:8] == 8'h02) ? dvb_mer_ref[31:0] : 32'd0;
                    6'h03: rd_data <= (ra[15:8] == 8'h02) ? {16'd0, dvb_mer_ref[47:32]} : 32'd0;
                    6'h04: rd_data <= (ra[15:8] == 8'h02) ? dab_mer_err[31:0] : 32'd0;
                    6'h05: rd_data <= (ra[15:8] == 8'h02) ? {16'd0, dab_mer_err[47:32]} : 32'd0;
                    6'h06: rd_data <= (ra[15:8] == 8'h02) ? dab_mer_ref[31:0] : 32'd0;
                    6'h07: rd_data <= (ra[15:8] == 8'h02) ? {16'd0, dab_mer_ref[47:32]} : 32'd0;
            6'h0E: rd_data <= {ra[8] ? ps_tag[1] : ps_tag[0], 15'd0, ra[8] ? ps_vld[1] : ps_vld[0]};
            default: rd_data <= (ra[7:3] >= 5'd8 && ra[7:3] < 5'd17) ? (ra[2] ? px[63:32] : px[31:0]) : 32'd0;
        endcase
    end
    `undef AT
endmodule
