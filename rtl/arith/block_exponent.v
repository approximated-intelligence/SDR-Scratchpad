`default_nettype none
// block_exponent: smallest right shift that brings the largest |value| of a frame below 2**(BITS-2) - 1.
// Twin of _block_exponent_jit. N signed values per clock; in_first / in_last frame them; done pulses with exponent.
// in_last more than once in a frame gives the exponent of the frame up to there; at most W + clog2(N) + 3 clocks later, and only then the next one.
module block_exponent #(
    parameter N    = 16,
    parameter W    = 54,
    parameter BITS = 18
) (
    input  wire           clk,
    input  wire           rst,
    input  wire           in_valid,
    input  wire           in_first,
    input  wire           in_last,
    input  wire [N*W-1:0] x,
    output reg            busy,
    output reg            done,
    output reg  [    5:0] exponent
);
    localparam L = $clog2(N);
    localparam [W-1:0] LIM = ({{(W - 1) {1'b0}}, 1'b1} << (BITS - 2)) - 1;

    reg [N*W-1:0] mag;
    wire [W-1:0] top;
    integer i;
    always @(posedge clk)
        for (i = 0; i < N; i = i + 1)
            mag[i*W+:W] <= x[i*W+W-1] ? -x[i*W+:W] : x[i*W+:W];
    max_tree #(.N(N), .W(W)) u_max (.clk(clk), .x(mag), .y(top));

    reg [L:0] vld, first, last;
    wire [L+1:0] vld_n = {vld, in_valid};
    wire [L+1:0] first_n = {first, in_first};
    wire [L+1:0] last_n = {last, in_last};
    reg [W-1:0] peak, rest;
    wire [W-1:0] now = (first[L] | (top > peak)) ? top : peak;
    always @(posedge clk) begin
        first <= first_n[L:0];
        last  <= last_n[L:0];
        done  <= 1'b0;
        if (rst) begin
            vld  <= 0;
            busy <= 1'b0;
        end else begin
            vld <= vld_n[L:0];
            if (vld[L]) peak <= now;
            if (vld[L] & last[L]) begin
                rest     <= now;
                busy     <= 1'b1;
                exponent <= 6'd0;
            end else if (busy) begin
                if (rest >= LIM) begin
                    rest     <= rest >> 1;
                    exponent <= exponent + 1'b1;
                end else begin
                    busy <= 1'b0;
                    done <= 1'b1;
                end
            end
        end
    end
endmodule
