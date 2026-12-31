`default_nettype none
// p1_find: looks for the P1 symbol that starts every DVB-T2 frame, at 64/7 MS/s for 8 MHz channels.
//
// P1 has 2048 samples: C, A, B. A has 1024, C is a copy of the first 542 of them, B of the last 482, both turned by one carrier of A.
// Sum 1 compares every sample with the one 542 before it, sum 2 with the one 482 before it, both without that turn. At the end of P1 sum 2 and
// the sum 1 of 964 samples ago are both at their largest, and the angle of their product does not depend on where P1 is.
// go starts a search over span samples (more than one frame). done: place is the number of the first sample behind P1 with the largest product,
// peak its value / 16. Carrier offset in cycles per sample: (angle / (2 pi) - 542 / 1024) / 1024, modulo 1 / 1024.
// number is the number of the sample at in. At least 12 clocks per sample, 4 block RAMs.
module p1_find #(
    parameter MUL3 = 0
) (
    input  wire               clk,
    input  wire               rst,
    input  wire               go,
    input  wire        [31:0] span,
    output reg                done,
    input  wire               in_valid,
    input  wire signed [15:0] in_re,
    input  wire signed [15:0] in_im,
    input  wire        [31:0] number,
    output reg         [31:0] place,
    output reg signed  [31:0] peak_re,
    output reg signed  [31:0] peak_im
);
    localparam LAG_C = 542, LAG_B = 482, APART = 964;
    // cos of 0, 1, 2 ... 15 sixteenths of a turn, 16384 = 1. The turn of 1024 samples in 16 steps costs 0.6 %
    function signed [17:0] cos16;
        input [3:0] a;
        case (a)
            4'd0: cos16 = 18'sd16384;
            4'd1, 4'd15: cos16 = 18'sd15137;
            4'd2, 4'd14: cos16 = 18'sd11585;
            4'd3, 4'd13: cos16 = 18'sd6270;
            4'd4, 4'd12: cos16 = 18'sd0;
            4'd5, 4'd11: cos16 = -18'sd6270;
            4'd6, 4'd10: cos16 = -18'sd11585;
            4'd7, 4'd9: cos16 = -18'sd15137;
            default: cos16 = -18'sd16384;
        endcase
    endfunction

    // k: clocks since the last sample. n: its place in the memories
    reg [3:0] k;
    reg [9:0] n;
    reg [10:0] seen;
    reg signed [15:0] x_re, x_im;
    reg [31:0] num;
    always @(posedge clk)
        if (rst) begin
            k    <= 4'd15;
            n    <= 10'd0;
            seen <= 11'd0;
        end else if (in_valid) begin
            k    <= 4'd0;
            n    <= n + 1'b1;
            x_re <= in_re;
            x_im <= in_im;
            num  <= number;
            if (~seen[10]) seen <= seen + 1'b1;
        end else if (k != 4'd15) k <= k + 1'b1;

    wire signed [15:0] o_re, o_im;
    wire [9:0] back = k[0] ? LAG_B : LAG_C;
    ram_sdp #(.W(32), .DEPTH(1024)) u_x (
        .clk(clk), .we(k == 4'd0), .waddr(n), .wdata({x_re, x_im}), .re(1'b1), .raddr(n - back), .rdata({o_re, o_im})
    );
    // one multiplier: k 1 2 the products of the two sums, 5 6 their turns
    wire signed [17:0] y_re, y_im;
    wire turning = k[2];
    wire signed [17:0] o_neg = -$signed({{2{o_im[15]}}, o_im});
    wire signed [17:0] c = cos16(n[9:6]);
    wire signed [17:0] s = cos16(n[9:6] - 4'd4);
    wire signed [17:0] xw_re = x_re, xw_im = x_im, ow_re = o_re;
    complex_mul_round #(.X_W(18), .W_W(18), .OUT_W(18), .SH(14), .ROUND(1), .SAT(1), .SYM(1), .MUL3(MUL3)) u_mul (
        .clk(clk), .rst(rst), .in_valid(1'b0), .x_re(turning ? y_re : xw_re), .x_im(turning ? y_im : xw_im), .w_re(turning ? c : ow_re),
        .w_im(turning ? (k[0] ? s : -s) : o_neg), .out_valid(), .y_re(y_re), .y_im(y_im), .ovf()
    );
    // moving sums: k 9 sum 1, 10 sum 2
    wire [35:0] old_1, old_2;
    ram_sdp #(.W(36), .DEPTH(1024)) u_1 (
        .clk(clk), .we(k == 4'd9), .waddr(n), .wdata({y_re, y_im}), .re(1'b1), .raddr(n - LAG_C[9:0]), .rdata(old_1)
    );
    ram_sdp #(.W(36), .DEPTH(1024)) u_2 (
        .clk(clk), .we(k == 4'd10), .waddr(n), .wdata({y_re, y_im}), .re(1'b1), .raddr(n - LAG_B[9:0]), .rdata(old_2)
    );
    reg signed [27:0] s1_re, s1_im, s2_re, s2_im;
    wire signed [17:0] o1_re = (seen > LAG_C) ? old_1[35:18] : 18'd0;
    wire signed [17:0] o1_im = (seen > LAG_C) ? old_1[17:0] : 18'd0;
    wire signed [17:0] o2_re = (seen > LAG_B) ? old_2[35:18] : 18'd0;
    wire signed [17:0] o2_im = (seen > LAG_B) ? old_2[17:0] : 18'd0;
    always @(posedge clk)
        if (rst) {s1_re, s1_im, s2_re, s2_im} <= 112'd0;
        else begin
            if (k == 4'd9) begin
                s1_re <= s1_re + y_re - o1_re;
                s1_im <= s1_im + y_im - o1_im;
            end
            if (k == 4'd10) begin
                s2_re <= s2_re + y_re - o2_re;
                s2_im <= s2_im + y_im - o2_im;
            end
        end
    wire [35:0] far;
    ram_sdp #(.W(36), .DEPTH(1024)) u_far (
        .clk(clk), .we(k == 4'd10), .waddr(n), .wdata({s1_re[27:10], s1_im[27:10]}), .re(1'b1), .raddr(n - APART[9:0]), .rdata(far)
    );
    wire p_vld;
    wire signed [36:0] p_re, p_im;
    complex_mul_round #(.X_W(18), .W_W(18), .OUT_W(37), .SH(0), .ROUND(1), .SAT(1), .SYM(1), .MUL3(MUL3)) u_prod (
        .clk(clk), .rst(rst), .in_valid((k == 4'd11) & seen[10]), .x_re(far[35:18]), .x_im(far[17:0]), .w_re(s2_re[27:10]), .w_im(s2_im[27:10]),
        .out_valid(p_vld), .y_re(p_re), .y_im(p_im), .ovf()
    );
    // size: the larger part and half of the smaller one
    wire [36:0] a_re = p_re[36] ? -p_re : p_re;
    wire [36:0] a_im = p_im[36] ? -p_im : p_im;
    reg [37:0] size, best;
    reg signed [36:0] q_re, q_im;
    reg [31:0] left, place_p, place_q;
    reg on, q_vld;
    always @(posedge clk) begin
        if (k == 4'd11) place_p <= num + 1'b1;
        if (p_vld) begin
            size    <= (a_re > a_im) ? a_re + (a_im >> 1) : a_im + (a_re >> 1);
            q_re    <= p_re;
            q_im    <= p_im;
            place_q <= place_p;
        end
        q_vld <= p_vld & ~rst;
        if (rst) begin
            on   <= 1'b0;
            done <= 1'b0;
        end else if (go) begin
            on   <= 1'b1;
            done <= 1'b0;
            left <= span;
            best <= 38'd0;
        end else if (on & q_vld) begin
            left <= left - 1'b1;
            if (left == 32'd1) {on, done} <= 2'b01;
            if (size > best) begin
                best    <= size;
                place   <= place_q;
                peak_re <= q_re >>> 4;
                peak_im <= q_im >>> 4;
            end
        end
    end
endmodule
