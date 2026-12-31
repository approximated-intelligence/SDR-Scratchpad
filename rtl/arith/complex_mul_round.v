`default_nettype none
// complex_mul_round: y = x * w narrowed by SH, one result per clock, latency 4 clocks.
// Twin of fixed_complex_mul (its rounding is ROUND = 3, its limits are symmetric).
// Tie x_im to zero for a real input: synthesis then removes two of the four multipliers.
module complex_mul_round #(
    parameter X_W   = 16,
    parameter W_W   = 16,
    parameter OUT_W = 16,
    parameter SH    = 15,
    parameter ROUND = 3,
    parameter SAT   = 1,
    parameter SYM   = 1
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    in_valid,
    input  wire signed [  X_W-1:0] x_re,
    input  wire signed [  X_W-1:0] x_im,
    input  wire signed [  W_W-1:0] w_re,
    input  wire signed [  W_W-1:0] w_im,
    output wire                    out_valid,
    output reg signed  [OUT_W-1:0] y_re,
    output reg signed  [OUT_W-1:0] y_im,
    output reg                     ovf
);
    localparam P_W = X_W + W_W;
    localparam [5:0] SH_C = SH;

    reg [3:0] vld;
    reg signed [X_W-1:0] xr, xi;
    reg signed [W_W-1:0] wr, wi;
    reg signed [P_W-1:0] rr, ii, ri, ir;
    reg signed [P_W:0] s_re, s_im;
    wire signed [OUT_W-1:0] q_re, q_im;
    wire o_re, o_im;

    requant #(
        .IN_W(P_W + 1), .OUT_W(OUT_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT), .SYM(SYM)
    ) u_re (
        .a(s_re), .sh(SH_C), .y(q_re), .ovf(o_re)
    );
    requant #(
        .IN_W(P_W + 1), .OUT_W(OUT_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT), .SYM(SYM)
    ) u_im (
        .a(s_im), .sh(SH_C), .y(q_im), .ovf(o_im)
    );

    assign out_valid = vld[3];
    always @(posedge clk) begin
        if (rst) vld <= 4'b0;
        else vld <= {vld[2:0], in_valid};
        xr   <= x_re;
        xi   <= x_im;
        wr   <= w_re;
        wi   <= w_im;
        rr   <= xr * wr;
        ii   <= xi * wi;
        ri   <= xr * wi;
        ir   <= xi * wr;
        s_re <= rr - ii;
        s_im <= ri + ir;
        y_re <= q_re;
        y_im <= q_im;
        ovf  <= (o_re | o_im) & vld[2];
    end
endmodule
