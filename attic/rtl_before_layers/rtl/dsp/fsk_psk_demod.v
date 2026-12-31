// fsk_psk_demod: CORDIC instantaneous frequency discriminator (RTTY/4FSK/FT8) + differential BPSK/QPSK slicer.
module fsk_psk_demod #(parameter W = 16, parameter ZW = 24) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire                 in_valid,
    input  wire signed [ W-1:0] in_re,
    input  wire signed [ W-1:0] in_im,
    output reg                  out_valid,
    output reg signed  [ZW-1:0] inst_freq,
    output reg         [ W-1:0] inst_mag,
    output reg         [   1:0] dpsk_dibit,
    output reg                  fsk_bit
);
    wire signed [W+3:0] c_mag;
    wire signed [ZW-1:0] c_ang;
    cordic #(.X_W(W), .ZW(ZW)) u_cordic (
        .clk(clk), .in_vec(1'b1), .in_x(in_re), .in_y(in_im), .in_phase(32'd0),
        .out_x(c_mag), .out_y(), .out_z(c_ang)
    );
    reg [16:0] vq;
    reg signed [ZW-1:0] prev_ang;
    reg signed [W-1:0] prev_re, prev_im;
    wire signed [2*W:0] dr = in_re * prev_re + in_im * prev_im;
    wire signed [2*W:0] di = in_im * prev_re - in_re * prev_im;
    wire signed [ZW-1:0] df = c_ang - prev_ang;
    always @(posedge clk) begin
        vq        <= rst ? 17'd0 : {vq[15:0], in_valid};
        out_valid <= vq[16] & ~rst;
        if (rst) begin
            prev_ang <= 0; prev_re <= 0; prev_im <= 0;
            inst_freq <= 0; inst_mag <= 0; dpsk_dibit <= 0; fsk_bit <= 0;
        end else begin
            if (in_valid) begin prev_re <= in_re; prev_im <= in_im; dpsk_dibit <= {di[2*W], dr[2*W]}; end
            if (vq[16]) begin prev_ang <= c_ang; inst_freq <= df; inst_mag <= c_mag[W+2:3]; fsk_bit <= ~df[ZW-1]; end
        end
    end
endmodule
