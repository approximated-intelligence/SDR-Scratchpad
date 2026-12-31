`default_nettype none
// fsk_psk_demod: instantaneous frequency, level and phase steps of a complex signal, one result per sample.
//
// inst_freq: turn since the sample before, one turn = 2**ZW. fsk_bit: 1 = positive frequency.
// quarter_turns: the same turn rounded to quarters, 0 to 3. For PSK feed one sample per symbol; BPSK is its upper bit.
// All outputs belong to the same sample and are valid with out_valid.
module fsk_psk_demod #(
    parameter W  = 16,
    parameter ZW = 24
) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire                 in_valid,
    input  wire signed [ W-1:0] in_re,
    input  wire signed [ W-1:0] in_im,
    output reg                  out_valid,
    output reg signed  [ZW-1:0] inst_freq,
    output reg         [ W-1:0] inst_mag,
    output reg         [   1:0] quarter_turns,
    output reg                  fsk_bit
);
    wire signed [W:0] c_mag;
    wire c_vld;
    wire signed [ZW-1:0] c_ang;
    cordic_scaled #(.X_W(W), .ZW(ZW), .OUT_W(W + 1)) u_cordic (
        .clk(clk), .rst(rst), .in_valid(in_valid), .in_vec(1'b1), .in_x(in_re), .in_y(in_im), .in_phase(32'd0),
        .out_valid(c_vld), .out_x(c_mag), .out_y(), .out_z(c_ang), .ovf()
    );
    reg [ZW-1:0] prev_ang;
    wire [ZW-1:0] df = c_ang - prev_ang;
    wire [ZW-1:0] df_mid = df + ({{(ZW - 1) {1'b0}}, 1'b1} << (ZW - 3));
    always @(posedge clk) begin
        out_valid <= c_vld & ~rst;
        if (rst) begin
            prev_ang      <= {ZW{1'b0}};
            inst_freq     <= {ZW{1'b0}};
            inst_mag      <= {W{1'b0}};
            quarter_turns <= 2'd0;
            fsk_bit       <= 1'b0;
        end else if (c_vld) begin
            prev_ang      <= c_ang;
            inst_freq     <= df;
            inst_mag      <= c_mag[W] ? {W{1'b0}} : c_mag[W-1:0];
            quarter_turns <= df_mid[ZW-1-:2];
            fsk_bit       <= ~df[ZW-1];
        end
    end
endmodule
