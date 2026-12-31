`default_nettype none
// tap_ramp: the taps of one lane on their way to new values, in 2**F equal steps. Part of fir_complex.
//
// Rows are read in turn, one per clock, once per sample; tap belongs to the row read in the clock before. turn: target holds
// the new value of the row, the distance to it is kept. step: the row moves by one step after it has been read. Both may come
// with the same sample. The value has F more bits than a tap and an offset of one half, so tap is rounded and not cut.
// A row comes back after 4 clocks or more.
module tap_ramp #(
    parameter W     = 18,
    parameter F     = 5,
    parameter DEPTH = 16,
    parameter AW    = 4
) (
    input  wire          clk,
    input  wire          re,
    input  wire [AW-1:0] raddr,
    input  wire          vld,
    input  wire [AW-1:0] row,
    input  wire          turn,
    input  wire          step,
    input  wire [ W-1:0] target,
    output wire [ W-1:0] tap
);
    wire [W+F-1:0] v;
    wire [W:0] d;
    assign tap = v[F+:W];
    wire [W:0] d_now = turn ? {target[W-1], target} - {tap[W-1], tap} : d;

    reg [AW-1:0] w_row;
    reg w_v, w_d, w_step;
    reg [W+F-1:0] base;
    reg [W:0] d_r;
    wire [W+F-1:0] v_next = base + (w_step ? {{(F - 1) {d_r[W]}}, d_r} : {(W + F) {1'b0}});
    initial begin
        w_v = 1'b0;
        w_d = 1'b0;
    end
    always @(posedge clk) begin
        w_v    <= vld & (turn | step);
        w_d    <= vld & turn;
        w_step <= step;
        w_row  <= row;
        d_r    <= d_now;
        base   <= turn ? {tap, 1'b1, {(F - 1) {1'b0}}} : v;
    end
    ram_sdp #(.W(W + F), .DEPTH(DEPTH), .AW(AW)) u_v (
        .clk(clk), .we(w_v), .waddr(w_row), .wdata(v_next), .re(re), .raddr(raddr), .rdata(v)
    );
    ram_sdp #(.W(W + 1), .DEPTH(DEPTH), .AW(AW)) u_d (
        .clk(clk), .we(w_d), .waddr(w_row), .wdata(d_r), .re(re), .raddr(raddr), .rdata(d)
    );
endmodule
