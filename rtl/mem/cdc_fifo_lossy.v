`default_nettype none
// cdc_fifo_lossy: takes one word per write clock into the read clock, 8 deep, Gray-coded pointers. The write side never waits.
// The reader has to be faster than the writer; lost (read clock) is high while a word may have been overwritten or skipped.
// The reader empties it at any time, so it needs no reset.
module cdc_fifo_lossy #(
    parameter W = 28
) (
    input  wire         wclk,
    input  wire [W-1:0] wdata,
    input  wire         rclk,
    output reg          rvalid,
    output reg  [W-1:0] rdata,
    output reg          lost
);
    reg [W-1:0] mem[0:7];
    reg [3:0] wb;
    (* ASYNC_REG = "TRUE" *) reg [3:0] g1, g2;
    reg [3:0] wg, rb;
    initial begin
        wb     = 4'd0;
        wg     = 4'd0;
        g1     = 4'd0;
        g2     = 4'd0;
        rb     = 4'd0;
        rvalid = 1'b0;
        lost   = 1'b0;
    end
    wire [3:0] wb_n = wb + 1'b1;
    always @(posedge wclk) begin
        mem[wb[2:0]] <= wdata;
        wb <= wb_n;
        wg <= wb_n ^ (wb_n >> 1);
    end
    wire [3:0] w_seen = {g2[3], g2[3] ^ g2[2], g2[3] ^ g2[2] ^ g2[1], ^g2};
    wire [3:0] fill = w_seen - rb;
    always @(posedge rclk) begin
        g1     <= wg;
        g2     <= g1;
        rvalid <= (fill != 0);
        if (fill != 0) begin
            rdata <= mem[rb[2:0]];
            rb    <= rb + 1'b1;
        end
        lost <= (fill > 4'd6);
    end
endmodule
