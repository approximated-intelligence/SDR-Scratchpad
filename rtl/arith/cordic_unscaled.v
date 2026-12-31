`default_nettype none
// cordic_unscaled: turns x + jy by phase, or finds its angle, one item per clock without a multiplier. Twin of fixed_cordic.
//
// in_vec = 0: out = (x + jy) * exp(j phase) * 1.64676. in_vec = 1: out_z is the angle of x + jy, out_x its size * 1.64676.
// phase is 32 bits, one turn = 2**32; out_z has ZW bits, one turn = 2**ZW. out_x and out_y carry 2 extra fraction bits:
// follow with requant. Latency 17 clocks (16 iterations). out_valid follows in_valid.
module cordic_unscaled #(
    parameter X_W = 18,
    parameter ZW  = 24
) (
    input  wire                  clk,
    input  wire                  rst,
    input  wire                  in_valid,
    output wire                  out_valid,
    input  wire                  in_vec,
    input  wire signed [X_W-1:0] in_x,
    input  wire signed [X_W-1:0] in_y,
    input  wire        [   31:0] in_phase,
    output wire signed [X_W+3:0] out_x,
    output wire signed [X_W+3:0] out_y,
    output wire signed [ ZW-1:0] out_z
);
    localparam ITER = 16;
    localparam W = X_W + 4;

    reg [ITER:0] vld;
    always @(posedge clk) vld <= rst ? {(ITER + 1) {1'b0}} : {vld[ITER-1:0], in_valid};
    assign out_valid = vld[ITER];

    // arctan(2**-i) in turns / 2**24
    function [23:0] angle;
        input integer i;
        case (i)
            0: angle = 24'd2097152;
            1: angle = 24'd1238021;
            2: angle = 24'd654136;
            3: angle = 24'd332050;
            4: angle = 24'd166669;
            5: angle = 24'd83416;
            6: angle = 24'd41718;
            7: angle = 24'd20860;
            8: angle = 24'd10430;
            9: angle = 24'd5215;
            10: angle = 24'd2608;
            11: angle = 24'd1304;
            12: angle = 24'd652;
            13: angle = 24'd326;
            14: angle = 24'd163;
            default: angle = 24'd81;
        endcase
    endfunction

    wire signed [W-1:0] x_in = in_x <<< 2;
    wire signed [W-1:0] y_in = in_y <<< 2;
    wire [ZW-1:0] z_in = in_phase[31-:ZW];
    // more than a quarter turn away: start from the opposite side
    wire flip = in_vec ? in_x[X_W-1] : (z_in[ZW-1] ^ z_in[ZW-2]);

    wire [ITER*W-1:0] xs, ys;
    wire [ITER*ZW-1:0] zs;
    wire [ITER-1:0] vs;
    reg signed [W-1:0] x0, y0;
    reg [ZW-1:0] z0;
    reg v0;
    always @(posedge clk) begin
        x0 <= flip ? -x_in : x_in;
        y0 <= flip ? -y_in : y_in;
        z0 <= z_in ^ {flip, {(ZW - 1) {1'b0}}};
        v0 <= in_vec;
    end
    genvar i;
    generate
        for (i = 0; i < ITER; i = i + 1) begin : it
            wire signed [W-1:0] x, y;
            wire [ZW-1:0] z;
            wire v;
            if (i == 0) begin : head
                assign x = x0;
                assign y = y0;
                assign z = z0;
                assign v = v0;
            end else begin : tail
                assign x = xs[(i-1)*W+:W];
                assign y = ys[(i-1)*W+:W];
                assign z = zs[(i-1)*ZW+:ZW];
                assign v = vs[i-1];
            end
            wire up = v ? y[W-1] : ~z[ZW-1];
            wire signed [W-1:0] dx = y >>> i;
            wire signed [W-1:0] dy = x >>> i;
            localparam [23:0] A24 = angle(i);
            localparam [ZW-1:0] A = (ZW < 24) ? (A24 + (1 << (23 - ZW))) >> (24 - ZW) : A24 << (ZW - 24);
            reg signed [W-1:0] xq, yq;
            reg [ZW-1:0] zq;
            reg vq;
            always @(posedge clk) begin
                xq <= up ? x - dx : x + dx;
                yq <= up ? y + dy : y - dy;
                zq <= up ? z - A : z + A;
                vq <= v;
            end
            assign xs[i*W+:W] = xq;
            assign ys[i*W+:W] = yq;
            assign zs[i*ZW+:ZW] = zq;
            assign vs[i] = vq;
        end
    endgenerate
    assign out_x = xs[(ITER-1)*W+:W];
    assign out_y = ys[(ITER-1)*W+:W];
    assign out_z = zs[(ITER-1)*ZW+:ZW];
endmodule
