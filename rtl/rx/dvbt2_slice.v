`default_nettype none
// dvbt2_slice: nearest level of one axis of a QAM cell, 21859 = 1 (root mean square). qam: 0 QPSK, 1 16-QAM, 2 64-QAM, 3 256-QAM.
// ideal: the level on the same scale, cell_v: the level with 13273 = 1. Combinational, only adders: some tools give every small product a multiplier.
module dvbt2_slice #(
    parameter W = 18
) (
    input  wire        [  1:0] qam,
    input  wire signed [W-1:0] x,
    output reg signed  [W-1:0] cell_v,
    output reg signed  [W-1:0] ideal
);
    // half the distance of two levels, times 4, and the same for cell_v
    reg [15:0] unit_x, unit_c;
    reg [3:0] top;
    always @*
        case (qam)
            2'd0: {top, unit_x, unit_c} = {4'd0, 16'd61827, 16'd37542};
            2'd1: {top, unit_x, unit_c} = {4'd1, 16'd27650, 16'd16789};
            2'd2: {top, unit_x, unit_c} = {4'd3, 16'd13492, 16'd8192};
            default: {top, unit_x, unit_c} = {4'd7, 16'd6706, 16'd4072};
        endcase
    wire [W+1:0] mag = {x[W-1] ? -x : x, 2'b00};
    // i * two units, i = 1 to 7
    wire [19:0] step_x = {3'b0, unit_x, 1'b0}, step_c = {3'b0, unit_c, 1'b0};
    reg [19:0] at_x[1:7];
    reg [2:0] n;
    integer i;
    always @* begin
        at_x[1] = step_x;
        at_x[2] = step_x << 1;
        at_x[3] = at_x[2] + step_x;
        at_x[4] = step_x << 2;
        at_x[5] = at_x[4] + step_x;
        at_x[6] = at_x[4] + at_x[2];
        at_x[7] = (step_x << 3) - step_x;
    end
    always @* begin
        n = 3'd0;
        for (i = 1; i < 8; i = i + 1) if ((i <= top) && (mag >= at_x[i])) n = i[2:0];
    end
    wire [19:0] a = (n[0] ? step_x : 20'd0) + (n[1] ? step_x << 1 : 20'd0) + (n[2] ? step_x << 2 : 20'd0) + unit_x + 2'd2;
    wire [19:0] b = (n[0] ? step_c : 20'd0) + (n[1] ? step_c << 1 : 20'd0) + (n[2] ? step_c << 2 : 20'd0) + unit_c + 2'd2;
    always @* begin
        ideal  = x[W-1] ? -$signed({1'b0, a[18:2]}) : $signed({1'b0, a[18:2]});
        cell_v = x[W-1] ? -$signed({1'b0, b[18:2]}) : $signed({1'b0, b[18:2]});
    end
endmodule
