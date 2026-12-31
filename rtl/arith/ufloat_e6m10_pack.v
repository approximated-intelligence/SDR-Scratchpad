`default_nettype none
// ufloat_e6m10_pack: 64-bit unsigned power to 16 bits, e = [15:10], m = [9:0], value = m * 2^e, rounded down by less than 0.2 %
// (0.01 dB). Four of them make one memory word, the first in the low bits. The number of values per frame is a multiple of 4.
// This is not IEEE half precision: 6 exponent bits, no sign, the leading one of the mantissa is stored.
module ufloat_e6m10_pack (
    input  wire        clk,
    input  wire        rst,
    input  wire        in_valid,
    input  wire [63:0] in_pwr,
    output reg         out_valid,
    output reg  [63:0] out_data
);
    // shift by 32, 16, 8, 4, 2, 1 while the top stays filled; then the value sits left-aligned in x
    reg [63:0] x0, x1;
    reg [5:0] z0, z1;
    reg v0, v1, v2;
    reg [63:0] a, b, c, d;
    reg [5:0] za, zd;
    always @* begin
        a  = (in_pwr[63:32] == 0) ? in_pwr << 32 : in_pwr;
        za[5] = (in_pwr[63:32] == 0);
        b  = (a[63:48] == 0) ? a << 16 : a;
        za[4] = (a[63:48] == 0);
        za[3:0] = 4'd0;
        c  = (x0[63:56] == 0) ? x0 << 8 : x0;
        d  = (c[63:60] == 0) ? c << 4 : c;
        zd = {z0[5:4], x0[63:56] == 0, c[63:60] == 0, 2'b00};
    end
    wire [63:0] f = (x1[63:62] == 0) ? x1 << 2 : x1;
    wire [63:0] g = f[63] ? f : f << 1;
    wire [5:0] zn = {z1[5:2], x1[63:62] == 0, ~f[63]};
    // zn leading zeros: exponent 54 - zn, or a plain integer if it has at most 10 bits
    reg [15:0] y;
    reg [1:0] n;
    reg [63:0] raw0, raw1;
    always @(posedge clk) begin
        x0   <= b;
        z0   <= za;
        raw0 <= in_pwr;
        x1   <= d;
        z1   <= zd;
        raw1 <= raw0;
        y    <= (zn >= 6'd54) ? {6'd0, raw1[9:0]} : {6'd54 - zn, g[63:54]};
        if (v2) out_data <= {y, out_data[63:16]};
        if (rst) begin
            v0        <= 1'b0;
            v1        <= 1'b0;
            v2        <= 1'b0;
            n         <= 2'd0;
            out_valid <= 1'b0;
        end else begin
            v0        <= in_valid;
            v1        <= v0;
            v2        <= v1;
            if (v2) n <= n + 1'b1;
            out_valid <= v2 & (n == 2'd3);
        end
    end
endmodule
