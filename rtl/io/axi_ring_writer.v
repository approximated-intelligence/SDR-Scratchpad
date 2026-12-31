`default_nettype none
// axi_ring_writer: writes a stream of 32-bit words into a ring buffer in memory, AXI3 master with 64 data bits, bursts of 16 (128 bytes).
//
// The buffer begins at base (a multiple of 4096) and has 2**(12 + size) bytes. written counts the bytes that are in memory for sure, without end: the reader takes
// it modulo the size of the buffer, and more than one size behind means that data were overwritten. on = 0 finishes a burst that has begun and
// starts from the beginning next time.
module axi_ring_writer (
    input  wire        clk,
    input  wire        rst,
    input  wire        on,
    input  wire [31:0] base,
    input  wire [ 4:0] size,
    output reg  [31:0] written,
    output reg         failed,
    input  wire        in_valid,
    output wire        in_ready,
    input  wire [31:0] in_data,
    output reg  [31:0] m_awaddr,
    output reg         m_awvalid,
    input  wire        m_awready,
    output wire [63:0] m_wdata,
    output wire        m_wlast,
    output wire        m_wvalid,
    input  wire        m_wready,
    input  wire [ 1:0] m_bresp,
    input  wire        m_bvalid,
    output wire        m_bready
);
    localparam [1:0] IDLE = 0, ADDR = 1, DATA = 2, RESP = 3;
    reg [1:0] st;
    reg [3:0] beat;
    reg half;
    reg [31:0] first;
    wire room, there;
    wire [5:0] count;
    assign in_ready = on & room;
    wire take = in_valid & in_ready;
    wire quiet = ~on & (st == IDLE);
    stream_fifo #(.W(64), .AW(5)) u_buf (
        .clk(clk), .rst(rst | quiet), .in_valid(take & half), .in_ready(room), .in_data({in_data, first}), .out_valid(there),
        .out_ready(m_wvalid & m_wready), .out_data(m_wdata), .count(count), .lost()
    );
    assign m_wvalid = (st == DATA) & there;
    assign m_wlast  = (beat == 4'd15);
    assign m_bready = (st == RESP);
    wire [31:0] mask = (32'd4096 << size) - 1'b1;
    always @(posedge clk) begin
        if (take) first <= in_data;
        if (rst | quiet) begin
            st        <= IDLE;
            half      <= 1'b0;
            beat      <= 4'd0;
            m_awvalid <= 1'b0;
            if (rst | on) failed <= 1'b0;
            if (rst) written <= 32'd0;
        end else begin
            if (take) half <= ~half;
            case (st)
                IDLE:
                if (count >= 16) begin
                    m_awvalid <= 1'b1;
                    m_awaddr  <= base + (written & mask);
                    st        <= ADDR;
                end
                ADDR:
                if (m_awready) begin
                    m_awvalid <= 1'b0;
                    st        <= DATA;
                end
                DATA:
                if (m_wvalid & m_wready) begin
                    beat <= beat + 1'b1;
                    if (m_wlast) st <= RESP;
                end
                default:
                if (m_bvalid) begin
                    failed  <= failed | m_bresp[1];
                    written <= written + 32'd128;
                    st      <= IDLE;
                end
            endcase
        end
        if (~on & (st == IDLE)) written <= 32'd0;
    end
endmodule
