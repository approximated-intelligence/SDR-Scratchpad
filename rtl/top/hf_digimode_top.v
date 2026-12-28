// hf_digimode_top: parameterized HF digital-mode coprocessor (DDC + FSK/PSK + Dechirp + FHT + LDPC/RS/Golay/Viterbi/Fano/Sync/CRC).
module hf_digimode_top #(
    parameter LO_PERIOD = 8,
    parameter DOWN      = 5,
    parameter N_DDC     = 75,
    parameter PAR_DDC   = 5,
    parameter LDPC_N    = 174,
    parameter LDPC_K    = 91,
    parameter LDPC_EDGE = 539,
    parameter LDPC_RROM = "data/rom/ft8_174_91_row_end.hex",
    parameter LDPC_CROM = "data/rom/ft8_174_91_edge_col.hex",
    parameter RS_M      = 6,
    parameter RS_N      = 63,
    parameter RS_K      = 12,
    parameter RS_EROM   = "data/rom/gf64_exp.hex",
    parameter RS_LROM   = "data/rom/gf64_log.hex",
    parameter GOLAY_ROM = "data/rom/golay24_p.hex",
    parameter VIT_K     = 5,
    parameter [VIT_K-1:0] VIT_G0 = 5'h19,
    parameter [VIT_K-1:0] VIT_G1 = 5'h17,
    parameter CRC_W     = 14,
    parameter [CRC_W-1:0] CRC_POLY = 14'h2757,
    parameter FHT_LOG2  = 6,
    parameter CSS_LOG2  = 6,
    parameter SYNC_LEN  = 79,
    parameter SYNC_N    = 21,
    parameter SYNC_TONE = 8,
    parameter SYNC_PROM = "data/rom/ft8_sync_pos.hex",
    parameter SYNC_TROM = "data/rom/ft8_sync_tone.hex",
    parameter FANO_K    = 32,
    parameter FANO_BITS = 81,
    parameter [FANO_K-1:0] FANO_P0 = 32'hF2D05351,
    parameter [FANO_K-1:0] FANO_P1 = 32'hE4613C47,
    parameter LDPC_GROM = "data/rom/ft8_174_91_g.hex",
    parameter FFT_N     = 288,
    parameter FFT_STG   = 7,
    parameter FFT_SROM  = "data/rom/fft_288_stages.hex",
    parameter FFT_TROM  = "data/rom/fft_288_tw.hex",
    parameter FFT_RROM  = "data/rom/fft_288_rev.hex",
    parameter FFT_KROM  = "data/rom/fft_288_kernel.hex"
) (
    input  wire        clk,
    input  wire        rst,
    input  wire        i2s_en, output wire i2s_scki, i2s_bck, i2s_lrck, input wire i2s_dout,
    input  wire        in_valid,
    input  wire signed [15:0] in_re,
    input  wire signed [15:0] in_im,
    input  wire [15:0] s_awaddr,
    input  wire        s_awvalid,
    output wire        s_awready,
    input  wire [31:0] s_wdata,
    input  wire        s_wvalid,
    output wire        s_wready,
    output wire [ 1:0] s_bresp,
    output wire        s_bvalid,
    input  wire        s_bready,
    input  wire [15:0] s_araddr,
    input  wire        s_arvalid,
    output wire        s_arready,
    output wire [31:0] s_rdata,
    output wire [ 1:0] s_rresp,
    output wire        s_rvalid,
    input  wire        s_rready,
    input  wire        tx_en,
    input  wire [31:0] tx_freq,
    input  wire        tx_valid,
    input  wire signed [15:0] tx_re,
    input  wire signed [15:0] tx_im,
    output wire        tx_out_valid,
    output wire signed [15:0] tx_rf_re,
    output wire signed [15:0] tx_rf_im,
    output wire [15:0] tx_polar_env,
    output wire [23:0] tx_polar_phase
);
    wire wr_en, rd_en; wire [15:0] wr_addr, rd_addr; wire [31:0] wd; reg [31:0] rd_data;
    axil_slave #(.AW(16), .RD_LAT(2)) u_axil (
        .clk(clk), .rst(rst), .s_awaddr(s_awaddr), .s_awvalid(s_awvalid), .s_awready(s_awready),
        .s_wdata(s_wdata), .s_wvalid(s_wvalid), .s_wready(s_wready), .s_bresp(s_bresp), .s_bvalid(s_bvalid), .s_bready(s_bready),
        .s_araddr(s_araddr), .s_arvalid(s_arvalid), .s_arready(s_arready), .s_rdata(s_rdata), .s_rresp(s_rresp), .s_rvalid(s_rvalid), .s_rready(s_rready),
        .wr_en(wr_en), .wr_addr(wr_addr), .wr_data(wd), .rd_en(rd_en), .rd_addr(rd_addr), .rd_data(rd_data)
    );
    wire [5:0] wa = wr_addr[7:2];
    `define W_AT(a) (wr_en && (wa == (a >> 2)))

    reg [7:0] lo_per; reg [17:0] ddc_mult; reg [4:0] ddc_sh; reg [31:0] css_f0, css_mu; reg [23:0] golay_cw;
    always @(posedge clk) begin
        if (rst) begin lo_per <= LO_PERIOD[7:0]; ddc_mult <= 18'd32768; ddc_sh <= 5'd15; css_f0 <= 0; css_mu <= 0; golay_cw <= 0; end
        else begin
            if (`W_AT(8'h08)) {ddc_sh, ddc_mult} <= wd[22:0];
            if (`W_AT(8'h0C)) lo_per <= wd[7:0];
            if (`W_AT(8'h20)) css_f0 <= wd;
            if (`W_AT(8'h24)) css_mu <= wd;
            if (`W_AT(8'h30)) golay_cw <= wd[23:0];
        end
    end

    wire i2s_vld; wire signed [15:0] i2s_re, i2s_im;
    i2s_iq_rx u_i2s (.clk(clk), .rst(rst), .i2s_scki(i2s_scki), .i2s_bck(i2s_bck), .i2s_lrck(i2s_lrck), .i2s_dout(i2s_dout), .iq_valid(i2s_vld), .iq_re(i2s_re), .iq_im(i2s_im));
    wire d_vld; wire signed [15:0] d_re, d_im;
    ddc #(.LO_PERIOD(LO_PERIOD), .DOWN(DOWN), .N_TAPS(N_DDC), .PAR(PAR_DDC)) u_ddc (
        .clk(clk), .rst(rst), .lo_period(lo_per), .lo_we(`W_AT(8'h10) | `W_AT(8'h14)), .lo_first(`W_AT(8'h10)),
        .lo_re(wd[15:0]), .lo_im(wd[31:16]), .coef_we(`W_AT(8'h18) | `W_AT(8'h1C)), .coef_first(`W_AT(8'h18)), .coef(wd[17:0]),
        .gain_mult(ddc_mult), .gain_sh(ddc_sh), .coef2_we(1'b0), .gain2_mult(18'd0), .gain2_sh(5'd0),
        .in_valid(i2s_en ? i2s_vld : in_valid), .in_start(1'b0), .in_last(1'b0), .in_re(i2s_en ? i2s_re : in_re), .in_im(i2s_en ? i2s_im : in_im), .out_valid(d_vld), .out_re(d_re), .out_im(d_im), .frame_done(), .overrun(), .ovf()
    );

    wire dm_vld, fsk_b; wire signed [23:0] inst_f; wire [15:0] inst_m; wire [1:0] dpsk_d;
    fsk_psk_demod #(.W(16), .ZW(24)) u_demod (.clk(clk), .rst(rst), .in_valid(d_vld), .in_re(d_re), .in_im(d_im), .out_valid(dm_vld), .inst_freq(inst_f), .inst_mag(inst_m), .dpsk_dibit(dpsk_d), .fsk_bit(fsk_b));

    wire css_vld; wire [CSS_LOG2-1:0] css_bin; wire [36:0] css_pwr;
    dechirp_fft #(.LOG2_N(CSS_LOG2), .X_W(16)) u_css (
        .clk(clk), .rst(rst), .tw_we(`W_AT(8'h28) | `W_AT(8'h2C)), .tw_first(`W_AT(8'h28)), .tw_cos(wd[31:14]), .tw_sin({wd[13:0], 4'd0}),
        .sym_start(`W_AT(8'h04) && wd[0]), .chirp_f0(css_f0), .chirp_mu(css_mu), .in_valid(d_vld), .in_re(d_re), .in_im(d_im), .sym_valid(css_vld), .peak_bin(css_bin), .peak_pwr(css_pwr)
    );

    wire fht_busy, fht_done; wire signed [15+FHT_LOG2:0] fht_q;
    fht_engine #(.LOG2_N(FHT_LOG2), .IN_W(16)) u_fht (.clk(clk), .rst(rst), .in_valid(`W_AT(8'h40)), .in_addr(wd[16+FHT_LOG2-1:16]), .in_data(wd[15:0]), .start(`W_AT(8'h04) && wd[1]), .busy(fht_busy), .done(fht_done), .out_addr(rd_addr[2+FHT_LOG2-1:2]), .out_data(fht_q));

    wire ldpc_busy, ldpc_done, ldpc_ok, ldpc_bit;
    ldpc_decoder #(.N_BITS(LDPC_N), .N_CHK(LDPC_N - LDPC_K), .N_EDGE(LDPC_EDGE), .ROW_ROM(LDPC_RROM), .COL_ROM(LDPC_CROM)) u_ldpc (
        .clk(clk), .rst(rst), .llr_we(`W_AT(8'h50)), .llr_addr(wd[15:8]), .llr_in(wd[5:0]), .start(`W_AT(8'h04) && wd[2]), .busy(ldpc_busy), .done(ldpc_done), .valid_cw(ldpc_ok), .out_addr(rd_addr[9:2]), .out_bit(ldpc_bit)
    );

    wire rs_busy, rs_done, rs_uncorr; wire [$clog2(RS_N+1)-1:0] rs_ecnt; wire [RS_M-1:0] rs_eloc;
    rs_bm_chien #(.M_BITS(RS_M), .N_SYM(RS_N), .K_SYM(RS_K), .EXP_ROM(RS_EROM), .LOG_ROM(RS_LROM)) u_rs (
        .clk(clk), .rst(rst), .syn_we(`W_AT(8'h60)), .syn_addr(wd[13:8]), .syn_in(wd[RS_M-1:0]), .start(`W_AT(8'h04) && wd[3]), .busy(rs_busy), .done(rs_done), .uncorr(rs_uncorr), .err_count(rs_ecnt), .err_addr(rd_addr[6:2]), .err_loc(rs_eloc)
    );

    wire g_busy, g_done, g_uncorr; wire [11:0] g_data; wire [23:0] g_enc;
    golay24 #(.P_ROM(GOLAY_ROM)) u_golay (.clk(clk), .rst(rst), .in_valid(`W_AT(8'h04) && wd[4]), .cw_in(golay_cw), .busy(g_busy), .done(g_done), .uncorr(g_uncorr), .data_out(g_data), .cw_enc(g_enc));

    wire vit_vld, vit_bit;
    viterbi_conv #(.K_LEN(VIT_K), .G0(VIT_G0), .G1(VIT_G1)) u_vit (.clk(clk), .rst(rst), .clr(`W_AT(8'h04) && wd[5]), .sym_valid(`W_AT(8'h70)), .s0(wd[7:4]), .s1(wd[3:0]), .bit_valid(vit_vld), .bit_out(vit_bit));

    wire [CRC_W-1:0] crc_q;
    crc_serial #(.POLY_W(CRC_W), .POLY(CRC_POLY)) u_crc (.clk(clk), .rst(rst), .clr(`W_AT(8'h04) && wd[6]), .in_valid(`W_AT(8'h80)), .in_bit(wd[0]), .crc(crc_q));

    wire sync_vld; wire [$clog2(SYNC_LEN)-1:0] sync_off; wire [24+$clog2(SYNC_N):0] sync_scr;
    sync_correlator #(.FRAME_LEN(SYNC_LEN), .N_SYNC(SYNC_N), .N_TONES(SYNC_TONE), .POS_ROM(SYNC_PROM), .TONE_ROM(SYNC_TROM)) u_sync (
        .clk(clk), .rst(rst), .sym_valid(`W_AT(8'h90)), .tone_idx(wd[24+$clog2(SYNC_TONE)-1:24]), .tone_pwr(wd[23:0]), .sym_last(wd[31]),
        .frame_valid(sync_vld), .best_offset(sync_off), .best_score(sync_scr)
    );

    wire fano_busy, fano_done, fano_to; wire [FANO_BITS-1:0] fano_bits;
    fano_seq #(.K_LEN(FANO_K), .N_BITS(FANO_BITS), .POLY0(FANO_P0), .POLY1(FANO_P1)) u_fano (
        .clk(clk), .rst(rst), .sym_we(`W_AT(8'hA0)), .sym_addr(wd[15:8]), .s0_in(wd[7:4]), .s1_in(wd[3:0]),
        .start(`W_AT(8'h04) && wd[7]), .busy(fano_busy), .done(fano_done), .timeout(fano_to), .bits_out(fano_bits)
    );


    wire g2_busy, g2_done, g2_hbit; wire [$clog2(LDPC_N)-1:0] g2_sadr, g2_ocol; wire [LDPC_K-1:0] g2_srow;
    gf2_gauss #(.N_BITS(LDPC_N), .K_BITS(LDPC_K), .G_ROM(LDPC_GROM)) u_gauss (
        .clk(clk), .rst(rst), .llr_we(`W_AT(8'h50)), .llr_addr(wd[15:8]), .llr_in(wd[5:0]),
        .start(`W_AT(8'h04) && wd[8]), .busy(g2_busy), .done(g2_done), .sys_addr(g2_sadr), .sys_row(g2_srow), .hard_bit(g2_hbit), .ord_col(g2_ocol)
    );

    reg [LDPC_K-1:0] osd_mask;
    always @(posedge clk) if (`W_AT(8'hB0)) osd_mask[wd[14:8]] <= wd[0];
    wire osd_rdy, osd_vld; wire [6+$clog2(LDPC_N):0] osd_scr; wire [LDPC_N-1:0] osd_cw;
    osd_decoder #(.N_BITS(LDPC_N), .K_BITS(LDPC_K)) u_osd (
        .clk(clk), .rst(rst), .llr_we(`W_AT(8'h50)), .llr_addr(wd[15:8]), .llr_in(wd[5:0]),
        .pat_valid(`W_AT(8'h04) && wd[9]), .pat_mask(osd_mask), .pat_ready(osd_rdy),
        .cand_valid(osd_vld), .cand_score(osd_scr), .cand_cw(osd_cw), .sys_addr(g2_sadr), .sys_row(g2_srow), .ord_col(g2_ocol)
    );

    wire fft235_busy, fft235_done; wire signed [17:0] fft235_re, fft235_im;
    fft_mixed_235 #(.N_FFT(FFT_N), .N_STAGES(FFT_STG), .STAGE_ROM(FFT_SROM), .TW_ROM(FFT_TROM), .REV_ROM(FFT_RROM), .KERN_ROM(FFT_KROM)) u_fft235 (
        .clk(clk), .rst(rst), .in_valid(`W_AT(8'hC0)), .in_addr(wd[16+$clog2(FFT_N)-1:16]), .in_re({wd[15:0], 2'b00}), .in_im(18'd0),
        .start(`W_AT(8'h04) && wd[10]), .inverse(wd[11]), .busy(fft235_busy), .done(fft235_done),
        .out_addr(rd_addr[2+$clog2(FFT_N)-1:2]), .out_re(fft235_re), .out_im(fft235_im)
    );

    tx_mod #(.W(16), .ZW(24)) u_tx (
        .clk(clk), .rst(rst), .tx_en(tx_en), .freq_word(tx_freq), .in_valid(tx_valid), .bb_re(tx_re), .bb_im(tx_im),
        .out_valid(tx_out_valid), .rf_re(tx_rf_re), .rf_im(tx_rf_im), .polar_env(tx_polar_env), .polar_phase(tx_polar_phase)
    );

    reg [15:0] ra;
    always @(posedge clk) begin
        if (rd_en) ra <= rd_addr;
        case (ra[7:2])
            6'h00: rd_data <= 32'h4846444D;
            6'h01: rd_data <= {20'd0, fft235_busy, g2_busy, osd_rdy, fano_to, fano_busy, g_uncorr, rs_uncorr, ldpc_ok, g_busy, rs_busy, ldpc_busy, fht_busy};
            6'h09: rd_data <= {8'd0, inst_f};
            6'h0A: rd_data <= {13'd0, fsk_b, dpsk_d, inst_m};
            6'h0B: rd_data <= {{(32-CSS_LOG2){1'b0}}, css_bin};
            6'h0D: rd_data <= {8'd0, g_enc};
            6'h0E: rd_data <= {19'd0, g_uncorr, g_data};
            6'h10: rd_data <= {{(16-FHT_LOG2){fht_q[15+FHT_LOG2]}}, fht_q};
            6'h14: rd_data <= {31'd0, ldpc_bit};
            6'h18: rd_data <= {{(32-RS_M){1'b0}}, rs_eloc};
            6'h1C: rd_data <= {31'd0, vit_bit};
            6'h20: rd_data <= {{(32-CRC_W){1'b0}}, crc_q};
            6'h24: rd_data <= {{(32-$clog2(SYNC_LEN)){1'b0}}, sync_off};
            6'h28: rd_data <= fano_bits[31:0];
            6'h29: rd_data <= fano_bits[63:32];
            6'h2A: rd_data <= {{(32-(7+$clog2(LDPC_N))){1'b0}}, osd_scr};
            6'h2B: rd_data <= {fft235_re[17:2], fft235_im[17:2]};
            default: rd_data <= 32'd0;
        endcase
    end
    `undef W_AT
endmodule
