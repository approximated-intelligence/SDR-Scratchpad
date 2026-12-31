`default_nettype none
// qr_solver: solves A w = b with Givens rotations. A is the Hermitian Toeplitz matrix of the sums R_xx plus floor on its diagonal, b the
// sums R_xy, see tap_solver, which gives the sums, writes the taps and lends its multiplier and divider for the last step.
//
// Unlike the Levinson recursion it does not need a positive definite matrix: it finds taps for every set of sums, and it does not form
// products of small numbers. A rotation only ever changes the direction of two rows, so rounding errors do not grow.
//
// Row i of [A | b] is turned against the rows 0 .. i of the triangle U until nothing is left of it. For column k one rotation in the
// complex plane makes x[k] real, a second one between U[k] and x moves it into U[k][k]. Both angles are found and applied by
// cordic_unscaled, one column per clock. Then U w = z from the last row to the first.
// No element of U is larger than the norm of a column of A or of b, so that sets the scale of the words first.
// About N**3 / 3 + 20 N**2 + 300 N clocks. Memory: (N + 1) (N + 2) / 2 words of 48 bits.
module qr_solver #(
    parameter N_TAPS = 128,
    parameter NW     = $clog2(N_TAPS)
) (
    input  wire                clk,
    input  wire                rst,
    input  wire                start,
    // word of lag rx_lag and ry_lag one clock after the address, 30 fraction bits
    output wire       [NW-1:0] rx_lag,
    output wire       [NW-1:0] ry_lag,
    input  wire signed [ 31:0] rx_re,
    input  wire signed [ 31:0] rx_im,
    input  wire signed [ 31:0] ry_re,
    input  wire signed [ 31:0] ry_im,
    input  wire        [ 31:0] floor,
    // cmul_serial and div_signed
    output reg                 mul_go,
    output wire                conj_b,
    output wire signed [ 31:0] a_re,
    output wire signed [ 31:0] a_im,
    output wire signed [ 31:0] b_re,
    output wire signed [ 31:0] b_im,
    input  wire                mul_done,
    input  wire signed [ 64:0] p_re,
    input  wire signed [ 64:0] p_im,
    output reg                 div_go,
    output wire signed [ 71:0] num,
    output wire        [ 71:0] den,
    input  wire                div_done,
    input  wire signed [ 71:0] quo,
    // taps with 24 fraction bits, the last one first
    output reg                 w_we,
    output reg        [NW-1:0] w_addr,
    output reg signed [  31:0] w_re,
    output reg signed [  31:0] w_im,
    output reg                 done
);
    localparam W = 24;
    localparam WORDS = (N_TAPS + 1) * (N_TAPS + 2) / 2 - 1;
    localparam UA = $clog2(WORDS);
    localparam [NW:0] N = N_TAPS;
    localparam LAT = 17;  // of cordic_unscaled
    localparam signed [17:0] GAIN = 18'sd39797;  // 2**16 / 1.64676

    localparam [3:0] IDLE = 0, ROW = 1, FLUSH = 2, ANGLE = 3, WAIT_A = 4, TURN = 5, NEXT = 6, BACK = 7, TERM = 8, PRODUCT = 9, DIVIDE = 10, SIZE = 11, SCALE = 12;
    reg [3:0] st;
    reg [1:0] c;
    reg [NW:0] i, j, k;
    reg [UA-1:0] base;  // word of U[k][k]; U[k][j] follows, the last one is z[k]

    // --- row i of [A | b] ---
    wire up = (j > i);
    wire [NW:0] apart = up ? j - i : i - j;
    assign rx_lag = apart[NW-1:0];
    assign ry_lag = (st == SIZE) ? j[NW-1:0] : i[NW-1:0];
    reg [1:0] head;  // the words have 22 - head fraction bits
    reg row_we, row_up, row_b, row_d;
    reg [NW:0] row_j;
    function signed [W-1:0] cut;
        input signed [32:0] v;
        cut = (v + (33'sd128 <<< head)) >>> (4'd8 + head);
    endfunction
    wire signed [32:0] row_re = row_b ? ry_re : rx_re + (row_d ? $signed({1'b0, floor}) : 33'sd0);
    wire signed [32:0] row_im = row_b ? ry_im : row_up ? -rx_im : rx_im;

    // --- x: the row being turned, U ---
    reg [2*W-1:0] x_mem[0:N_TAPS], u_mem[0:WORDS-1], x_q, u_q;
    reg x_go, x_vec;
    reg [NW:0] x_j;
    // first rotation: exp(-j angle of x[k]); what travels along is the column, its word in U, whether U[k] is still empty, and find
    localparam SW = NW + 1 + UA + 2;
    reg a_vld, a_vec;
    reg [SW-1:0] a_note;
    reg [23:0] phi, theta;
    wire a_out, b_out;
    wire signed [W+3:0] ar_re, ar_im;
    wire [23:0] ar_z;
    cordic_unscaled #(.X_W(W), .ZW(24)) u_a (
        .clk(clk), .rst(rst), .in_valid(a_vld), .out_valid(a_out), .in_vec(a_vec), .in_x(x_q[W+:W]), .in_y(x_q[0+:W]),
        .in_phase(a_vec ? 32'd0 : {-phi, 8'd0}), .out_x(ar_re), .out_y(ar_im), .out_z(ar_z)
    );
    function signed [W-1:0] scaled;
        input signed [42:0] p;
        scaled = (p + 43'sd32768) >>> 16;
    endfunction
    wire [SW-1:0] a_end, b_end;
    delay_line #(.W(SW), .D(LAT - 1)) u_na (.clk(clk), .en(1'b1), .d(a_note), .q(a_end));
    reg y_1, y_2;
    reg signed [42:0] py_re, py_im;
    reg signed [W-1:0] y_re, y_im;
    reg [SW-1:0] note_1, note_y;
    wire empty = note_y[1];
    // second rotation: U[k] and x, real and imaginary parts apart. The first word is |x[k]| against U[k][k], both real
    wire signed [W+3:0] br_u, br_x, bi_u, bi_x;
    wire [23:0] b_z;
    wire [31:0] turn_b = note_y[0] ? 32'd0 : {-theta, 8'd0};
    cordic_unscaled #(.X_W(W), .ZW(24)) u_br (
        .clk(clk), .rst(rst), .in_valid(y_2), .out_valid(b_out), .in_vec(note_y[0]), .in_x(empty ? {W{1'b0}} : u_q[W+:W]), .in_y(y_re),
        .in_phase(turn_b), .out_x(br_u), .out_y(br_x), .out_z(b_z)
    );
    cordic_unscaled #(.X_W(W), .ZW(24)) u_bi (
        .clk(clk), .rst(rst), .in_valid(y_2), .out_valid(), .in_vec(1'b0), .in_x(empty ? {W{1'b0}} : u_q[0+:W]), .in_y(y_im),
        .in_phase(turn_b), .out_x(bi_u), .out_y(bi_x), .out_z()
    );
    delay_line #(.W(SW), .D(LAT - 1)) u_nb (.clk(clk), .en(1'b1), .d(note_y), .q(b_end));
    reg o_1, o_2, o_vec, o_vec_1, o_own, o_own_1;
    reg signed [42:0] pu_re, pu_im, px_re, px_im;
    reg [NW:0] o_j, o_j_1;
    reg [UA-1:0] o_adr, o_adr_1;
    reg signed [W-1:0] ou_re, ou_im, ox_re, ox_im;

    // --- U w = z ---
    reg [63:0] w_mem[0:N_TAPS-1], wq;
    reg signed [71:0] acc_re, acc_im;
    reg second;
    wire solving = (st >= BACK && st <= DIVIDE);
    reg [UA-1:0] b_adr;
    wire signed [W-1:0] u_re = u_q[W+:W], u_im = u_q[0+:W];
    wire sizing = (st == SIZE);
    assign conj_b = sizing;
    assign a_re = ~sizing ? u_re : second ? ry_re : rx_re;
    assign a_im = ~sizing ? u_im : second ? ry_im : rx_im;
    assign b_re = ~sizing ? wq[63:32] : second ? ry_re : rx_re;
    assign b_im = ~sizing ? wq[31:0] : second ? ry_im : rx_im;
    assign num  = second ? acc_im : acc_re;
    reg [W-1:0] diag;
    assign den = {{(72 - W) {1'b0}}, diag};
    function signed [31:0] fit;
        input signed [71:0] v;
        fit = (v > 72'sd2147483647) ? 32'sd2147483647 : (v < -72'sd2147483647) ? -32'sd2147483647 : v[31:0];
    endfunction

    wire signed [W-1:0] ou_vec_im = o_vec ? {W{1'b0}} : ou_im;
    reg seen;
    reg [NW:0] next_k;
    always @(posedge clk) begin
        // memories
        x_q <= x_mem[x_j];
        u_q <= u_mem[solving ? b_adr : note_1[2+:UA]];
        wq  <= w_mem[j[NW-1:0]];
        if (row_we) x_mem[row_j] <= {cut(row_re), cut(row_im)};
        else if (o_2) x_mem[o_j] <= {ox_re, ox_im};
        if (o_2) u_mem[o_adr] <= {ou_re, ou_vec_im};
        if (w_we) w_mem[w_addr] <= {w_re, w_im};
    end

    always @(posedge clk) begin
        // the two rotations
        a_vld  <= x_go & ~rst;
        a_vec  <= x_vec;
        a_note <= {x_j, base + (x_j - k), (k == i), x_vec};
        if (a_out & a_end[0]) phi <= ar_z;
        y_1    <= a_out & ~rst;
        py_re  <= $signed(ar_re[W+2:2]) * GAIN;
        py_im  <= $signed(ar_im[W+2:2]) * GAIN;
        y_2    <= y_1 & ~rst;
        y_re   <= scaled(py_re);
        y_im   <= note_1[0] ? {W{1'b0}} : scaled(py_im);
        note_1 <= a_end;
        note_y <= note_1;
        if (b_out & b_end[0]) theta <= b_z;
        o_1    <= b_out & ~rst;
        o_vec_1 <= b_end[0];
        {o_j_1, o_adr_1, o_own_1} <= b_end[SW-1:1];
        pu_re  <= $signed(br_u[W+2:2]) * GAIN;
        pu_im  <= $signed(bi_u[W+2:2]) * GAIN;
        px_re  <= $signed(br_x[W+2:2]) * GAIN;
        px_im  <= $signed(bi_x[W+2:2]) * GAIN;
        o_2    <= o_1 & ~rst;
        o_vec  <= o_vec_1;
        {o_j, o_adr, o_own} <= {o_j_1, o_adr_1, o_own_1};
        ou_re  <= scaled(pu_re);
        ou_im  <= scaled(pu_im);
        ox_re  <= scaled(px_re);
        ox_im  <= scaled(px_im);
    end

    always @(posedge clk) begin
        {x_go, x_vec, mul_go, div_go, w_we, done} <= 6'd0;
        c      <= (c == 2'd3) ? c : c + 1'b1;
        row_we <= (st == ROW);
        row_j  <= j;
        row_up <= up;
        row_b  <= (j == N);
        row_d  <= (j == i);
        if (o_2 & ~o_vec & (o_j == next_k)) seen <= 1'b1;
        case (st)
            // square sums of a column of A, R_xx[l] and its conjugate count, and of b
            SIZE: begin
                if (c == 1) mul_go <= 1'b1;
                if (mul_done) begin
                    c      <= 2'd0;
                    second <= ~second;
                    if (second) begin
                        acc_im <= acc_im + p_re;
                        j      <= j + 1'b1;
                        if (j == N - 1'b1) st <= SCALE;
                    end else acc_re <= acc_re + ((j == 0) ? p_re : p_re <<< 1);
                end
            end
            // the limits are 15 / 16 of the full range
            SCALE: begin
                if (acc_im > acc_re) acc_re <= acc_im;
                head <= (acc_re[71:56] < 16'd60) ? 2'd0 : (acc_re[71:56] < 16'd240) ? 2'd1 : (acc_re[71:56] < 16'd960) ? 2'd2 : 2'd3;
                j    <= 0;
                k    <= 0;
                base <= 0;
                if (c == 1) st <= ROW;
            end
            ROW: begin
                j <= j + 1'b1;
                if (j == N) begin
                    seen <= 1'b1;
                    st   <= ANGLE;
                end
            end
            // x[k] was changed by the rotation before
            ANGLE: if (seen & ~row_we) begin
                x_go  <= 1'b1;
                x_vec <= 1'b1;
                x_j   <= k;
                st    <= WAIT_A;
            end
            WAIT_A: if (a_out & a_end[0]) begin
                j    <= k + 1'b1;
                seen <= 1'b0;
                next_k <= k + 1'b1;
                st   <= TURN;
            end
            TURN: begin
                x_go <= 1'b1;
                x_j  <= j;
                j    <= j + 1'b1;
                if (j == N) st <= NEXT;
            end
            NEXT:
            if (k == i) st <= FLUSH;
            else begin
                k    <= k + 1'b1;
                base <= base + (N + 1'b1 - k);
                st   <= ANGLE;
            end
            FLUSH: if (o_2 & o_own & (o_j == N)) begin
                c <= 2'd0;
                if (i == N - 1'b1) st <= BACK;
                else begin
                    i    <= i + 1'b1;
                    j    <= 0;
                    k    <= 0;
                    base <= 0;
                    st   <= ROW;
                end
            end
            // w[k] = (z[k] - sum of U[k][j] w[j]) / U[k][k]
            BACK: begin
                if (c == 0) b_adr <= base + (N - k);
                if (c == 1) b_adr <= base;
                if (c == 2) begin
                    acc_re <= u_re <<< 24;
                    acc_im <= u_im <<< 24;
                end
                if (c == 3) begin
                    diag   <= (u_re > 0) ? u_re : 1;
                    j      <= k + 1'b1;
                    second <= 1'b0;
                    c      <= 2'd0;
                    div_go <= (k == N - 1'b1);
                    st     <= (k == N - 1'b1) ? DIVIDE : TERM;
                end
            end
            TERM: begin
                if (c == 0) b_adr <= base + (j - k);
                if (c == 2) begin
                    mul_go <= 1'b1;
                    st     <= PRODUCT;
                end
            end
            PRODUCT: if (mul_done) begin
                acc_re <= acc_re - p_re;
                acc_im <= acc_im - p_im;
                c      <= 2'd0;
                j      <= j + 1'b1;
                div_go <= (j == N - 1'b1);
                st     <= (j == N - 1'b1) ? DIVIDE : TERM;
            end
            DIVIDE: if (div_done) begin
                second <= 1'b1;
                if (~second) begin
                    w_re   <= fit(quo);
                    div_go <= 1'b1;
                end else begin
                    w_im   <= fit(quo);
                    w_we   <= 1'b1;
                    w_addr <= k[NW-1:0];
                    c      <= 2'd0;
                    k      <= k - 1'b1;
                    base   <= base - (N + 2'd2 - k);
                    done   <= (k == 0);
                    st     <= (k == 0) ? IDLE : BACK;
                end
            end
            default: begin
                c      <= 2'd0;
                i      <= 0;
                j      <= 0;
                second <= 1'b0;
                acc_re <= 72'd0;
                acc_im <= 72'd0;
                if (start) st <= SIZE;
            end
        endcase
        if (rst) st <= IDLE;
    end
endmodule
