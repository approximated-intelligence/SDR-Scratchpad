`default_nettype none
// fft_sorted: FFT of 2**LOG2_N words with natural order at both ends. fft_unsorted does the work, this turns the addresses around.
//
// Load by waddr, pulse start, wait until busy is low, read by raddr one clock later. Hold inverse from the first word to start:
// a forward transform takes its input as it comes, an inverse one stores it bit-reversed. Reads follow the last transform.
module fft_sorted #(
    parameter LOG2_N  = 11,
    parameter W       = 18,
    parameter HALV_F  = LOG2_N / 2,
    parameter HALV_I  = LOG2_N / 2
) (
    input  wire              clk,
    input  wire              rst,
    input  wire              tw_we,
    input  wire [      15:0] tw_addr,
    input  wire [     W-1:0] tw_cos,
    input  wire [     W-1:0] tw_sin,
    input  wire              start,
    input  wire              inverse,
    output wire              busy,
    input  wire              we,
    input  wire [LOG2_N-1:0] waddr,
    input  wire [   2*W-1:0] wdata,
    input  wire [LOG2_N-1:0] raddr,
    output wire [   2*W-1:0] rdata,
    output wire              ovf
);
    function [LOG2_N-1:0] bitrev;
        input [LOG2_N-1:0] v;
        integer b;
        for (b = 0; b < LOG2_N; b = b + 1) bitrev[b] = v[LOG2_N-1-b];
    endfunction

    reg holds_bins;
    always @(posedge clk)
        if (rst) holds_bins <= 1'b0;
        else if (start & ~busy) holds_bins <= ~inverse;

    fft_unsorted #(.LOG2_N(LOG2_N), .W(W), .HALV_F(HALV_F), .HALV_I(HALV_I)) u_fft (
        .clk(clk), .rst(rst), .tw_we(tw_we), .tw_addr(tw_addr), .tw_cos(tw_cos), .tw_sin(tw_sin), .start(start),
        .inverse(inverse), .busy(busy), .we(we), .waddr(inverse ? bitrev(waddr) : waddr), .wdata(wdata),
        .raddr(holds_bins ? bitrev(raddr) : raddr), .rdata(rdata), .ovf(ovf)
    );
endmodule
