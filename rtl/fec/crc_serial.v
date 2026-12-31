`default_nettype none
// crc_serial: CRC of up to MAX_W bits, one data bit per in_valid, highest power first.
//
// width: number of check bits. poly: generator without its highest term, bit 0 = 1. clr loads init. crc is the remainder of the data times
// x**width, so the check bits follow by themselves: do not append zeros for them. Feeding data and check bits gives 0 with init = 0.
module crc_serial #(
    parameter MAX_W = 32
) (
    input  wire             clk,
    input  wire             rst,
    input  wire [      5:0] width,
    input  wire [MAX_W-1:0] poly,
    input  wire [MAX_W-1:0] init,
    input  wire             clr,
    input  wire             in_valid,
    input  wire             in_bit,
    output reg  [MAX_W-1:0] crc
);
    wire [MAX_W-1:0] top = {{(MAX_W - 1) {1'b0}}, 1'b1} << (width - 1'b1);
    wire [MAX_W-1:0] mask = top | (top - 1'b1);
    always @(posedge clk)
        if (rst | clr) crc <= init;
        else if (in_valid) crc <= ({crc[MAX_W-2:0], 1'b0} ^ ((|(crc & top) ^ in_bit) ? poly : {MAX_W{1'b0}})) & mask;
endmodule
