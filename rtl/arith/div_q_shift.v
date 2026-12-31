`default_nettype none
// div_q_shift: signed fixed-point divider computing clamp((num <<< SH) / den, -LIM, +LIM).
module div_q_shift #(
    parameter NUM_W = 48,
    parameter DEN_W = 48,
    parameter OUT_W = 18,
    parameter SH    = 17,
    parameter signed [OUT_W-1:0] LIM = ({{(OUT_W-1){1'b0}}, 1'b1} <<< (OUT_W - 1)) - 1
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    start,
    input  wire signed [NUM_W-1:0] num,
    input  wire        [DEN_W-1:0] den,
    output wire                    done,
    output wire signed [OUT_W-1:0] quo
);
    localparam DIV_W = NUM_W + SH + 2;
    wire signed [DIV_W-1:0] n_ext = $signed({{(DIV_W - NUM_W){num[NUM_W-1]}}, num}) <<< SH;
    wire signed [DIV_W-1:0] d_ext = $signed({{(DIV_W - DEN_W){1'b0}}, den});
    wire signed [DIV_W-1:0] raw_q;

    div_signed #(.W(DIV_W)) u_div (
        .clk(clk), .rst(rst), .start(start), .num(n_ext), .den(d_ext), .busy(), .done(done), .quo(raw_q)
    );
    // divided by zero: the limit with the sign of num, and 0 / 0 = 0
    reg by_zero;
    reg signed [OUT_W-1:0] q_zero;
    always @(posedge clk)
        if (start) begin
            by_zero <= (den == 0);
            q_zero  <= (num == 0) ? {OUT_W{1'b0}} : num[NUM_W-1] ? -LIM : LIM;
        end
    assign quo = by_zero ? q_zero : (raw_q > LIM) ? LIM : (raw_q < -LIM) ? -LIM : raw_q[OUT_W-1:0];
endmodule
