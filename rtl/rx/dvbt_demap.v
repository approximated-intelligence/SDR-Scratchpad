`default_nettype none
// dvbt_demap: soft bits of one QPSK, 16-QAM or 64-QAM cell (Gray mapping of EN 300 744), positive = 0.
// 3373 = half the distance of two levels; it gives the soft value 3 of 7. Bit e of the cell sits in llr[4*e+:4]; bits that the
// constellation does not have are 0. Combinational.
module dvbt_demap #(
    parameter W = 18
) (
    input  wire        [  1:0] qam,
    input  wire signed [W-1:0] re,
    input  wire signed [W-1:0] im,
    output wire        [ 23:0] llr
);
    localparam signed [W:0] UNIT = 3373;
    genvar a;
    generate
        for (a = 0; a < 2; a = a + 1) begin : axis
            wire signed [W-1:0] x = (a == 0) ? re : im;
            wire signed [W:0] mag = x[W-1] ? -x : x;
            wire signed [W:0] mid = mag - ((qam == 2'd2) ? 4 * UNIT : 2 * UNIT);
            wire signed [W:0] low = (mid[W] ? -mid : mid) - 2 * UNIT;
            // the inner bits know their distance to the nearest threshold only
            wire signed [W:0] b[0:2];
            assign b[0] = x;
            assign b[1] = mid;
            assign b[2] = low;
            genvar e;
            for (e = 0; e < 3; e = e + 1) begin : level
                wire signed [W:0] s = (b[e] + 512) >>> 10;
                wire signed [3:0] lim = (s > 7) ? 4'sd7 : (s < -7) ? -4'sd7 : s[3:0];
                assign llr[4*(2*e+a)+:4] = (e <= qam) ? lim : 4'd0;
            end
        end
    endgenerate
endmodule
