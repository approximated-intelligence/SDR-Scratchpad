`default_nettype none
// hf_core: receiver, transmitter and decoders for narrow digital modes behind one register port.
//
// HAS leaves blocks out: bit 0 converter input and tuner, 1 phase steps, 2 chirp receiver, 3 Hadamard transform, 4 LDPC, 5 Reed-Solomon, 6 Golay,
// 7 Viterbi, 8 CRC, 9 sync search, 10 Fano, 11 ordered statistics, 12 FFT, 13 transmitter,
// 14 Q65 decoder (needs bit 3). A block that is left out reads as 0.
// PAR_DDC = 0 takes the tuner with a single multiplier. Sizes are the largest ones; codes, lengths and sync patterns are tables and registers. The ROMs start it with FT8.
//
// Registers, byte addresses. Page 0: settings read back what was written, tables go to the word TAB_ADDR, which then counts up.
//   000 ID 4846444D        004 START (write) / HAS (read)     008 TUNER_GAIN shift[22:18] mult[17:0]    00C TUNER_PERIOD
//   010 TAB_ADDR           014 table oscillator im:re         01C table filter taps                     020 CHIRP_F0  024 CHIRP_MU
//   02C table chirp twiddles cos[31:16] sin[15:0]             030 GOLAY_IN         034 RS n_par[4:0] gf64[8] first_root[23:16]
//   038 FFT_SIZE points[11:0] stages[19:16] inverse[31]       03C ERRORS, write 1 to clear
//   040 Hadamard in, index[31:16] value[15:0]                 044 LDPC_CHECKS      048 table LDPC row ends   04C table LDPC columns
//   050 soft bit in, index[15:8] value[5:0]                   054 SYNC length[8:0] count[21:16]
//   058 table sync places  05C table sync tones               060 RS in, last[8] symbol[7:0]
//   064 VITERBI_POLY       070 Viterbi in, 4 soft bits (512 may wait)       074 CRC_POLY         078 CRC_INIT    07C CRC_WIDTH
//   080 CRC in, count - 1 [28:24], bits [23:0], highest first
//   090 sync symbol, last[31] tone[26:24] power[23:0]         0A0 Fano in, index[15:8] soft[7:4] soft[3:0]
//   0B0 information position to flip, index[14:8] flip[0]     0C0 FFT in, index[31:16] value[15:0], 0C4 the same, imaginary part
//   0D0 table FFT stages   0D4 table FFT twiddles             0D8 table FFT order  0E0 TX_FREQ     0E4 TX_ON
//   0F0 Q65 likelihood in, symbol[28:22] tone[21:16] value[15:0]                    0F4 table Q65 code, symbol[9:6] power[5:0]
//   0F8 Q65_ITERATIONS
// START bits: 0 chirp symbol, 1 Hadamard, 2 LDPC, 4 Golay, 5 Viterbi new frame, 6 CRC new frame, 7 Fano, 8 basis, 9 pattern, 10 FFT, 11 Viterbi end, 13 Q65.
// Page 1, results: 1000 BUSY (bits as in START; 3 RS, 9 pattern, 12 sync)  1004 LDPC ok[0], Golay bad[1], Fano timeout[2], sync frames [15:8]
//   1008 frequency  100C level[15:0] quarter turns[17:16] sign[18]  1010 chirp count[31:16] bin[15:0]  1014 chirp power  1018 Golay data
//   101C Golay code word  1020 CRC  1024 sync offset  1028 sync score  102C pattern score  1030.. Fano bits, 32 per word, first bit lowest
//   1040 tuner output, takes it out of a buffer: valid[31], lost samples show in ERRORS; the pair follows at 1044 re:im
//   1048 RS out, takes it: valid[31] bad[30] count[20:16] last[8] symbol[7:0]   104C Viterbi out, takes it: valid[31] bit[0]
//   1050 Q65 valid[31] iterations[5:0]
// Page 2 Hadamard results, page 3 LDPC code word, page 4 best code word of the pattern, both 32 bits per word, first bit lowest,
// page 5 FFT results re:im, page 6 Q65 message symbols, one per word.
module hf_core #(
    parameter [14:0] HAS = 15'h7FFF,
    parameter LO_PERIOD  = 8,
    parameter DOWN       = 5,
    parameter N_DDC      = 75,
    parameter PAR_DDC    = 5,
    parameter LDPC_N     = 240,
    parameter LDPC_CHK   = 166,
    parameter LDPC_EDGE  = 720,
    parameter LDPC_RROM  = "ft8_174_91_row_end.hex",
    parameter LDPC_CROM  = "ft8_174_91_edge_col.hex",
    parameter OSD_N      = 174,
    parameter OSD_K      = 91,
    parameter OSD_ROM    = "ft8_174_91_g.hex",
    parameter VIT_K      = 7,
    parameter FHT_LOG2   = 6,
    parameter CSS_LOG2   = 6,
    parameter SYNC_LEN   = 160,
    parameter SYNC_N     = 40,
    parameter FFT_N      = 288,
    parameter FFT_STG    = 7,
    parameter FFT_SROM   = "fft_288_stages.hex",
    parameter FFT_TROM   = "fft_288_tw.hex",
    parameter FFT_RROM   = "fft_288_rev.hex",
    parameter FFT_KROM   = "fft_288_kernel.hex",
    parameter IQ_AW      = 6
) (
    input  wire               clk,
    input  wire               rst,
    // register port: rd_data is there two clocks after rd_en and stays until the next read
    input  wire               wr_en,
    input  wire        [15:0] wr_addr,
    input  wire        [31:0] wr_data,
    input  wire               rd_en,
    input  wire        [15:0] rd_addr,
    output reg         [31:0] rd_data,
    output wire               irq,
    input  wire               in_valid,
    input  wire signed [15:0] in_re,
    input  wire signed [15:0] in_im,
    input  wire               tx_valid,
    input  wire signed [15:0] tx_re,
    input  wire signed [15:0] tx_im,
    output wire               tx_out_valid,
    output wire signed [15:0] tx_rf_re,
    output wire signed [15:0] tx_rf_im,
    output wire        [15:0] tx_polar_env,
    output wire        [23:0] tx_polar_phase
);
    localparam LAW = $clog2(LDPC_N), CKW = $clog2(LDPC_CHK + 1), FAW = $clog2(FFT_N);
    wire page0 = wr_en & (wr_addr[15:8] == 8'd0);
    wire [5:0] wa = wr_addr[7:2];
    wire [31:0] wd = wr_data;
    // one strobe per register of page 0
    wire [63:0] at = page0 ? (64'd1 << wa) : 64'd0;
    wire [13:0] go = at[6'h01] ? wd[13:0] : 14'd0;

    // the address of the last clock
    reg [15:0] ra;

    // --- settings ---
    wire [31:0] set[0:63];
    // only the settings of the blocks that are there
    localparam [63:0] KEEP = (HAS[0] ? 64'h0C : 64'd0) | (HAS[2] ? 64'h300 : 64'd0) | (HAS[4] ? 64'h2_0000 : 64'd0) | (HAS[5] ? 64'h2000 : 64'd0) | (HAS[6] ? 64'h1000 : 64'd0)
        | (HAS[7] ? 64'h200_0000 : 64'd0) | (HAS[8] ? 64'hE000_0000 : 64'd0) | (HAS[9] ? 64'h20_0000 : 64'd0) | (HAS[12] ? 64'h4000 : 64'd0)
        | (HAS[13] ? 64'h0300_0000_0000_0000 : 64'd0) | (HAS[14] ? 64'h4000_0000_0000_0000 : 64'd0);
    function [31:0] start_value;
        input [5:0] n;
        case (n)
            6'h02: start_value = {9'd0, 5'd15, 18'd32768};
            6'h03: start_value = LO_PERIOD;
            6'h11: start_value = 32'd83;
            6'h15: start_value = {10'd0, 6'd21, 7'd0, 9'd79};
            6'h19: start_value = {4'd0, 7'h00, 7'h00, 7'h17, 7'h19};
            6'h1D: start_value = 32'h2757;
            6'h1F: start_value = 32'd14;
            6'h3E: start_value = 32'd30;
            default: start_value = 32'd0;
        endcase
    endfunction
    genvar w;
    generate
        for (w = 0; w < 64; w = w + 1) begin : setting
            if (KEEP[w]) begin : g_reg
                reg [31:0] value;
                always @(posedge clk)
                    if (rst) value <= start_value(w);
                    else if (at[w]) value <= wd;
                assign set[w] = value;
            end else begin : g_no_reg
                assign set[w] = 32'd0;
            end
        end
    endgenerate
    reg [15:0] tab;
    wire is_table = at[6'h05] | at[6'h07] | at[6'h0B] | at[6'h12] | at[6'h13] | at[6'h16] | at[6'h17] | at[6'h34] | at[6'h35] | at[6'h36] | at[6'h3D];
    always @(posedge clk)
        if (rst) tab <= 16'd0;
        else if (at[6'h04]) tab <= wd[15:0];
        else if (is_table) tab <= tab + 1'b1;

    // --- tuner ---
    wire d_vld, t_err, d_over, d_ovf, iq_vld, iq_lost;
    wire signed [15:0] d_re, d_im;
    wire [31:0] iq_word;
    wire iq_take = rd_en & (rd_addr == 16'h1044);
    generate
        if (HAS[0]) begin : g_tuner
            if (PAR_DDC > 0) begin : g_fast
                ddc #(.LO_PERIOD(LO_PERIOD), .DOWN(DOWN), .N_TAPS(N_DDC), .PAR(PAR_DDC)) u_ddc (
                    .clk(clk), .rst(rst), .lo_period(set[6'h03][7:0]), .lo_we(at[6'h05]), .lo_addr(tab), .table_err(t_err), .lo_re(wd[15:0]),
                    .lo_im(wd[31:16]), .coef_we(at[6'h07]), .coef_addr(tab), .coef(wd[17:0]), .gain_mult(set[6'h02][17:0]),
                    .gain_sh(set[6'h02][22:18]), .coef2_we(1'b0), .gain2_mult(18'd0), .gain2_sh(5'd0), .in_valid(in_valid), .in_start(1'b0),
                    .in_last(1'b0), .in_re(in_re), .in_im(in_im), .out_valid(d_vld), .out_re(d_re), .out_im(d_im), .frame_done(),
                    .overrun(d_over), .ovf(d_ovf)
                );
            end else begin : g_slow
                ddc_serial #(.LO_PERIOD(LO_PERIOD), .DOWN(DOWN), .N_TAPS(N_DDC)) u_ddc (
                    .clk(clk), .rst(rst), .lo_period(set[6'h03][7:0]), .lo_we(at[6'h05]), .coef_we(at[6'h07]), .tab_addr(tab), .lo_re(wd[15:0]),
                    .lo_im(wd[31:16]), .coef(wd[17:0]), .table_err(t_err), .gain_mult(set[6'h02][17:0]), .gain_sh(set[6'h02][22:18]),
                    .in_valid(in_valid), .in_re(in_re), .in_im(in_im), .out_valid(d_vld), .out_re(d_re), .out_im(d_im), .overrun(d_over),
                    .ovf(d_ovf)
                );
            end
            stream_fifo #(.W(32), .AW(IQ_AW)) u_iq (
                .clk(clk), .rst(rst), .in_valid(d_vld), .in_ready(), .in_data({d_re, d_im}), .out_valid(iq_vld), .out_ready(iq_take),
                .out_data(iq_word), .count(), .lost(iq_lost)
            );
        end else begin : g_no_tuner
            assign {d_vld, t_err, d_over, d_ovf, iq_vld, iq_lost, d_re, d_im, iq_word} = 70'd0;
        end
    endgenerate

    wire signed [23:0] inst_f;
    wire [15:0] inst_m;
    wire [1:0] quarter;
    wire fsk_b;
    generate
        if (HAS[1]) begin : g_steps
            fsk_psk_demod u_demod (
                .clk(clk), .rst(rst), .in_valid(d_vld), .in_re(d_re), .in_im(d_im), .out_valid(), .inst_freq(inst_f), .inst_mag(inst_m),
                .quarter_turns(quarter), .fsk_bit(fsk_b)
            );
        end else begin : g_no_steps
            assign {inst_f, inst_m, quarter, fsk_b} = 43'd0;
        end
    endgenerate

    wire css_vld, css_ovf, css_lost, css_terr;
    wire [CSS_LOG2-1:0] css_bin;
    wire [36:0] css_pwr;
    generate
        if (HAS[2]) begin : g_chirp
            assign css_terr = at[6'h0B] & (tab >= (1 << (CSS_LOG2 - 2)));
            dechirp_fft #(.LOG2_N(CSS_LOG2)) u_css (
                .clk(clk), .rst(rst), .tw_we(at[6'h0B]), .tw_addr(tab), .tw_cos({wd[31:16], 2'b11}), .tw_sin({wd[15:0], 2'b10}),
                .sym_start(go[0]), .chirp_f0(set[6'h08]), .chirp_mu(set[6'h09]), .in_valid(d_vld), .in_re(d_re), .in_im(d_im),
                .ovf(css_ovf), .lost(css_lost), .sym_valid(css_vld), .peak_bin(css_bin), .peak_pwr(css_pwr)
            );
        end else begin : g_no_chirp
            assign {css_vld, css_ovf, css_lost, css_terr, css_bin, css_pwr} = 0;
        end
    endgenerate
    reg [15:0] css_n;
    reg [CSS_LOG2-1:0] css_bin_r;
    reg [31:0] css_pwr_r;
    always @(posedge clk)
        if (rst) css_n <= 16'd0;
        else if (css_vld) begin
            css_n     <= css_n + 1'b1;
            css_bin_r <= css_bin;
            css_pwr_r <= css_pwr[36:5];
        end

    // --- decoders ---
    // the transform serves the registers or, while it decodes, the Q65 decoder
    wire fht_busy, fht_done, q_busy, q_valid, q_we, q_go;
    wire [5:0] q_iter, q_sym, q_ia, q_oa;
    wire signed [17:0] q_in;
    wire signed [17+FHT_LOG2:0] fht_q;
    generate
        if (HAS[3]) begin : g_fht
            fht_engine #(.LOG2_N(FHT_LOG2), .IN_W(18)) u_fht (
                .clk(clk), .rst(rst), .in_valid(q_busy ? q_we : at[6'h10]), .in_addr(q_busy ? q_ia[FHT_LOG2-1:0] : wd[16+:FHT_LOG2]),
                .in_data(q_busy ? q_in : {{2{wd[15]}}, wd[15:0]}), .start(q_busy ? q_go : go[1]), .busy(fht_busy), .done(fht_done),
                .out_addr(q_busy ? q_oa[FHT_LOG2-1:0] : ra[2+:FHT_LOG2]), .out_data(fht_q)
            );
        end else begin : g_no_fht
            assign {fht_busy, fht_done} = 2'd0;
            assign fht_q    = 0;
        end
        if (HAS[14] && HAS[3]) begin : g_q65
            gf64_ra_decoder u_q65 (
                .clk(clk), .rst(rst), .tab_we(at[6'h3D]), .tab_addr(tab[5:0]), .tab_data(wd[9:0]), .in_we(at[6'h3C]), .in_addr(wd[28:16]),
                .in_data(wd[15:0]), .start(go[13]), .max_iter(set[6'h3E][5:0]), .busy(q_busy), .done(), .valid(q_valid), .iterations(q_iter),
                .out_addr(ra[5:2]), .out_data(q_sym), .fht_we(q_we), .fht_in_addr(q_ia), .fht_in(q_in), .fht_start(q_go), .fht_done(fht_done),
                .fht_out_addr(q_oa), .fht_out(fht_q)
            );
        end else begin : g_no_q65
            assign {q_busy, q_valid, q_we, q_go, q_iter, q_sym, q_ia, q_oa, q_in} = 46'd0;
        end
    endgenerate

    // the code word is read one bit per clock into words of 32
    wire ldpc_busy, ldpc_ok, ldpc_bit, ldpc_terr, ldpc_done;
    reg [LAW:0] cw_n;
    reg [31:0] ldpc_cw[0:7];
    reg cw_copy, cw_bit;
    reg [31:0] cw_sr;
    localparam [LAW:0] CW_END = (LDPC_N + 31) / 32 * 32;
    generate
        if (HAS[4]) begin : g_ldpc
            ldpc_decoder #(.N_BITS(LDPC_N), .N_CHK(LDPC_CHK), .N_EDGE(LDPC_EDGE), .ROW_ROM(LDPC_RROM), .COL_ROM(LDPC_CROM)) u_ldpc (
                .clk(clk), .rst(rst), .n_chk(set[6'h11][CKW-1:0]), .tab_we(at[6'h12] | at[6'h13]), .tab_sel(at[6'h13]), .tab_addr(tab),
                .tab_data(wd[15:0]), .tab_err(ldpc_terr), .llr_we(at[6'h14]), .llr_addr(wd[8+:LAW]), .llr_in(wd[5:0]), .start(go[2]),
                .busy(ldpc_busy), .done(ldpc_done), .valid_cw(ldpc_ok), .out_addr(cw_n[LAW-1:0]), .out_bit(ldpc_bit)
            );
        end else begin : g_no_ldpc
            assign {ldpc_busy, ldpc_ok, ldpc_bit, ldpc_terr, ldpc_done} = 5'd0;
        end
    endgenerate
    always @(posedge clk)
        if (rst) cw_copy <= 1'b0;
        else if (ldpc_done) begin
            cw_copy <= 1'b1;
            cw_n    <= 0;
        end else if (cw_copy) begin
            // the bits come one clock after their address, a word is stored when it is full
            cw_bit <= ldpc_bit & (cw_n < LDPC_N);
            cw_sr  <= {cw_bit, cw_sr[31:1]};
            cw_n   <= cw_n + 1'b1;
            if (cw_n[4:0] == 0 && cw_n != 0) ldpc_cw[cw_n[LAW:5]-1'b1] <= {cw_bit, cw_sr[31:1]};
            if (cw_n == CW_END) cw_copy <= 1'b0;
        end

    wire rs_rdy, rs_vld, rs_last, rs_bad, rs_lost;
    wire [7:0] rs_out;
    wire [4:0] rs_n;
    wire rs_take = rd_en & (rd_addr == 16'h1048);
    generate
        if (HAS[5]) begin : g_rs
            // the decoder takes a symbol every few clocks, a word may be written at full speed
            wire [8:0] in;
            wire in_vld, in_rdy;
            assign rs_rdy = in_rdy & ~in_vld;
            stream_fifo #(.W(9), .AW(8)) u_in (
                .clk(clk), .rst(rst), .in_valid(at[6'h18]), .in_ready(), .in_data(wd[8:0]), .out_valid(in_vld), .out_ready(in_rdy),
                .out_data(in), .count(), .lost(rs_lost)
            );
            rs_decoder u_rs (
                .clk(clk), .rst(rst), .gf64(set[6'h0D][8]), .n_par(set[6'h0D][4:0]), .first_root(set[6'h0D][23:16]), .in_valid(in_vld),
                .in_ready(in_rdy), .in_data(in[7:0]), .in_last(in[8]), .out_valid(rs_vld), .out_ready(rs_take), .out_data(rs_out),
                .out_last(rs_last), .uncorr(rs_bad), .err_count(rs_n)
            );
        end else begin : g_no_rs
            assign {rs_rdy, rs_vld, rs_last, rs_bad, rs_out, rs_n, rs_lost} = {1'b1, 17'd0};
        end
    endgenerate

    wire g_busy, g_bad;
    wire [11:0] g_data;
    wire [23:0] g_enc;
    generate
        if (HAS[6]) begin : g_golay
            golay24 u_golay (
                .clk(clk), .rst(rst), .in_valid(go[4]), .cw_in(set[6'h0C][23:0]), .busy(g_busy), .done(), .uncorr(g_bad), .data_out(g_data),
                .cw_enc(g_enc)
            );
        end else begin : g_no_golay
            assign {g_busy, g_bad, g_data, g_enc} = 38'd0;
        end
    endgenerate

    wire vit_busy, vit_vld, vit_bit, vit_lost, vq_vld, vq_bit;
    wire vq_take = rd_en & (rd_addr == 16'h104C);
    generate
        if (HAS[7]) begin : g_viterbi
            // the decoder takes some hundred clocks per symbol, the symbols wait in front of it
            wire full, over, sym_vld, work;
            wire [15:0] sym;
            reg ending;
            wire last = ending & ~sym_vld & ~work;
            assign vit_busy = work | sym_vld | ending;
            assign vit_lost = over | full;
            always @(posedge clk)
                if (rst | go[5]) ending <= 1'b0;
                else ending <= go[11] | (ending & ~last);
            stream_fifo #(.W(16), .AW(9)) u_in (
                .clk(clk), .rst(rst | go[5]), .in_valid(at[6'h1C]), .in_ready(), .in_data(wd[15:0]), .out_valid(sym_vld), .out_ready(~work),
                .out_data(sym), .count(), .lost(over)
            );
            viterbi_serial #(.K_LEN(VIT_K), .N_OUT(4), .SOFT_W(4)) u_vit (
                .clk(clk), .rst(rst), .clr(go[5]), .poly(set[6'h19][4*VIT_K-1:0]), .sym_valid(sym_vld), .llr(sym), .flush(last),
                .busy(work), .bit_valid(vit_vld), .bit_out(vit_bit)
            );
            stream_fifo #(.W(1), .AW(9)) u_out (
                .clk(clk), .rst(rst | go[5]), .in_valid(vit_vld), .in_ready(), .in_data(vit_bit), .out_valid(vq_vld), .out_ready(vq_take),
                .out_data(vq_bit), .count(), .lost(full)
            );
        end else begin : g_no_viterbi
            assign {vit_busy, vit_vld, vit_bit, vit_lost, vq_vld, vq_bit} = 6'd0;
        end
    endgenerate

    wire [31:0] crc_q;
    reg [23:0] crc_sr;
    reg [5:0] crc_left;
    wire crc_busy = (crc_left != 0);
    generate
        if (HAS[8]) begin : g_crc
            crc_serial u_crc (
                .clk(clk), .rst(rst), .width(set[6'h1F][5:0]), .poly(set[6'h1D]), .init(set[6'h1E]), .clr(go[6]), .in_valid(crc_busy),
                .in_bit(crc_sr[23]), .crc(crc_q)
            );
        end else begin : g_no_crc
            assign crc_q = 32'd0;
        end
    endgenerate
    always @(posedge clk)
        if (rst) crc_left <= 6'd0;
        else if (at[6'h20]) begin
            crc_left <= wd[28:24] + 1'b1;
            crc_sr   <= wd[23:0] << (5'd23 - wd[28:24]);
        end else if (crc_busy) begin
            crc_left <= crc_left - 1'b1;
            crc_sr   <= crc_sr << 1;
        end

    localparam SFW = $clog2(SYNC_LEN + 1), SNW = $clog2(SYNC_N + 1);
    wire sync_busy, sync_lost, sync_terr, sync_vld;
    wire [SFW-1:0] sync_off;
    wire [23+SNW:0] sync_scr;
    generate
        if (HAS[9]) begin : g_sync
            sync_correlator #(.FRAME_LEN(SYNC_LEN), .N_SYNC(SYNC_N)) u_sync (
                .clk(clk), .rst(rst), .frame_len(set[6'h15][SFW-1:0]), .n_sync(set[6'h15][16+:SNW]), .tab_we(at[6'h16] | at[6'h17]),
                .tab_sel(at[6'h17]), .tab_addr(tab), .tab_data(wd[15:0]), .tab_err(sync_terr), .sym_valid(at[6'h24]), .tone_idx(wd[26:24]),
                .tone_pwr(wd[23:0]), .sym_last(wd[31]), .busy(sync_busy), .lost(sync_lost), .frame_valid(sync_vld), .best_offset(sync_off),
                .best_score(sync_scr)
            );
        end else begin : g_no_sync
            assign {sync_busy, sync_lost, sync_terr, sync_vld, sync_off, sync_scr} = 0;
        end
    endgenerate
    reg [7:0] sync_frames;
    always @(posedge clk)
        if (rst) sync_frames <= 8'd0;
        else if (sync_vld) sync_frames <= sync_frames + 1'b1;

    wire fano_busy, fano_to;
    wire [80:0] fano_bits;
    generate
        if (HAS[10]) begin : g_fano
            fano_seq u_fano (
                .clk(clk), .rst(rst), .sym_we(at[6'h28]), .sym_addr(wd[14:8]), .s0_in(wd[7:4]), .s1_in(wd[3:0]), .start(go[7]), .busy(fano_busy),
                .done(), .timeout(fano_to), .bits_out(fano_bits)
            );
        end else begin : g_no_fano
            assign {fano_busy, fano_to, fano_bits} = 83'd0;
        end
    endgenerate

    localparam OAW = $clog2(OSD_N);
    wire basis_busy, osd_rdy;
    wire [6+OAW:0] osd_scr;
    wire [OSD_N-1:0] osd_cw;
    generate
        if (HAS[11]) begin : g_osd
            wire [OAW-1:0] s_adr, o_col;
            wire [OSD_K-1:0] s_row;
            reg [OSD_K-1:0] flips;
            always @(posedge clk)
                if (go[9] | go[8] | rst) flips <= {OSD_K{1'b0}};
                else if (at[6'h2C]) flips[wd[14:8]] <= wd[0];
            osd_basis #(.N_BITS(OSD_N), .K_BITS(OSD_K), .G_ROM(OSD_ROM)) u_basis (
                .clk(clk), .rst(rst), .llr_we(at[6'h14]), .llr_addr(wd[8+:OAW]), .llr_in(wd[5:0]), .start(go[8]), .busy(basis_busy), .done(),
                .sys_addr(s_adr), .sys_row(s_row), .hard_bit(), .ord_col(o_col)
            );
            osd_reencode #(.N_BITS(OSD_N), .K_BITS(OSD_K)) u_osd (
                .clk(clk), .rst(rst), .llr_we(at[6'h14]), .llr_addr(wd[8+:OAW]), .llr_in(wd[5:0]), .pat_valid(go[9]), .pat_mask(flips),
                .pat_ready(osd_rdy), .cand_valid(), .cand_score(osd_scr), .cand_cw(osd_cw), .sys_addr(s_adr), .sys_row(s_row), .ord_col(o_col)
            );
        end else begin : g_no_osd
            assign basis_busy = 1'b0;
            assign osd_rdy    = 1'b1;
            assign osd_scr    = 0;
            assign osd_cw     = 0;
        end
    endgenerate

    wire fft_busy, fft_terr;
    wire signed [17:0] fft_re, fft_im;
    generate
        if (HAS[12]) begin : g_fft
            // the real part waits for the imaginary part of the same index, 0 if there is none
            reg [FAW-1:0] a;
            reg [15:0] re;
            reg we;
            reg [15:0] im;
            always @(posedge clk) begin
                we <= at[6'h30] | at[6'h31];
                a  <= wd[16+:FAW];
                if (at[6'h30]) re <= wd[15:0];
                im <= at[6'h31] ? wd[15:0] : 16'd0;
            end
            fft_mixed_235 #(.N_FFT(FFT_N), .N_STAGES(FFT_STG), .STAGE_ROM(FFT_SROM), .TW_ROM(FFT_TROM), .REV_ROM(FFT_RROM), .KERN_ROM(FFT_KROM)) u_fft (
                .clk(clk), .rst(rst), .n_fft(set[6'h0E][FAW:0]), .n_stages(set[6'h0E][19:16]), .tab_we(at[6'h34] | at[6'h35] | at[6'h36]),
                .tab_sel({at[6'h36], at[6'h35]}), .tab_addr(tab), .tab_data(wd), .tab_err(fft_terr), .in_valid(we), .in_addr(a),
                .in_re({re, 2'b00}), .in_im({im, 2'b00}), .start(go[10]), .inverse(set[6'h0E][31]), .busy(fft_busy), .done(),
                .out_addr(rd_addr[2+:FAW]), .out_re(fft_re), .out_im(fft_im)
            );
        end else begin : g_no_fft
            assign {fft_busy, fft_terr, fft_re, fft_im} = 38'd0;
        end
    endgenerate

    wire tx_ovf;
    generate
        if (HAS[13]) begin : g_tx
            tx_mod u_tx (
                .clk(clk), .rst(rst), .tx_en(set[6'h39][0]), .freq_word(set[6'h38]), .in_valid(tx_valid), .bb_re(tx_re), .bb_im(tx_im),
                .ovf(tx_ovf), .out_valid(tx_out_valid), .rf_re(tx_rf_re), .rf_im(tx_rf_im), .polar_env(tx_polar_env),
                .polar_phase(tx_polar_phase)
            );
        end else begin : g_no_tx
            assign {tx_ovf, tx_out_valid, tx_rf_re, tx_rf_im, tx_polar_env, tx_polar_phase} = 74'd0;
        end
    endgenerate

    // --- errors: a bit stays set until 1 is written to it ---
    wire osd_busy = ~osd_rdy;
    wire [13:0] busy = {q_busy, sync_busy, vit_busy, fft_busy, osd_busy, basis_busy, fano_busy, crc_busy, 1'b0, g_busy, ~rs_rdy, ldpc_busy | ldpc_done | cw_copy, fht_busy, 1'b0};
    // written or started while the block was working
    wire too_early = (at[6'h10] & fht_busy) | (at[6'h14] & (ldpc_busy | basis_busy | osd_busy)) | (at[6'h20] & crc_busy) | (at[6'h28] & fano_busy)
        | ((at[6'h30] | at[6'h31]) & fft_busy) | |(go[10:1] & busy[10:1] & 10'b1111101011);
    wire [9:0] err_now = {
        too_early, rs_lost | vit_lost | sync_lost, iq_lost & HAS[0], tx_ovf, css_lost, css_ovf, t_err | css_terr | ldpc_terr | sync_terr | fft_terr, d_ovf, d_over, 1'b0
    };
    reg [9:0] err;
    always @(posedge clk)
        if (rst) err <= 10'd0;
        else err <= (err & ~(at[6'h0F] ? wd[9:0] : 10'd0)) | err_now;
    assign irq = |err;

    // --- reading: address, then block memories and this register, then the word ---
    reg [31:0] page1;
    reg [31:0] osd_word;
    reg rd_q;
    always @(posedge clk) begin
        rd_q <= rd_en;
        ra   <= rd_addr;
        case (rd_addr[6:2])
            5'h00: page1 <= {18'd0, busy};
            5'h01: page1 <= {16'd0, sync_frames, 5'd0, fano_to, g_bad, ldpc_ok};
            5'h02: page1 <= {{8{inst_f[23]}}, inst_f};
            5'h03: page1 <= {13'd0, fsk_b, quarter, inst_m};
            5'h04: page1 <= {css_n, {(16 - CSS_LOG2) {1'b0}}, css_bin_r};
            5'h05: page1 <= css_pwr_r;
            5'h06: page1 <= {20'd0, g_data};
            5'h07: page1 <= {8'd0, g_enc};
            5'h08: page1 <= crc_q;
            5'h09: page1 <= sync_off;
            5'h0A: page1 <= sync_scr;
            5'h0B: page1 <= osd_scr;
            5'h0C: page1 <= fano_bits[31:0];
            5'h0D: page1 <= fano_bits[63:32];
            5'h0E: page1 <= {15'd0, fano_bits[80:64]};
            5'h10: page1 <= {iq_vld, 31'd0};
            5'h11: page1 <= iq_word;
            5'h12: page1 <= {rs_vld, rs_bad, 9'd0, rs_n, 7'd0, rs_last, rs_out};
            5'h13: page1 <= {vq_vld, 30'd0, vq_bit};
            5'h14: page1 <= {q_valid, 25'd0, q_iter};
            default: page1 <= 32'd0;
        endcase
        osd_word <= osd_cw >> {rd_addr[4:2], 5'd0};
        if (rd_q) case (ra[15:12])
            4'd0:
            case (ra[7:2])
                6'h00: rd_data <= 32'h4846444D;
                6'h01: rd_data <= {17'd0, HAS};
                6'h04: rd_data <= {16'd0, tab};
                6'h0F: rd_data <= {22'd0, err};
                default: rd_data <= set[ra[7:2]];
            endcase
            4'd1: rd_data <= page1;
            4'd2: rd_data <= {{(14 - FHT_LOG2) {fht_q[17+FHT_LOG2]}}, fht_q};
            4'd3: rd_data <= ldpc_cw[ra[4:2]];
            4'd4: rd_data <= osd_word;
            4'd5: rd_data <= {fft_re[17:2], fft_im[17:2]};
            4'd6: rd_data <= {26'd0, q_sym};
            default: rd_data <= 32'd0;
        endcase
    end
endmodule
