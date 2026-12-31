`default_nettype none
// i2s_iq_rx: clock master for a stereo audio converter in I2S format; left channel = in-phase, right = quadrature, the upper 16 bits of each.
// clk is 256 times the sample rate and also the master clock, bit clock clk / 4, 24.576 MHz give 96 kHz.
module i2s_iq_rx (
    input  wire               clk,
    input  wire               rst,
    output wire               i2s_scki,
    output wire               i2s_bck,
    output wire               i2s_lrck,
    input  wire               i2s_dout,
    output reg                iq_valid,
    output reg signed  [15:0] iq_re,
    output reg signed  [15:0] iq_im
);
    reg [7:0] cnt;
    reg [15:0] left, right;
    wire [5:0] slot = cnt[7:2];
    assign i2s_scki = clk;
    assign i2s_bck  = cnt[1];
    assign i2s_lrck = cnt[7];
    always @(posedge clk) begin
        cnt      <= rst ? 8'd0 : cnt + 1'b1;
        iq_valid <= 1'b0;
        // the converter changes its bit at the falling edge of the bit clock, one bit after the channel
        if (~rst & (cnt[1:0] == 2'd2)) begin
            if (slot >= 6'd1 && slot <= 6'd16) left <= {left[14:0], i2s_dout};
            if (slot >= 6'd33 && slot <= 6'd48) right <= {right[14:0], i2s_dout};
            if (slot == 6'd49) begin
                iq_re    <= left;
                iq_im    <= right;
                iq_valid <= 1'b1;
            end
        end
    end
endmodule
