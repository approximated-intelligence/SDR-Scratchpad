module i2s_iq_rx (
    input wire clk, rst,
    output wire i2s_scki, i2s_bck, i2s_lrck, input wire i2s_dout,
    output reg iq_valid, output reg signed [15:0] iq_re, iq_im
);
    reg [8:0] cnt;
    always @(posedge clk) cnt <= rst ? 9'd0 : cnt + 9'd1;
    assign i2s_scki = cnt[0], i2s_bck = cnt[2], i2s_lrck = cnt[8];
    reg [15:0] sr_l, sr_r;
    always @(posedge clk) begin
        iq_valid <= 1'b0;
        if (rst) begin sr_l <= 0; sr_r <= 0; iq_re <= 0; iq_im <= 0; end
        else if (cnt[2:0] == 3'b011) begin
            if (cnt[8:3] >= 6'd1 && cnt[8:3] <= 6'd16) sr_l <= {sr_l[14:0], i2s_dout};
            if (cnt[8:3] >= 6'd33 && cnt[8:3] <= 6'd48) sr_r <= {sr_r[14:0], i2s_dout};
            if (cnt[8:3] == 6'd49) begin iq_re <= sr_l; iq_im <= sr_r; iq_valid <= 1'b1; end
        end
    end
endmodule
