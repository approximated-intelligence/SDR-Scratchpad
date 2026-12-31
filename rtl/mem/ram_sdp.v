`default_nettype none
// ram_sdp: one write port, one read port with a registered, held output. Contents start at zero.
// Synthesis picks block RAM or LUT RAM from the size; LUT = 1 always takes LUT RAM. Reading an address in the clock that writes it returns the old word.
module ram_sdp #(
    parameter W     = 36,
    parameter DEPTH = 512,
    parameter AW    = (DEPTH > 1) ? $clog2(DEPTH) : 1,
    parameter LUT   = 0
) (
    input  wire          clk,
    input  wire          we,
    input  wire [AW-1:0] waddr,
    input  wire [ W-1:0] wdata,
    input  wire          re,
    input  wire [AW-1:0] raddr,
    output reg  [ W-1:0] rdata
);
    generate
        if (LUT != 0) begin : lut
            (* ram_style = "distributed" *) reg [W-1:0] mem[0:DEPTH-1];
            // the memories of the chips start at zero by themselves
`ifndef SYNTHESIS
            integer i;
            initial begin
                for (i = 0; i < DEPTH; i = i + 1) mem[i] = {W{1'b0}};
                rdata = {W{1'b0}};
            end
`endif
            always @(posedge clk) if (we) mem[waddr] <= wdata;
            always @(posedge clk) if (re) rdata <= mem[raddr];
        end else begin : any
            reg [W-1:0] mem[0:DEPTH-1];
`ifndef SYNTHESIS
            integer i;
            initial begin
                for (i = 0; i < DEPTH; i = i + 1) mem[i] = {W{1'b0}};
                rdata = {W{1'b0}};
            end
`endif
            always @(posedge clk) if (we) mem[waddr] <= wdata;
            always @(posedge clk) if (re) rdata <= mem[raddr];
        end
    endgenerate
endmodule
