`default_nettype none
// tap_solver: finds the taps w that turn x into d from the sums of one block: sum over k of w[k] R_xx[l-k] = R_xy[l].
//
// method 0: off, somebody else reads the sums and writes the taps. 1: exact solution (Levinson). 2: one gradient step
// (block NLMS) of size 2**step_sh / N_TAPS. forget: the sums are averaged, the newest block counts 2**-forget; 0 uses the newest
// block alone. Method 1 with forget > 0 is a block RLS. sum_new: the average starts again with this set.
// method 3, only with QR = 1: the same equations with Givens rotations, see qr_solver. Slower, but it finds taps for every set of sums, also with
// little or no loading.
// ridge_sh: the power of x is raised by 2**-ridge_sh, that keeps method 1 stable where x has no signal: about
// 8 for 128 taps and 65536 samples, as the sums of a block are not quite those of an endless signal. failed pulses when it was not
// enough; that block gives no taps.
//
// R_xx[l] = sum of x[t] conj(x[t-l]), R_xy[l] = sum of d[t] conj(x[t-l]). Word (sum_sig, sum_lag) has to arrive within three clocks
// after the address. Taps leave with 17 fraction bits after a common shift, the gain word takes the shift back; FIX_SH >= 0 always
// uses this shift (0 to 7).
// Two dividers and LANES multipliers of 32 bits, 1 or 3. Method 1 takes about 8 N**2 + 240 N clocks with one and 2 N**2 + 260 N with three, method 2
// 4 N**2 + 120 N and N**2 + 120 N, with the same taps.
module tap_solver #(
    parameter N_TAPS = 128,
    parameter ACC_W  = 54,
    parameter TAG_W  = 16,
    parameter FIX_SH = -1,
    parameter QR     = 0,
    parameter LANES  = 1,
    parameter NW     = $clog2(N_TAPS)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire        [      1:0] method,
    input  wire        [      3:0] forget,
    input  wire        [      4:0] ridge_sh,
    input  wire        [      3:0] step_sh,
    input  wire                    sum_valid,
    input  wire        [TAG_W-1:0] sum_tag,
    input  wire                    sum_new,
    output reg                     sum_done,
    output reg                     sum_sig,
    output wire        [   NW-1:0] sum_lag,
    input  wire signed [ACC_W-1:0] sum_re,
    input  wire signed [ACC_W-1:0] sum_im,
    input  wire                    load_ready,
    output reg                     coef_we,
    output reg         [     15:0] coef_addr,
    output reg signed  [     17:0] coef_re,
    output reg signed  [     17:0] coef_im,
    output reg                     gain_we,
    output wire signed [     17:0] gain_mult,
    output wire        [      4:0] gain_sh,
    output reg                     commit,
    output reg         [TAG_W-1:0] commit_tag,
    output wire                    busy,
    output reg                     failed
);
    // sums: 30 fraction bits, 1.0 is above the largest one. Taps and predictor: 24 fraction bits, 8 before the point.
    localparam W = 32;
    localparam AW = 72;
    localparam [4:0] IDLE = 0, READ = 1, SCALE = 2, NORM = 3, FIRST = 4, PRED = 5, REFLECT = 6, TURN = 7, POWER = 9,
        ERROR = 10, REST = 11, WEIGHT = 12, STEP = 13, GRAD = 14, MOVE = 15, COPY = 16, SIZE = 17, LOAD = 18, FINISH = 19, ROTATE = 20, LAST_TAP = 21;
    localparam [NW:0] LAST = N_TAPS - 1;
    localparam signed [AW-1:0] TOP = 72'sd2147483647, HALF = 72'sd8388608, ONE24 = 72'sd16777215;

    reg [4:0] st;
    reg [3:0] c;  // clock within the step
    reg [NW:0] m, j;
    assign busy    = (st != IDLE);
    assign sum_lag = j[NW-1:0];

    function signed [W-1:0] fit;
        input signed [AW-1:0] v;
        fit = (v > TOP) ? TOP[W-1:0] : (v < -TOP) ? -TOP[W-1:0] : v[W-1:0];
    endfunction
    function signed [W-1:0] round24;
        input signed [AW-1:0] v;
        round24 = fit((v + HALF) >>> 24);
    endfunction

    // memories: the averaged sums, the same in 32 bits, the predictor (new taps for method 2), the taps
    reg [2*ACC_W-1:0] avg[0:(2<<NW)-1];
    reg [2*W-1:0] rx[0:N_TAPS-1], ry[0:N_TAPS-1], taps[0:N_TAPS-1];
    // the predictor of the next order is written to the other half while this one is read, at two places at once
    reg [2*W-1:0] pred[0:(2<<NW)-1], pred_b[0:(2<<NW)-1];
    reg half, wr_half;
    integer i;
    initial for (i = 0; i < N_TAPS; i = i + 1) taps[i] = {(2 * W) {1'b0}};
    reg [2*ACC_W-1:0] avg_q;
    reg signed [W-1:0] rx_re, rx_im, ry_re, ry_im, pred_re, pred_im, far_re, far_im, taps_re, taps_im;
    wire up = (j > m);
    wire [NW:0] back = m - j;
    wire [NW:0] apart = up ? j - m : back;
    wire [NW-1:0] taps_ra = (st == MOVE) ? m[NW-1:0] : j[NW-1:0];
    reg pred_we, taps_we;
    // method 3 takes over the addresses of the sums, the multiplier and the divider
    wire qr = (QR != 0) & (st == ROTATE);
    wire [NW-1:0] q_rx, q_ry;
    reg [NW-1:0] wa;
    reg signed [W-1:0] w_re, w_im;

    wire signed [ACC_W-1:0] old_re = avg_q[ACC_W+:ACC_W], old_im = avg_q[0+:ACC_W];
    reg have_avg;
    reg signed [ACC_W:0] diff_re, diff_im;
    wire fresh = ~have_avg | (forget == 0);
    wire signed [ACC_W-1:0] avg_re = fresh ? sum_re : old_re + diff_re, avg_im = fresh ? sum_im : old_im + diff_im;
    reg [5:0] shift;
    wire signed [ACC_W-1:0] n_re = old_re >>> shift, n_im = old_im >>> shift;
    always @(posedge clk) begin
        avg_q              <= avg[{sum_sig, j[NW-1:0]}];
        {rx_re, rx_im}     <= rx[qr ? q_rx : apart[NW-1:0]];
        {ry_re, ry_im}     <= ry[qr ? q_ry : m[NW-1:0]];
        {pred_re, pred_im} <= pred[{half, j[NW-1:0]}];
        {far_re, far_im}   <= pred_b[{half, back[NW-1:0]}];
        {taps_re, taps_im} <= taps[taps_ra];
        diff_re            <= (sum_re - old_re) >>> forget;
        diff_im            <= (sum_im - old_im) >>> forget;
        if (st == READ && c == 4) avg[{sum_sig, j[NW-1:0]}] <= {avg_re, avg_im};
        if (st == NORM && c == 2 && !sum_sig) rx[j[NW-1:0]] <= {fit(n_re), fit(n_im)};
        if (st == NORM && c == 2 && sum_sig) ry[j[NW-1:0]] <= {fit(n_re), fit(n_im)};
        if (pred_we) pred[{wr_half, wa}] <= {w_re, w_im};
        if (pred_we) pred_b[{wr_half, wa}] <= {w_re, w_im};
        if (taps_we) taps[wa] <= {w_re, w_im};
    end

    reg mul_go, conj_b;
    reg signed [W-1:0] a_re, a_im, b_re, b_im;
    wire mul_done;
    wire signed [2*W:0] p_re, p_im;
    wire q_mul, q_conj, q_div, q_we, q_done;
    wire signed [W-1:0] qa_re, qa_im, qb_re, qb_im, qw_re, qw_im;
    wire signed [AW-1:0] q_num;
    wire [AW-1:0] q_den;
    wire [NW-1:0] q_wa;
    // sums and updates run through the multiplier one behind the other: address, memory, factors, LAT clocks, result
    localparam LAT = 8, GAP = (LANES == 1) ? 4 : 1;
    reg run, v1, up1, last1;
    reg [1:0] pace;
    reg [NW:0] j_end, j1;
    wire issue = run & (pace == 2'd0);
    reg [NW:0] go_tag;
    reg [2*W-1:0] go_x;
    reg [NW:0] tag[0:LAT-1];
    reg [2*W-1:0] wait_x[0:LAT-1];
    integer t;
    always @(posedge clk) begin
        for (t = 1; t < LAT; t = t + 1) begin
            tag[t]    <= tag[t-1];
            wait_x[t] <= wait_x[t-1];
        end
        tag[0]    <= go_tag;
        wait_x[0] <= go_x;
    end
    // the result that is there with mul_done: its j, whether it is the last one, the word it is added to
    wire end_of = tag[LAT-1][NW];
    wire [NW-1:0] at_j = tag[LAT-1][NW-1:0];
    wire signed [W-1:0] x_re = wait_x[LAT-1][W+:W], x_im = wait_x[LAT-1][0+:W];
    cmul_stream #(.W(W), .LANES(LANES), .LAT(LAT)) u_mul (
        .clk(clk), .start(mul_go | q_mul), .conj_b(qr ? q_conj : conj_b), .a_re(qr ? qa_re : a_re), .a_im(qr ? qa_im : a_im),
        .b_re(qr ? qb_re : b_re), .b_im(qr ? qb_im : b_im), .done(mul_done),
        .y_re(p_re), .y_im(p_im)
    );
    reg div_go;
    reg signed [AW-1:0] num, num_im, acc_re, acc_im;
    reg [W-1:0] err, power, floor;
    wire div_done;
    wire signed [AW-1:0] quo, quo_im;
    reg [1:0] method_q;
    wire [AW-1:0] den = (method_q == 2'd1) ? err : {power, {NW{1'b0}}} >> step_sh;
    div_signed #(.W(AW)) u_div (
        .clk(clk), .rst(rst), .start(div_go | q_div), .num(qr ? q_num : num), .den(qr ? q_den : den), .busy(), .done(div_done), .quo(quo)
    );
    // real and imaginary part at the same time
    div_signed #(.W(AW)) u_div_im (
        .clk(clk), .rst(rst), .start(div_go), .num(num_im), .den(den), .busy(), .done(), .quo(quo_im)
    );
    reg q_go;
    generate
        if (QR != 0) begin : rotations
            qr_solver #(.N_TAPS(N_TAPS)) u_qr (
                .clk(clk), .rst(rst), .start(q_go), .rx_lag(q_rx), .ry_lag(q_ry), .rx_re(rx_re), .rx_im(rx_im), .ry_re(ry_re), .ry_im(ry_im),
                .floor(floor), .mul_go(q_mul), .conj_b(q_conj), .a_re(qa_re), .a_im(qa_im), .b_re(qb_re), .b_im(qb_im), .mul_done(mul_done),
                .p_re(p_re), .p_im(p_im), .div_go(q_div), .num(q_num), .den(q_den), .div_done(div_done), .quo(quo), .w_we(q_we), .w_addr(q_wa),
                .w_re(qw_re), .w_im(qw_im), .done(q_done)
            );
        end else begin : no_rotations
            assign {q_rx, q_ry, q_mul, q_conj, q_div, q_we, q_done, q_wa} = 0;
            assign {qa_re, qa_im, qb_re, qb_im, qw_re, qw_im, q_num, q_den} = 0;
        end
    endgenerate
    reg signed [W-1:0] k_re, k_im;
    wire signed [AW-1:0] rx54_re = $signed({{(AW - W) {rx_re[W-1]}}, rx_re}) <<< 24;
    wire signed [AW-1:0] rx54_im = $signed({{(AW - W) {rx_im[W-1]}}, rx_im}) <<< 24;
    wire signed [AW-1:0] ry54_re = $signed({{(AW - W) {ry_re[W-1]}}, ry_re}) <<< 24;
    wire signed [AW-1:0] ry54_im = $signed({{(AW - W) {ry_im[W-1]}}, ry_im}) <<< 24;
    function signed [W-1:0] one24;
        input signed [AW-1:0] v;
        one24 = (v > ONE24) ? ONE24[W-1:0] : (v < -ONE24) ? -ONE24[W-1:0] : v[W-1:0];
    endfunction

    reg [5:0] msb;
    reg [ACC_W-1:0] p0;  // every bit that any sum uses
    always @* begin
        msb = 6'd0;
        for (i = 0; i < ACC_W; i = i + 1) if (p0[i]) msb = i;
    end

    // common shift of the taps
    reg [W-1:0] bits;
    reg [2:0] big;
    wire [4:0] out_sh = 5'd7 + big;
    wire signed [W:0] r_re = (taps_re + $signed((33'd1 << out_sh) >> 1)) >>> out_sh;
    wire signed [W:0] r_im = (taps_im + $signed((33'd1 << out_sh) >> 1)) >>> out_sh;
    function signed [17:0] clip;
        input signed [W:0] v;
        clip = (v > 131071) ? 18'sd131071 : (v < -131071) ? -18'sd131071 : v[17:0];
    endfunction
    assign gain_mult = 18'sd65536;
    assign gain_sh   = 5'd16 - big;

    always @(posedge clk) begin
        {sum_done, coef_we, gain_we, commit, pred_we, taps_we, mul_go, div_go} <= 8'd0;
        q_go   <= 1'b0;
        failed <= 1'b0;
        c <= (c == 4'd15) ? c : c + 1'b1;
        // the stream of products of the states PRED, REST, GRAD, TURN and STEP
        pace  <= (!run || pace == GAP - 1) ? 2'd0 : pace + 1'b1;
        v1    <= issue;
        j1    <= j;
        up1   <= up;
        last1 <= (j == j_end);
        if (issue) begin
            j <= j + 1'b1;
            if (j == j_end) run <= 1'b0;
        end
        if (v1) begin
            {a_re, a_im} <= (st == PRED) ? {pred_re, pred_im} : (st == TURN || st == STEP) ? {k_re, k_im} : {taps_re, taps_im};
            {b_re, b_im} <= (st == TURN || st == STEP) ? {far_re, far_im} : {rx_re, rx_im};
            conj_b       <= (st == TURN || st == STEP) | up1;
            go_x         <= (st == TURN) ? {pred_re, pred_im} : {taps_re, taps_im};
            go_tag       <= {last1, j1[NW-1:0]};
            mul_go       <= 1'b1;
        end
        if (rst) begin
            run      <= 1'b0;
            v1       <= 1'b0;
            half     <= 1'b0;
            st       <= IDLE;
            have_avg <= 1'b0;
        end else
            case (st)
                IDLE: begin
                    c        <= 4'd0;
                    j        <= 0;
                    m        <= 0;
                    sum_sig  <= 1'b0;
                    method_q <= method;
                    if (method == 2'd0) have_avg <= 1'b0;
                    else if (sum_valid & ~sum_done) begin
                        commit_tag <= sum_tag;
                        st         <= READ;
                        if (sum_new) have_avg <= 1'b0;
                    end
                end
                READ: if (c == 4) begin
                    c <= 4'd0;
                    j <= j + 1'b1;
                    p0 <= ((j == 0 && !sum_sig) ? {ACC_W{1'b0}} : p0) | (avg_re ^ {ACC_W{avg_re[ACC_W-1]}}) | (avg_im ^ {ACC_W{avg_im[ACC_W-1]}});
                    if (j == LAST) begin
                        j       <= 0;
                        sum_sig <= ~sum_sig;
                        if (sum_sig) begin
                            sum_done <= 1'b1;
                            have_avg <= 1'b1;
                            st       <= SCALE;
                        end
                    end
                end
                SCALE: begin
                    c     <= 4'd0;
                    shift <= (msb > 6'd29) ? msb - 6'd29 : 6'd0;
                    st    <= NORM;
                end
                NORM: if (c == 2) begin
                    c <= 4'd0;
                    j <= j + 1'b1;
                    if (j == 0 && !sum_sig) begin
                        power <= fit(n_re) + 1'b1;
                        floor <= (fit(n_re) >> ridge_sh) + 1'b1;
                    end
                    if (j == LAST) begin
                        j       <= 0;
                        sum_sig <= ~sum_sig;
                        if (sum_sig) begin
                            err    <= power + floor;
                            acc_re <= {AW{1'b0}};
                            acc_im <= {AW{1'b0}};
                            q_go   <= (method_q == 2'd3);
                            st     <= (method_q == 2'd3) ? ROTATE : (method_q == 2'd1) ? FIRST : GRAD;
                            run    <= (method_q == 2'd2);
                            j_end  <= LAST;
                        end
                    end
                end
                FIRST: if (c == 1) begin
                    acc_re <= ry54_re;
                    acc_im <= ry54_im;
                    c      <= 4'd0;
                    st     <= WEIGHT;
                end
                ROTATE: begin
                    c <= 4'd0;
                    j <= 0;
                    if (q_we) begin
                        taps_we      <= 1'b1;
                        wa           <= q_wa;
                        {w_re, w_im} <= {qw_re, qw_im};
                    end
                    if (q_done) begin
                        bits <= {W{1'b0}};
                        st   <= (QR != 0) ? SIZE : IDLE;
                    end
                    if (QR == 0) st <= IDLE;
                end
                // PRED: acc = rx[m] + sum pred[j] rx[m-j], j = 1 .. m-1. REST: acc = ry[m] - sum taps[j] rx[m-j], j = 0 .. m-1.
                // GRAD: the same over all taps
                PRED, REST, GRAD: begin
                    if (mul_done) begin
                        acc_re <= (st == PRED) ? acc_re + p_re : acc_re - p_re;
                        acc_im <= (st == PRED) ? acc_im + p_im : acc_im - p_im;
                    end
                    if ((mul_done & end_of) || (st == PRED && m == 1)) begin
                        c  <= 4'd0;
                        j  <= 0;
                        st <= (st == PRED) ? REFLECT : WEIGHT;
                    end
                end
                // k = -(rx[m] + acc) / err
                REFLECT: begin
                    if (c == 1) begin
                        num    <= -(acc_re + rx54_re);
                        num_im <= -(acc_im + rx54_im);
                        div_go <= 1'b1;
                    end
                    if (div_done) begin
                        k_re  <= one24(quo);
                        k_im  <= one24(quo_im);
                        j     <= 1;
                        j_end <= m - 1'b1;
                        run   <= (m != 1);
                        c     <= 4'd0;
                        st    <= (m == 1) ? POWER : TURN;
                    end
                end
                // pred[j] += k conj(pred[m-j]), j = 1 .. m-1
                TURN: if (mul_done) begin
                    pred_we <= 1'b1;
                    wr_half <= ~half;
                    wa      <= at_j;
                    w_re    <= fit(x_re + ((p_re + HALF) >>> 24));
                    w_im    <= fit(x_im + ((p_im + HALF) >>> 24));
                    if (end_of) begin
                        c  <= 4'd0;
                        st <= POWER;
                    end
                end
                // err = err (1 - |k|**2)
                POWER: begin
                    if (c == 0) begin
                        pred_we      <= 1'b1;
                        wr_half      <= ~half;
                        wa           <= m[NW-1:0];
                        {w_re, w_im} <= {k_re, k_im};
                        {a_re, a_im} <= {k_re, k_im};
                        {b_re, b_im} <= {k_re, k_im};
                        conj_b       <= 1'b1;
                        mul_go       <= 1'b1;
                    end
                    if (mul_done && p_re >= $signed(65'd1 << 48) - $signed(65'd1 << 34)) begin
                        failed <= 1'b1;
                        st     <= IDLE;
                    end else if (mul_done) begin
                        {a_re, a_im} <= {err, 32'd0};
                        {b_re, b_im} <= {32'sd1073741824 - p_re[49:18], 32'd0};
                        mul_go       <= 1'b1;
                        half         <= ~half;
                        st           <= ERROR;
                    end
                end
                ERROR: if (mul_done) begin
                    err    <= (p_re >>> 30 > $signed({1'b0, floor})) ? p_re[30+:W] : floor;
                    acc_re <= ry54_re;
                    acc_im <= ry54_im;
                    j      <= 0;
                    j_end  <= m - 1'b1;
                    run    <= 1'b1;
                    c      <= 4'd0;
                    st     <= REST;
                end
                // the new weight, or the step of method 2: acc / den
                WEIGHT: begin
                    if (c == 0) begin
                        num    <= (method_q == 2'd1) ? acc_re : acc_re + ry54_re;
                        num_im <= (method_q == 2'd1) ? acc_im : acc_im + ry54_im;
                        div_go <= 1'b1;
                    end
                    if (div_done) begin
                        k_re <= fit(quo);
                        k_im <= fit(quo_im);
                        j    <= 0;
                        c    <= 4'd0;
                        j_end <= m - 1'b1;
                        run   <= (method_q != 2'd2) && (m != 0);
                        st    <= (method_q == 2'd2) ? MOVE : (m == 0) ? LAST_TAP : STEP;
                    end
                end
                // taps[j] += q conj(pred[m-j]), j = 0 .. m-1, and the new one
                STEP: if (mul_done) begin
                    taps_we <= 1'b1;
                    wa      <= at_j;
                    w_re    <= fit(x_re + ((p_re + HALF) >>> 24));
                    w_im    <= fit(x_im + ((p_im + HALF) >>> 24));
                    if (end_of) st <= LAST_TAP;
                end
                LAST_TAP: begin
                    taps_we      <= 1'b1;
                    wa           <= m[NW-1:0];
                    {w_re, w_im} <= {k_re, k_im};
                    c            <= 4'd0;
                    j            <= (m == LAST) ? 0 : 1;
                    j_end        <= m;
                    run          <= (m != LAST) && (m != 0);
                    m            <= m + 1'b1;
                    acc_re       <= {AW{1'b0}};
                    acc_im       <= {AW{1'b0}};
                    bits         <= {W{1'b0}};
                    st           <= (m == LAST) ? SIZE : PRED;
                end
                // method 2 keeps its new taps apart until all of them are known
                MOVE: if (c == 1) begin
                    pred_we <= 1'b1;
                    wr_half <= ~half;
                    wa      <= m[NW-1:0];
                    w_re    <= fit(taps_re + $signed({{8{k_re[W-1]}}, k_re}));
                    w_im    <= fit(taps_im + $signed({{8{k_im[W-1]}}, k_im}));
                    acc_re  <= {AW{1'b0}};
                    acc_im  <= {AW{1'b0}};
                    c       <= 4'd0;
                    m       <= m + 1'b1;
                    bits    <= {W{1'b0}};
                    st      <= (m == LAST) ? COPY : GRAD;
                    run     <= (m != LAST);
                    j_end   <= LAST;
                    if (m == LAST) half <= ~half;
                end
                COPY: if (c == 2) begin
                    taps_we      <= 1'b1;
                    wa           <= j[NW-1:0];
                    {w_re, w_im} <= {pred_re, pred_im};
                    c            <= 4'd0;
                    j            <= (j == LAST) ? 0 : j + 1'b1;
                    if (j == LAST) st <= SIZE;
                end
                SIZE: if (c == 2) begin
                    bits <= bits | (taps_re ^ {W{taps_re[W-1]}}) | (taps_im ^ {W{taps_im[W-1]}});
                    c    <= 4'd0;
                    j    <= (j == LAST) ? 0 : j + 1'b1;
                    if (j == LAST) st <= LOAD;
                end
                LOAD: begin
                    if (c <= 1) begin
                        big <= (FIX_SH >= 0) ? FIX_SH : bits[30] ? 3'd7 : bits[29] ? 3'd6 : bits[28] ? 3'd5 : bits[27] ? 3'd4 :
                               bits[26] ? 3'd3 : bits[25] ? 3'd2 : bits[24] ? 3'd1 : 3'd0;
                    end
                    if (!load_ready && j == 0) c <= 4'd0;
                    else if (c == 3) begin
                        coef_we   <= 1'b1;
                        gain_we   <= (j == 0);
                        coef_addr <= j;
                        coef_re   <= clip(r_re);
                        coef_im   <= clip(r_im);
                        c         <= 4'd1;
                        j         <= j + 1'b1;
                        if (j == LAST) begin
                            c  <= 4'd0;
                            st <= FINISH;
                        end
                    end
                end
                default: if (c == 1) begin
                    commit <= 1'b1;
                    st     <= IDLE;
                end
            endcase
    end
endmodule

// cmul_stream: complex product a * b, or a * conj(b) with conj_b, done LAT clocks after start. LANES 1: one multiplier, a new start every 4 clocks at most, the
// factors have to stay that long. LANES 3: three multipliers of one bit more, a new start every clock.
module cmul_stream #(
    parameter W     = 32,
    parameter LANES = 1,
    parameter LAT   = 8
) (
    input  wire                clk,
    input  wire                start,
    input  wire                conj_b,
    input  wire signed [W-1:0] a_re,
    input  wire signed [W-1:0] a_im,
    input  wire signed [W-1:0] b_re,
    input  wire signed [W-1:0] b_im,
    output wire                done,
    output reg signed  [2*W:0] y_re,
    output reg signed  [2*W:0] y_im
);
    reg [LAT-1:0] at;
    initial at = {LAT{1'b0}};
    assign done = at[LAT-1];
    always @(posedge clk) at <= {at[LAT-2:0], start};
    generate
        if (LANES == 1) begin : serial
            wire [1:0] n = at[0] ? 2'd1 : at[1] ? 2'd2 : at[2] ? 2'd3 : 2'd0;
            reg signed [W-1:0] fa, fb;
            reg signed [2*W-1:0] p, p_q;
            wire signed [2*W:0] px = p_q;
            reg signed [2*W:0] s_re, s_im;
            reg other;
            always @(posedge clk) begin
                // re re, im im, re im, im re
                fa  <= n[0] ? a_im : a_re;
                fb  <= (n == 2'd1 || n == 2'd2) ? b_im : b_re;
                if (at[2]) other <= conj_b;
                p   <= fa * fb;
                p_q <= p;
                if (at[2]) s_re <= px;
                if (at[3]) s_re <= other ? s_re + px : s_re - px;
                if (at[4]) s_im <= other ? -px : px;
                if (at[5]) s_im <= s_im + px;
                if (at[LAT-2]) {y_re, y_im} <= {s_re, s_im};
            end
        end else begin : wide
            // re = b_re (a_re + a_im) - a_im (b_re + b_im), im = b_re (a_re + a_im) + a_re (b_im - b_re)
            wire signed [W:0] bi = conj_b ? -b_im : b_im;
            reg signed [W:0] sum_a, bq, ar, ai;
            reg signed [W+1:0] more, less;
            reg signed [2*W+2:0] p, q, r, p1, q1, r1, p2, q2, r2;
            reg signed [2*W+2:0] p3, q3, r3, p4, q4, r4, p5, q5, r5;
            always @(posedge clk) begin
                sum_a <= a_re + a_im;
                bq    <= b_re;
                ar    <= a_re;
                ai    <= a_im;
                more  <= b_re + bi;
                less  <= bi - b_re;
                p     <= sum_a * bq;
                q     <= ai * more;
                r     <= ar * less;
                {p1, q1, r1} <= {p, q, r};
                {p2, q2, r2} <= {p1, q1, r1};
                {p3, q3, r3} <= {p2, q2, r2};
                {p4, q4, r4} <= {p3, q3, r3};
                {p5, q5, r5} <= {p4, q4, r4};
                if (at[LAT-2]) begin
                    y_re <= p5 - q5;
                    y_im <= p5 + r5;
                end
            end
        end
    endgenerate
endmodule
