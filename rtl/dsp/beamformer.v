`default_nettype none
// beamformer: dual complex digital beamformer from two or three antennas, plus spatial covariance sums.
// Twin of fixed_pair_null and pair_power_sums.
//
//   s = ws0 * z0 + ws1 * z1 (+ ws2 * z2)    primary steered beam s
//   r = wr0 * z0 + wr1 * z1 (+ wr2 * z2)    secondary steered beam r
//
// Every L_SUM samples, from the samples before the weights: the power of each antenna, then for every pair a < b (01, 02, 12) the
// real and imaginary part of za * conj(zb); N_ANT * N_ANT sums, the first one lowest in sums. The processor solves that matrix
// (tower_weights_from_cov) and loads the conjugated weights.
// 2 * PAR multipliers; a sample takes 2 * ceil(2 * N_ANT / PAR) + ceil(N_ANT * N_ANT / PAR) clocks: 12 for two antennas with
// PAR = 1, 11 for three with PAR = 2. in_ready is low in between.
//
// Weights: 1.0 is 2**W_F. Write 4 * N_ANT words, first ws0 re, ws0 im, ws1 re, ..., then wr (w_addr counts them), then
// commit: all change together between two samples. The canceller behind it has taps for the old beams then and needs two
// blocks to follow. Reset gives s = z0, r = z1.
// sum_valid: a set of block sum_tag waits, sum_done frees it; until then the sums of later blocks are dropped (sum_lost).
// z: antenna 0 lowest, in each the real part above the imaginary part.
module beamformer #(
    parameter N_ANT = 2,
    parameter PAR   = 1,
    parameter X_W   = 16,
    parameter W_W   = 18,
    parameter W_F   = 16,
    parameter OUT_W = 16,
    parameter ACC_W = 54,
    parameter L_SUM = 80000,
    parameter TAG_W = 16,
    parameter N_SUM = N_ANT * N_ANT
) (
    input  wire                       clk,
    input  wire                       rst,
    input  wire        [      31:0] l_sum_cfg,
    input  wire                       w_we,
    input  wire        [      15:0] w_addr,
    output wire                       w_err,
    input  wire signed [     W_W-1:0] w,
    input  wire                       commit,
    input  wire                       in_valid,
    output wire                       in_ready,
    input  wire [2*N_ANT*X_W-1:0]     z,
    output reg                        out_valid,
    output reg signed  [   OUT_W-1:0] s_re,
    output reg signed  [   OUT_W-1:0] s_im,
    output reg signed  [   OUT_W-1:0] r_re,
    output reg signed  [   OUT_W-1:0] r_im,
    output reg                        ovf,
    output reg                        sum_valid,
    output reg         [   TAG_W-1:0] sum_tag,
    output reg                        sum_lost,
    input  wire                       sum_done,
    output reg         [N_SUM*ACC_W-1:0] sums
);
    // words of a sample and weights of a beam: antenna i / 2, imaginary part if i is odd
    localparam NP = 2 * N_ANT;
    localparam TB = (NP + PAR - 1) / PAR;
    localparam TS = (N_SUM + PAR - 1) / PAR;
    localparam T = 2 * TB + TS;
    localparam KW = $clog2(T);
    localparam IW = $clog2(NP);
    localparam LW = $clog2(2 * NP);
    localparam P_W = X_W + W_W;
    localparam B_W = P_W + IW + 1;
    localparam CW = $clog2(L_SUM + 1);
    localparam [5:0] SH_C = W_F;
    localparam signed [W_W-1:0] ONE = 1 << W_F;

    wire w_ok = w_addr < 2 * NP;
    assign w_err = w_we & ~w_ok;
    reg signed [W_W-1:0] next[0:2*NP-1];
    reg signed [W_W-1:0] use_w[0:2*NP-1];
    reg pend;
    integer i;
    initial for (i = 0; i < 2 * NP; i = i + 1) next[i] = {W_W{1'b0}};
    always @(posedge clk) if (w_we & w_ok) next[w_addr[LW-1:0]] <= w;

    // clocks of a sample: TB for the real parts of both beams, TB for the imaginary parts, TS for the sums
    reg busy;
    reg [KW-1:0] k;
    reg signed [X_W-1:0] x[0:NP-1];
    assign in_ready = ~busy;
    wire take = in_valid & in_ready;
    always @(posedge clk) begin
        if (rst) begin
            busy <= 1'b0;
            k    <= {KW{1'b0}};
            pend <= 1'b0;
            for (i = 0; i < 2 * NP; i = i + 1) use_w[i] <= (i == 0 || i == NP + 2) ? ONE : {W_W{1'b0}};
        end else begin
            if (take) begin
                busy <= 1'b1;
                pend <= commit;
                if (pend) for (i = 0; i < 2 * NP; i = i + 1) use_w[i] <= next[i];
            end else if (commit) pend <= 1'b1;
            if (busy) begin
                k <= (k == T - 1) ? {KW{1'b0}} : k + 1'b1;
                if (k == T - 1) busy <= 1'b0;
            end
        end
        if (take)
            for (i = 0; i < N_ANT; i = i + 1) begin
                x[2*i]   <= z[(2*i+1)*X_W+:X_W];
                x[2*i+1] <= z[2*i*X_W+:X_W];
            end
    end

    // sum j: antenna pair {a, b}, a = b for a power
    function [3:0] pair_of;
        input integer j;
        integer a, b, n;
        begin
            pair_of = 4'd0;
            n       = N_ANT;
            for (a = 0; a < N_ANT; a = a + 1) begin
                if (j == a) pair_of = {a[1:0], a[1:0]};
                for (b = a + 1; b < N_ANT; b = b + 1) begin
                    if (j == n || j == n + 1) pair_of = {a[1:0], b[1:0]};
                    n = n + 2;
                end
            end
        end
    endfunction

    reg [KW-1:0] k1, k2;
    reg v1, v2;
    always @(posedge clk) begin
        k1 <= k;
        k2 <= k1;
        v1 <= busy & ~rst;
        v2 <= v1 & ~rst;
    end

    // two multipliers per lane: primary and secondary beams, or both products of one sum
    wire [PAR*(P_W+1)-1:0] ta, tb;
    genvar m;
    generate
        for (m = 0; m < PAR; m = m + 1) begin : lane
            reg signed [X_W-1:0] xa, xb;
            reg signed [W_W-1:0] ya, yb;
            reg on, na, nb, on_q, na_q, nb_q;
            reg signed [P_W-1:0] pa, pb;
            integer q;
            reg part;
            reg [3:0] ab;
            always @(posedge clk) begin
                if (k < 2 * TB) begin
                    part = (k >= TB);
                    q    = (part ? k - TB : k) * PAR + m;
                    on <= (q < NP);
                    xa <= x[q[IW-1:0]^part];
                    xb <= x[q[IW-1:0]^part];
                    ya <= use_w[q[IW-1:0]];
                    yb <= use_w[NP+q[IW-1:0]];
                    na <= ~part & q[0];
                    nb <= ~part & q[0];
                end else begin
                    q    = (k - 2 * TB) * PAR + m;
                    ab   = pair_of(q);
                    // the imaginary part of a pair, a power has none
                    part = (q >= N_ANT) & (q[0] ^ N_ANT[0]);
                    on <= (q < N_SUM);
                    xa <= x[{ab[3:2], part}];
                    ya <= x[{ab[1:0], 1'b0}];
                    na <= 1'b0;
                    xb <= x[{ab[3:2], ~part}];
                    yb <= x[{ab[1:0], 1'b1}];
                    nb <= part;
                end
                pa   <= xa * ya;
                pb   <= xb * yb;
                on_q <= on;
                na_q <= na;
                nb_q <= nb;
            end
            wire signed [P_W:0] sa = ~on_q ? $signed({(P_W + 1) {1'b0}}) : na_q ? -pa : pa;
            wire signed [P_W:0] sb = ~on_q ? $signed({(P_W + 1) {1'b0}}) : nb_q ? -pb : pb;
            assign ta[m*(P_W+1)+:P_W+1] = sa;
            assign tb[m*(P_W+1)+:P_W+1] = sb;
        end
    endgenerate

    reg signed [B_W-1:0] ba, bb, ba_n, bb_n;
    reg e_re, e_im;
    wire new_part = (k2 == 0) | (k2 == TB);
    integer l;
    always @* begin
        ba_n = new_part ? {B_W{1'b0}} : ba;
        bb_n = new_part ? {B_W{1'b0}} : bb;
        for (l = 0; l < PAR; l = l + 1) begin
            ba_n = ba_n + $signed(ta[l*(P_W+1)+:P_W+1]);
            bb_n = bb_n + $signed(tb[l*(P_W+1)+:P_W+1]);
        end
    end
    always @(posedge clk) begin
        if (v2 & (k2 < 2 * TB)) begin
            ba <= ba_n;
            bb <= bb_n;
        end
        e_re <= v2 & (k2 == TB - 1) & ~rst;
        e_im <= v2 & (k2 == 2 * TB - 1) & ~rst;
    end
    wire signed [OUT_W-1:0] qa, qb;
    wire oa, ob;
    requant #(.IN_W(B_W), .OUT_W(OUT_W), .SH_W(6)) u_a (.a(ba), .sh(SH_C), .y(qa), .ovf(oa));
    requant #(.IN_W(B_W), .OUT_W(OUT_W), .SH_W(6)) u_b (.a(bb), .sh(SH_C), .y(qb), .ovf(ob));
    reg o_re;
    always @(posedge clk) begin
        if (e_re) begin
            s_re <= qa;
            r_re <= qb;
            o_re <= oa | ob;
        end
        if (e_im) begin
            s_im <= qa;
            r_im <= qb;
        end
        out_valid <= e_im & ~rst;
        ovf       <= e_im & (o_re | oa | ob) & ~rst;
    end

    // sums; the finished set moves to the output register
    reg [CW-1:0] n;
    reg [TAG_W-1:0] tag;
    reg signed [ACC_W-1:0] acc[0:N_SUM-1];
    reg end_smp;
    wire first = (n == 0);
    // L_SUM is the default and the longest block
    wire [CW-1:0] sum_lim = (l_sum_cfg != 32'd0 && l_sum_cfg < L_SUM) ? (l_sum_cfg[CW-1:0] - 1'b1) : (L_SUM - 1);
    wire last = end_smp & (n >= sum_lim);
    integer j;
    always @(posedge clk) begin
        for (j = 0; j < N_SUM; j = j + 1)
            if (v2 & (k2 == 2 * TB + j / PAR))
                acc[j] <= (first ? $signed({ACC_W{1'b0}}) : acc[j]) + $signed(ta[(j%PAR)*(P_W+1)+:P_W+1])
                    + $signed(tb[(j%PAR)*(P_W+1)+:P_W+1]);
        end_smp  <= v2 & (k2 == T - 1) & ~rst;
        sum_lost <= 1'b0;
        if (rst) begin
            n         <= {CW{1'b0}};
            tag       <= {TAG_W{1'b0}};
            sum_valid <= 1'b0;
        end else begin
            if (sum_done) sum_valid <= 1'b0;
            if (end_smp) n <= last ? {CW{1'b0}} : n + 1'b1;
            if (last) begin
                tag <= tag + 1'b1;
                if (sum_valid & ~sum_done) sum_lost <= 1'b1;
                else begin
                    sum_valid <= 1'b1;
                    sum_tag   <= tag;
                    for (j = 0; j < N_SUM; j = j + 1) sums[j*ACC_W+:ACC_W] <= acc[j];
                end
            end
        end
    end
endmodule
