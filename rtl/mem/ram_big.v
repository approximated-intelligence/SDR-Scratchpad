`default_nettype none
// ram_big: large memory supporting internal block RAM (EXT_MEM=0) or external memory bus pass-through (EXT_MEM=1).
module ram_big #(
    parameter W       = 36,
    parameter DEPTH   = 16384,
    parameter AW      = $clog2(DEPTH),
    parameter EXT_MEM = 0
) (
    input  wire          clk,
    input  wire          we,
    input  wire [AW-1:0] waddr,
    input  wire [ W-1:0] wdata,
    input  wire          re,
    input  wire [AW-1:0] raddr,
    output wire [ W-1:0] rdata,
    output wire          ext_we,
    output wire [AW-1:0] ext_waddr,
    output wire [ W-1:0] ext_wdata,
    output wire          ext_re,
    output wire [AW-1:0] ext_raddr,
    input  wire [ W-1:0] ext_rdata
);
    generate
        if (EXT_MEM == 0) begin : bram
            (* ram_style = "block" *) reg [W-1:0] mem[0:DEPTH-1];
            reg [W-1:0] q;
`ifndef SYNTHESIS
            integer i;
            initial begin
                for (i = 0; i < DEPTH; i = i + 1) mem[i] = {W{1'b0}};
                q = {W{1'b0}};
            end
`endif
            always @(posedge clk) if (we) mem[waddr] <= wdata;
            always @(posedge clk) if (re) q <= mem[raddr];
            assign rdata     = q;
            assign ext_we    = 1'b0;
            assign ext_waddr = {AW{1'b0}};
            assign ext_wdata = {W{1'b0}};
            assign ext_re    = 1'b0;
            assign ext_raddr = {AW{1'b0}};
        end else begin : ext
            assign ext_we    = we;
            assign ext_waddr = waddr;
            assign ext_wdata = wdata;
            assign ext_re    = re;
            assign ext_raddr = raddr;
            assign rdata     = ext_rdata;
        end
    endgenerate
endmodule
