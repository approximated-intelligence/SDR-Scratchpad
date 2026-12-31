`default_nettype none
// cmul_serial: complex product a * b, or a * conj(b) with conj_b, with one multiplier. done comes 8 clocks after start; the
// result stays until the next start. The factors have to stay for 4 clocks from start on.
module cmul_serial #(
    parameter W = 32
) (
    input  wire                  clk,
    input  wire                  start,
    input  wire                  conj_b,
    input  wire signed [  W-1:0] a_re,
    input  wire signed [  W-1:0] a_im,
    input  wire signed [  W-1:0] b_re,
    input  wire signed [  W-1:0] b_im,
    output wire                  done,
    output reg signed  [2*W:0] y_re,
    output reg signed  [2*W:0] y_im
);
    reg [7:0] at;
    initial at = 8'd0;
    assign done = at[7];
    wire [1:0] n = at[0] ? 2'd1 : at[1] ? 2'd2 : at[2] ? 2'd3 : 2'd0;
    reg signed [W-1:0] fa, fb;
    reg signed [2*W-1:0] p, p_q;
    wire signed [2*W:0] px = p_q;
    always @(posedge clk) begin
        at  <= {at[6:0], start};
        // re re, im im, re im, im re
        fa  <= n[0] ? a_im : a_re;
        fb  <= (n == 2'd1 || n == 2'd2) ? b_im : b_re;
        p   <= fa * fb;
        p_q <= p;
        if (at[2]) y_re <= px;
        if (at[3]) y_re <= conj_b ? y_re + px : y_re - px;
        if (at[4]) y_im <= conj_b ? -px : px;
        if (at[5]) y_im <= y_im + px;
    end
endmodule
