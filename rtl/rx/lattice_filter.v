`default_nettype none
// lattice_filter: least-squares lattice. Removes from d what x of the last N_TAPS samples explains, sample by sample, without blocks,
// sums or a solver: the coefficients of a sample come from everything up to about REFRESH samples before it.
//
// Stage m, with f = b = x and e = d at its input and o = b of the sample before:
//   f' = f - kf o,  b' = o - kb f,  e' = e - kd b
//   kf = <f o*> / (<b b*> + load),  kb = <o f*> / (<f f*> + load),  kd = <e b*> / (<b b*> + load)
// <> are sums with exponential memory of 2**forget samples, load = <x x*> / 2**ridge_sh, about the diagonal loading of a block solver.
// It is the a priori lattice with the conversion factor taken as 1, which is off by N_TAPS / 2**forget at most.
//
// CELLS cells share the stages. A sample may enter every T clocks, when in_ready is high for one clock, and spends
// 5 clocks in a stage. So T is no multiple of 5, CELLS * T >= N_TAPS, and samples have to wait outside if they do not come in this rhythm. A cell has 19 multipliers and one serial divider that renews the coefficients of its stages in turn:
// REFRESH = 6 (ACC_W + 20) stages / T samples.
// forget at most ACC_W - 36.
// Every sample taken gives the result of LATE samples before, zeros for the first LATE ones: out_x is its x, there while the new sample is
// taken, y and e = d - y come one clock later. EARLY as in adaptive_filter.
// act_tag, act_live as in adaptive_filter for blocks of l_blk samples: the newest block whose begin is five times the memory ago, so that
// all but 1/150 of the sums come from it and later ones. It is there for taps_fit, the lattice itself has no blocks.
module lattice_filter #(
    parameter N_TAPS = 107,
    parameter T      = 19,
    parameter X_W    = 16,
    parameter ACC_W  = 56,
    parameter EARLY  = 0,
    parameter CELLS  = (N_TAPS + T - 1) / T,
    parameter LATE   = (5 * N_TAPS + 8) / T + 2
) (
    input  wire                  clk,
    input  wire                  rst,
    input  wire        [    4:0] forget,
    input  wire        [    4:0] ridge_sh,
    input  wire        [   31:0] l_blk,
    input  wire                  in_valid,
    output wire                  in_ready,
    input  wire signed [X_W-1:0] x_re,
    input  wire signed [X_W-1:0] x_im,
    input  wire signed [X_W-1:0] d_re,
    input  wire signed [X_W-1:0] d_im,
    output reg         [2*X_W-1:0] out_x,
    output reg                   out_valid,
    output reg signed  [X_W-1:0] y_re,
    output reg signed  [X_W-1:0] y_im,
    output reg signed  [X_W-1:0] e_re,
    output reg signed  [X_W-1:0] e_im,
    output wire                  ovf,
    output wire        [   15:0] act_tag,
    output wire                  act_live
);
    // three bits below the ones of the input and one above
    localparam G = 3, W = X_W + G + 1;
    localparam S = (N_TAPS + CELLS - 1) / CELLS;
    localparam CW = $clog2(T), LW = $clog2(LATE + 1);

    reg [CW-1:0] cnt;
    assign in_ready = (cnt == 0);
    wire take = in_valid & in_ready;
    wire signed [X_W-1:0] dd_re, dd_im;
    generate
        if (EARLY > 0) begin : wait_d
            reg [2*X_W*EARLY-1:0] old;
            always @(posedge clk)
                if (rst) old <= {(2 * X_W * EARLY) {1'b0}};
                else if (take) old <= {old, d_re, d_im};
            assign {dd_re, dd_im} = old[2*X_W*EARLY-1-:2*X_W];
        end else begin : direct
            assign {dd_re, dd_im} = {d_re, d_im};
        end
    endgenerate
    always @(posedge clk)
        if (rst) cnt <= {CW{1'b0}};
        else cnt <= (cnt == T - 1) ? {CW{1'b0}} : cnt + 1'b1;

    // f, b, e from cell to cell
    wire [CELLS:0] v;
    wire [6*W-1:0] s[0:CELLS];
    wire signed [W-1:0] xi = {x_re[X_W-1], x_re, {G{1'b0}}}, xq = {x_im[X_W-1], x_im, {G{1'b0}}};
    assign v[0] = take;
    assign s[0] = {xi, xq, xi, xq, {dd_re[X_W-1], dd_re, {G{1'b0}}}, {dd_im[X_W-1], dd_im, {G{1'b0}}}};
    wire [ACC_W-1:0] power[0:CELLS-1];
    wire [CELLS-1:0] sat;
    reg [ACC_W-1:0] load;
    always @(posedge clk) load <= (power[0] >> ridge_sh) | 1'b1;
    genvar c;
    generate
        for (c = 0; c < CELLS; c = c + 1) begin : cell_
            lattice_cell #(.S((c == CELLS - 1) ? N_TAPS - (CELLS - 1) * S : S), .W(W), .G(G), .ACC_W(ACC_W)) u_cell (
                .clk(clk), .rst(rst), .forget(forget), .load(load), .in_valid(v[c]), .in(s[c]), .out_valid(v[c+1]), .out(s[c+1]),
                .power(power[c]), .sat(sat[c])
            );
        end
    endgenerate

    // back to the width of the input
    wire signed [W-1:0] l_re = s[CELLS][2*W-1-:W], l_im = s[CELLS][0+:W];
    wire signed [X_W-1:0] q_re, q_im;
    wire o_re, o_im;
    requant #(.IN_W(W), .OUT_W(X_W), .SH_W(2)) u_re (.a(l_re), .sh(G[1:0]), .y(q_re), .ovf(o_re));
    requant #(.IN_W(W), .OUT_W(X_W), .SH_W(2)) u_im (.a(l_im), .sh(G[1:0]), .y(q_im), .ovf(o_im));
    reg bad;
    always @(posedge clk) bad <= ~rst & ((|sat) | (v[CELLS] & (o_re | o_im)));
    assign ovf = bad;

    // the last LATE samples and results
    localparam AW = $clog2(LATE + 1);
    reg [2*X_W-1:0] em[0:(1<<AW)-1];
    reg [4*X_W-1:0] xm[0:(1<<AW)-1];
    reg [AW-1:0] pi, pe;
    reg [LW-1:0] fill;
    wire full = (fill == LATE);
    wire [AW-1:0] po = pi - LATE[AW-1:0];
    reg signed [X_W-1:0] eo_re, eo_im, do_re, do_im;
    wire signed [X_W:0] yd_re = do_re - eo_re, yd_im = do_im - eo_im;
    wire signed [X_W-1:0] yq_re, yq_im;
    requant #(.IN_W(X_W + 1), .OUT_W(X_W), .SH_W(1)) u_yr (.a(yd_re), .sh(1'b0), .y(yq_re), .ovf());
    requant #(.IN_W(X_W + 1), .OUT_W(X_W), .SH_W(1)) u_yi (.a(yd_im), .sh(1'b0), .y(yq_im), .ovf());
    always @(posedge clk) begin
        // read long before the next sample
        {out_x, do_re, do_im} <= full ? xm[po] : {(4 * X_W) {1'b0}};
        {eo_re, eo_im}        <= full ? em[po] : {(2 * X_W) {1'b0}};
        if (take) begin
            xm[pi] <= {x_re, x_im, dd_re, dd_im};
            {e_re, e_im, y_re, y_im} <= {eo_re, eo_im, yq_re, yq_im};
        end
        if (v[CELLS]) em[pe] <= {q_re, q_im};
        out_valid <= take & ~rst;
        if (rst) begin
            pi   <= {AW{1'b0}};
            pe   <= {AW{1'b0}};
            fill <= {LW{1'b0}};
        end else begin
            if (take) pi <= pi + 1'b1;
            if (take & ~full) fill <= fill + 1'b1;
            if (v[CELLS]) pe <= pe + 1'b1;
        end
    end

    // blocks for taps_fit
    reg [31:0] idx, span;
    reg [15:0] blk, back;
    wire short = (span < (32'd5 << forget));
    assign act_tag  = blk - back;
    assign act_live = ~short & (blk >= back);
    always @(posedge clk)
        if (rst) begin
            idx  <= 32'd0;
            blk  <= 16'd0;
            span <= 32'd0;
            back <= 16'd0;
        end else begin
            if (short) begin
                span <= span + l_blk;
                back <= back + 1'b1;
            end
            if (take) begin
                idx <= (idx == l_blk - 1'b1) ? 32'd0 : idx + 1'b1;
                if (idx == l_blk - 1'b1) blk <= blk + 1'b1;
            end
        end
endmodule

// lattice_cell: S stages one after the other. in = {f, b, e} of the first stage, out behind the last one, 5 S clocks later.
module lattice_cell #(
    parameter S     = 18,
    parameter W     = 20,
    parameter G     = 3,
    parameter ACC_W = 56
) (
    input  wire             clk,
    input  wire             rst,
    input  wire [      4:0] forget,
    input  wire [ACC_W-1:0] load,
    input  wire             in_valid,
    input  wire [  6*W-1:0] in,
    output wire             out_valid,
    output wire [  6*W-1:0] out,
    output reg  [ACC_W-1:0] power,
    output reg              sat
);
    localparam AW = (S > 1) ? $clog2(S) : 1;
    localparam K = 17;    // coefficients: kf, kb with 15 bits behind the point, kd with 14
    localparam P = W - G;    // width into the sums, as the input
    localparam [AW-1:0] LAST = S - 1;

    // five clocks per stage: 0 memories, 1 sums for the products, 2 products, 3 sums, 4 differences. The stage number goes along.
    reg [4:0] go;
    reg [AW-1:0] m0, m1, m2, m3, m4;
    wire signed [W-1:0] nf_re, nf_im, nb_re, nb_im, ne_re, ne_im;
    wire more = go[4] & (m4 != LAST);
    wire en = in_valid | more;
    wire [AW-1:0] m = more ? m4 + 1'b1 : {AW{1'b0}};
    reg signed [W-1:0] f_re, f_im, b_re, b_im, e_re, e_im;
    assign out_valid = go[4] & (m4 == LAST);
    assign out = {nf_re, nf_im, nb_re, nb_im, ne_re, ne_im};

    // memories are not cleared: a stage reads zero until it was written once
    reg [S-1:0] seen, set;
    reg [2*W-1:0] o_mem[0:S-1];
    reg [6*K-1:0] k_mem[0:S-1];
    reg [6*ACC_W-1:0] a_mem[0:S-1];
    reg [2*W-1:0] o;
    reg [6*K-1:0] k;
    always @(posedge clk) begin
        go <= rst ? 5'd0 : {go[3:0], en};
        m0 <= m;
        m1 <= m0;
        m2 <= m1;
        m3 <= m2;
        m4 <= m3;
        if (en) begin
            {f_re, f_im, b_re, b_im, e_re, e_im} <= more ? {nf_re, nf_im, nb_re, nb_im, ne_re, ne_im} : in;
            o <= seen[m] ? o_mem[m] : {(2 * W) {1'b0}};
            k <= set[m] ? k_mem[m] : {(6 * K) {1'b0}};
        end
        if (go[0]) o_mem[m0] <= {b_re, b_im};
    end
    wire signed [W-1:0] o_re = o[W+:W], o_im = o[0+:W];

    // products with the coefficients: kf o, kb f, kd b
    localparam MW = W + K + 1;
    localparam signed [MW:0] H15 = 1 << 14, H14 = 1 << 13;
    wire signed [MW-1:0] tf_re, tf_im, tb_re, tb_im, te_re, te_im;
    lattice_mult #(.A_W(W), .B_W(K)) u_f (.clk(clk), .a_re(o_re), .a_im(o_im), .b_re(k[5*K+:K]), .b_im(k[4*K+:K]), .y_re(tf_re), .y_im(tf_im));
    lattice_mult #(.A_W(W), .B_W(K)) u_b (.clk(clk), .a_re(f_re), .a_im(f_im), .b_re(k[3*K+:K]), .b_im(k[2*K+:K]), .y_re(tb_re), .y_im(tb_im));
    lattice_mult #(.A_W(W), .B_W(K)) u_e (.clk(clk), .a_re(b_re), .a_im(b_im), .b_re(k[K+:K]), .b_im(k[0+:K]), .y_re(te_re), .y_im(te_im));
    reg [6*W-1:0] w0, w1, w2;
    always @(posedge clk) begin
        w0 <= {f_re, f_im, o_re, o_im, e_re, e_im};
        w1 <= w0;
        w2 <= w1;
    end
    // differences, held at the end of the range
    function signed [W:0] less;
        input signed [W-1:0] a;
        input signed [MW-1:0] t;
        reg signed [MW+1:0] y;
        begin
            y = a - t;
            if (y > (1 <<< (W - 1)) - 1) less = {1'b1, 1'b0, {(W - 1) {1'b1}}};
            else if (y < -(1 <<< (W - 1))) less = {1'b1, 1'b1, {(W - 1) {1'b0}}};
            else less = {1'b0, y[W-1:0]};
        end
    endfunction
    reg [6*W-1:0] n;
    reg [5:0] x;
    always @(posedge clk) begin
        {x[5], n[5*W+:W]} <= less(w2[5*W+:W], (tf_re + H15) >>> 15);
        {x[4], n[4*W+:W]} <= less(w2[4*W+:W], (tf_im + H15) >>> 15);
        {x[3], n[3*W+:W]} <= less(w2[3*W+:W], (tb_re + H15) >>> 15);
        {x[2], n[2*W+:W]} <= less(w2[2*W+:W], (tb_im + H15) >>> 15);
        {x[1], n[W+:W]}   <= less(w2[1*W+:W], (te_re + H14) >>> 14);
        {x[0], n[0+:W]}   <= less(w2[0*W+:W], (te_im + H14) >>> 14);
        sat               <= go[4] & (|x);
    end
    assign {nf_re, nf_im, nb_re, nb_im, ne_re, ne_im} = n;

    // the sums: <f o*>, <e b*>, <f f*>, <b b*>
    function signed [P-1:0] cut;
        input signed [W-1:0] a;
        reg signed [W:0] y;
        begin
            y   = (a + (1 <<< (G - 1))) >>> G;
            cut = y;
        end
    endfunction
    wire signed [P-1:0] cf_re = cut(f_re), cf_im = cut(f_im), cb_re = cut(b_re), cb_im = cut(b_im), ce_re = cut(e_re), ce_im = cut(e_im);
    wire signed [P-1:0] co_re = cut(o_re), co_im = cut(o_im);
    wire signed [2*P:0] u[0:3];
    lattice_mult #(.A_W(P), .B_W(P)) u_fo (.clk(clk), .a_re(cf_re), .a_im(cf_im), .b_re(co_re), .b_im(-co_im), .y_re(u[0]), .y_im(u[1]));
    lattice_mult #(.A_W(P), .B_W(P)) u_eb (.clk(clk), .a_re(ce_re), .a_im(ce_im), .b_re(cb_re), .b_im(-cb_im), .y_re(u[2]), .y_im(u[3]));
    reg signed [P-1:0] g[0:3];
    reg signed [2*P-1:0] r[0:3];
    reg signed [2*P:0] ff, bb;
    reg [6*ACC_W-1:0] acc, acc_new;
    wire [6*(2*P+1)-1:0] add = {bb, ff, u[3], u[2], u[1], u[0]};
    integer i;
    reg signed [ACC_W-1:0] old;
    reg signed [2*P:0] one;
    always @(posedge clk) begin
        g[0] <= cf_re;
        g[1] <= cf_im;
        g[2] <= cb_re;
        g[3] <= cb_im;
        for (i = 0; i < 4; i = i + 1) r[i] <= g[i] * g[i];
        ff <= r[0] + r[1];
        bb <= r[2] + r[3];
        acc <= seen[m2] ? a_mem[m2] : {(6 * ACC_W) {1'b0}};
        for (i = 0; i < 6; i = i + 1) begin
            old = acc[i*ACC_W+:ACC_W];
            one = add[i*(2*P+1)+:2*P+1];
            acc_new[i*ACC_W+:ACC_W] <= old - (old >>> forget) + one;
        end
        if (go[4]) a_mem[m4] <= acc_new;
        if (go[4] & (m4 == 0)) power <= acc_new[4*ACC_W+:ACC_W];
        if (rst) seen <= {S{1'b0}};
        else if (go[4]) seen[m4] <= 1'b1;
        if (rst) power <= {ACC_W{1'b0}};
    end

    // one stage after the other: note its sums, six quotients, new coefficients
    localparam DW = ACC_W + 18;
    reg [AW-1:0] q;
    reg [6*ACC_W-1:0] a;
    reg [2:0] part;
    reg busy, start;
    reg [5*K-1:0] done_k;
    reg signed [ACC_W-1:0] num;
    reg [ACC_W-1:0] den;
    wire signed [DW-1:0] top = num;
    wire signed [DW-1:0] quo;
    wire ready;
    always @* begin
        case (part)
            3'd0: num = a[0+:ACC_W];
            3'd1: num = a[ACC_W+:ACC_W];
            3'd2: num = a[0+:ACC_W];
            3'd3: num = -a[ACC_W+:ACC_W];
            3'd4: num = a[2*ACC_W+:ACC_W];
            default: num = a[3*ACC_W+:ACC_W];
        endcase
        den = ((part[2:1] == 2'd1) ? a[4*ACC_W+:ACC_W] : a[5*ACC_W+:ACC_W]) + load;
    end
    div_signed #(.W(DW)) u_div (
        .clk(clk), .rst(rst), .start(start), .num(part[2] ? top <<< 14 : top <<< 15), .den({{(DW - ACC_W) {1'b0}}, den}), .busy(), .done(ready), .quo(quo)
    );
    wire big = (quo[DW-1:K-1] != {(DW - K + 1) {quo[DW-1]}});
    wire [K-1:0] new_k = big ? {quo[DW-1], {(K - 1) {~quo[DW-1]}}} : quo[K-1:0];
    always @(posedge clk) begin
        start <= 1'b0;
        if (rst) begin
            q    <= {AW{1'b0}};
            busy <= 1'b0;
            set  <= {S{1'b0}};
        end else if (!busy) begin
            if (go[4] & (m4 == q)) begin
                a     <= acc_new;
                part  <= 3'd0;
                busy  <= 1'b1;
                start <= 1'b1;
            end
        end else if (ready) begin
            done_k <= {done_k, new_k};
            part   <= part + 1'b1;
            start  <= (part != 3'd5);
            if (part == 3'd5) begin
                k_mem[q] <= {done_k, new_k};
                set[q]   <= 1'b1;
                busy     <= 1'b0;
                q        <= (q == LAST) ? {AW{1'b0}} : q + 1'b1;
            end
        end
    end
endmodule

// lattice_mult: a * b with three multipliers, y three clocks later. The sums of b fit 18 bits if b has 17.
module lattice_mult #(
    parameter A_W = 20,
    parameter B_W = 17
) (
    input  wire                      clk,
    input  wire signed [    A_W-1:0] a_re,
    input  wire signed [    A_W-1:0] a_im,
    input  wire signed [    B_W-1:0] b_re,
    input  wire signed [    B_W-1:0] b_im,
    output reg signed  [A_W+B_W:0]   y_re,
    output reg signed  [A_W+B_W:0]   y_im
);
    reg signed [A_W:0] s;
    reg signed [B_W:0] less, more;
    reg signed [B_W-1:0] b;
    reg signed [A_W-1:0] a, c;
    reg signed [A_W+B_W:0] p, q, r;
    always @(posedge clk) begin
        s    <= a_re + a_im;
        less <= b_im - b_re;
        more <= b_re + b_im;
        b    <= b_re;
        a    <= a_re;
        c    <= a_im;
        p    <= s * b;
        q    <= a * less;
        r    <= c * more;
        y_re <= p - r;
        y_im <= p + q;
    end
endmodule
