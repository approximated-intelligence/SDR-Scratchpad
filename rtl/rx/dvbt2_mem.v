`default_nettype none
// dvbt2_mem: two symbols in memory and one FFT for both. Samples go in and out of one of them (io), the FFT and the carriers have the other.
// swap = 1: io has symbol memory 1. The FFT leaves the carriers in bit-reversed order and takes them so. Reads take one clock.
// Memory: 2 * N words of 36 bits, 32 block RAMs for N = 16384, 64 for 32768.
module dvbt2_mem #(
    parameter LOG2_N = 14,
    parameter HALV_F = 6,
    parameter HALV_I = 8,
    parameter MUL3   = 0
) (
    input  wire              clk,
    input  wire              rst,
    input  wire              tw_we,
    input  wire [      15:0] tw_addr,
    input  wire [      17:0] tw_cos,
    input  wire [      17:0] tw_sin,
    input  wire              swap,
    input  wire              start,
    input  wire              inverse,
    output wire              busy,
    output wire              ovf,
    input  wire              io_we,
    input  wire [LOG2_N-1:0] io_wadr,
    input  wire [      35:0] io_wdata,
    input  wire [LOG2_N-1:0] io_radr,
    output wire [      35:0] io_rdata,
    input  wire              we,
    input  wire [LOG2_N-1:0] wadr,
    input  wire [      35:0] wdata,
    input  wire [LOG2_N-1:0] radr,
    output wire [      35:0] rdata
);
    localparam AW = LOG2_N - 2;
    localparam ODD = LOG2_N % 2;
    // the same bank as in fft_quad
    function [1:0] bank;
        input [LOG2_N-1:0] a;
        integer s;
        begin
            bank = 2'd0;
            for (s = ODD; s < LOG2_N; s = s + 2) bank = bank + a[s+:2];
            if (ODD) bank = bank + {a[0], 1'b0};
        end
    endfunction

    wire f_we;
    wire [4*AW-1:0] f_ra, f_wa;
    wire [4*36-1:0] f_wd;
    wire [4*36-1:0] q[0:1];
    fft_quad #(.LOG2_N(LOG2_N), .W(18), .HALV_F(HALV_F), .HALV_I(HALV_I), .MUL3(MUL3)) u_fft (
        .clk(clk), .rst(rst), .tw_we(tw_we), .tw_addr(tw_addr), .tw_cos(tw_cos), .tw_sin(tw_sin), .start(start), .inverse(inverse),
        .busy(busy), .ra(f_ra), .rd(swap ? q[0] : q[1]), .we(f_we), .wa(f_wa), .wd(f_wd), .ovf(ovf)
    );
    wire [1:0] io_wb = bank(io_wadr);
    wire [1:0] c_wb = bank(wadr);
    genvar s, b;
    generate
        for (s = 0; s < 2; s = s + 1) begin : symbol
            wire io = (swap == s);
            for (b = 0; b < 4; b = b + 1) begin : part
                ram_big #(.W(36), .DEPTH(1 << AW), .AW(AW)) u_ram (
                    .clk(clk), .we(io ? io_we & (io_wb == b) : busy ? f_we : we & (c_wb == b)),
                    .waddr(io ? io_wadr[LOG2_N-1:2] : busy ? f_wa[b*AW+:AW] : wadr[LOG2_N-1:2]),
                    .wdata(io ? io_wdata : busy ? f_wd[b*36+:36] : wdata), .re(1'b1),
                    .raddr(io ? io_radr[LOG2_N-1:2] : busy ? f_ra[b*AW+:AW] : radr[LOG2_N-1:2]), .rdata(q[s][b*36+:36]), .ext_we(),
                    .ext_waddr(), .ext_wdata(), .ext_re(), .ext_raddr(), .ext_rdata(36'd0)
                );
            end
        end
    endgenerate
    reg [1:0] io_rb, c_rb;
    always @(posedge clk) begin
        io_rb <= bank(io_radr);
        c_rb  <= bank(radr);
    end
    assign io_rdata = swap ? q[1][io_rb*36+:36] : q[0][io_rb*36+:36];
    assign rdata    = swap ? q[0][c_rb*36+:36] : q[1][c_rb*36+:36];
endmodule
