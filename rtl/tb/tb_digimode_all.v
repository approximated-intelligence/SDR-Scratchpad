`timescale 1ns/1ps
module tb_digimode_all;
    reg clk = 0, rst = 1;
    always #5 clk = ~clk;

    // 1. FT8 Costas Sync Correlator (79 symbols, 3x7 Costas at offset 12)
    reg s_vld = 0, s_last = 0; reg [2:0] s_tone = 0; reg [23:0] s_pwr = 0;
    wire f_vld; wire [6:0] best_off; wire [28:0] best_scr;
    sync_correlator #(.FRAME_LEN(79), .N_SYNC(21), .N_TONES(8), .POS_ROM("data/rom/ft8_sync_pos.hex"), .TONE_ROM("data/rom/ft8_sync_tone.hex")) u_sync (
        .clk(clk), .rst(rst), .sym_valid(s_vld), .tone_idx(s_tone), .tone_pwr(s_pwr), .sym_last(s_last),
        .frame_valid(f_vld), .best_offset(best_off), .best_score(best_scr)
    );

    // 2. FT8 (174, 91) LDPC + CRC-14
    reg crc_clr = 0, crc_vld = 0, crc_b = 0; wire [13:0] crc_q;
    crc_serial #(.POLY_W(14), .POLY(14'h2757)) u_crc (.clk(clk), .rst(rst), .clr(crc_clr), .in_valid(crc_vld), .in_bit(crc_b), .crc(crc_q));

    reg llr_we = 0, ldpc_go = 0; reg [7:0] llr_a = 0, out_a = 0; reg signed [5:0] llr_d = 0;
    wire ldpc_busy, ldpc_done, ldpc_ok, ldpc_bit;
    ldpc_decoder #(.N_BITS(174), .N_CHK(83), .N_EDGE(539), .ROW_ROM("data/rom/ft8_174_91_row_end.hex"), .COL_ROM("data/rom/ft8_174_91_edge_col.hex")) u_ldpc (
        .clk(clk), .rst(rst), .llr_we(llr_we), .llr_addr(llr_a), .llr_in(llr_d), .start(ldpc_go), .busy(ldpc_busy), .done(ldpc_done), .valid_cw(ldpc_ok), .out_addr(out_a), .out_bit(ldpc_bit)
    );

    // 3. WSPR K=32 Fano Sequential Decoder (shortened N_BITS=24 test frame)
    reg fn_we = 0, fn_go = 0; reg [4:0] fn_a = 0; reg signed [3:0] fn_s0 = 0, fn_s1 = 0;
    wire fn_busy, fn_done, fn_to; wire [23:0] fn_bits;
    fano_seq #(.K_LEN(32), .N_BITS(24), .POLY0(32'hF2D05351), .POLY1(32'hE4613C47)) u_fano (
        .clk(clk), .rst(rst), .sym_we(fn_we), .sym_addr(fn_a), .s0_in(fn_s0), .s1_in(fn_s1), .start(fn_go), .busy(fn_busy), .done(fn_done), .timeout(fn_to), .bits_out(fn_bits)
    );

    // 4. Q65 / JT65 FHT-64 + RS(63, 12) over GF(64)
    reg fht_we = 0, fht_go = 0; reg [5:0] fht_ia = 0, fht_oa = 0; reg signed [15:0] fht_id = 0;
    wire fht_busy, fht_done; wire signed [21:0] fht_od;
    fht_engine #(.LOG2_N(6), .IN_W(16)) u_fht (.clk(clk), .rst(rst), .in_valid(fht_we), .in_addr(fht_ia), .in_data(fht_id), .start(fht_go), .busy(fht_busy), .done(fht_done), .out_addr(fht_oa), .out_data(fht_od));

    reg rs_we = 0, rs_go = 0; reg [5:0] rs_sa = 0, rs_sd = 0, rs_ea = 0; wire rs_busy, rs_done, rs_uncorr; wire [5:0] rs_ecnt, rs_eloc;
    rs_bm_chien #(.M_BITS(6), .N_SYM(63), .K_SYM(12), .EXP_ROM("data/rom/gf64_exp.hex"), .LOG_ROM("data/rom/gf64_log.hex")) u_rs (
        .clk(clk), .rst(rst), .syn_we(rs_we), .syn_addr(rs_sa), .syn_in(rs_sd), .start(rs_go), .busy(rs_busy), .done(rs_done), .uncorr(rs_uncorr), .err_count(rs_ecnt), .err_addr(rs_ea), .err_loc(rs_eloc)
    );

    // 5. M17 Golay(24,12,8) + Viterbi K=5
    reg g_vld = 0; reg [23:0] g_in = 0; wire g_busy, g_done, g_uncorr; wire [11:0] g_data; wire [23:0] g_enc;
    golay24 #(.P_ROM("data/rom/golay24_p.hex")) u_golay (.clk(clk), .rst(rst), .in_valid(g_vld), .cw_in(g_in), .busy(g_busy), .done(g_done), .uncorr(g_uncorr), .data_out(g_data), .cw_enc(g_enc));

    reg vit_vld = 0; reg signed [3:0] vs0 = 0, vs1 = 0; wire vit_bv, vit_bo;
    viterbi_conv #(.K_LEN(5), .G0(5'h19), .G1(5'h17), .TB_LEN(16)) u_vit (.clk(clk), .rst(rst), .clr(1'b0), .sym_valid(vit_vld), .s0(vs0), .s1(vs1), .bit_valid(vit_bv), .bit_out(vit_bo));

    reg [173:0] g_rows[0:90];
    reg [2:0] ft8_c[0:6];
    reg [31:0] wspr_sr;
    reg [23:0] wspr_msg;
    integer i, rel;
    initial begin
        $readmemb("data/rom/ft8_174_91_g.hex", g_rows);
        ft8_c[0]=3; ft8_c[1]=1; ft8_c[2]=4; ft8_c[3]=0; ft8_c[4]=6; ft8_c[5]=5; ft8_c[6]=2;
        repeat (5) @(negedge clk); rst = 0;

        // A. Test FT8 Costas sync correlator with frame offset = 12
        for (i = 0; i < 79; i = i + 1) begin
            rel = (i + 79 - 12) % 79;
            s_vld = 1; s_last = (i == 78); s_pwr = 24'd1000;
            if (rel < 7) s_tone = ft8_c[rel];
            else if (rel >= 36 && rel < 43) s_tone = ft8_c[rel - 36];
            else if (rel >= 72 && rel < 79) s_tone = ft8_c[rel - 72];
            else s_tone = (i * 3) % 8;
            @(negedge clk); s_vld = 0;
            repeat (25) @(negedge clk);
        end
        if (best_off !== 7'd12) begin $display("FAIL FT8 SYNC: off=%0d", best_off); $finish; end

        // B. Test FT8 LDPC decode with 2 flipped bits
        for (i = 0; i < 174; i = i + 1) begin
            llr_we = 1; llr_a = i[7:0];
            llr_d = (g_rows[0][173 - i] ^ (i == 10 || i == 50)) ? -6'sd12 : 6'sd12;
            @(negedge clk);
        end
        llr_we = 0; ldpc_go = 1; @(negedge clk); ldpc_go = 0;
        while (!ldpc_done) @(negedge clk);
        if (!ldpc_ok) begin $display("FAIL FT8 LDPC"); $finish; end

        // C. Test WSPR K=32 Fano decoder on encoded message 24'hA55A3C with 1 flipped soft bit
        wspr_msg = 24'hA55A3C; wspr_sr = 32'd0;
        for (i = 0; i < 24; i = i + 1) begin
            wspr_sr = {wspr_sr[30:0], wspr_msg[i]};
            fn_we = 1; fn_a = i[4:0];
            fn_s0 = ((^(wspr_sr & 32'hF2D05351)) ^ (i == 5)) ? -4'sd6 : 4'sd6;
            fn_s1 = (^(wspr_sr & 32'hE4613C47)) ? -4'sd6 : 4'sd6;
            @(negedge clk);
        end
        fn_we = 0; fn_go = 1; @(negedge clk); fn_go = 0;
        while (!fn_done) @(negedge clk);
        if (fn_to || fn_bits !== wspr_msg) begin $display("FAIL WSPR FANO: to=%b bits=%h", fn_to, fn_bits); $finish; end

        // D. Test FHT-64 + RS(63,12) over GF(64)
        for (i = 0; i < 64; i = i + 1) begin fht_we = 1; fht_ia = i[5:0]; fht_id = (i == 0) ? 16'sd100 : 16'sd0; @(negedge clk); end
        fht_we = 0; fht_go = 1; @(negedge clk); fht_go = 0;
        while (!fht_done) @(negedge clk);
        fht_oa = 6'd42; #1;
        if (fht_od !== 22'sd100) begin $display("FAIL FHT64: %0d", fht_od); $finish; end

        for (i = 0; i < 51; i = i + 1) begin rs_we = 1; rs_sa = i[5:0]; rs_sd = u_rs.gf_exp[(7 * (i + 1)) % 63]; @(negedge clk); end
        rs_we = 0; rs_go = 1; @(negedge clk); rs_go = 0;
        while (!rs_done) @(negedge clk);
        if (rs_uncorr || rs_ecnt != 1 || rs_eloc != 6'd7) begin $display("FAIL RS64"); $finish; end

        // E. Test Golay(24,12,8) 3-bit error correction
        g_in = 24'h5A3000; g_vld = 1; @(negedge clk); g_vld = 0;
        while (!g_done) @(negedge clk);
        g_in = g_enc ^ 24'h000007; g_vld = 1; @(negedge clk); g_vld = 0;
        while (!g_done) @(negedge clk);
        if (g_uncorr || g_data !== 12'h5A3) begin $display("FAIL GOLAY24"); $finish; end

        $display("PASS ALL DIGITAL MODES (FT8-Sync + FT8-LDPC + WSPR-Fano32 + Q65-FHT/RS64 + M17-Golay24)");
        $finish;
    end
endmodule
