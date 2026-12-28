module crc_serial #(
    parameter POLY_W = 14,
    parameter [POLY_W-1:0] POLY = 14'h2757,
    parameter [POLY_W-1:0] INIT = {POLY_W{1'b0}}
) (
    input  wire              clk,
    input  wire              rst,
    input  wire              clr,
    input  wire              in_valid,
    input  wire              in_bit,
    output reg  [POLY_W-1:0] crc
);
    wire fb = crc[POLY_W-1] ^ in_bit;
    always @(posedge clk) begin
        if (rst || clr) crc <= INIT;
        else if (in_valid) crc <= {crc[POLY_W-2:0], 1'b0} ^ (fb ? POLY : {POLY_W{1'b0}});
    end
endmodule
