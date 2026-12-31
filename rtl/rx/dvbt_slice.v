`default_nettype none
// dvbt_slice: nearest level of one axis of a QAM cell. qam: 0 QPSK (2 levels), 1 16-QAM (4), 2 64-QAM (8).
// x: 3373 = half the distance of two levels. ideal: the level on the same scale, cell_v: the level with 2048 instead.
module dvbt_slice #(
    parameter W = 18
) (
    input  wire        [  1:0] qam,
    input  wire signed [W-1:0] x,
    output wire signed [W-1:0] cell_v,
    output wire signed [W-1:0] ideal
);
    wire [3:0] top = (qam == 2'd2) ? 4'd7 : (qam == 2'd1) ? 4'd3 : 4'd1;
    wire [W-1:0] mag = x[W-1] ? -x : x;
    wire [3:0] near = (mag >= 18'd20235) ? 4'd7 : (mag >= 18'd13490) ? 4'd5 : (mag >= 18'd6745) ? 4'd3 : 4'd1;
    wire [3:0] level = (near > top) ? top : near;
    wire signed [W-1:0] ideal_mag = (level == 7) ? 18'd23608 : (level == 5) ? 18'd16863 : (level == 3) ? 18'd10118 : 18'd3373;
    wire signed [W-1:0] cell_mag = {3'd0, level, 11'd0};
    assign ideal  = x[W-1] ? -ideal_mag : ideal_mag;
    assign cell_v = x[W-1] ? -cell_mag : cell_mag;
endmodule
