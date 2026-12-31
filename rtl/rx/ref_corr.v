`default_nettype none
// ref_corr: how much of a clean signal is in each antenna: the sums z_i * conj(r) and |r|**2 that a beamformer needs which follows the
// signal itself (minimum mean square error: weights = inverse of the antenna covariance times these sums).
//
// The clean copy r comes much later than the antenna samples z. So go stores every STEP-th antenna sample, LEN of them, and waits
// until ref_align delivers the pairs that belong to them. Pair number p after reset belongs to sample p - delay,
// delay is constant while rst = 0 and at most DELAY.
// done rises when all sums are there and stays until the next go. sum_adr: 0 .. N_ANT - 1 the antennas, N_ANT the power of r.
// One multiplier; STEP samples have to last at least 10 * (N_ANT + 1) + 4 clocks.
module ref_corr #(
    parameter N_ANT = 3,
    parameter DELAY = 20160,
    parameter LEN   = 2048,
    parameter STEP  = 4,
    parameter ACC_W = 48,
    parameter SW    = $clog2(N_ANT + 1)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire        [     31:0] delay,
    input  wire                    go,
    output reg                     done,
    input  wire                    in_valid,
    input  wire [32*N_ANT-1:0]     z,
    input  wire                    ref_valid,
    input  wire        [     31:0] r,
    input  wire        [   SW-1:0] sum_adr,
    output wire signed [ACC_W-1:0] sum_re,
    output wire signed [ACC_W-1:0] sum_im
);
    localparam AW = $clog2(LEN);
    localparam CW = $clog2(DELAY + STEP * LEN + 1) + 1;
    // both counters run from reset, their difference is what counts
    reg [CW-1:0] n_in, n_ref, begin_at;
    reg [$clog2(STEP+1)-1:0] skip_in, skip_ref;
    reg [AW:0] put, get;
    reg on;
    wire store = on & in_valid & (skip_in == 0) & ~put[AW];
    wire due = (n_ref == begin_at);
    reg following;
    wire use_it = on & ref_valid & (following ? (skip_ref == 0) : due) & ~get[AW];
    wire last_sum;
    always @(posedge clk)
        if (rst) begin
            n_in      <= {CW{1'b0}};
            n_ref     <= {CW{1'b0}} - delay[CW-1:0];
            on        <= 1'b0;
            following <= 1'b0;
            put       <= {(AW + 1) {1'b0}};
            get       <= {(AW + 1) {1'b0}};
            skip_in   <= 0;
            skip_ref  <= 0;
        end else begin
            if (in_valid) n_in <= n_in + 1'b1;
            if (ref_valid) n_ref <= n_ref + 1'b1;
            if (go) begin
                on        <= 1'b1;
                following <= 1'b0;
                put       <= {(AW + 1) {1'b0}};
                get       <= {(AW + 1) {1'b0}};
                skip_in   <= 0;
                begin_at  <= n_in + in_valid;
            end else begin
                if (on & in_valid) skip_in <= (skip_in == STEP - 1) ? 0 : skip_in + 1'b1;
                if (store) put <= put + 1'b1;
                if (use_it) begin
                    following <= 1'b1;
                    get       <= get + 1'b1;
                    skip_ref  <= STEP - 1;
                end else if (ref_valid & following) skip_ref <= skip_ref - 1'b1;
                if (last_sum) on <= 1'b0;
            end
        end

    wire [32*N_ANT-1:0] z_q;
    ram_sdp #(.W(32 * N_ANT), .DEPTH(LEN), .AW(AW)) u_z (
        .clk(clk), .we(store), .waddr(put[AW-1:0]), .wdata(z), .re(use_it), .raddr(get[AW-1:0]), .rdata(z_q)
    );

    reg [31:0] r_q;
    reg [SW-1:0] k;
    reg start, first, busy;
    wire p_done;
    wire signed [32:0] p_re, p_im;
    reg signed [ACC_W-1:0] acc_re[0:N_ANT], acc_im[0:N_ANT];
    wire [32*N_ANT+31:0] all = {r_q, z_q};
    wire [31:0] one = all[k*32+:32];
    cmul_serial #(.W(16)) u_mul (
        .clk(clk), .start(start), .conj_b(1'b1), .a_re(one[31:16]), .a_im(one[15:0]), .b_re(r_q[31:16]), .b_im(r_q[15:0]), .done(p_done),
        .y_re(p_re), .y_im(p_im)
    );
    assign last_sum = p_done & busy & (k == N_ANT) & get[AW];
    always @(posedge clk) begin
        start <= use_it | (p_done & busy & (k != N_ANT));
        if (use_it) begin
            r_q   <= r;
            k     <= {SW{1'b0}};
            first <= (get == 0);
            busy  <= 1'b1;
        end else if (p_done & busy) begin
            acc_re[k] <= (first ? $signed({ACC_W{1'b0}}) : acc_re[k]) + p_re;
            acc_im[k] <= (first ? $signed({ACC_W{1'b0}}) : acc_im[k]) + p_im;
            if (k == N_ANT) busy <= 1'b0;
            else k <= k + 1'b1;
        end
        if (rst | go) begin
            busy <= 1'b0;
            done <= 1'b0;
        end else if (last_sum & on) done <= 1'b1;
    end
    assign sum_re = acc_re[sum_adr];
    assign sum_im = acc_im[sum_adr];
endmodule
