`default_nettype none
// iq_snapshot: keeps 2**AW successive samples for a slow reader, which makes a spectrum of them.
//
// start empties it, then it fills once and holds. count = 2**AW says that it is full, before that rdata means nothing. After reset it
// fills by itself. rdata comes one clock after raddr. The memory has one port for both, so it fits the large memories of the iCE40UP.
module iq_snapshot #(
    parameter AW = 10
) (
    input  wire          clk,
    input  wire          rst,
    input  wire          start,
    input  wire          in_valid,
    input  wire [  31:0] in_data,
    output reg  [  AW:0] count,
    input  wire [AW-1:0] raddr,
    output reg  [  31:0] rdata
);
    (* ram_style = "huge" *) reg [31:0] mem[0:(1<<AW)-1];
    wire put = in_valid & ~count[AW];
    wire [AW-1:0] a = count[AW] ? raddr : count[AW-1:0];
    always @(posedge clk) begin
        if (rst | start) count <= 0;
        else if (put) count <= count + 1'b1;
        if (put) mem[a] <= in_data;
        else rdata <= mem[a];
    end
endmodule
