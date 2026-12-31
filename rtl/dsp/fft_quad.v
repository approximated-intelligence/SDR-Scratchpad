`default_nettype none
// fft_quad: FFT of 2**LOG2_N complex words, four words per clock, words stay in one memory of four banks.
//
// inverse = 0: natural order in, bit-reversed order out. inverse = 1: bit-reversed in, natural out. The same orders as fft_inplace.
// Every pass does two stages; with an odd LOG2_N one pass does a single stage. ceil(LOG2_N / 2) * (N / 4 + 24) clocks:
// 28840 for 16384 words, 65728 for 32768. HALV_F and HALV_I of the stages divide by two.
// Word a is at address a >> 2 of the bank that the sum of its base-4 digits, counted from the top, gives modulo 4. An odd LOG2_N leaves
// bit 0 over, it counts twice. So the four words of a butterfly are always in different banks. Reads take one clock.
// Twiddles: product of two small tables that the processor loads, index 0 to 255: cos and sin of 2 pi index / 256,
// from index 256 on: 2 pi (index - 256) / N, up to N / 256 of them. MUL3 = 1: their three products take 3 multipliers each instead of 4.
module fft_quad #(
    parameter LOG2_N = 14,
    parameter W      = 18,
    parameter HALV_F = 6,
    parameter HALV_I = 8,
    parameter MUL3   = 0
) (
    input  wire                      clk,
    input  wire                      rst,
    input  wire                      tw_we,
    input  wire [              15:0] tw_addr,
    input  wire [             W-1:0] tw_cos,
    input  wire [             W-1:0] tw_sin,
    input  wire                      start,
    input  wire                      inverse,
    output reg                       busy,
    output wire [4*(LOG2_N-2)-1:0]   ra,
    input  wire [         4*2*W-1:0] rd,
    output reg                       we,
    output reg  [4*(LOG2_N-2)-1:0]   wa,
    output reg  [         4*2*W-1:0] wd,
    output reg                       ovf
);
    localparam AW = LOG2_N - 2;
    localparam FW = LOG2_N - 8;
    localparam ODD = LOG2_N % 2;
    localparam P = (LOG2_N + 1) / 2;
    localparam WAIT = 23;
    localparam XW = W + 4;

    // passes divide by 1, 2 or 4, spread evenly
    function [2*P-1:0] plan;
        input integer h;
        integer s;
        for (s = 0; s < P; s = s + 1) plan[2*s+:2] = ((s + 1) * h + P - 1) / P - (s * h + P - 1) / P;
    endfunction
    localparam [2*P-1:0] PLAN_F = plan(HALV_F);
    localparam [2*P-1:0] PLAN_I = plan(HALV_I);

    // bank of a word
    function [1:0] bank;
        input [LOG2_N-1:0] a;
        integer s;
        begin
            bank = 2'd0;
            for (s = ODD; s < LOG2_N; s = s + 2) bank = bank + a[s+:2];
            if (ODD) bank = bank + {a[0], 1'b0};
        end
    endfunction

    reg inv, idle;
    reg [3:0] st;
    reg [AW-1:0] i;
    reg [4:0] w;
    always @(posedge clk) begin
        if (rst) begin
            busy <= 1'b0;
            idle <= 1'b0;
        end else if (start & ~busy) begin
            busy <= 1'b1;
            idle <= 1'b0;
            inv  <= inverse;
            st   <= 4'd0;
            i    <= {AW{1'b0}};
        end else if (busy) begin
            if (~idle) begin
                i    <= i + 1'b1;
                idle <= &i;
                w    <= 5'd0;
            end else begin
                w <= w + 1'b1;
                if (w == WAIT - 1) begin
                    idle <= 1'b0;
                    st   <= st + 1'b1;
                    if (st == P - 1) busy <= 1'b0;
                end
            end
        end
    end

    // butterfly i of the pass: its words differ in the bits d + 1 and d. single: in bit 0 only, two butterflies at once
    wire [3:0] pass = inv ? P - 1 - st : st;
    wire one_now = (ODD != 0) & (pass == P - 1);
    wire [3:0] d_now = one_now ? 4'd0 : LOG2_N - 2 - {pass[2:0], 1'b0};
    reg single;
    reg [3:0] d;
    reg [1:0] sh;
    always @(posedge clk) begin
        single <= one_now;
        d      <= d_now;
        sh     <= inv ? PLAN_I[2*st+:2] : PLAN_F[2*st+:2];
    end
    // a pass takes many clocks, so the first ones can wait until d is there
    reg on_0, on_1;
    reg [AW-1:0] i_0;
    wire [LOG2_N-1:0] low_mask = ~({LOG2_N{1'b1}} << d);
    wire [LOG2_N-1:0] i_x = {2'b00, i_0};
    reg [LOG2_N-1:0] a_1, j_1;
    always @(posedge clk) begin
        on_0 <= busy & ~idle & ~rst;
        i_0  <= i;
        on_1 <= on_0 & ~rst;
        a_1  <= ((i_x & ~low_mask) << 2) | (i_x & low_mask);
        j_1  <= single ? {LOG2_N{1'b0}} : (i_x & low_mask) << (LOG2_N - 2 - d);
    end

    // twiddles: W**2j for word 1, W**j for word 2, W**3j for word 3, ready with the operands of the multipliers
    reg [LOG2_N-1:0] k_2[1:3];
    always @(posedge clk) begin
        k_2[1] <= j_1 << 1;
        k_2[2] <= j_1;
        k_2[3] <= (j_1 << 1) + j_1;
    end
    wire [2*W-1:0] tw[1:3];
    genvar g;
    generate
        for (g = 1; g < 4; g = g + 1) begin : twiddle
            wire [2*W-1:0] tc, tf;
            ram_sdp #(.W(2 * W), .DEPTH(256), .AW(8)) u_coarse (
                .clk(clk), .we(tw_we & (tw_addr < 256)), .waddr(tw_addr[7:0]), .wdata({tw_cos, tw_sin}), .re(1'b1),
                .raddr(k_2[g][LOG2_N-1:FW]), .rdata(tc)
            );
            ram_sdp #(.W(2 * W), .DEPTH(1 << FW), .AW(FW)) u_fine (
                .clk(clk), .we(tw_we & (tw_addr >= 256) & (tw_addr < 256 + (1 << FW))), .waddr(tw_addr[FW-1:0]), .wdata({tw_cos, tw_sin}),
                .re(1'b1), .raddr(k_2[g][FW-1:0]), .rdata(tf)
            );
            wire signed [W-1:0] p_re, p_im;
            complex_mul_round #(.X_W(W), .W_W(W), .OUT_W(W), .SH(W - 1), .ROUND(1), .SAT(1), .SYM(1), .MUL3(MUL3)) u_mul (
                .clk(clk), .rst(rst), .in_valid(1'b1), .x_re(tc[W+:W]), .x_im(tc[0+:W]), .w_re(tf[W+:W]), .w_im(tf[0+:W]),
                .out_valid(), .y_re(p_re), .y_im(p_im), .ovf()
            );
            reg signed [W-1:0] w_re, w_im;
            always @(posedge clk) begin
                w_re <= p_re;
                w_im <= inv ? p_im : -p_im;
            end
            assign tw[g] = {w_re, w_im};
        end
    endgenerate

    // addresses, two clocks later so that the operands meet the twiddles
    wire [LOG2_N-1:0] a_3;
    delay_line #(.W(LOG2_N), .D(1)) u_wait (.clk(clk), .en(1'b1), .d(a_1), .q(a_3));
    reg [1:0] base_4;
    reg [4*AW-1:0] ra_4;
    integer k;
    reg [1:0] mk;
    reg [LOG2_N-1:0] ak;
    always @(posedge clk) begin
        base_4 <= bank(a_3);
        for (k = 0; k < 4; k = k + 1) begin
            mk = k - bank(a_3);
            ak = a_3 | (single ? {LOG2_N{1'b0}} : ({{(LOG2_N - 2) {1'b0}}, mk} << d));
            ra_4[k*AW+:AW] <= ak[LOG2_N-1:2];
        end
    end
    assign ra = ra_4;
    reg [12:0] vld;
    always @(posedge clk)
        if (rst) vld <= 13'd0;
        else vld <= {vld[11:0], on_1};

    // word m is in bank base + m. The two butterflies of a single stage are words 0 2 and 1 3; the inverse adds neighbours first
    reg [1:0] base_5;
    reg signed [W-1:0] o_re[0:3], o_im[0:3];
    reg [1:0] m_in, m_out;
    integer n;
    always @(posedge clk) begin
        base_5 <= base_4;
        for (n = 0; n < 4; n = n + 1) begin
            m_in = (single & inv) ? {n[0], n[1]} : n[1:0];
            m_in = m_in + base_5;
            {o_re[n], o_im[n]} <= rd[m_in*2*W+:2*W];
        end
    end
    // forward: sums, then twiddles
    reg signed [XW-1:0] s_re[0:3], s_im[0:3], q_re[0:3], q_im[0:3];
    always @(posedge clk) begin
        for (n = 0; n < 4; n = n + 1) begin
            s_re[n] <= o_re[n];
            s_im[n] <= o_im[n];
            q_re[n] <= s_re[n];
            q_im[n] <= s_im[n];
        end
        if (~inv) begin
            s_re[0] <= o_re[0] + o_re[2];
            s_im[0] <= o_im[0] + o_im[2];
            s_re[1] <= o_re[0] - o_re[2];
            s_im[1] <= o_im[0] - o_im[2];
            s_re[2] <= o_re[1] + o_re[3];
            s_im[2] <= o_im[1] + o_im[3];
            s_re[3] <= o_re[1] - o_re[3];
            s_im[3] <= o_im[1] - o_im[3];
        end
        if (~inv & ~single) begin
            q_re[0] <= s_re[0] + s_re[2];
            q_im[0] <= s_im[0] + s_im[2];
            q_re[1] <= s_re[0] - s_re[2];
            q_im[1] <= s_im[0] - s_im[2];
            q_re[2] <= s_re[1] + s_im[3];
            q_im[2] <= s_im[1] - s_re[3];
            q_re[3] <= s_re[1] - s_im[3];
            q_im[3] <= s_im[1] + s_re[3];
        end
    end
    wire [4*XW-1:0] c_re, c_im;
    delay_line #(.W(2 * XW), .D(3)) u_c0 (.clk(clk), .en(1'b1), .d({q_re[0], q_im[0]}), .q({c_re[0+:XW], c_im[0+:XW]}));
    wire [3:1] c_ovf;
    generate
        for (g = 1; g < 4; g = g + 1) begin : turn
            wire signed [W+1:0] x_re = q_re[g][W+1:0];
            wire signed [W+1:0] x_im = q_im[g][W+1:0];
            complex_mul_round #(.X_W(W + 2), .W_W(W), .OUT_W(XW), .SH(W - 1), .ROUND(1), .SAT(1), .SYM(0)) u_mul (
                .clk(clk), .rst(rst), .in_valid(1'b1), .x_re(x_re), .x_im(x_im), .w_re(tw[g][W+:W]), .w_im(tw[g][0+:W]),
                .out_valid(), .y_re(c_re[g*XW+:XW]), .y_im(c_im[g*XW+:XW]), .ovf(c_ovf[g])
            );
        end
    endgenerate
    wire signed [XW-1:0] e_re[0:3], e_im[0:3];
    generate
        for (g = 0; g < 4; g = g + 1) begin : split
            assign e_re[g] = c_re[g*XW+:XW];
            assign e_im[g] = c_im[g*XW+:XW];
        end
    endgenerate
    // inverse: twiddles, then sums
    reg signed [XW-1:0] u_re[0:3], u_im[0:3], v_re[0:3], v_im[0:3];
    always @(posedge clk) begin
        for (n = 0; n < 4; n = n + 1) begin
            u_re[n] <= e_re[n];
            u_im[n] <= e_im[n];
            v_re[n] <= u_re[n];
            v_im[n] <= u_im[n];
        end
        if (inv) begin
            u_re[0] <= e_re[0] + e_re[1];
            u_im[0] <= e_im[0] + e_im[1];
            u_re[1] <= e_re[0] - e_re[1];
            u_im[1] <= e_im[0] - e_im[1];
            u_re[2] <= e_re[2] + e_re[3];
            u_im[2] <= e_im[2] + e_im[3];
            u_re[3] <= e_re[2] - e_re[3];
            u_im[3] <= e_im[2] - e_im[3];
        end
        if (inv & ~single) begin
            v_re[0] <= u_re[0] + u_re[2];
            v_im[0] <= u_im[0] + u_im[2];
            v_re[2] <= u_re[0] - u_re[2];
            v_im[2] <= u_im[0] - u_im[2];
            v_re[1] <= u_re[1] - u_im[3];
            v_im[1] <= u_im[1] + u_re[3];
            v_re[3] <= u_re[1] + u_im[3];
            v_im[3] <= u_im[1] - u_re[3];
        end
    end
    wire [4*2*W-1:0] y;
    wire [7:0] y_ovf;
    generate
        for (g = 0; g < 4; g = g + 1) begin : narrow
            requant #(.IN_W(XW), .OUT_W(W), .SH_W(2)) u_re_q (.a(v_re[g]), .sh(sh), .y(y[2*g*W+W+:W]), .ovf(y_ovf[2*g]));
            requant #(.IN_W(XW), .OUT_W(W), .SH_W(2)) u_im_q (.a(v_im[g]), .sh(sh), .y(y[2*g*W+:W]), .ovf(y_ovf[2*g+1]));
        end
    endgenerate

    // the words go back to where they came from
    wire [4*AW-1:0] ra_w;
    wire [1:0] base_w;
    delay_line #(.W(4 * AW + 2), .D(9)) u_back (.clk(clk), .en(1'b1), .d({ra_4, base_4}), .q({ra_w, base_w}));
    always @(posedge clk) begin
        we  <= vld[12] & ~rst;
        wa  <= ra_w;
        ovf <= vld[12] & (|y_ovf) & ~rst;
        for (n = 0; n < 4; n = n + 1) begin
            m_out = single ? {n[0], n[1]} : n[1:0];
            m_out = m_out + base_w;
            wd[m_out*2*W+:2*W] <= y[n*2*W+:2*W];
        end
    end
endmodule
