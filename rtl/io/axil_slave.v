// axil_slave: AXI4-Lite slave onto a plain register port. One access at a time, always OKAY, whole words only (WSTRB ignored).
// rd_en is high for one clock with rd_addr; rd_data is taken RD_LAT clocks later.
module axil_slave #(
    parameter AW     = 16,
    parameter RD_LAT = 3
) (
    input  wire          clk,
    input  wire          rst,
    input  wire [AW-1:0] s_awaddr,
    input  wire          s_awvalid,
    output wire          s_awready,
    input  wire [  31:0] s_wdata,
    input  wire          s_wvalid,
    output wire          s_wready,
    output wire [   1:0] s_bresp,
    output reg           s_bvalid,
    input  wire          s_bready,
    input  wire [AW-1:0] s_araddr,
    input  wire          s_arvalid,
    output wire          s_arready,
    output reg  [  31:0] s_rdata,
    output wire [   1:0] s_rresp,
    output reg           s_rvalid,
    input  wire          s_rready,
    output wire          wr_en,
    output wire [AW-1:0] wr_addr,
    output wire [  31:0] wr_data,
    output wire          rd_en,
    output wire [AW-1:0] rd_addr,
    input  wire [  31:0] rd_data
);
    // a write is taken when address and data are both there
    assign wr_en     = s_awvalid & s_wvalid & ~s_bvalid & ~rst;
    assign s_awready = wr_en;
    assign s_wready  = wr_en;
    assign wr_addr   = s_awaddr;
    assign wr_data   = s_wdata;
    assign s_bresp   = 2'b00;
    always @(posedge clk)
        if (rst) s_bvalid <= 1'b0;
        else if (wr_en) s_bvalid <= 1'b1;
        else if (s_bready) s_bvalid <= 1'b0;

    reg [RD_LAT-1:0] wt;
    assign s_arready = ~s_rvalid & (wt == 0) & ~rst;
    assign rd_en     = s_arvalid & s_arready;
    assign rd_addr   = s_araddr;
    assign s_rresp   = 2'b00;
    always @(posedge clk)
        if (rst) begin
            wt       <= {RD_LAT{1'b0}};
            s_rvalid <= 1'b0;
        end else begin
            wt <= {wt[RD_LAT-2:0], rd_en};
            if (wt[RD_LAT-1]) begin
                s_rvalid <= 1'b1;
                s_rdata  <= rd_data;
            end else if (s_rready) s_rvalid <= 1'b0;
        end
endmodule
