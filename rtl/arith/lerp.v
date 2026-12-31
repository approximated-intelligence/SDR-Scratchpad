`default_nettype none
// lerp: y = (x0 * (2**FRAC - w) + x1 * w) narrowed by FRAC, one result per clock, latency 4 clocks.
// Twin of fixed_lerp_gather for one real component; w = round(frac * 2**FRAC), 0 to 2**FRAC inclusive.
// The caller fetches x0 = x[i0] and x1 = x[i0 + 1]; i0 and w come from the processor with the track or Doppler geometry.
module lerp #(
    parameter X_W   = 18,
    parameter FRAC  = 10,
    parameter ROUND = 1,
    parameter SAT   = 1
) (
    input  wire                  clk,
    input  wire                  rst,
    input  wire                  in_valid,
    input  wire signed [X_W-1:0] x0,
    input  wire signed [X_W-1:0] x1,
    input  wire        [ FRAC:0] w,
    output wire                  out_valid,
    output reg signed  [X_W-1:0] y,
    output reg                   ovf
);
    localparam P_W = X_W + FRAC + 2;
    localparam [5:0] SH_C = FRAC;

    reg [3:0] vld;
    reg signed [X_W-1:0] a0, a1;
    reg signed [FRAC+1:0] w0, w1;
    reg signed [P_W-1:0] p0, p1;
    reg signed [P_W:0] s;
    wire signed [X_W-1:0] q;
    wire o;

    requant #(
        .IN_W(P_W + 1), .OUT_W(X_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT), .SYM(0)
    ) u_q (
        .a(s), .sh(SH_C), .y(q), .ovf(o)
    );

    assign out_valid = vld[3];
    always @(posedge clk) begin
        if (rst) vld <= 4'b0;
        else vld <= {vld[2:0], in_valid};
        a0  <= x0;
        a1  <= x1;
        w0  <= $signed({2'b01, {FRAC{1'b0}}}) - $signed({1'b0, w});
        w1  <= $signed({1'b0, w});
        p0  <= a0 * w0;
        p1  <= a1 * w1;
        s   <= p0 + p1;
        y   <= q;
        ovf <= o & vld[2];
    end
endmodule
