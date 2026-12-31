`default_nettype none
// gain_stage: output path of the FIR and the resampler, 3 clocks.
// Twin of requant_gain: accumulator >> SH1 onto MID_W bits, times mult, >> sh2 onto OUT_W bits.
// The older kernels do not limit the middle word: give them MID_W = ACC_W - SH1 + 1.
module gain_stage #(
    parameter ACC_W  = 54,
    parameter MID_W  = 18,
    parameter MULT_W = 18,
    parameter OUT_W  = 16,
    parameter SH1    = 17,
    parameter SH2_W  = 5,
    parameter ROUND  = 1,
    parameter SAT    = 1,
    parameter SYM    = 0
) (
    input  wire                     clk,
    input  wire signed [ ACC_W-1:0] acc,
    input  wire signed [MULT_W-1:0] mult,
    input  wire        [ SH2_W-1:0] sh2,
    output reg signed  [ OUT_W-1:0] y,
    output reg                      ovf
);
    localparam PROD_W = MID_W + MULT_W;
    localparam [5:0] SH1_C = SH1;

    wire signed [MID_W-1:0] mid;
    wire signed [OUT_W-1:0] out;
    wire mid_ovf, out_ovf;
    reg signed [MID_W-1:0] mid_q;
    reg signed [MULT_W-1:0] mult_q;
    reg signed [PROD_W-1:0] prod_q;
    reg [SH2_W-1:0] sh2_q, sh2_qq;
    reg mid_ovf_q, mid_ovf_qq;

    requant #(
        .IN_W(ACC_W), .OUT_W(MID_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT), .SYM(0)
    ) u_mid (
        .a(acc), .sh(SH1_C), .y(mid), .ovf(mid_ovf)
    );
    requant #(
        .IN_W(PROD_W), .OUT_W(OUT_W), .SH_W(SH2_W), .ROUND(ROUND), .SAT(SAT), .SYM(SYM)
    ) u_out (
        .a(prod_q), .sh(sh2_qq), .y(out), .ovf(out_ovf)
    );

    always @(posedge clk) begin
        mid_q      <= mid;
        mult_q     <= mult;
        sh2_q      <= sh2;
        mid_ovf_q  <= mid_ovf;
        prod_q     <= mid_q * mult_q;
        sh2_qq     <= sh2_q;
        mid_ovf_qq <= mid_ovf_q;
        y          <= out;
        ovf        <= out_ovf | mid_ovf_qq;
    end
endmodule
