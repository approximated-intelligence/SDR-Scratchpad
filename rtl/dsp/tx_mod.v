`default_nettype none
// tx_mod: NCO I/Q upconverter + Class-E polar (envelope + phase) modulator for TRX_V4 LF/HF TX.
module tx_mod #(parameter W = 16, parameter ZW = 24) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire                 tx_en,
    input  wire        [  31:0] freq_word,
    input  wire                 in_valid,
    input  wire signed [ W-1:0] bb_re,
    input  wire signed [ W-1:0] bb_im,
    output wire                 ovf,
    output wire                 out_valid,
    output wire signed [ W-1:0] rf_re,
    output wire signed [ W-1:0] rf_im,
    output wire        [ W-1:0] polar_env,
    output wire        [ZW-1:0] polar_phase
);
    reg [31:0] nco_acc;
    always @(posedge clk) begin
        if (rst || !tx_en) nco_acc <= 32'd0;
        else if (in_valid) nco_acc <= nco_acc + freq_word;
    end
    wire signed [W:0] env_s;
    wire signed [ZW-1:0] bb_ang;
    cordic_scaled #(.X_W(W), .ZW(ZW), .OUT_W(W + 1)) u_polar (
        .rst(rst | ~tx_en), .in_valid(in_valid), .out_valid(), .ovf(),
        .clk(clk), .in_vec(1'b1), .in_x(bb_re), .in_y(bb_im), .in_phase(32'd0),
        .out_x(env_s), .out_y(), .out_z(bb_ang)
    );
    assign polar_env   = env_s[W] ? {W{1'b0}} : env_s[W-1:0];
    // the oscillator phase waits as long as the CORDIC takes, so that both belong to the same sample
    wire [ZW-1:0] nco_d;
    delay_line #(.W(ZW), .D(18)) u_nco (.clk(clk), .en(1'b1), .d(nco_acc[31-:ZW]), .q(nco_d));
    assign polar_phase = bb_ang + nco_d;
    cordic_scaled #(.X_W(W), .ZW(ZW), .OUT_W(W)) u_upconv (
        .rst(rst | ~tx_en), .in_valid(in_valid), .out_valid(out_valid), .ovf(ovf),
        .clk(clk), .in_vec(1'b0), .in_x(bb_re), .in_y(bb_im), .in_phase(nco_acc),
        .out_x(rf_re), .out_y(rf_im), .out_z()
    );
endmodule
