`default_nettype none
// round_limit: fl + up limited to OUT_W bits, second half of requant (combinational). SAT, SYM and ovf as in requant.
module round_limit #(
    parameter W     = 50,
    parameter OUT_W = 18,
    parameter SAT   = 1,
    parameter SYM   = 0
) (
    input  wire signed [    W-1:0] fl,
    input  wire                    up,
    output wire signed [OUT_W-1:0] y,
    output wire                    ovf
);
    wire signed [W-1:0] q = fl + $signed({{(W - 1) {1'b0}}, up});

    localparam signed [W-1:0] HI = ({{(W - 1) {1'b0}}, 1'b1} << (OUT_W - 1)) - 1;
    localparam signed [W-1:0] LO = (SYM != 0) ? -HI : -HI - 1;

    wire over = q > HI;
    wire under = q < LO;
    assign ovf = over | under;
    assign y = (SAT != 0 && over)  ? HI[OUT_W-1:0] :
               (SAT != 0 && under) ? LO[OUT_W-1:0] : q[OUT_W-1:0];
endmodule
