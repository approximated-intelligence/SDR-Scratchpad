`default_nettype none
// axi3_slave: AXI3 or AXI4-Lite slave for the general purpose port of a Zynq, turned into single register accesses.
//
// Bursts are taken apart (always counted up by 4). Whole words only, WSTRB is ignored, the answer is always OKAY. For AXI4-Lite tie id and len to
// zero and wlast to one. One transfer at a time, a write goes first.
// Register side: req for one clock with we, addr and wdata, which stay until ack; ack comes with rdata, any time later.
module axi3_slave #(
    parameter ID_W = 12,
    parameter AW   = 20
) (
    input  wire            clk,
    input  wire            rst,
    input  wire [ID_W-1:0] s_awid,
    input  wire [  AW-1:0] s_awaddr,
    input  wire            s_awvalid,
    output wire            s_awready,
    input  wire [    31:0] s_wdata,
    input  wire            s_wlast,
    input  wire            s_wvalid,
    output wire            s_wready,
    output reg  [ID_W-1:0] s_bid,
    output wire [     1:0] s_bresp,
    output wire            s_bvalid,
    input  wire            s_bready,
    input  wire [ID_W-1:0] s_arid,
    input  wire [  AW-1:0] s_araddr,
    input  wire [     3:0] s_arlen,
    input  wire            s_arvalid,
    output wire            s_arready,
    output reg  [ID_W-1:0] s_rid,
    output reg  [    31:0] s_rdata,
    output wire [     1:0] s_rresp,
    output wire            s_rlast,
    output wire            s_rvalid,
    input  wire            s_rready,
    output reg             req,
    output reg             we,
    output reg  [  AW-1:0] addr,
    output reg  [    31:0] wdata,
    input  wire            ack,
    input  wire [    31:0] rdata
);
    localparam [2:0] IDLE = 0, W_DATA = 1, W_WAIT = 2, W_DONE = 3, R_WAIT = 4, R_DATA = 5;
    reg [2:0] st;
    reg [3:0] left;
    reg last;
    assign s_awready = (st == IDLE) & ~rst;
    assign s_arready = (st == IDLE) & ~s_awvalid & ~rst;
    assign s_wready  = (st == W_DATA);
    assign s_bvalid  = (st == W_DONE);
    assign s_rvalid  = (st == R_DATA);
    assign s_rlast   = (left == 0);
    assign s_bresp   = 2'b00;
    assign s_rresp   = 2'b00;
    always @(posedge clk) begin
        req <= 1'b0;
        if (rst) st <= IDLE;
        else
            case (st)
                IDLE: begin
                    we <= s_awvalid;
                    if (s_awvalid) begin
                        addr  <= s_awaddr;
                        s_bid <= s_awid;
                        st    <= W_DATA;
                    end else if (s_arvalid) begin
                        addr  <= s_araddr;
                        s_rid <= s_arid;
                        left  <= s_arlen;
                        req   <= 1'b1;
                        st    <= R_WAIT;
                    end
                end
                W_DATA:
                if (s_wvalid) begin
                    wdata <= s_wdata;
                    last  <= s_wlast;
                    req   <= 1'b1;
                    st    <= W_WAIT;
                end
                W_WAIT:
                if (ack) begin
                    addr <= addr + 3'd4;
                    st   <= last ? W_DONE : W_DATA;
                end
                W_DONE: if (s_bready) st <= IDLE;
                R_WAIT:
                if (ack) begin
                    s_rdata <= rdata;
                    st      <= R_DATA;
                end
                default:
                if (s_rready) begin
                    addr <= addr + 3'd4;
                    left <= left - 1'b1;
                    req  <= (left != 0);
                    st   <= (left != 0) ? R_WAIT : IDLE;
                end
            endcase
    end
endmodule
