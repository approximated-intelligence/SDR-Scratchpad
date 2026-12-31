`default_nettype none
module cmul_shift #(
    parameter A_W    = 32,
    parameter B_W    = 32,
    parameter OUT_W  = 32,
    parameter SH     = 30,
    parameter CONJ_B = 0
) (
    input  wire signed [  A_W-1:0] a_re,
    input  wire signed [  A_W-1:0] a_im,
    input  wire signed [  B_W-1:0] b_re,
    input  wire signed [  B_W-1:0] b_im,
    output wire signed [OUT_W-1:0] y_re,
    output wire signed [OUT_W-1:0] y_im
);
    localparam P_W = A_W + B_W + 2;
    wire signed [B_W:0] b_im_x = b_im;
    wire signed [B_W:0] bi = (CONJ_B != 0) ? -b_im_x : b_im_x;
    wire signed [P_W-1:0] pr = $signed(a_re) * $signed(b_re) - $signed(a_im) * $signed(bi);
    wire signed [P_W-1:0] pi = $signed(a_re) * $signed(bi) + $signed(a_im) * $signed(b_re);
    wire signed [P_W-1:0] sr = pr >>> SH;
    wire signed [P_W-1:0] si = pi >>> SH;
    assign y_re = sr[OUT_W-1:0];
    assign y_im = si[OUT_W-1:0];
endmodule
