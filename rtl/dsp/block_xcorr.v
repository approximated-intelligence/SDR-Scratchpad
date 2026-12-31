`default_nettype none
// block_xcorr: c[b][l] = sum_t x[b*L_BLK + t] * conj(r[b*L_BLK + t - LAG_MIN - l]) for l = 0 .. N_LAGS-1.
// Twin of the accumulation in fixed_block_xcorr_conv, fixed_causal_block_xcorr and _ecab_fixed_corr_jit.
//
// N_X signals x share one reference r (ECA: r and s against r gives R_xx and R_xy in one pass).
// l_blk     length of the next block, 0 or more than L_BLK: L_BLK. Leave it at 0 with SUB_LEN or P.
// SKIP      samples at the start of every block that are not accumulated (ECA: N_TAPS, else 0)
// SUB_LEN,P staged accumulation of stream_xcorr_plan: partial sums of SUB_LEN samples, narrowed by P. P = 0: one stage.
//
// PAR lanes with 4 * N_X multipliers each (MUL3 = 1: 3 * N_X, same result): one sample takes T = ceil(N_LAGS / PAR) clocks (T >= 2).
// in_start marks the first sample of a frame; r counts as zero outside the frame of x. A frame is a whole number of
// blocks (drop the remainder) and has at least N_LAGS samples. With LAG_MIN < 0 the last -LAG_MIN samples stay in the
// module until as many samples of the next frame, or zeros sent with in_start, push them out.
//
// At the end of a block every lane sends its T sums: lane p at step out_t holds l = p * T + out_t (ignore l >= N_LAGS).
// Word (n * PAR + p) of out_re / out_im belongs to signal n, lane p.
module block_xcorr #(
    parameter N_LAGS  = 153,
    parameter LAG_MIN = 0,
    parameter L_BLK   = 19531,
    parameter SKIP    = 0,
    parameter SUB_LEN = L_BLK,
    parameter P       = 0,
    parameter N_X     = 1,
    parameter PAR     = 8,
    parameter X_W     = 16,
    parameter ACC_W   = 54,
    parameter ROUND   = 1,
    parameter SAT     = 1,
    parameter MUL3    = 0,
    parameter T       = (N_LAGS + PAR - 1) / PAR,
    parameter TW      = (T > 1) ? $clog2(T) : 1
) (
    input  wire                         clk,
    input  wire                         rst,
    input  wire        [          31:0] l_blk,
    input  wire                         in_valid,
    output wire                         in_ready,
    input  wire                         in_start,
    input  wire        [   N_X*X_W-1:0] x_re,
    input  wire        [   N_X*X_W-1:0] x_im,
    input  wire signed [       X_W-1:0] r_re,
    input  wire signed [       X_W-1:0] r_im,
    output reg                          out_valid,
    output reg         [        TW-1:0] out_t,
    output reg         [N_X*PAR*ACC_W-1:0] out_re,
    output reg         [N_X*PAR*ACC_W-1:0] out_im,
    output reg                          ovf
);
    localparam DX = (LAG_MIN < 0) ? -LAG_MIN : 0;
    localparam DR = (LAG_MIN > 0) ? LAG_MIN : 0;
    localparam R_W = 2 * X_W + 1;
    localparam XT_W = 2 * N_X * X_W + 3;
    localparam D_W = 2 * X_W + 1;
    localparam BW = $clog2(L_BLK + 1);
    localparam STAGED = (P > 0);
    localparam [TW-1:0] T_LAST = T - 1;
    localparam [5:0] P_C = P;

    // front: pace the input, tag it with the frame parity, align x and r to LAG_MIN
    reg [TW-1:0] pace;
    reg ep, go;
    initial ep = 1'b0;
    assign in_ready = (pace == 0);
    wire take = in_valid & in_ready;
    wire ep_now = ep ^ in_start;
    wire [XT_W-1:0] xd;
    wire [R_W-1:0] rd0;
    delay_line #(.W(XT_W), .D(DX)) u_dx (
        .clk(clk), .en(take), .d({1'b1, in_start, ep_now, x_re, x_im}), .q(xd)
    );
    delay_line #(.W(R_W), .D(DR)) u_dr (.clk(clk), .en(take), .d({ep_now, r_re, r_im}), .q(rd0));
    always @(posedge clk) begin
        if (rst) begin
            pace <= {TW{1'b0}};
            go   <= 1'b0;
        end else begin
            go <= take;
            if (take) pace <= 1;
            else if (pace != 0) pace <= (pace == T_LAST) ? {TW{1'b0}} : pace + 1'b1;
        end
        if (take) ep <= ep_now;
    end

    // position of x in its block
    wire xd_vld = xd[XT_W-1];
    wire xd_sof = xd[XT_W-2];
    reg [BW-1:0] idx_r, sub_r;
    reg ended;
    wire [BW-1:0] idx = (xd_sof | ended) ? {BW{1'b0}} : idx_r;
    wire [BW-1:0] sub = (idx == 0 | (sub_r == SUB_LEN)) ? {BW{1'b0}} : sub_r;
    // the length belongs to the whole block
    reg [BW-1:0] len_q, len_r;
    initial ended = 1'b1;
    always @(posedge clk) if (take) len_q <= (l_blk != 0 && l_blk < L_BLK) ? l_blk[BW-1:0] : L_BLK;
    wire [BW-1:0] len = (idx == 0) ? len_q : len_r;
    wire last_blk = (idx == len - 1'b1);

    reg [TW-1:0] c, wp, ra;
    reg [2*N_X*X_W-1:0] xh;
    reg xh_ep, h_en, h_first, h_first_blk, h_last, h_last_blk, byp;
    wire scan = go | (c != 0);
    always @(posedge clk) begin
        if (rst) begin
            c     <= {TW{1'b0}};
            wp    <= {TW{1'b0}};
            ra    <= {TW{1'b0}};
            idx_r <= {BW{1'b0}};
            sub_r <= {BW{1'b0}};
            ended <= 1'b1;
        end else if (go) begin
            c     <= 1;
            wp    <= (wp == T_LAST) ? {TW{1'b0}} : wp + 1'b1;
            ra    <= (wp == 0) ? T_LAST : wp - 1'b1;
            idx_r <= idx + 1'b1;
            len_r <= len;
            ended <= last_blk;
            sub_r <= sub + 1'b1;
        end else if (c != 0) begin
            c  <= (c == T_LAST) ? {TW{1'b0}} : c + 1'b1;
            ra <= (ra == 0) ? T_LAST : ra - 1'b1;
        end
        byp <= go;
        if (go) begin
            xh          <= xd[0+:2*N_X*X_W];
            xh_ep       <= xd[XT_W-3];
            h_en        <= xd_vld & (SKIP == 0 || idx + 1 > SKIP);
            h_first     <= (idx == SKIP) | (STAGED & (sub == 0));
            h_first_blk <= (idx < SUB_LEN) | ~STAGED;
            h_last      <= last_blk | (STAGED & (sub == SUB_LEN - 1));
            h_last_blk  <= last_blk;
        end
    end

    // s0 = RAM outputs and held x, s1 = operands, s2 = products, s3 = lane terms, s4 = accumulate, s5 = second stage
    reg [5:0] k_en, k_first, k_first_blk, k_last, k_last_blk;
    reg [6*TW-1:0] k_t;
    reg [TW-1:0] t_s0;
    reg s0;
    wire [5:0] n_en = {k_en[4:0], s0 & h_en};
    always @(posedge clk) begin
        if (rst) begin
            s0   <= 1'b0;
            k_en <= 6'b0;
        end else begin
            s0   <= scan;
            k_en <= n_en;
        end
        k_first     <= {k_first[4:0], h_first};
        k_first_blk <= {k_first_blk[4:0], h_first_blk};
        k_last      <= {k_last[4:0], h_last};
        k_last_blk  <= {k_last_blk[4:0], h_last_blk};
        k_t         <= {k_t[0+:5*TW], t_s0};
    end
    always @(posedge clk) t_s0 <= go ? {TW{1'b0}} : c;
    // after n clocks from s0 the tags sit in bit n-1: s3 terms go with bit 2, their registered copy (s4) with bit 3
    wire [TW-1:0] t_s3 = k_t[2*TW+:TW];
    wire [TW-1:0] t_s4 = k_t[3*TW+:TW];
    wire [TW-1:0] t_s5 = k_t[4*TW+:TW];

    wire [(PAR+1)*D_W-1:0] chain;
    assign chain[0+:D_W] = rd0;
    wire [N_X*PAR*ACC_W-1:0] res_re, res_im;
    wire [N_X*PAR-1:0] res_ovf;

    genvar p, n;
    generate
        for (p = 0; p < PAR; p = p + 1) begin : lane
            wire [D_W-1:0] rd;
            reg [D_W-1:0] fresh;
            wire [D_W-1:0] cur = byp ? fresh : rd;
            wire live = (cur[D_W-1] == xh_ep);
            assign chain[(p+1)*D_W+:D_W] = rd;
            ram_sdp #(.W(D_W), .DEPTH(T), .AW(TW)) u_r (
                .clk(clk), .we(go), .waddr(wp), .wdata(chain[p*D_W+:D_W]),
                .re(c != 0), .raddr(ra), .rdata(rd)
            );
            wire signed [X_W-1:0] rr_n = live ? cur[X_W+:X_W] : {X_W{1'b0}};
            wire signed [X_W-1:0] ri_n = live ? cur[0+:X_W] : {X_W{1'b0}};
            reg signed [X_W-1:0] rr, ri;
            reg signed [X_W:0] rs, rd_i;
            always @(posedge clk) begin
                fresh <= chain[p*D_W+:D_W];
                rr    <= rr_n;
                ri    <= ri_n;
                rs    <= rr_n + ri_n;
                rd_i  <= rr_n - ri_n;
            end

            for (n = 0; n < N_X; n = n + 1) begin : sig
                reg signed [2*X_W:0] t_re, t_im, u_re, u_im;
                wire signed [X_W-1:0] xr_n = xh[(N_X+n)*X_W+:X_W];
                wire signed [X_W-1:0] xi_n = xh[n*X_W+:X_W];
                wire signed [ACC_W-1:0] m_re, m_im;
                wire signed [ACC_W-1:0] s_re = (k_first[3] ? $signed({ACC_W{1'b0}}) : m_re) + u_re;
                wire signed [ACC_W-1:0] s_im = (k_first[3] ? $signed({ACC_W{1'b0}}) : m_im) + u_im;
                // x conj(r) = xr rr + xi ri + j (xi rr - xr ri)
                if (MUL3 != 0) begin : mul3
                    reg signed [X_W-1:0] xr, xi;
                    reg signed [X_W:0] xs;
                    reg signed [2*X_W:0] a, b, d;
                    always @(posedge clk) begin
                        xr   <= xr_n;
                        xi   <= xi_n;
                        xs   <= xr_n + xi_n;
                        a    <= xs * rr;
                        b    <= xi * rd_i;
                        d    <= xr * rs;
                        t_re <= a - b;
                        t_im <= a - d;
                    end
                end else begin : mul4
                    reg signed [X_W-1:0] xr, xi;
                    reg signed [2*X_W-1:0] a, b, d, e;
                    always @(posedge clk) begin
                        xr   <= xr_n;
                        xi   <= xi_n;
                        a    <= xr * rr;
                        b    <= xi * ri;
                        d    <= xi * rr;
                        e    <= xr * ri;
                        t_re <= a + b;
                        t_im <= d - e;
                    end
                end
                always @(posedge clk) begin
                    u_re <= t_re;
                    u_im <= t_im;
                end
                ram_sdp #(.W(2 * ACC_W), .DEPTH(T), .AW(TW)) u_acc (
                    .clk(clk), .we(k_en[3]), .waddr(t_s4), .wdata({s_re, s_im}),
                    .re(k_en[2]), .raddr(t_s3), .rdata({m_re, m_im})
                );
                if (STAGED) begin : two
                    wire signed [ACC_W-1:0] q_re, q_im, w_re, w_im;
                    reg signed [ACC_W-1:0] part_re, part_im;
                    reg part_ovf;
                    wire o_re, o_im;
                    requant #(
                        .IN_W(ACC_W), .OUT_W(ACC_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT), .SYM(0)
                    ) u_pr (
                        .a(s_re), .sh(P_C), .y(q_re), .ovf(o_re)
                    );
                    requant #(
                        .IN_W(ACC_W), .OUT_W(ACC_W), .SH_W(6), .ROUND(ROUND), .SAT(SAT), .SYM(0)
                    ) u_pi (
                        .a(s_im), .sh(P_C), .y(q_im), .ovf(o_im)
                    );
                    wire signed [ACC_W-1:0] z_re = (k_first_blk[4] ? $signed({ACC_W{1'b0}}) : w_re) + part_re;
                    wire signed [ACC_W-1:0] z_im = (k_first_blk[4] ? $signed({ACC_W{1'b0}}) : w_im) + part_im;
                    always @(posedge clk) begin
                        part_re  <= q_re;
                        part_im  <= q_im;
                        part_ovf <= o_re | o_im;
                    end
                    ram_sdp #(.W(2 * ACC_W), .DEPTH(T), .AW(TW)) u_tot (
                        .clk(clk), .we(k_en[4] & k_last[4]), .waddr(t_s5), .wdata({z_re, z_im}),
                        .re(k_en[3]), .raddr(t_s4), .rdata({w_re, w_im})
                    );
                    assign res_re[(n*PAR+p)*ACC_W+:ACC_W] = z_re;
                    assign res_im[(n*PAR+p)*ACC_W+:ACC_W] = z_im;
                    assign res_ovf[n*PAR+p] = part_ovf;
                end else begin : one
                    assign res_re[(n*PAR+p)*ACC_W+:ACC_W] = s_re;
                    assign res_im[(n*PAR+p)*ACC_W+:ACC_W] = s_im;
                    assign res_ovf[n*PAR+p] = 1'b0;
                end
            end
        end
    endgenerate

    wire res_vld = STAGED ? (k_en[4] & k_last_blk[4]) : (k_en[3] & k_last_blk[3]);
    always @(posedge clk) begin
        if (rst) out_valid <= 1'b0;
        else out_valid <= res_vld;
        if (res_vld) begin
            out_t  <= STAGED ? t_s5 : t_s4;
            out_re <= res_re;
            out_im <= res_im;
        end
        ovf <= STAGED ? (k_en[4] & k_last[4] & (|res_ovf)) : 1'b0;
    end

`ifndef SYNTHESIS
    initial
        if (T < 2) begin
            $display("%m: PAR is too large, every lane needs at least 2 clocks per sample");
            $finish;
        end
`endif
endmodule
