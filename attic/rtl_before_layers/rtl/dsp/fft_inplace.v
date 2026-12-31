// fft_inplace: radix-2 FFT of 2**LOG2_N complex words that stay in one memory of two banks. Twin of fixed_fft_inplace.
//
// inverse = 0: natural order in, bit-reversed order out. inverse = 1: bit-reversed in, natural out. No reordering anywhere.
// One butterfly per clock: LOG2_N * (N/2 + 13) clocks. HALV_F and HALV_I of the stages divide by two.
// Word a is in bank ^a at address a >> 1, so the two words of a butterfly are always in different banks. Reads take one clock.
// Twiddles: the processor loads cos and sin of the first quarter turn, N/4 words (tw_first with the first one).
module fft_inplace #(
    parameter LOG2_N = 13,
    parameter W      = 18,
    parameter HALV_F = 6,
    parameter HALV_I = 8
) (
    input  wire                clk,
    input  wire                rst,
    input  wire                tw_we,
    input  wire                tw_first,
    input  wire [         W-1:0] tw_cos,
    input  wire [         W-1:0] tw_sin,
    input  wire                start,
    input  wire                inverse,
    output reg                 busy,
    output reg  [LOG2_N-2:0]   ra0,
    output reg  [LOG2_N-2:0]   ra1,
    input  wire [     2*W-1:0] rd0,
    input  wire [     2*W-1:0] rd1,
    output reg                 we,
    output reg  [LOG2_N-2:0]   wa0,
    output reg  [LOG2_N-2:0]   wa1,
    output reg  [     2*W-1:0] wd0,
    output reg  [     2*W-1:0] wd1,
    output reg                 ovf
);
    localparam N = 1 << LOG2_N;
    localparam SW = $clog2(LOG2_N);
    localparam AW = LOG2_N - 1;
    localparam QW = LOG2_N - 2;
    localparam WAIT = 12;

    // stages that divide by two, spread evenly: ceil((s+1) h / L) - ceil(s h / L)
    function [LOG2_N-1:0] plan;
        input integer h;
        integer s;
        for (s = 0; s < LOG2_N; s = s + 1)
            plan[s] = (((s + 1) * h + LOG2_N - 1) / LOG2_N) > ((s * h + LOG2_N - 1) / LOG2_N);
    endfunction
    localparam [LOG2_N-1:0] PLAN_F = plan(HALV_F);
    localparam [LOG2_N-1:0] PLAN_I = plan(HALV_I);

    reg inv, idle;
    reg [SW-1:0] st;
    reg [AW-1:0] i;
    reg [3:0] w;
    wire last_i = &i;
    always @(posedge clk) begin
        if (rst) begin
            busy <= 1'b0;
            idle <= 1'b0;
        end else if (start) begin
            busy <= 1'b1;
            idle <= 1'b0;
            inv  <= inverse;
            st   <= {SW{1'b0}};
            i    <= {AW{1'b0}};
        end else if (busy) begin
            if (~idle) begin
                i    <= i + 1'b1;
                idle <= last_i;
                w    <= 4'd0;
            end else begin
                w <= w + 1'b1;
                if (w == WAIT - 1) begin
                    idle <= 1'b0;
                    st   <= st + 1'b1;
                    if (st == LOG2_N - 1) busy <= 1'b0;
                end
            end
        end
    end

    // butterfly i of the stage: its two words differ in bit b
    wire [SW-1:0] b = inv ? st : LOG2_N - 1 - st;
    wire [LOG2_N-1:0] low_mask = ~({LOG2_N{1'b1}} << b);
    wire [LOG2_N-1:0] low = {1'b0, i} & low_mask;
    wire [LOG2_N-1:0] lo = (({1'b0, i} & ~low_mask) << 1) | low;
    wire [LOG2_N-1:0] hi = lo | ({{(LOG2_N - 1) {1'b0}}, 1'b1} << b);
    wire [LOG2_N-1:0] j = low << (LOG2_N - 1 - b);

    reg [QW-1:0] ta, tl;
    reg [8:0] vld;
    reg par0, par1, far0, far1;
    wire [2*W-1:0] tw;
    always @(posedge clk) begin
        ra0  <= (^lo) ? hi[LOG2_N-1:1] : lo[LOG2_N-1:1];
        ra1  <= (^lo) ? lo[LOG2_N-1:1] : hi[LOG2_N-1:1];
        ta   <= j[QW-1:0];
        far0 <= j[QW];
        par0 <= ^lo;
        far1 <= far0;
        par1 <= par0;
        if (tw_we) tl <= (tw_first ? {QW{1'b0}} : tl) + 1'b1;
        if (rst) vld <= 9'd0;
        else vld <= {vld[7:0], busy & ~idle};
    end
    ram_sdp #(.W(2 * W), .DEPTH(N / 4), .AW(QW)) u_tw (
        .clk(clk), .we(tw_we), .waddr(tw_first ? {QW{1'b0}} : tl), .wdata({tw_cos, tw_sin}), .re(1'b1), .raddr(ta),
        .rdata(tw)
    );

    // operands; W**(j + N/4) = -j W**j, the inverse takes the conjugate
    wire signed [W-1:0] c = tw[W+:W];
    wire signed [W-1:0] s = tw[0+:W];
    reg signed [W-1:0] a_re, a_im, b_re, b_im, w_re, w_im;
    always @(posedge clk) begin
        {a_re, a_im} <= par1 ? rd1 : rd0;
        {b_re, b_im} <= par1 ? rd0 : rd1;
        w_re <= far1 ? -s : c;
        w_im <= (far1 ? c : s) * (inv ? 2'sd1 : -2'sd1);
    end
    reg signed [W:0] p_re, p_im, q_re, q_im;
    reg signed [W-1:0] v_re, v_im;
    always @(posedge clk) begin
        p_re <= inv ? a_re : a_re + b_re;
        p_im <= inv ? a_im : a_im + b_im;
        q_re <= inv ? b_re : a_re - b_re;
        q_im <= inv ? b_im : a_im - b_im;
        v_re <= w_re;
        v_im <= w_im;
    end
    wire signed [W+1:0] m_re, m_im;
    wire m_vld, m_ovf;
    complex_mul #(.X_W(W + 1), .W_W(W), .OUT_W(W + 2), .SH(W - 1), .ROUND(1), .SAT(1), .SYM(0)) u_mul (
        .clk(clk), .rst(rst), .in_valid(vld[3]), .x_re(q_re), .x_im(q_im), .w_re(v_re), .w_im(v_im), .out_valid(m_vld),
        .y_re(m_re), .y_im(m_im), .ovf(m_ovf)
    );
    wire [2*W+1:0] p_d;
    delay_line #(.W(2 * W + 2), .D(3)) u_p (.clk(clk), .en(1'b1), .d({p_re, p_im}), .q(p_d));
    wire signed [W:0] pd_re = p_d[W+1+:W+1];
    wire signed [W:0] pd_im = p_d[0+:W+1];

    reg signed [W+2:0] u_re, u_im, d_re, d_im;
    reg sh, u_vld;
    always @(posedge clk) begin
        u_re  <= inv ? pd_re + m_re : pd_re;
        u_im  <= inv ? pd_im + m_im : pd_im;
        d_re  <= inv ? pd_re - m_re : m_re;
        d_im  <= inv ? pd_im - m_im : m_im;
        sh    <= inv ? PLAN_I[st] : PLAN_F[st];
        u_vld <= m_vld & ~rst;
    end
    wire [W-1:0] y0, y1, y2, y3;
    wire [3:0] o;
    requant #(.IN_W(W + 3), .OUT_W(W), .SH_W(1)) u_q0 (.a(u_re), .sh(sh), .y(y0), .ovf(o[0]));
    requant #(.IN_W(W + 3), .OUT_W(W), .SH_W(1)) u_q1 (.a(u_im), .sh(sh), .y(y1), .ovf(o[1]));
    requant #(.IN_W(W + 3), .OUT_W(W), .SH_W(1)) u_q2 (.a(d_re), .sh(sh), .y(y2), .ovf(o[2]));
    requant #(.IN_W(W + 3), .OUT_W(W), .SH_W(1)) u_q3 (.a(d_im), .sh(sh), .y(y3), .ovf(o[3]));

    // the addresses follow 8 clocks behind, the words go back to where they came from
    wire [2*AW:0] a_d;
    delay_line #(.W(2 * AW + 1), .D(7)) u_a (.clk(clk), .en(1'b1), .d({par0, ra0, ra1}), .q(a_d));
    always @(posedge clk) begin
        we  <= u_vld & ~rst;
        wa0 <= a_d[AW+:AW];
        wa1 <= a_d[0+:AW];
        wd0 <= a_d[2*AW] ? {y2, y3} : {y0, y1};
        wd1 <= a_d[2*AW] ? {y0, y1} : {y2, y3};
        ovf <= u_vld & (|o);
    end
endmodule
