`default_nettype none
// broadcast_core: DVB-T, DAB and passive radar receiver for up to four antennas behind one register port.
//
// Two bands, each with a tuner per antenna and two beams s and r. Band 0 feeds the DVB-T receiver, band 1 the DAB receiver, both with beam s.
// Both receivers rebuild the clean signal; the adaptive filter, ref_corr and the recorder can use it like any other signal.
// HAS leaves blocks out: bit 0 band 1, 1 DVB-T receiver, 2 DVB-T decoder, 3 DAB receiver, 4 DAB decoder, 5 adaptive filter, 6 ref_corr,
// 7 recorder. What is left out reads as 0.
//
// T2 = 1 puts the DVB-T2 receiver dvbt2_ref in the place of the DVB-T receiver, with LOG2_N = 14 or 15: up to the clean signal, without a decoder.
// Two of its limits: no rotated constellations, one constellation for all cells of a frame.
//
// fir_*: the stream of the adaptive filter for a block outside, see FILTER STREAM below.
//
// Registers, byte addresses. Page 0: settings read back what was written. Tables go to the word TAB_ADDR, which then counts up. A gain is
// shift[22:18] mult[17:0].
//   000 ID 42434D44     004 HAS             008 ERRORS, write 1 to clear        00C IRQ_EN bit 0 errors, 1 2 sums of band 0 1, 3 filter sums,
//   010 TAB_ADDR        014 RUN             018 RECORD source                                      4 sums with the clean signal
//   01C START           020 TAB_HIGH: the first value of table words with two values; writing the second one stores both
//   RUN: bit 0 1 bands, 2 DVB-T, 3 DAB, 4 filter, 5 recorder
//   START, only for what already runs: bit 0 1 use the weights of band 0 1, 2 3 free the sums of band 0 1, 4 DVB-T from START_AT on, 5 DVB-T guard sums,
//   6 free the DVB-T row, 7 DAB from START_AT on, 8 DAB guard sums, 9 use the filter taps, 10 free the filter sums, 11 sums with the clean signal
//   Bands, 040 and 080:  +00 table oscillator im:re  +04 table taps  +08 table taps, second stage  +0C table beam weights
//     +10 GAIN  +14 GAIN2  +18 LO_PERIOD  +1C samples per sum
//   DVB-T:  0C0 table taps in  0C4 table taps back  0C8 table twiddles (cos, sin)  0CC table equaliser (re, im)  0D0 GAIN_IN  0D4 GAIN_BACK
//     0D8 NCO  0DC START_AT  0E0 CONTROL qam[1:0] sp0[3:2] clean copy on[4] dc_zero[5] track_clock[6] row_auto[7] row_first[11:8] rate[14:12]
//   DVB-T2 (T2 = 1): registers of DVB-T, 0E0 with the constellation of dvbt2_remod and without sp0, row_first and rate; START bit 5 looks for P1
//     1A0 frame_len[11:0] n_p2[15:12] guard[22:16] closing[23]  1A4 gap[12:0] dx[20:16] dy[28:24]  1A8 half  1AC recip  1B0 m_mid[6:0] m_low[14:8]
//     1B4 prbs_mid[10:0] prbs_low[26:16]  1B8 amp_sp  1BC amp_cp  1C0 table carriers  1C4 table frame sequence  1C8 delay of the clean copy
//     1CC samples to search for P1  1D0 row_first[6:0] page of the row[9:8]. Write 1A0 to 1BC and 1C8 before RUN bit 2.
//   DAB:  100 table taps  104 table twiddles (cos, sin)  108 table phase reference (-, value)  10C table decoder settings  110 GAIN
//     114 NCO  118 START_AT  11C CONTROL clean copy on[0] find[1] track_nco[2] track_clock[3]  120 SUBCHANNEL first[9:0] count[25:16]
//   Filter:  140 table taps (re, im)  144 GAIN  148 CONTROL signal[1:0] swap[2] method[5:4] forget[11:8] step[15:12] ridge[20:16]
//     With LATTICE it is lattice_filter: no sums, taps or gain, memory of 2^(forget + 5) samples, at most 2^20.
//     14C samples per block  150 TAG    signal: 0 1 beams of band 0 1, 2 DVB-T, 3 DAB. It cancels r in s; with swap = 1 y is s equalised to r.
// Page 1: 1000 STATUS bit 0 1 sums of band 0 1, 2 DVB-T runs, 3 its guard sums, 4 its row, 5 DAB runs, 6 null symbol found, 7 its guard sums,
//     8 filter sums, 9 filter takes taps, 10 filter has taps, 11 sums with the clean signal, 12 transport stream locked
//   1004 tags of the band sums  1008 DVB-T samples  100C tags of row and symbol  1010 phase  1014 slope  1018 101C error power  1020 1024 cell
//   power  1028 packets  102C bad ones  1030 corrected bytes  1034 DAB samples  1038 place of the null symbol  103C symbol[14:8] shift[7:0]
//   1040 DAB frequency  1044 size  1048 distance  104C DAB byte, takes it: valid[31] FIC[10] first[9] last[8]
//   1050 tags of filter sums and taps  1054 DVB-T distance  1058 stretch[2:1] tps_neg[0]
//   DVB-T2:  1060 first sample behind P1  1064 1068 its size, re, im. STATUS bit 3: search is over
//     106C place in the frame of the symbol row[27:16] and of the last symbol[11:0]
//   1100 + 80 * band + 8 * sum: sums of the band, low word first, see beamformer
//   1200 + 10 * antenna: antenna times clean signal re low, high, im low, high; then the power of the clean signal
// Pages 2, 3: DVB-T guard sums, 10 per bin like 1200. Page 4: DAB guard sums. Page 5: filter sums, address sig[11] lag[10:4].
// Pages 6, 7: DVB-T row, 8 per word, low 32 bits first.
//
// RECORD: 0 1 beams of band 0 1 (s, r), 2 3 antennas of band 0 1, 4 DVB-T (s, r), 5 DAB (s, r), 6 filter (e, y), 7 DVB-T cells, 8 DAB soft bits,
// 9 transport stream bytes, 10 DAB bytes, 11 converters 0 and 1, 12 converters 2 and 3. The words of a sample follow each other. A signal word
// is re[29:15] im[14:0], the upper 15 bits; gaps are marked, see sample_recorder.
//
// FILTER STREAM: fir_take marks a sample that enters the filter, fir_x is the x the filter works on, a block and FIR_WAIT samples old if FIR_WAIT > 0. fir_valid marks a result, fir_e; results come in the order of
// the samples, e belongs to the x of FIR_EARLY samples before. fir_tag, fir_live: act_tag and act_live of adaptive_filter, for the sample
// that enters now. fir_moved: new weights for the band the filter listens to.
module broadcast_core #(
    parameter [7:0] HAS   = 8'hFF,
    parameter N_ANT      = 3,
    parameter LO_PERIOD  = 125,
    parameter DOWN       = 5,
    parameter N_DDC      = 75,
    parameter PAR_DDC    = 5,
    parameter UP2        = 1,
    parameter DOWN2      = 1,
    parameter N_DDC2     = 95,
    parameter PAR_DDC2   = 5,
    parameter PAR_NULL   = (N_ANT > 3) ? 4 : 2,
    parameter BYPASS_BF  = 0,
    parameter L_SUM      = 80000,
    parameter LOG2_N     = 13,
    parameter EXT_MEM    = 0,
    parameter MAX_CU     = 128,
    parameter N_TAPS     = 128,
    parameter PAR_FIR    = 8,
    parameter L_BLK      = 65536,
    parameter SOLVER     = 1,
    parameter PAR_SOLVE  = 1,
    parameter LATTICE    = 0,
    parameter MUL3       = 0,
    parameter FIR_EARLY  = 0,
    parameter FIR_WAIT   = 0,
    parameter RAMP_F     = 0,
    parameter RAMP_STEP  = 16,
    parameter REC_AW     = 12,
    parameter FOLD       = 0,
    // DVB-T symbol: 1.125 * 1.09375 * 2**LOG2_N samples at 10 MS/s, guard sums in bins of BIN. For another rate of the band change all of them
    parameter OF_UP      = 32,
    parameter OF_DOWN    = 35,
    parameter OF_TAPS    = 895,
    parameter OF_PAR     = 2,
    parameter LAG        = (1 << LOG2_N) / OF_UP * OF_DOWN,
    parameter SYM_LEN    = LAG / 8 * 9,
    parameter BIN        = (LOG2_N == 13) ? 32 : 30,
    // DVB-T2: longest guard interval in 1/256 that the copy of the received signal has room for, T2_COPY = 0 leaves the copy out
    parameter T2         = 0,
    parameter T2_COPY    = 1,
    parameter T2_GUARD   = 64,
    parameter T2_DELAY   = (2 * ((1 << LOG2_N) + (T2_GUARD << (LOG2_N - 8))) + 2048) / OF_UP * OF_DOWN,
    parameter EW         = $clog2(((T2 != 0) ? T2_DELAY : 2 * SYM_LEN) + 128)
) (
    input  wire                clk,
    input  wire                rst,
    // register port: rd_data is there four clocks after rd_en and stays until the next read
    input  wire                wr_en,
    input  wire        [ 15:0] wr_addr,
    input  wire        [ 31:0] wr_data,
    input  wire                rd_en,
    input  wire        [ 15:0] rd_addr,
    output reg         [ 31:0] rd_data,
    output wire                irq,
    input  wire                in_valid,
    input  wire                in_lost,
    input  wire [14*N_ANT-1:0] in_adc,
    input  wire                rec_clk,
    output wire                rec_valid,
    input  wire                rec_ready,
    output wire        [ 31:0] rec_data,
    output wire                fir_on,
    output wire        [ 31:0] fir_len,
    output wire                fir_moved,
    output wire                fir_take,
    output wire        [ 31:0] fir_x,
    output wire                fir_valid,
    output wire        [ 31:0] fir_e,
    output wire        [ 15:0] fir_tag,
    output wire                fir_live,
    // delay memory of the DVB-T receiver with EXT_MEM = 1, see ram_big
    output wire                ext_we,
    output wire        [EW-1:0] ext_waddr,
    output wire        [ 31:0] ext_wdata,
    output wire                ext_re,
    output wire        [EW-1:0] ext_raddr,
    input  wire        [ 31:0] ext_rdata
);
    localparam ACC_W = 54, N_SUM = N_ANT * N_ANT, SA = $clog2(N_ANT + 1);
    localparam [31:0] SYM_2 = 2 * SYM_LEN;
    localparam GW = $clog2(SYM_LEN / BIN), RW = LOG2_N - 3, NW = $clog2(N_TAPS);
    wire [31:0] wd = wr_data;
    wire [6:0] wa = wr_addr[8:2];
    // one strobe per register of page 0
    wire [127:0] at = (wr_en && wr_addr[15:9] == 7'd0) ? (128'd1 << wa) : 128'd0;
    wire [11:0] go = at[7'h07] ? wd[11:0] : 12'd0;

    // --- settings ---
    wire [31:0] set[0:127];
    genvar g;
    generate
        for (g = 0; g < 128; g = g + 1) begin : setting
            reg [31:0] v;
            always @(posedge clk)
                if (rst) v <= 32'd0;
                else if (at[g]) v <= wd;
            assign set[g] = v;
        end
    endgenerate
    // the address of the read that is going on
    reg [15:0] ra;
    // a copy for reading back, so that only the bits in use need registers
    reg [31:0] copy[0:127];
    reg [127:0] written;
    reg [31:0] back;
    always @(posedge clk) begin
        if (|at) copy[wa] <= wd;
        back <= written[ra[8:2]] ? copy[ra[8:2]] : 32'd0;
        if (rst) written <= 128'd0;
        else written <= written | at;
    end
    wire [5:0] run = set[7'h05][5:0];
    wire [31:0] dvb = set[7'h38], dab = set[7'h47], sub = set[7'h48], flt = set[7'h52];
    wire [17:0] high = set[7'h08][17:0];
    reg [15:0] tab;
    wire is_table = (|at[7'h13:7'h10]) | (|at[7'h23:7'h20]) | (|at[7'h33:7'h30]) | (|at[7'h43:7'h40]) | at[7'h50] | (|at[7'h71:7'h70]);
    always @(posedge clk)
        if (rst) tab <= 16'd0;
        else if (at[7'h04]) tab <= wd[15:0];
        else if (is_table) tab <= tab + 1'b1;

    // --- bands ---
    wire [1:0] b_err, z_vld, b_vld, sum_vld, e_over, e_ovf, e_drop, e_sum;
    reg started;
    always @(posedge clk)
        if (rst) started <= 1'b0;
        else if (in_valid) started <= 1'b1;
    wire [32*N_ANT-1:0] z[0:1];
    wire [31:0] b_s[0:1], b_r[0:1];
    wire [15:0] b_tag[0:1];
    wire [N_SUM*ACC_W-1:0] b_sums[0:1];
    generate
        for (g = 0; g < 2; g = g + 1) begin : band
            if (g == 0 || HAS[0]) begin : g_on
                band_slice #(
                    .LO_PERIOD(LO_PERIOD), .DOWN(DOWN), .N_DDC(N_DDC), .PAR_DDC(PAR_DDC), .UP2(UP2), .DOWN2(DOWN2), .N_DDC2(N_DDC2),
                    .PAR_DDC2(PAR_DDC2), .L_SUM(L_SUM), .N_ANT(N_ANT), .PAR_NULL(PAR_NULL), .BYPASS_BF(BYPASS_BF), .FOLD(FOLD),
                    .LUT(T2 != 0)
                ) u_band (
                    .clk(clk), .rst(rst), .core_rst(rst | ~run[g]), .lo_period(set[16*g+22][7:0]), .l_sum_cfg(set[16*g+23]), .lo_we(at[16*g+16]),
                    .tab_addr(tab), .table_err(b_err[g]), .lo_word(wd), .coef_we(at[16*g+17]), .coef(wd[17:0]), .gain_mult(set[16*g+20][17:0]),
                    .gain_sh(set[16*g+20][22:18]), .coef2_we(at[16*g+18]), .gain2_mult(set[16*g+21][17:0]), .gain2_sh(set[16*g+21][22:18]),
                    .w_we(at[16*g+19]), .w(wd[17:0]), .commit(go[g]), .in_valid(in_valid), .in_start(~started), .adc_packed(in_adc),
                    .z_valid(z_vld[g]), .z(z[g]), .out_valid(b_vld[g]), .s_re(b_s[g][31:16]), .s_im(b_s[g][15:0]), .r_re(b_r[g][31:16]),
                    .r_im(b_r[g][15:0]), .sum_valid(sum_vld[g]), .sum_tag(b_tag[g]), .sum_done(go[2+g]), .sums(b_sums[g]),
                    .err_over(e_over[g]), .err_ovf(e_ovf[g]), .err_drop(e_drop[g]), .err_sum(e_sum[g])
                );
            end else begin : g_off
                assign {b_err[g], z_vld[g], b_vld[g], sum_vld[g], e_over[g], e_ovf[g], e_drop[g], e_sum[g]} = 8'd0;
                assign z[g]      = {(32 * N_ANT) {1'b0}};
                assign {b_s[g], b_r[g], b_tag[g]} = 80'd0;
                assign b_sums[g] = {(N_SUM * ACC_W) {1'b0}};
            end
        end
    endgenerate

    // --- DVB-T ---
    wire v_vld, v_cell, v_low, v_run, v_gdone, v_row, v_sym, v_odd, v_neg, v_lost, v_ovf, v_err;
    wire signed [17:0] v_cre, v_cim;
    wire [31:0] v_s, v_r, v_count, v_phase, v_slope;
    wire [15:0] v_rtag, v_stag;
    wire [11:0] v_rno, v_sno;
    wire [35:0] v_rdata;
    wire [1:0] v_str;
    wire [39:0] v_dist;
    wire [47:0] v_epwr, v_cpwr, v_gre, v_gim;
    wire [31:0] v_place, v_pre, v_pim;
    wire [31:0] t2_a = set[7'h68], t2_b = set[7'h69], t2_m = set[7'h6C], t2_p = set[7'h6D], t2_row = set[7'h74];
    generate
        if (HAS[1] && T2 != 0) begin : g_dvbt2
            wire [RW-1:0] row_at = {t2_row[9:8], ra[12:3]};
            dvbt2_ref #(
                .LOG2_N(LOG2_N), .UP(OF_UP), .DOWN(OF_DOWN), .N_TAPS(OF_TAPS), .PAR(OF_PAR), .EXT_MEM(EXT_MEM), .COPY(T2_COPY), .MAX_GUARD(T2_GUARD),
                .MUL3(MUL3)
            ) u_dvbt2 (
                .clk(clk), .rst(rst | ~run[2]), .a_we(at[7'h30]), .b_we(at[7'h31]), .tw_we(at[7'h32]), .eq_we(at[7'h33]), .kind_we(at[7'h70]),
                .pn_we(at[7'h71]), .tab_addr(tab), .tab_a(high), .tab_b(wd[17:0]), .table_err(v_err), .a_mult(set[7'h34][17:0]),
                .a_sh(set[7'h34][22:18]), .b_mult(set[7'h35][17:0]), .b_sh(set[7'h35][22:18]), .run(run[2]), .arm(go[4]), .start(set[7'h37]),
                .count(v_count), .running(v_run), .use_ref(dvb[4]), .delay(set[7'h72]), .nco(set[7'h36]), .qam(dvb[1:0]), .guard(t2_a[22:16]),
                .frame_len(t2_a[11:0]), .gap(t2_b[12:0]), .n_p2(t2_a[15:12]), .closing(t2_a[23]), .half(set[7'h6A][LOG2_N-1:0]),
                .recip(set[7'h6B][17:0]), .dx(t2_b[20:16]), .dy(t2_b[28:24]), .m_mid(t2_m[6:0]), .m_low(t2_m[14:8]), .prbs_mid(t2_p[10:0]),
                .prbs_low(t2_p[26:16]), .amp_sp(set[7'h6E][17:0]), .amp_cp(set[7'h6F][17:0]), .dc_zero(dvb[5]), .track_clock(dvb[6]),
                .in_valid(b_vld[0]), .in_re(b_s[0][31:16]), .in_im(b_s[0][15:0]), .out_valid(v_vld), .s(v_s), .r(v_r), .cell_valid(v_cell),
                .cell_low(v_low), .cell_re(v_cre), .cell_im(v_cim), .row_first(t2_row[6:0]), .row_auto(dvb[7]), .row_done(go[6]),
                .row_valid(v_row), .row_tag(v_rtag), .row_no(v_rno), .row_adr(row_at), .row_data(v_rdata), .sym_valid(v_sym), .sym_parity(v_odd),
                .sym_tag(v_stag), .sym_no(v_sno), .sym_phase(v_phase), .sym_slope(v_slope), .sym_stretch(v_str), .sym_distance(v_dist), .mer_err_pwr(v_epwr),
                .mer_ref_pwr(v_cpwr), .p1_go(go[5]), .p1_span(set[7'h73]), .p1_done(v_gdone), .p1_place(v_place), .p1_re(v_pre),
                .p1_im(v_pim), .lost(v_lost), .ovf(v_ovf), .ext_we(ext_we), .ext_waddr(ext_waddr), .ext_wdata(ext_wdata), .ext_re(ext_re),
                .ext_raddr(ext_raddr), .ext_rdata(ext_rdata)
            );
            assign v_neg = 1'b0;
            assign {v_gre, v_gim} = 96'd0;
        end else if (HAS[1]) begin : g_dvbt
            assign {v_place, v_pre, v_pim, v_rno, v_sno} = 120'd0;
            dvbt_ref #(
                .LOG2_N(LOG2_N), .UP(OF_UP), .DOWN(OF_DOWN), .N_TAPS(OF_TAPS), .PAR(OF_PAR), .LAG(LAG), .SYM_LEN(SYM_LEN), .BIN(BIN), .EXT_MEM(EXT_MEM)
            ) u_dvbt (
                .clk(clk), .rst(rst | ~run[2]), .a_we(at[7'h30]), .b_we(at[7'h31]), .tw_we(at[7'h32]), .eq_we(at[7'h33]), .tab_addr(tab), .tab_a(high),
                .tab_b(wd[17:0]), .table_err(v_err), .a_mult(set[7'h34][17:0]), .a_sh(set[7'h34][22:18]), .b_mult(set[7'h35][17:0]),
                .b_sh(set[7'h35][22:18]), .run(run[2]), .arm(go[4]), .start(set[7'h37]), .count(v_count), .running(v_run), .use_ref(dvb[4]),
                .nco(set[7'h36]), .qam(dvb[1:0]), .sp0(dvb[3:2]), .dc_zero(dvb[5]), .track_clock(dvb[6]), .in_valid(b_vld[0]),
                .in_re(b_s[0][31:16]), .in_im(b_s[0][15:0]), .out_valid(v_vld), .s(v_s), .r(v_r), .cell_valid(v_cell), .cell_low(v_low),
                .cell_re(v_cre), .cell_im(v_cim), .row_first(dvb[11:8]), .row_auto(dvb[7]), .row_done(go[6]), .row_valid(v_row),
                .row_tag(v_rtag), .row_adr(ra[3+:RW]), .row_data(v_rdata), .sym_valid(v_sym), .sym_parity(v_odd), .sym_tag(v_stag),
                .sym_phase(v_phase), .sym_slope(v_slope), .sym_stretch(v_str), .sym_tps_neg(v_neg), .sym_distance(v_dist),
                .mer_err_pwr(v_epwr), .mer_ref_pwr(v_cpwr), .gc_go(go[5]), .gc_done(v_gdone), .gc_adr(ra[4+:GW]), .gc_re(v_gre),
                .gc_im(v_gim), .lost(v_lost), .ovf(v_ovf), .ext_we(ext_we), .ext_waddr(ext_waddr), .ext_wdata(ext_wdata), .ext_re(ext_re),
                .ext_raddr(ext_raddr), .ext_rdata(ext_rdata)
            );
        end else begin : g_no_dvbt
            assign {v_vld, v_cell, v_low, v_run, v_gdone, v_row, v_sym, v_odd, v_neg, v_lost, v_ovf, v_err, ext_we, ext_re} = 14'd0;
            assign {v_cre, v_cim, v_s, v_r, v_count, v_phase, v_slope, v_rtag, v_stag, v_rdata, v_str, v_dist} = 0;
            assign {v_epwr, v_cpwr, v_gre, v_gim, v_place, v_pre, v_pim, v_rno, v_sno, ext_waddr, ext_raddr, ext_wdata} = 0;
        end
    endgenerate
    wire ts_lock, ts_vld, ts_first, ts_bad, ts_lost;
    wire [7:0] ts_byte;
    wire [31:0] ts_n, ts_nbad, ts_fixed;
    generate
        if (HAS[2] && HAS[1] && T2 == 0) begin : g_ts
            dvbt_decoder #(.LOG2_N(LOG2_N)) u_ts (
                .clk(clk), .rst(rst | ~run[2]), .qam(dvb[1:0]), .rate(dvb[14:12]), .cell_valid(v_cell), .cell_low(v_low), .cell_re(v_cre),
                .cell_im(v_cim), .sym_end(v_sym), .sym_odd(v_odd), .locked(ts_lock), .ts_valid(ts_vld), .ts_first(ts_first),
                .ts_error(ts_bad), .ts_data(ts_byte), .packets(ts_n), .errors(ts_nbad), .corrected(ts_fixed), .lost(ts_lost)
            );
        end else begin : g_no_ts
            assign {ts_lock, ts_vld, ts_first, ts_bad, ts_lost, ts_byte, ts_n, ts_nbad, ts_fixed} = 0;
        end
    endgenerate

    // --- DAB ---
    wire a_vld, a_run, a_found, a_soft, a_gdone, a_lost, a_ovf, a_err;
    wire [31:0] a_s, a_r, a_count, a_at, a_freq;
    wire [6:0] a_ssym, a_no;
    wire [10:0] a_sn;
    wire signed [3:0] a_sre, a_sim;
    wire [7:0] a_shift;
    wire [47:0] a_size, a_apart, a_gre, a_gim;
    generate
        if (HAS[3] && HAS[0]) begin : g_dab
            dab_ref u_dab (
                .clk(clk), .rst(rst | ~run[3]), .tap_we(at[7'h40]), .tw_we(at[7'h41]), .pr_we(at[7'h42]), .tab_addr(tab), .tab_a(high),
                .tab_b(wd[17:0]), .table_err(a_err), .gain_mult(set[7'h44][17:0]), .gain_sh(set[7'h44][22:18]), .run(run[3]), .find(dab[1]),
                .arm(go[7]), .start(set[7'h46]), .count(a_count), .running(a_run), .found(a_found), .found_at(a_at), .nco(set[7'h45]),
                .track_nco(dab[2]), .track_clock(dab[3]), .use_ref(dab[0]), .in_valid(b_vld[1]), .in_re(b_s[1][31:16]), .in_im(b_s[1][15:0]),
                .out_valid(a_vld), .s(a_s), .r(a_r), .soft_valid(a_soft), .soft_sym(a_ssym), .soft_n(a_sn), .soft_re(a_sre), .soft_im(a_sim),
                .sym_valid(), .sym_no(a_no), .sym_freq(a_freq), .frame_shift(a_shift), .sym_size(a_size), .sym_apart(a_apart),
                .gc_go(go[8]), .gc_done(a_gdone), .gc_adr(ra[4+:7]), .gc_re(a_gre), .gc_im(a_gim), .lost(a_lost), .ovf(a_ovf)
            );
        end else begin : g_no_dab
            assign {a_vld, a_run, a_found, a_soft, a_gdone, a_lost, a_ovf, a_err, a_s, a_r, a_count, a_at, a_freq} = 0;
            assign {a_ssym, a_no, a_sn, a_sre, a_sim, a_shift, a_size, a_apart, a_gre, a_gim} = 0;
        end
    endgenerate
    wire c_vld, c_fic, c_first, c_last, c_lost, cq_vld, cq_full;
    wire [7:0] c_byte;
    wire [10:0] cq;
    wire cq_take = rd_en & (rd_addr == 16'h104C);
    generate
        if (HAS[4] && HAS[3] && HAS[0]) begin : g_audio
            dab_decoder #(.MAX_CU(MAX_CU)) u_bytes (
                .clk(clk), .rst(rst), .on(run[3]), .cu_first(sub[9:0]), .cu_count(sub[25:16]), .set_we(at[7'h43]), .set_addr(tab[4:0]),
                .set_data(wd), .soft_valid(a_soft), .soft_sym(a_ssym), .soft_n(a_sn), .soft_re(a_sre), .soft_im(a_sim), .out_valid(c_vld),
                .out_fic(c_fic), .out_first(c_first), .out_last(c_last), .out_data(c_byte), .lost(c_lost)
            );
            stream_fifo #(.W(11), .AW(10)) u_out (
                .clk(clk), .rst(rst | ~run[3]), .in_valid(c_vld), .in_ready(), .in_data({c_fic, c_first, c_last, c_byte}), .out_valid(cq_vld),
                .out_ready(cq_take), .out_data(cq), .count(), .lost(cq_full)
            );
        end else begin : g_no_audio
            assign {c_vld, c_fic, c_first, c_last, c_lost, c_byte, cq_vld, cq_full, cq} = 0;
        end
    endgenerate

    // --- adaptive filter: any pair of signals ---
    reg p_vld;
    reg [31:0] p_s, p_r;
    always @(posedge clk) begin
        case (flt[1:0])
            2'd0: {p_vld, p_s, p_r} <= {b_vld[0], b_s[0], b_r[0]};
            2'd1: {p_vld, p_s, p_r} <= {b_vld[1], b_s[1], b_r[1]};
            2'd2: {p_vld, p_s, p_r} <= {v_vld, v_s, v_r};
            default: {p_vld, p_s, p_r} <= {a_vld, a_s, a_r};
        endcase
    end
    wire f_drop, f_rdy, f_vld, f_ovf, f_sum, f_lost, f_fail, f_load, f_terr, f_live;
    // the samples of a pair come at the right rate, but not evenly. A filter that needs all clocks of a sample would lose some
    wire f_wait;
    wire [31:0] f_x, f_d;
    stream_fifo #(.W(64), .AW(3)) u_pair (
        .clk(clk), .rst(rst | ~run[4]), .in_valid(p_vld), .in_ready(), .in_data(flt[2] ? {p_s, p_r} : {p_r, p_s}), .out_valid(f_wait),
        .out_ready(f_rdy), .out_data({f_x, f_d}), .count(), .lost(f_drop)
    );
    wire [31:0] f_y, f_e;
    wire [15:0] f_stag, f_atag;
    wire signed [ACC_W-1:0] f_sre, f_sim;
    generate
        if (HAS[5]) begin : g_filter
            if (LATTICE != 0) begin : g_lattice
                lattice_filter #(.N_TAPS(N_TAPS), .T(LATTICE), .ACC_W(56), .EARLY(FIR_EARLY)) u_filter (
                    .clk(clk), .rst(rst | ~run[4]), .forget(flt[11:8] + 5'd5), .ridge_sh(flt[20:16]), .l_blk(fir_len), .in_valid(f_wait), .in_ready(f_rdy),
                    .x_re(f_x[31:16]), .x_im(f_x[15:0]), .d_re(f_d[31:16]), .d_im(f_d[15:0]), .out_x(fir_x), .out_valid(f_vld), .y_re(f_y[31:16]),
                    .y_im(f_y[15:0]), .e_re(f_e[31:16]), .e_im(f_e[15:0]), .ovf(f_ovf), .act_tag(f_atag), .act_live(f_live)
                );
                assign {f_sum, f_lost, f_fail, f_load, f_terr} = 5'd0;
                assign {f_stag, f_sre, f_sim} = 0;
            end else begin : g_blocks
                adaptive_filter #(.N_TAPS(N_TAPS), .PAR(PAR_FIR), .L_BLK(L_BLK), .ACC_W(ACC_W), .SOLVER(SOLVER), .PAR_SOLVE(PAR_SOLVE), .MUL3(MUL3), .EARLY(FIR_EARLY), .WAIT(FIR_WAIT), .RAMP_F(RAMP_F), .RAMP_STEP(RAMP_STEP)) u_filter (
                    .clk(clk), .rst(rst | ~run[4]), .restart(1'b0), .l_blk(set[7'h53]), .method(flt[5:4]), .forget(flt[11:8]), .ridge_sh(flt[20:16]),
                    .step_sh(flt[15:12]), .in_valid(f_wait), .in_ready(f_rdy), .x_re(f_x[31:16]), .x_im(f_x[15:0]), .d_re(f_d[31:16]),
                    .d_im(f_d[15:0]), .late_x(fir_x), .out_valid(f_vld), .y_re(f_y[31:16]), .y_im(f_y[15:0]), .e_re(f_e[31:16]), .e_im(f_e[15:0]), .ovf(f_ovf),
                    .sum_valid(f_sum), .sum_tag(f_stag), .sum_lost(f_lost), .failed(f_fail), .sum_done(go[10]), .sum_sig(ra[11]),
                    .sum_lag(ra[4+:NW]), .sum_re(f_sre), .sum_im(f_sim), .coef_we(at[7'h50]), .coef_addr(tab), .coef_re(high), .coef_im(wd[17:0]),
                    .gain_we(at[7'h51]), .gain_mult(wd[17:0]), .gain_sh(wd[22:18]), .commit(go[9]), .commit_tag(set[7'h54][15:0]),
                    .load_ready(f_load), .load_err(f_terr), .act_tag(f_atag), .act_live(f_live)
                );
            end
        end else begin : g_no_filter
            assign fir_x = f_x;
            assign {f_rdy, f_vld, f_ovf, f_sum, f_lost, f_fail, f_load, f_terr, f_live} = 9'h100;
            assign {f_y, f_e, f_stag, f_atag, f_sre, f_sim} = 0;
        end
    endgenerate

    assign fir_on    = run[4];
    assign fir_len   = (set[7'h53] != 0 && set[7'h53] < L_BLK) ? set[7'h53] : L_BLK;
    assign fir_moved = ~flt[1] & go[flt[0]];
    assign fir_take  = f_wait & f_rdy;
    assign fir_valid = f_vld;
    assign fir_e     = f_e;
    assign fir_tag   = f_atag;
    assign fir_live  = f_live;

    // --- what the clean DVB-T signal has in common with every antenna ---
    wire k_done;
    // the beams come some clocks after the antennas of the same sample
    reg [32*N_ANT-1:0] z_1;
    always @(posedge clk) if (z_vld[0]) z_1 <= z[0];
    wire signed [47:0] k_re, k_im;
    generate
        if (HAS[6] && HAS[1]) begin : g_corr
            ref_corr #(.N_ANT(N_ANT), .DELAY((T2 != 0) ? T2_DELAY : 2 * SYM_LEN)) u_corr (
                .clk(clk), .rst(rst | ~run[2]), .delay((T2 != 0) ? set[7'h72] : SYM_2), .go(go[11]), .done(k_done), .in_valid(b_vld[0]), .z(z_1), .ref_valid(v_vld), .r(v_r),
                .sum_adr(ra[4+:SA]), .sum_re(k_re), .sum_im(k_im)
            );
        end else begin : g_no_corr
            assign {k_done, k_re, k_im} = 97'd0;
        end
    endgenerate

    // --- recorder ---
    function [29:0] short;
        input [31:0] a;
        short = {a[31:17], a[15:1]};
    endfunction
    wire rec_lost;
    generate
        if (HAS[7]) begin : g_rec
            wire src = set[7'h06][0];
            reg q_vld;
            reg [1:0] q_more;
            reg [119:0] q;
            reg pick;
            reg [1:0] more;
            reg [119:0] w;
            wire [55:0] adc4 = in_adc;
            integer i;
            always @* begin
                {pick, more} = 3'd0;
                w = 120'd0;
                case (set[7'h06][3:0])
                    4'd0, 4'd1: {pick, more, w[59:0]} = {b_vld[src], 2'd1, short(b_r[src]), short(b_s[src])};
                    4'd2, 4'd3: begin
                        {pick, more} = {z_vld[src], N_ANT[1:0] - 2'd1};
                        for (i = 0; i < N_ANT; i = i + 1) w[30*i+:30] = short(z[src][32*i+:32]);
                    end
                    4'd4: {pick, more, w[59:0]} = {v_vld, 2'd1, short(v_r), short(v_s)};
                    4'd5: {pick, more, w[59:0]} = {a_vld, 2'd1, short(a_r), short(a_s)};
                    4'd6: {pick, more, w[59:0]} = {f_vld, 2'd1, short(f_y), short(f_e)};
                    4'd7: {pick, w[29:0]} = {v_cell, v_low, v_odd, v_cre[17:4], v_cim[17:4]};
                    4'd8: {pick, w[25:0]} = {a_soft, a_ssym, a_sn, a_sre, a_sim};
                    4'd9: {pick, w[9:0]} = {ts_vld, ts_bad, ts_first, ts_byte};
                    4'd10: {pick, w[10:0]} = {c_vld, c_fic, c_first, c_last, c_byte};
                    4'd11: {pick, w[27:0]} = {in_valid, adc4[27:0]};
                    4'd12: {pick, w[27:0]} = {in_valid, adc4[55:28]};
                    default: ;
                endcase
            end
            always @(posedge clk) begin
                q_vld <= ~rst & run[5] & (pick | (q_more != 0));
                if (rst | ~run[5]) q_more <= 2'd0;
                else if (pick) q_more <= more;
                else if (q_more != 0) q_more <= q_more - 1'b1;
                q <= pick ? w : q >> 30;
            end
            assign rec_lost = pick & (q_more != 0);
            wire rec_wait;
            assign rec_valid = ~rec_wait;
            sample_recorder #(.AW(REC_AW)) u_rec (
                .in_clk(clk), .in_valid(q_vld), .in_word(q[29:0]), .tx_clk(rec_clk), .tx_txe_n(~rec_ready), .tx_wr_n(rec_wait), .tx_data(rec_data)
            );
        end else begin : g_no_rec
            assign {rec_lost, rec_valid, rec_data} = 34'd0;
        end
    endgenerate

    // --- errors: a bit stays until 1 is written to it ---
    //   0 converter samples lost   1 2 band 0 1 too slow   3 4 band 0 1 too loud   5 6 sums of band 0 1 lost   7 table address or value
    //   8 DVB-T samples lost   9 DVB-T too loud   10 cells lost   11 DAB samples lost   12 DAB too loud   13 DAB bytes lost
    //   14 filter too slow   15 filter too loud   16 filter sums lost   17 filter has no solution   18 recorder source too fast
    reg [18:0] err;
    wire [18:0] err_now = {
        rec_lost & run[5], f_fail, f_lost, f_ovf, f_drop, c_lost | cq_full, a_ovf, a_lost, ts_lost, v_ovf, v_lost,
        (|b_err) | v_err | a_err | f_terr, e_sum, e_ovf, e_over | e_drop, in_lost
    };
    always @(posedge clk)
        if (rst) err <= 19'd0;
        else err <= (err & ~(at[7'h02] ? wd[18:0] : 19'd0)) | err_now;
    assign irq = |(set[7'h03][4:0] & {k_done, f_sum, sum_vld, |err});

    // --- reading ---
    wire [12:0] status = {ts_lock, k_done, f_live, f_load, f_sum, a_gdone, a_found, a_run, v_row, v_gdone, v_run, sum_vld};
    wire signed [ACC_W-1:0] one_sum = (ra[6:3] < N_SUM) ? b_sums[ra[7]][ra[6:3]*ACC_W+:ACC_W] : {ACC_W{1'b0}};
    // two values of up to 64 bits: re low, re high, im low, im high
    reg signed [63:0] wide;
    always @*
        case (ra[15:12])
            4'd1: wide = ra[9] ? (ra[3] ? k_im : k_re) : one_sum;
            4'd2, 4'd3: wide = ra[3] ? $signed(v_gim) : $signed(v_gre);
            4'd4: wide = ra[3] ? $signed(a_gim) : $signed(a_gre);
            4'd5: wide = ra[3] ? f_sim : f_sre;
            default: wide = {28'd0, v_rdata};
        endcase
    reg [2:0] rd_q;
    reg [31:0] page1;
    always @(posedge clk) begin
        rd_q <= {rd_q[1:0], rd_en & ~rst};
        if (rd_en) ra <= rd_addr;
        // a byte leaves the buffer with the read, so the word is taken in the same clock
        if (rd_en)
            case (rd_addr[6:2])
                5'h00: page1 <= {19'd0, status};
                5'h01: page1 <= {b_tag[1], b_tag[0]};
                5'h02: page1 <= v_count;
                5'h03: page1 <= {v_rtag, v_stag};
                5'h04: page1 <= v_phase;
                5'h05: page1 <= v_slope;
                5'h06: page1 <= v_epwr[31:0];
                5'h07: page1 <= {16'd0, v_epwr[47:32]};
                5'h08: page1 <= v_cpwr[31:0];
                5'h09: page1 <= {16'd0, v_cpwr[47:32]};
                5'h0A: page1 <= ts_n;
                5'h0B: page1 <= ts_nbad;
                5'h0C: page1 <= ts_fixed;
                5'h0D: page1 <= a_count;
                5'h0E: page1 <= a_at;
                5'h0F: page1 <= {17'd0, a_no, a_shift};
                5'h10: page1 <= a_freq;
                5'h11: page1 <= a_size[47:16];
                5'h12: page1 <= a_apart[47:16];
                5'h13: page1 <= {cq_vld, 20'd0, cq};
                5'h14: page1 <= {f_stag, f_atag};
                5'h15: page1 <= v_dist[39:8];
                5'h16: page1 <= {29'd0, v_str, v_neg};
                5'h18: page1 <= v_place;
                5'h19: page1 <= v_pre;
                5'h1A: page1 <= v_pim;
                5'h1B: page1 <= {4'd0, v_rno, 4'd0, v_sno};
                default: page1 <= 32'd0;
            endcase
        if (rd_q[2])
            if (ra[15:9] == 7'd0)
                case (ra[8:2])
                    7'h00: rd_data <= 32'h42434D44;
                    7'h01: rd_data <= {24'd0, HAS};
                    7'h02: rd_data <= {13'd0, err};
                    7'h04: rd_data <= {16'd0, tab};
                    default: rd_data <= back;
                endcase
            else if (ra[15:8] == 8'h10) rd_data <= page1;
            else rd_data <= ra[2] ? wide[63:32] : wide[31:0];
    end
endmodule
