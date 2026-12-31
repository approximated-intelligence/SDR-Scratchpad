// fft_engine: two-bank parity-interleaved memory + fft_inplace controller.
module fft_engine #(
    parameter LOG2_N  = 11,
    parameter W       = 18,
    parameter HALV_F  = LOG2_N / 2,
    parameter HALV_I  = LOG2_N / 2,
    parameter EXT_MEM = 0,
    parameter N       = 1 << LOG2_N,
    parameter AW      = LOG2_N - 1
) (
    input  wire              clk,
    input  wire              rst,
    input  wire              tw_we,
    input  wire              tw_first,
    input  wire [     W-1:0] tw_cos,
    input  wire [     W-1:0] tw_sin,
    input  wire              start,
    input  wire              inverse,
    output wire              busy,
    input  wire              we,
    input  wire [LOG2_N-1:0] waddr,
    input  wire [   2*W-1:0] wdata,
    input  wire [LOG2_N-1:0] raddr,
    input  wire              rev_raddr,
    output wire [   2*W-1:0] rdata,
    output wire              ovf
);
    function [LOG2_N-1:0] bitrev;
        input [LOG2_N-1:0] v;
        integer b;
        for (b = 0; b < LOG2_N; b = b + 1) bitrev[b] = v[LOG2_N-1-b];
    endfunction
    wire f_we;
    wire [AW-1:0] f_ra0, f_ra1, f_wa0, f_wa1;
    wire [2*W-1:0] f_rd0, f_rd1, f_wd0, f_wd1;
    wire [LOG2_N-1:0] eff_raddr = rev_raddr ? bitrev(raddr) : raddr;
    wire w_par = ^waddr;
    reg r_par_q;
    always @(posedge clk) r_par_q <= ^eff_raddr;
    ram_big #(.EXT_MEM(EXT_MEM), .W(2 * W), .DEPTH(N / 2), .AW(AW)) u_b0 (
        .clk(clk), .we(busy ? f_we : (we & ~w_par)), .waddr(busy ? f_wa0 : waddr[LOG2_N-1:1]),
        .wdata(busy ? f_wd0 : wdata), .re(1'b1), .raddr(busy ? f_ra0 : eff_raddr[LOG2_N-1:1]), .rdata(f_rd0)
    );
    ram_big #(.EXT_MEM(EXT_MEM), .W(2 * W), .DEPTH(N / 2), .AW(AW)) u_b1 (
        .clk(clk), .we(busy ? f_we : (we & w_par)), .waddr(busy ? f_wa1 : waddr[LOG2_N-1:1]),
        .wdata(busy ? f_wd1 : wdata), .re(1'b1), .raddr(busy ? f_ra1 : eff_raddr[LOG2_N-1:1]), .rdata(f_rd1)
    );
    assign rdata = r_par_q ? f_rd1 : f_rd0;
    fft_inplace #(.LOG2_N(LOG2_N), .W(W), .HALV_F(HALV_F), .HALV_I(HALV_I)) u_fft (
        .clk(clk), .rst(rst), .tw_we(tw_we), .tw_first(tw_first), .tw_cos(tw_cos), .tw_sin(tw_sin),
        .start(start), .inverse(inverse), .busy(busy), .ra0(f_ra0), .ra1(f_ra1), .rd0(f_rd0), .rd1(f_rd1),
        .we(f_we), .wa0(f_wa0), .wa1(f_wa1), .wd0(f_wd0), .wd1(f_wd1), .ovf(ovf)
    );
endmodule
