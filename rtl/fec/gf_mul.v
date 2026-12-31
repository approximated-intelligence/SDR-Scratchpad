`default_nettype none
// gf_mul: product of two field elements. gf64 = 0: GF(256) with x^8 + x^4 + x^3 + x^2 + 1. gf64 = 1: GF(64) with x^6 + x + 1.
module gf_mul (
    input  wire       gf64,
    input  wire [7:0] a,
    input  wire [7:0] b,
    output wire [7:0] p
);
    wire [7:0] acc[0:8];
    assign acc[0] = 8'd0;
    genvar i;
    generate
        for (i = 0; i < 8; i = i + 1) begin : bit_of_b
            wire over = gf64 ? acc[i][5] : acc[i][7];
            wire [7:0] twice = {acc[i][6:5] & {2{~gf64}}, acc[i][4:0], 1'b0} ^ (over ? (gf64 ? 8'h03 : 8'h1D) : 8'h00);
            assign acc[i+1] = twice ^ (b[7-i] ? a : 8'h00);
        end
    endgenerate
    assign p = acc[8];
endmodule
