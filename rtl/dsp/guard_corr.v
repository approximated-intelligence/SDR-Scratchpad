`default_nettype none
// guard_corr: sums that show where the DVB-T symbols start and how far the carrier is off. Twin of fixed_guard_sums.
//
// Adds z[t] * conj(z[t - LAG]) over N_SYM symbols of SYM_LEN samples, in bins of BIN samples. LAG is the useful part of a symbol:
// inside the guard interval both samples are the same signal. The processor looks for the SYM_LEN / 9 samples with the
// largest sum; its angle is the carrier offset.
// Bin 0 starts LAG samples after reset, and then every SYM_LEN samples. go starts at the next bin 0 (right after reset too), done stays
// high until the next go. One multiplier, 5 clocks per sample. old_* is the delayed sample, valid together with in_valid.
module guard_corr #(
    parameter LAG     = 8960,
    parameter SYM_LEN = 10080,
    parameter BIN     = 32,
    parameter N_SYM   = 8,
    parameter X_W     = 16,
    parameter ACC_W   = 48,
    parameter N_BIN   = SYM_LEN / BIN,
    parameter AW      = $clog2(N_BIN)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    go,
    output reg                     done,
    input  wire                    in_valid,
    input  wire signed [  X_W-1:0] in_re,
    input  wire signed [  X_W-1:0] in_im,
    input  wire signed [  X_W-1:0] old_re,
    input  wire signed [  X_W-1:0] old_im,
    input  wire        [   AW-1:0] sum_adr,
    output wire signed [ACC_W-1:0] sum_re,
    output wire signed [ACC_W-1:0] sum_im
);
    localparam BW = (BIN > 1) ? $clog2(BIN) : 1;
    localparam NW = $clog2(N_SYM + 1);
    // place of the first sample after reset
    localparam PRE = SYM_LEN - LAG;
    reg [BW-1:0] n;
    reg [AW-1:0] b;
    reg [NW-1:0] s;
    reg want, on;
    wire bin_end = (n == BIN - 1);
    wire sym_end = bin_end & (b == N_BIN - 1);
    wire sym_begin = (n == 0) & (b == 0);
    wire use_it = on | (want & sym_begin);

    reg [2:0] k;
    reg act, first, last, first_sym, end_all, w_en, w_last;
    reg [AW-1:0] ba;
    reg signed [X_W-1:0] x[0:3];
    always @(posedge clk) begin
        if (rst) begin
            n    <= PRE % BIN;
            b    <= PRE / BIN;
            s    <= {NW{1'b0}};
            want <= 1'b0;
            on   <= 1'b0;
            done <= 1'b0;
            act  <= 1'b0;
            k    <= 3'd0;
        end else begin
            if (go) begin
                want <= 1'b1;
                done <= 1'b0;
            end
            if (in_valid) begin
                n   <= bin_end ? {BW{1'b0}} : n + 1'b1;
                if (bin_end) b <= sym_end ? {AW{1'b0}} : b + 1'b1;
                act <= use_it;
                k   <= 3'd0;
                if (use_it) begin
                    on   <= 1'b1;
                    want <= go;
                    if (sym_end) begin
                        s <= (s == N_SYM - 1) ? {NW{1'b0}} : s + 1'b1;
                        if (s == N_SYM - 1) on <= 1'b0;
                    end
                end
            end else if (act) begin
                k <= k + 1'b1;
                if (k == 3'd3) act <= 1'b0;
            end
            if (w_en & w_last) done <= 1'b1;
        end
        if (in_valid) begin
            first     <= (n == 0);
            last      <= bin_end;
            first_sym <= (s == 0);
            end_all   <= sym_end & (s == N_SYM - 1);
            ba        <= b;
            x[0]      <= in_re;
            x[1]      <= in_im;
            x[2]      <= old_re;
            x[3]      <= old_im;
        end
    end

    // k = 0, 1: real part x0 x2 + x1 x3;  2, 3: imaginary part x1 x2 - x0 x3
    reg signed [X_W-1:0] ma, mb;
    reg signed [2*X_W-1:0] mp;
    reg [2:0] k1, k2;
    reg v1, v2;
    always @(posedge clk) begin
        ma <= (k[1] ^ k[0]) ? x[1] : x[0];
        mb <= k[0] ? x[3] : x[2];
        mp <= ma * mb;
        k1 <= k;
        k2 <= k1;
        v1 <= act & ~rst & ~k[2];
        v2 <= v1 & ~rst;
    end
    reg signed [ACC_W-1:0] a_re, a_im;
    wire signed [ACC_W-1:0] zero = {ACC_W{1'b0}};
    wire signed [2*X_W:0] term = (k2 == 3'd3) ? -mp : mp;
    wire signed [ACC_W-1:0] n_im = ((first & (k2 == 3'd2)) ? zero : a_im) + term;
    // the sum of a bin goes on from the symbol before
    wire [2*ACC_W-1:0] q;
    reg [2*ACC_W-1:0] tot;
    wire signed [ACC_W-1:0] o_re = first_sym ? zero : q[ACC_W+:ACC_W];
    wire signed [ACC_W-1:0] o_im = first_sym ? zero : q[0+:ACC_W];
    always @(posedge clk) begin
        if (v2 & ~k2[1]) a_re <= ((first & (k2 == 3'd0)) ? zero : a_re) + term;
        if (v2 & k2[1]) a_im <= n_im;
        w_en   <= v2 & (k2 == 3'd3) & last & ~rst;
        w_last <= end_all;
        tot    <= {a_re + o_re, n_im + o_im};
    end
    ram_sdp #(.W(2 * ACC_W), .DEPTH(N_BIN), .AW(AW)) u_sum (
        .clk(clk), .we(w_en), .waddr(ba), .wdata(tot), .re(1'b1), .raddr(done ? sum_adr : ba), .rdata(q)
    );
    assign sum_re = q[ACC_W+:ACC_W];
    assign sum_im = q[0+:ACC_W];
endmodule
