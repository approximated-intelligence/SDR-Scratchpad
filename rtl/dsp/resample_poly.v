`default_nettype none
// resample_poly: rational UP/DOWN resampler, complex samples and real taps, then gain_stage.
// Twin of fixed_resample_conv and, with an unlimited middle word and SYM = 1, of fixed_polyphase_rational_fir_1d.
// Output m sits at m * DOWN + (N_TAPS-1)/2 on the UP-times finer grid; N_TAPS is odd.
//
// PAR lanes with 2 multipliers each: one output takes T = ceil(ceil(N_TAPS/UP) / PAR) clocks.
// in_last closes a frame: the module appends the zeros it needs, sends all (N*UP + DOWN/2) / DOWN outputs, pulses
// frame_done and starts the next frame with cleared history. Never raise in_last to run as one endless stream.
// A frame needs at least ceil(N_TAPS/UP) samples. Outputs have no back-pressure.
// FOLD = 1, only with UP = 1: for symmetric taps, h[k] = h[N_TAPS-1-k]. The two samples of a pair are added first, so T is only half as long with
// the same multipliers (17 bits times 18). The second half of the taps is written as always, but not used.
// LUT = 1: the samples go to LUT RAM, see ram_sdp.
// Taps: write h[0], h[1], ... and then zeros up to a multiple of UP (coef_addr = 0, 1, ...) while no data flows.
module resample_poly #(
    parameter UP     = 1,
    parameter DOWN   = 5,
    parameter N_TAPS = 315,
    parameter PAR    = 8,
    parameter X_W    = 16,
    parameter COEF_W = 18,
    parameter ACC_W  = 54,
    parameter MID_W  = 18,
    parameter MULT_W = 18,
    parameter SH2_W  = 5,
    parameter OUT_W  = 16,
    parameter ROUND  = 1,
    parameter SAT    = 1,
    parameter SYM    = 0,
    parameter FOLD   = 0,
    parameter LUT    = 0
) (
    input  wire                     clk,
    input  wire                     rst,
    input  wire                     coef_we,
    input  wire        [       15:0] coef_addr,
    output wire                     coef_err,
    input  wire signed [COEF_W-1:0] coef,
    input  wire signed [MULT_W-1:0] gain_mult,
    input  wire        [ SH2_W-1:0] gain_sh,
    input  wire                     in_valid,
    output wire                     in_ready,
    input  wire                     in_last,
    input  wire signed [   X_W-1:0] in_re,
    input  wire signed [   X_W-1:0] in_im,
    output wire                     out_valid,
    output wire signed [ OUT_W-1:0] out_re,
    output wire signed [ OUT_W-1:0] out_im,
    output wire                     frame_done,
    output wire                     ovf
);
    localparam KP = (FOLD != 0) ? (N_TAPS + 1) / 2 : (N_TAPS + UP - 1) / UP;
    localparam T = (KP + PAR - 1) / PAR;
    localparam TW = (T > 1) ? $clog2(T) : 1;
    localparam LW = (PAR > 1) ? $clog2(PAR) : 1;
    localparam L = $clog2(PAR);
    localparam SPAN = (FOLD != 0) ? N_TAPS : PAR * T;
    localparam AW = $clog2(SPAN + DOWN + 4);
    localparam DEP = 1 << AW;
    localparam CD = UP * T;
    localparam CW = (CD > 1) ? $clog2(CD) : 1;
    localparam UW = (UP > 1) ? $clog2(UP) : 1;
    localparam M = (N_TAPS - 1) / 2;
    localparam QD = DOWN / UP;
    localparam RD = DOWN % UP;
    localparam NW = AW + $clog2(M / UP + DOWN + 2) + 2;
    localparam KW = $clog2(UP + DOWN) + NW + 2;
    localparam P_W = X_W + COEF_W + (FOLD != 0);
    localparam S_W = P_W + L;
    localparam D_W = 2 * X_W + 1;
    localparam PIPE = 3 + L;

    localparam signed [NW-1:0] NEED0 = M / UP + 1;
    localparam signed [NW-1:0] AHEAD = SPAN - DEP;
    localparam signed [KW-1:0] CRED0 = DOWN / 2;
    localparam signed [KW-1:0] CRED_IN = UP;
    localparam signed [KW-1:0] CRED_OUT = DOWN;
    localparam [UW-1:0] R0 = M % UP;
    localparam [CW-1:0] CB0 = (M % UP) * T;
    localparam [AW-1:0] N0 = M / UP;
    localparam [TW-1:0] T_LAST = T - 1;

    // need = samples still missing for the next output, cred = output positions covered by the frame so far
    reg signed [NW-1:0] need;
    reg signed [KW-1:0] cred;
    reg [UW-1:0] r;
    reg [CW-1:0] cbase;
    reg [AW-1:0] wp, bp;
    reg [TW-1:0] c;
    reg flush, ep;
    initial ep = 1'b1;

    wire idle = (c == 0);
    wire covered = (cred >= CRED_OUT);
    wire start = idle & (need <= 0) & covered;
    wire scan = start | ~idle;
    wire last = scan & (c == T_LAST);
    wire close = flush & idle & ~covered;
    wire pad = flush & covered & (need > 0);
    wire take = in_valid & in_ready;
    wire wr = take | pad;
    assign in_ready = ~flush & (need > AHEAD);

    wire wrap = (r + RD >= UP);
    wire signed [NW-1:0] step = wrap ? QD + 1 : QD;

    always @(posedge clk) begin
        if (rst) begin
            need  <= NEED0;
            cred  <= CRED0;
            r     <= R0;
            cbase <= CB0;
            wp    <= {AW{1'b0}};
            bp    <= N0;
            c     <= {TW{1'b0}};
            flush <= 1'b0;
        end else if (close) begin
            need  <= NEED0;
            cred  <= CRED0;
            r     <= R0;
            cbase <= CB0;
            bp    <= wp + N0;
            flush <= 1'b0;
        end else begin
            if (wr) wp <= wp + 1'b1;
            if (take & in_last) flush <= 1'b1;
            if (scan) c <= last ? {TW{1'b0}} : c + 1'b1;
            if (last) begin
                r     <= wrap ? r + RD - UP : r + RD;
                cbase <= wrap ? cbase + RD * T - CD : cbase + RD * T;
                bp    <= bp + step[AW-1:0];
            end
            need <= need + (last ? step : {NW{1'b0}}) - $signed({{(NW - 1) {1'b0}}, wr});
            cred <= cred + (take ? CRED_IN : {KW{1'b0}}) - (last ? CRED_OUT : {KW{1'b0}});
        end
        if (rst | close) ep <= ~ep;
    end

    // tap loader: word n = i * UP + r goes to lane i / T, address r * T + i % T
    reg [15:0] cl_next;
    initial cl_next = 16'd0;
    wire coef_first = (coef_addr == 0);
    wire cl_we = coef_we & (coef_first | coef_addr == cl_next) & (coef_addr < PAR * CD);
    // the second half of symmetric taps
    wire cl_rest = (FOLD != 0) & (coef_addr >= PAR * T) & (coef_addr < N_TAPS);
    wire signed [COEF_W-1:0] coef_in = (FOLD != 0 && coef_addr > M) ? {COEF_W{1'b0}} : coef;
    assign coef_err = coef_we & ~cl_we & ~cl_rest;
    reg [LW-1:0] cl_lane, cl_lane_r;
    reg [TW-1:0] cl_t, cl_t_r;
    reg [UW-1:0] cl_r, cl_r_r;
    reg [CW-1:0] cl_a, cl_a_r;
    always @* begin
        cl_lane = coef_first ? {LW{1'b0}} : cl_lane_r;
        cl_t    = coef_first ? {TW{1'b0}} : cl_t_r;
        cl_r    = coef_first ? {UW{1'b0}} : cl_r_r;
        cl_a    = coef_first ? {CW{1'b0}} : cl_a_r;
    end
    always @(posedge clk)
        if (cl_we) begin
            cl_next   <= coef_addr + 1'b1;
            cl_lane_r <= cl_lane;
            cl_t_r    <= cl_t;
            if (cl_r == UP - 1) begin
                cl_r_r <= {UW{1'b0}};
                if (cl_t == T_LAST) begin
                    cl_t_r    <= {TW{1'b0}};
                    cl_a_r    <= {CW{1'b0}};
                    cl_lane_r <= cl_lane + 1'b1;
                end else begin
                    cl_t_r <= cl_t + 1'b1;
                    cl_a_r <= cl_t + 1'b1;
                end
            end else begin
                cl_r_r <= cl_r + 1'b1;
                cl_a_r <= cl_a + T;
            end
        end

    // s0 = RAM outputs, s1 = operand registers, s2 = products, then the adder tree
    reg [PIPE-1:0] p_vld, p_first, p_last;
    always @(posedge clk) begin
        if (rst) p_vld <= 0;
        else p_vld <= {p_vld[PIPE-2:0], scan};
        p_first <= {p_first[PIPE-2:0], start};
        p_last  <= {p_last[PIPE-2:0], last};
    end
    reg ep_s0;
    always @(posedge clk) ep_s0 <= ep;

    wire [PAR*P_W-1:0] lane_re, lane_im;
    genvar p;
    generate
        for (p = 0; p < PAR; p = p + 1) begin : lane
            localparam [AW-1:0] OFS = p * T;
            wire [D_W-1:0] x;
            wire signed [COEF_W-1:0] h;
            ram_sdp #(.W(D_W), .DEPTH(DEP), .AW(AW), .LUT(LUT)) u_x (
                .clk(clk), .we(wr & ~rst), .waddr(wp),
                .wdata({ep, pad ? {(2 * X_W) {1'b0}} : {in_re, in_im}}),
                .re(scan), .raddr(bp - OFS - c), .rdata(x)
            );
            ram_sdp #(.W(COEF_W), .DEPTH(CD), .AW(CW)) u_h (
                .clk(clk), .we(cl_we & (cl_lane == p)), .waddr(cl_a), .wdata(coef_in),
                .re(scan), .raddr(cbase + c), .rdata(h)
            );
            reg signed [COEF_W-1:0] hq;
            reg signed [P_W-1:0] pr, pi;
            wire live = (x[D_W-1] == ep_s0);
            wire signed [X_W-1:0] a_re = live ? x[X_W+:X_W] : {X_W{1'b0}};
            wire signed [X_W-1:0] a_im = live ? x[0+:X_W] : {X_W{1'b0}};
            if (FOLD != 0) begin : pair
                localparam [AW-1:0] FAR = N_TAPS - 1 - p * T;
                wire [D_W-1:0] o;
                reg middle;
                ram_sdp #(.W(D_W), .DEPTH(DEP), .AW(AW), .LUT(LUT)) u_o (
                    .clk(clk), .we(wr & ~rst), .waddr(wp), .wdata({ep, pad ? {(2 * X_W) {1'b0}} : {in_re, in_im}}),
                    .re(scan), .raddr(bp - FAR + c), .rdata(o)
                );
                wire pair_on = (o[D_W-1] == ep_s0) & ~middle;
                wire signed [X_W-1:0] b_re = pair_on ? o[X_W+:X_W] : {X_W{1'b0}};
                wire signed [X_W-1:0] b_im = pair_on ? o[0+:X_W] : {X_W{1'b0}};
                reg signed [X_W:0] xr, xi;
                always @(posedge clk) begin
                    middle <= (p * T + c == M);
                    xr     <= a_re + b_re;
                    xi     <= a_im + b_im;
                    pr     <= xr * hq;
                    pi     <= xi * hq;
                end
            end else begin : single
                reg signed [X_W-1:0] xr, xi;
                always @(posedge clk) begin
                    xr <= a_re;
                    xi <= a_im;
                    pr <= xr * hq;
                    pi <= xi * hq;
                end
            end
            always @(posedge clk) hq <= h;
            assign lane_re[p*P_W+:P_W] = pr;
            assign lane_im[p*P_W+:P_W] = pi;
        end
    endgenerate

    wire signed [S_W-1:0] t_re, t_im;
    adder_tree #(.N(PAR), .IN_W(P_W), .OUT_W(S_W)) u_tre (.clk(clk), .x(lane_re), .y(t_re));
    adder_tree #(.N(PAR), .IN_W(P_W), .OUT_W(S_W)) u_tim (.clk(clk), .x(lane_im), .y(t_im));

    reg signed [ACC_W-1:0] acc_re, acc_im;
    reg [3:0] g_vld;
    reg [PIPE+3:0] fd;
    always @(posedge clk) begin
        if (p_vld[PIPE-1]) begin
            acc_re <= (p_first[PIPE-1] ? $signed({ACC_W{1'b0}}) : acc_re) + t_re;
            acc_im <= (p_first[PIPE-1] ? $signed({ACC_W{1'b0}}) : acc_im) + t_im;
        end
        if (rst) begin
            g_vld <= 4'b0;
            fd    <= 0;
        end else begin
            g_vld <= {g_vld[2:0], p_vld[PIPE-1] & p_last[PIPE-1]};
            fd    <= {fd[PIPE+2:0], close};
        end
    end

    wire o_re, o_im;
    gain_stage #(
        .ACC_W(ACC_W), .MID_W(MID_W), .MULT_W(MULT_W), .OUT_W(OUT_W), .SH1(COEF_W - 1),
        .SH2_W(SH2_W), .ROUND(ROUND), .SAT(SAT), .SYM(SYM)
    ) u_gre (
        .clk(clk), .acc(acc_re), .mult(gain_mult), .sh2(gain_sh), .y(out_re), .ovf(o_re)
    );
    gain_stage #(
        .ACC_W(ACC_W), .MID_W(MID_W), .MULT_W(MULT_W), .OUT_W(OUT_W), .SH1(COEF_W - 1),
        .SH2_W(SH2_W), .ROUND(ROUND), .SAT(SAT), .SYM(SYM)
    ) u_gim (
        .clk(clk), .acc(acc_im), .mult(gain_mult), .sh2(gain_sh), .y(out_im), .ovf(o_im)
    );
    assign out_valid = g_vld[3];
    assign frame_done = fd[PIPE+3];
    assign ovf = out_valid & (o_re | o_im);

`ifndef SYNTHESIS
    initial
        if (FOLD != 0 && UP != 1) begin
            $display("%m: FOLD needs UP = 1");
            $finish;
        end
`endif
endmodule
