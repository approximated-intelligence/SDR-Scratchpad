// tx_mod: NCO I/Q upconverter + Class-E polar (envelope + phase) modulator for TRX_V4 LF/HF TX.
module tx_mod #(parameter W = 16, parameter ZW = 24) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire                 tx_en,
    input  wire        [  31:0] freq_word,
    input  wire                 in_valid,
    input  wire signed [ W-1:0] bb_re,
    input  wire signed [ W-1:0] bb_im,
    output wire                 out_valid,
    output wire signed [ W-1:0] rf_re,
    output wire signed [ W-1:0] rf_im,
    output wire        [ W-1:0] polar_env,
    output wire        [ZW-1:0] polar_phase
);
    reg [31:0] nco_acc;
    reg [16:0] vq;
    always @(posedge clk) begin
        vq <= (rst || !tx_en) ? 17'd0 : {vq[15:0], in_valid};
        if (rst || !tx_en) nco_acc <= 32'd0;
        else if (in_valid) nco_acc <= nco_acc + freq_word;
    end
    assign out_valid = vq[16];
    wire signed [W+3:0] env_s, rf_x, rf_y;
    wire signed [ZW-1:0] bb_ang;
    cordic #(.X_W(W), .ZW(ZW)) u_polar (
        .clk(clk), .in_vec(1'b1), .in_x(bb_re), .in_y(bb_im), .in_phase(32'd0),
        .out_x(env_s), .out_y(), .out_z(bb_ang)
    );
    assign polar_env   = env_s[W+3] ? {W{1'b0}} : env_s[W+2:3];
    assign polar_phase = bb_ang + nco_acc[31 -: ZW];
    cordic #(.X_W(W), .ZW(ZW)) u_upconv (
        .clk(clk), .in_vec(1'b0), .in_x(bb_re), .in_y(bb_im), .in_phase(nco_acc),
        .out_x(rf_x), .out_y(rf_y), .out_z()
    );
    assign rf_re = rf_x[W+2:3];
    assign rf_im = rf_y[W+2:3];
endmodule
