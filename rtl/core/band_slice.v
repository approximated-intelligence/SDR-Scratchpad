`default_nettype none
// band_slice: one band of up to four antennas: a tuner per antenna and two beams from them, s and r. z: the antennas before the beamformer,
// antenna 0 lowest, re above im. Tables and settings are the same for all antennas; see ddc and beamformer.
module band_slice #(
    parameter LO_PERIOD = 125,
    parameter DOWN      = 5,
    parameter N_DDC     = 75,
    parameter PAR_DDC   = 5,
    parameter UP2       = 1,
    parameter DOWN2     = 1,
    parameter N_DDC2    = 95,
    parameter PAR_DDC2  = 5,
    parameter ACC_W     = 54,
    parameter L_SUM     = 80000,
    parameter N_ANT     = 3,
    parameter PAR_NULL  = (N_ANT > 3) ? 4 : 2,
    parameter BYPASS_BF = 0,
    parameter FOLD      = 0,
    parameter LUT       = 0,
    parameter N_PAIR    = (N_ANT * (N_ANT - 1)) / 2,
    parameter N_SUM     = N_ANT + 2 * N_PAIR
) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire                 core_rst,
    input  wire        [   7:0] lo_period,
    input  wire        [  31:0] l_sum_cfg,
    input  wire                 lo_we,
    input  wire        [  15:0] tab_addr,
    output wire                 table_err,
    input  wire        [  31:0] lo_word,
    input  wire                 coef_we,
    input  wire signed [  17:0] coef,
    input  wire signed [  17:0] gain_mult,
    input  wire        [   4:0] gain_sh,
    input  wire                 coef2_we,
    input  wire signed [  17:0] gain2_mult,
    input  wire        [   4:0] gain2_sh,
    input  wire                 w_we,
    input  wire signed [  17:0] w,
    input  wire                 commit,
    input  wire                 in_valid,
    input  wire                 in_start,
    input  wire [14*N_ANT-1:0]  adc_packed,
    output wire                 z_valid,
    output wire [32*N_ANT-1:0]  z,
    output wire                 out_valid,
    output wire signed [  15:0] s_re,
    output wire signed [  15:0] s_im,
    output wire signed [  15:0] r_re,
    output wire signed [  15:0] r_im,
    output wire                 sum_valid,
    output wire        [  15:0] sum_tag,
    input  wire                 sum_done,
    output wire [N_SUM*ACC_W-1:0] sums,
    output wire                 err_over,
    output wire                 err_ovf,
    output wire                 err_drop,
    output wire                 err_sum
);
    wire [N_ANT-1:0] d_vld, d_over, d_ovf;
    wire [32*N_ANT-1:0] d_iq;
    wire n_rdy, b_ovf, w_err;
    wire [N_ANT-1:0] t_err;
    assign table_err = (|t_err) | w_err;
    genvar c;
    generate
        for (c = 0; c < N_ANT; c = c + 1) begin : ch
            ddc #(
                .LO_PERIOD(LO_PERIOD), .DOWN(DOWN), .N_TAPS(N_DDC), .PAR(PAR_DDC), .ACC_W(ACC_W), .UP2(UP2), .DOWN2(DOWN2), .N_TAPS2(N_DDC2), .PAR2(PAR_DDC2), .FOLD(FOLD), .LUT(LUT)
            ) u_ddc (
                .clk(clk), .rst(rst), .lo_period(lo_period), .lo_we(lo_we), .lo_addr(tab_addr), .table_err(t_err[c]),
                .lo_re(lo_word[15:0]), .lo_im(lo_word[31:16]), .coef_we(coef_we),
                .coef_addr(tab_addr), .coef(coef), .gain_mult(gain_mult), .gain_sh(gain_sh),
                .coef2_we(coef2_we), .gain2_mult(gain2_mult), .gain2_sh(gain2_sh),
                .in_valid(in_valid), .in_start(in_start), .in_last(1'b0),
                .in_re({adc_packed[14*c+:14], 2'b00}), .in_im(16'd0),
                .out_valid(d_vld[c]), .out_re(d_iq[32*c+16+:16]), .out_im(d_iq[32*c+:16]),
                .frame_done(), .overrun(d_over[c]), .ovf(d_ovf[c])
            );
        end
    endgenerate
    generate
        if (BYPASS_BF != 0) begin : bypass
            assign out_valid = d_vld[0] & ~core_rst; assign {s_re, s_im} = d_iq[31:0];
            assign {r_re, r_im} = (N_ANT > 1) ? d_iq[63:32] : 32'd0;
            assign sum_valid = 1'b0; assign sum_tag = 16'd0; assign err_sum = 1'b0; assign sums = {(N_SUM * ACC_W){1'b0}};
            assign n_rdy = 1'b1; assign w_err = w_we; assign b_ovf = 1'b0;
        end else begin : beam
            beamformer #(.N_ANT(N_ANT), .PAR(PAR_NULL), .ACC_W(ACC_W), .L_SUM(L_SUM)) u_beam (
                .clk(clk), .rst(core_rst), .l_sum_cfg(l_sum_cfg), .w_we(w_we), .w_addr(tab_addr), .w_err(w_err), .w(w), .commit(commit),
                .in_valid(d_vld[0] & ~core_rst), .in_ready(n_rdy), .z(d_iq), .out_valid(out_valid),
                .s_re(s_re), .s_im(s_im), .r_re(r_re), .r_im(r_im), .ovf(b_ovf),
                .sum_valid(sum_valid), .sum_tag(sum_tag), .sum_lost(err_sum), .sum_done(sum_done), .sums(sums)
            );
        end
    endgenerate
    assign z_valid  = d_vld[0] & ~core_rst;
    assign z        = d_iq;
    assign err_over = |d_over;
    assign err_ovf  = (|d_ovf) | b_ovf;
    assign err_drop = d_vld[0] & ~core_rst & ~n_rdy;
endmodule
