`default_nettype none
// gf64_ra_decoder: message-passing decoder for a repeat-accumulate code over GF(64), such as the (65, 15) code of Q65.
//
// The code: check symbol j = check symbol j - 1 + alpha**log[j] * x[idx[j]] for j = 0 .. N_CHK - 1, starting from zero, and a last step
// N_CHK that comes back to zero. x are the N_MSG message symbols. The table (idx, log) of the N_CHK + 1 steps is written with tab_*.
// Input: for each symbol and each of the 64 values a likelihood of 16 bits, not a logarithm; only the ratios within a symbol count.
// Symbols 0 .. N_MSG - 1 are the message, then come the checks. Message symbols from N_SENT on were not sent, their input is not read.
// Exact sum-product on the chain with Walsh-Hadamard transforms. valid = 1: all hard decisions together are a code word. The CRC in the
// message is for the reader to check. About 260000 clocks per iteration.
// The transform is outside (fht_engine, LOG2_N = 6, IN_W = 18), so that others can use it while this decoder rests.
module gf64_ra_decoder #(
    parameter N_MSG  = 15,
    parameter N_SENT = 13,
    parameter N_CHK  = 50
) (
    input  wire               clk,
    input  wire               rst,
    input  wire               tab_we,
    input  wire        [ 5:0] tab_addr,
    input  wire        [ 9:0] tab_data,
    input  wire               in_we,
    input  wire        [12:0] in_addr,
    input  wire        [15:0] in_data,
    input  wire               start,
    input  wire        [ 5:0] max_iter,
    output wire               busy,
    output reg                done,
    output reg                valid,
    output reg         [ 5:0] iterations,
    input  wire        [ 3:0] out_addr,
    output wire        [ 5:0] out_data,
    output reg                fht_we,
    output reg         [ 5:0] fht_in_addr,
    output reg signed  [17:0] fht_in,
    output reg                fht_start,
    input  wire               fht_done,
    output wire        [ 5:0] fht_out_addr,
    input  wire signed [23:0] fht_out
);
    localparam [5:0] LAST = N_CHK;

    // idx[9:6] log[5:0]
    reg [9:0] code[0:63];
    always @(posedge clk) if (tab_we & ~busy) code[tab_addr] <= tab_data;

    // --- a program of steps; most of them handle one vector of 64 values ---
    localparam [4:0] S_IDLE = 0, S_POWER = 1, S_B_LOAD = 2, S_B_CHAN = 3, S_B_FEED = 4, S_B_WAIT = 5, S_B_KEEP = 6, S_A_LOAD = 7,
        S_A_CHAN = 8, S_A_FEED = 9, S_A_WAIT = 10, S_A_KEEP = 11, S_E_MUL = 12, S_E_WAIT = 13, S_E_GET = 14, S_E_SAVE = 15, S_X_LOAD = 16,
        S_X_SCAN = 17, S_X_MUL = 18, S_X_FEED = 19, S_X_WAIT = 20, S_X_KEEP = 21, S_P_MUL = 22, S_P_WAIT = 23, S_P_GET = 24,
        S_P_SAVE = 25, S_D_BACK = 26, S_D_CHAN = 27, S_NEXT = 28, S_CHECK = 29, S_END = 30;
    reg [4:0] st;
    reg forward, deciding;
    reg [5:0] j, scan;
    reg [3:0] sym;
    reg [5:0] pw, pw_n;
    reg [LAST:0] e_ok;
    reg [5:0] hx[0:15], hp[0:63];
    reg [5:0] acc;
    reg good;
    wire [9:0] step = code[j];
    wire [9:0] seen = code[scan];
    assign busy     = (st != S_IDLE);
    assign out_data = hx[out_addr];

    // --- one pass: address n, data one clock later, product two clocks after that ---
    reg [6:0] n;
    reg run1, run2, run3;
    reg [5:0] n1, n2, n3;
    wire pass = (st == S_B_LOAD || st == S_B_CHAN || st == S_B_FEED || st == S_B_KEEP || st == S_A_LOAD || st == S_A_CHAN ||
        st == S_A_FEED || st == S_A_KEEP || st == S_E_MUL || st == S_E_GET || st == S_E_SAVE || st == S_X_LOAD || st == S_X_MUL ||
        st == S_X_FEED || st == S_X_KEEP || st == S_P_MUL || st == S_P_GET || st == S_P_SAVE || st == S_D_BACK || st == S_D_CHAN);
    wire run0 = pass & ~n[6];
    wire pass_end = pass & n[6] & ~run1 & ~run2 & ~run3;

    // memories: channel, message to the message symbols, message from the right, message from the left
    wire [6:0] ch_sym = (st == S_X_LOAD) ? {3'd0, sym} : (st == S_A_CHAN) ? N_MSG - 1 + j : N_MSG + j;
    wire [15:0] ch_q, e_q, b_q;
    reg [15:0] f_mem[0:63], f_q;
    wire [15:0] w_norm;
    wire save = run1 & (st == S_E_SAVE | st == S_P_SAVE);
    ram_sdp #(.W(16), .DEPTH(8192)) u_ch (
        .clk(clk), .we(in_we & ~busy), .waddr(in_addr), .wdata(in_data), .re(1'b1), .raddr({ch_sym, n[5:0]}), .rdata(ch_q)
    );
    ram_sdp #(.W(16), .DEPTH(4096)) u_e (
        .clk(clk), .we(save & (st == S_E_SAVE)), .waddr({j, n1}), .wdata(w_norm), .re(1'b1), .raddr({scan, n[5:0]}), .rdata(e_q)
    );
    ram_sdp #(.W(16), .DEPTH(4096)) u_b (
        .clk(clk), .we(save & (st == S_P_SAVE) & ~forward), .waddr({j - 6'd1, n1}), .wdata(w_norm), .re(1'b1), .raddr({j, n[5:0]}),
        .rdata(b_q)
    );
    always @(posedge clk) begin
        if (save & (st == S_P_SAVE) & forward) f_mem[n1] <= w_norm;
        f_q <= f_mem[n[5:0]];
    end

    // working vector, scaled to 16 bits when it is read; nothing is impossible
    reg [31:0] w_mem[0:63], w_q;
    reg [31:0] any, w_any;
    reg [4:0] lift, lift_n;
    integer i;
    always @* begin
        lift_n = 5'd0;
        for (i = 0; i < 32; i = i + 1) if (any[i]) lift_n = 31 - i;
    end
    wire [31:0] w_up = w_q << lift;
    assign w_norm = (w_up[31:16] == 16'd0) ? 16'd1 : w_up[31:16];

    // places are multiplied by alpha**log on the way to and from the chain
    wire turned = (st == S_X_FEED) | (st == S_E_GET);
    wire [7:0] place;
    gf_mul u_place (.gf64(1'b1), .a({2'b00, n[5:0]}), .b(turned ? {2'b00, pw} : 8'd1), .p(place));
    reg [5:0] place1;
    assign fht_out_addr = (st == S_E_GET) ? place[5:0] : n[5:0];
    reg signed [23:0] h_q;

    // two transforms, scaled so that their largest value, the one at 0, has 17 bits
    reg signed [17:0] ta[0:63], tb[0:63], ta_q, tb_q;
    reg [2:0] down, down_n;
    integer m;
    always @* begin
        down_n = 3'd0;
        for (m = 17; m < 23; m = m + 1) if (fht_out[m]) down_n = m - 16;
    end
    wire signed [23:0] h_dn = h_q >>> down;

    wire by_t = (st == S_E_MUL) | (st == S_P_MUL);
    reg signed [17:0] fa, fb;
    reg signed [35:0] p;
    wire [15:0] other = (st == S_X_MUL) ? e_q : (st == S_D_BACK) ? b_q : ch_q;
    reg [31:0] w_new;
    reg w_put;
    reg [5:0] w_at;
    reg [31:0] top;
    reg [5:0] best;
    always @* begin
        w_put = 1'b0;
        w_at  = n1;
        w_new = 32'd0;
        case (st)
            S_B_LOAD: {w_put, w_new} = {run1, (j == LAST) ? {(n1 == 0), 31'd0} : {b_q, 16'd0}};
            S_A_LOAD: {w_put, w_new} = {run1, (j == 0) ? {(n1 == 0), 31'd0} : {f_q, 16'd0}};
            S_X_LOAD: {w_put, w_new} = {run1, (sym >= N_SENT) ? 32'h80000000 : {ch_q, 16'd0}};
            S_E_GET, S_P_GET: {w_put, w_new} = {run1, h_q[23] ? 32'd0 : {h_q[22:0], 9'd0}};
            S_B_CHAN, S_A_CHAN, S_X_MUL, S_D_BACK, S_D_CHAN: {w_put, w_new, w_at} = {run3, p[31:0], n3};
            default: ;
        endcase
    end

    always @(posedge clk) begin
        n1     <= n[5:0];
        n2     <= n1;
        n3     <= n2;
        place1 <= place[5:0];
        w_q    <= w_mem[n[5:0]];
        h_q    <= fht_out;
        ta_q   <= ta[n[5:0]];
        tb_q   <= tb[n[5:0]];
        // the scale belongs to the vector of the pass before
        if (n == 0 && !run1) begin
            lift <= lift_n;
            down <= down_n;
        end
        fa <= by_t ? ta_q : {2'b00, w_norm};
        fb <= by_t ? tb_q : {2'b00, other};
        p  <= fa * fb;
        if (w_put) w_mem[w_at] <= w_new;
        if (pass_end) begin
            // passes that do not write leave the vector and its scale
            if (|w_any) any <= w_any;
        end
        if (w_put) begin
            if (w_new > top || w_at == 0) begin
                top  <= w_new;
                best <= w_at;
            end
        end
        if (run1 & (st == S_A_KEEP | (st == S_B_KEEP & ~forward))) ta[n1] <= h_dn[17:0];
        if (run1 & (st == S_X_KEEP | (st == S_B_KEEP & forward))) tb[n1] <= h_dn[17:0];
        // to the transform
        fht_we      <= (run1 & (st == S_A_FEED | st == S_B_FEED | st == S_X_FEED)) | (run3 & by_t);
        fht_in_addr <= by_t ? n3 : place1;
        fht_in      <= by_t ? p[34:17] : {2'b00, w_norm};
    end
    always @(posedge clk)
        if (!busy || pass_end) w_any <= 32'd0;
        else if (w_put) w_any <= w_any | w_new;

    wire [7:0] term;
    gf_mul u_term (.gf64(1'b1), .a({2'b00, hx[step[9:6]]}), .b({2'b00, pw}), .p(term));
    wire [5:0] acc_n = acc ^ term[5:0];

    always @(posedge clk) begin
        done      <= 1'b0;
        fht_start <= 1'b0;
        run1      <= run0;
        run2      <= run1;
        run3      <= run2;
        n         <= (!pass || pass_end) ? 7'd0 : n[6] ? n : n + 1'b1;
        if (rst) begin
            st    <= S_IDLE;
            valid <= 1'b0;
            {run1, run2, run3} <= 3'd0;
        end else
            case (st)
                S_IDLE: begin
                    forward    <= 1'b0;
                    deciding   <= 1'b0;
                    j          <= LAST;
                    pw         <= 6'd1;
                    pw_n       <= 6'd0;
                    if (start) begin
                        e_ok       <= 0;
                        iterations <= 6'd1;
                        valid      <= 1'b0;
                        st         <= S_POWER;
                    end
                end
                // pw = alpha ** log
                S_POWER:
                if (pw_n == step[5:0]) st <= deciding ? S_CHECK : forward ? S_A_LOAD : S_B_LOAD;
                else begin
                    pw_n <= pw_n + 1'b1;
                    pw   <= {pw[4:0], 1'b0} ^ (pw[5] ? 6'h03 : 6'h00);
                end
                // forward: transform of what comes from the left
                S_A_LOAD: if (pass_end) st <= (j == 0) ? S_A_FEED : S_A_CHAN;
                S_A_CHAN: if (pass_end) st <= S_A_FEED;
                S_A_FEED: if (pass_end) {st, fht_start} <= {S_A_WAIT, 1'b1};
                S_A_WAIT: if (fht_done) st <= S_A_KEEP;
                S_A_KEEP: if (pass_end) st <= S_B_LOAD;
                // transform of what comes from the right
                S_B_LOAD: if (pass_end) st <= (j == LAST) ? S_B_FEED : S_B_CHAN;
                S_B_CHAN: if (pass_end) st <= S_B_FEED;
                S_B_FEED: if (pass_end) {st, fht_start} <= {S_B_WAIT, 1'b1};
                S_B_WAIT: if (fht_done) st <= S_B_KEEP;
                S_B_KEEP: if (pass_end) begin
                    sym  <= step[9:6];
                    scan <= 6'd0;
                    st   <= forward ? S_E_MUL : S_X_LOAD;
                end
                // both together: what the chain says about the message symbol
                S_E_MUL: if (pass_end) {st, fht_start} <= {S_E_WAIT, 1'b1};
                S_E_WAIT: if (fht_done) st <= S_E_GET;
                S_E_GET: if (pass_end) st <= S_E_SAVE;
                S_E_SAVE: if (pass_end) begin
                    e_ok[j] <= 1'b1;
                    st      <= S_X_LOAD;
                end
                // the message symbol from the channel and all its other places in the chain
                S_X_LOAD: if (pass_end) st <= S_X_SCAN;
                S_X_SCAN:
                if (scan > LAST) begin
                    if (deciding) begin
                        hx[sym] <= best;
                        sym     <= sym + 1'b1;
                        scan    <= 6'd0;
                        st      <= S_X_LOAD;
                        if (sym == N_MSG - 1) begin
                            j    <= 6'd0;
                            acc  <= 6'd0;
                            good <= 1'b1;
                            pw   <= 6'd1;
                            pw_n <= 6'd0;
                            st   <= S_POWER;
                        end
                    end else st <= S_X_FEED;
                end else if (seen[9:6] == sym && e_ok[scan] && (deciding || scan != j)) st <= S_X_MUL;
                else scan <= scan + 1'b1;
                S_X_MUL: if (pass_end) begin
                    scan <= scan + 1'b1;
                    st   <= S_X_SCAN;
                end
                S_X_FEED: if (pass_end) {st, fht_start} <= {S_X_WAIT, 1'b1};
                S_X_WAIT: if (fht_done) st <= S_X_KEEP;
                S_X_KEEP: if (pass_end) st <= S_P_MUL;
                // on along the chain
                S_P_MUL: if (pass_end) {st, fht_start} <= {S_P_WAIT, 1'b1};
                S_P_WAIT: if (fht_done) st <= S_P_GET;
                S_P_GET: if (pass_end) st <= S_P_SAVE;
                S_P_SAVE: if (pass_end) st <= (forward && j != LAST) ? S_D_BACK : S_NEXT;
                S_D_BACK: if (pass_end) st <= S_D_CHAN;
                S_D_CHAN: if (pass_end) st <= S_NEXT;
                S_NEXT: begin
                    hp[j] <= best;
                    pw    <= 6'd1;
                    pw_n  <= 6'd0;
                    st    <= S_POWER;
                    if (!forward) begin
                        if (j == 6'd1) {forward, j} <= {1'b1, 6'd0};
                        else j <= j - 1'b1;
                    end else if (j != LAST) j <= j + 1'b1;
                    else begin
                        deciding <= 1'b1;
                        sym      <= 4'd0;
                        scan     <= 6'd0;
                        st       <= S_X_LOAD;
                    end
                end
                // is it a code word?
                S_CHECK: begin
                    acc  <= acc_n;
                    pw   <= 6'd1;
                    pw_n <= 6'd0;
                    j    <= j + 1'b1;
                    st   <= S_POWER;
                    if (acc_n != ((j == LAST) ? 6'd0 : hp[j])) good <= 1'b0;
                    if (j == LAST) st <= S_END;
                end
                default: begin
                    deciding <= 1'b0;
                    forward  <= 1'b0;
                    j        <= LAST;
                    valid    <= good;
                    if (good || iterations >= max_iter) begin
                        done <= 1'b1;
                        st   <= S_IDLE;
                    end else begin
                        iterations <= iterations + 1'b1;
                        st         <= S_POWER;
                    end
                end
            endcase
    end
endmodule
