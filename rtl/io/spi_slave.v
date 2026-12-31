`default_nettype none
// spi_slave: SPI mode 0 slave, most significant bit first, turned into register accesses of 32 bits. SCK is sampled with clk and may have
// at most a sixth of its frequency.
//
// A transfer: command byte, two address bytes, then data. Command bit 7 = 1 reads, bit 6 = 1 keeps the address, otherwise it counts up by 4 after
// every word. When reading, one byte without meaning goes before every word; the word is only fetched when that byte begins. So nothing is taken out
// of a buffer that does not go out.
// The chip select ends a transfer at any time, an incomplete word is not written.
// Register side as in axi3_slave: req for one clock, ack with rdata within a byte.
module spi_slave (
    input  wire        clk,
    input  wire        rst,
    input  wire        spi_sck,
    input  wire        spi_cs_n,
    input  wire        spi_mosi,
    output wire        spi_miso,
    output reg         req,
    output reg         we,
    output reg  [15:0] addr,
    output reg  [31:0] wdata,
    input  wire        ack,
    input  wire [31:0] rdata
);
    (* ASYNC_REG = "TRUE" *) reg [2:0] sck, cs;
    (* ASYNC_REG = "TRUE" *) reg [1:0] mosi;
    wire rise = sck[1] & ~sck[2];
    wire fall = ~sck[1] & sck[2];
    reg [5:0] n;
    reg [31:0] sr, out, next;
    reg head, keep, again;
    wire [31:0] sr_n = {sr[30:0], mosi[1]};
    assign spi_miso = out[31];
    always @(posedge clk) begin
        sck  <= {sck[1:0], spi_sck};
        cs   <= {cs[1:0], spi_cs_n};
        mosi <= {mosi[0], spi_mosi};
        req  <= 1'b0;
        if (ack) next <= rdata;
        if (ack & we & ~keep) addr <= addr + 3'd4;
        if (rst | cs[1]) begin
            n    <= 6'd0;
            head <= 1'b1;
            again <= 1'b0;
            out  <= 32'd0;
        end else begin
            if (rise) begin
                sr <= sr_n;
                n  <= n + 1'b1;
                if (head && n == 23) begin
                    we   <= ~sr_n[23];
                    keep <= sr_n[22];
                    addr <= sr_n[15:0];
                    req  <= sr_n[23];
                    if (~sr_n[23]) begin
                        head <= 1'b0;
                        n    <= 6'd0;
                    end
                end else if (head && n == 31) begin
                    head <= 1'b0;
                    n    <= 6'd0;
                end else if (~head && n == 31) begin
                    head  <= ~we;
                    again <= 1'b1;
                    n     <= ~we ? 6'd24 : 6'd0;
                    wdata <= sr_n;
                    req   <= we;
                end
                if (head & again & (n == 24)) begin
                    req <= 1'b1;
                    if (~keep) addr <= addr + 3'd4;
                end
            end
            if (fall) out <= (~head & (n == 0)) ? next : {out[30:0], 1'b0};
        end
    end
endmodule
