`default_nettype none
module cordic_scaled #(
    parameter X_W = 18, ZW = 24, OUT_W = 18, K_INV_W = 18, K_INV_VAL = 39797, ROUND = 1, SAT = 1
) (
    input wire clk, rst, in_valid, in_vec,
    input wire signed [X_W-1:0] in_x, in_y,
    input wire [31:0] in_phase,
    output reg out_valid,
    output reg signed [OUT_W-1:0] out_x, out_y,
    output reg signed [ZW-1:0] out_z,
    output reg ovf
);
    localparam K_SH = K_INV_W - 2;
    localparam signed [K_INV_W-1:0] K_INV = K_INV_VAL;
    wire signed [X_W+3:0] raw_x, raw_y;
    wire raw_vld, o_x, o_y;
    wire signed [ZW-1:0] raw_z;
    wire signed [OUT_W-1:0] q_x, q_y;
    cordic_unscaled #(.X_W(X_W), .ZW(ZW)) u_c (.clk(clk), .rst(rst), .in_valid(in_valid), .out_valid(raw_vld), .in_vec(in_vec), .in_x(in_x), .in_y(in_y), .in_phase(in_phase), .out_x(raw_x), .out_y(raw_y), .out_z(raw_z));
    reg signed [X_W+3+K_INV_W:0] p_x, p_y;
    reg signed [ZW-1:0] z_q;
    reg v_q;
    always @(posedge clk) begin
        p_x <= raw_x * K_INV;
        p_y <= raw_y * K_INV;
        z_q <= raw_z;
        v_q <= raw_vld & ~rst;
        out_x <= q_x;
        out_y <= q_y;
        out_z <= z_q;
        out_valid <= v_q & ~rst;
        ovf <= v_q & (o_x | o_y) & ~rst;
    end
    requant #(.IN_W(X_W + 4 + K_INV_W), .OUT_W(OUT_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT)) u_rx (.a(p_x), .sh(K_SH[5:0] + 6'd2), .y(q_x), .ovf(o_x));
    requant #(.IN_W(X_W + 4 + K_INV_W), .OUT_W(OUT_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT)) u_ry (.a(p_y), .sh(K_SH[5:0] + 6'd2), .y(q_y), .ovf(o_y));
endmodule
