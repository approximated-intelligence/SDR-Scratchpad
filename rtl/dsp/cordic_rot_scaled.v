module cordic_rot_scaled #(
    parameter X_W = 18, ZW = 24, OUT_W = 18, K_INV_W = 18, K_INV_VAL = 39797, ROUND = 1, SAT = 1
) (
    input wire clk, in_vec,
    input wire signed [X_W-1:0] in_x, in_y,
    input wire [31:0] in_phase,
    output wire signed [OUT_W-1:0] out_x, out_y,
    output wire signed [ZW-1:0] out_z
);
    localparam K_SH = K_INV_W - 2;
    localparam signed [K_INV_W-1:0] K_INV = K_INV_VAL;
    wire signed [X_W+3:0] raw_x, raw_y;
    cordic #(.X_W(X_W), .ZW(ZW)) u_c (.clk(clk), .in_vec(in_vec), .in_x(in_x), .in_y(in_y), .in_phase(in_phase), .out_x(raw_x), .out_y(raw_y), .out_z(out_z));
    requant #(.IN_W(X_W + 4 + K_INV_W), .OUT_W(OUT_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT)) u_rx (.a($signed(raw_x) * $signed(K_INV)), .sh(K_SH[5:0] + 6'd2), .y(out_x), .ovf());
    requant #(.IN_W(X_W + 4 + K_INV_W), .OUT_W(OUT_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT)) u_ry (.a($signed(raw_y) * $signed(K_INV)), .sh(K_SH[5:0] + 6'd2), .y(out_y), .ovf());
endmodule
