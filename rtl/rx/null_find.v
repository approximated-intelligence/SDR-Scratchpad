`default_nettype none
// null_find: finds the ends of the null symbols of DAB in 2.048 MS/s. Compares the size of the last 256 samples with that of the last
// 16384; less than half for MIN samples, then more than three quarters, is the end of a null symbol. found pulses about 160 samples
// after it. at is the count then: the phase reference symbol began near at - 160.
module null_find #(
    parameter MIN = 1500
) (
    input  wire               clk,
    input  wire               rst,
    input  wire               in_valid,
    input  wire signed [15:0] in_re,
    input  wire signed [15:0] in_im,
    input  wire        [31:0] count,
    output reg                found,
    output reg         [31:0] at
);
    wire [15:0] a_re = in_re[15] ? -in_re : in_re, a_im = in_im[15] ? -in_im : in_im;
    reg [16:0] size;
    reg [24:0] short_sum;
    reg [30:0] long_sum;
    reg vld;
    reg [11:0] low;
    wire [16:0] now = short_sum[24:8], usual = long_sum[30:14];
    always @(posedge clk) begin
        vld   <= in_valid & ~rst;
        size  <= a_re + a_im;
        found <= 1'b0;
        if (rst) begin
            short_sum <= 25'd0;
            long_sum  <= 31'd0;
            low       <= 12'd0;
        end else if (vld) begin
            short_sum <= short_sum + size - now;
            long_sum  <= long_sum + size - usual;
            if (now < usual[16:1]) begin
                if (low != MIN) low <= low + 1'b1;
            end else if (low != MIN) low <= 12'd0;
            else if (now > usual - usual[16:2]) begin
                low   <= 12'd0;
                found <= 1'b1;
                at    <= count;
            end
        end
    end
endmodule
