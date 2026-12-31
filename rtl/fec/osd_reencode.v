`default_nettype none
// osd_reencode: re-encodes one test pattern of ordered-statistics decoding from the basis that osd_basis prepared.
//
// It takes the same log-likelihood ratios as osd_basis (positive = bit 0) and drives its read port. After osd_basis is done, set
// pat_mask and pulse pat_valid while pat_ready is high. Mask bit p flips information position p, 0 being the most reliable, so
// order-0 decoding is mask 0 and the useful single flips are the highest positions. N_BITS + 4 clocks later cand_valid pulses with
// the codeword, code bit n in cand_cw[n], and its distance from the received word: the sum of |LLR| over the bits that differ.
// The smallest score over all patterns wins; the caller keeps it and checks the CRC. Outputs hold until the next pattern.
module osd_reencode #(
    parameter N_BITS = 174,
    parameter K_BITS = 91,
    parameter LLR_W  = 6,
    parameter AW     = $clog2(N_BITS)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    llr_we,
    input  wire        [   AW-1:0] llr_addr,
    input  wire signed [LLR_W-1:0] llr_in,
    input  wire                    pat_valid,
    input  wire        [K_BITS-1:0] pat_mask,
    output wire                    pat_ready,
    output reg                     cand_valid,
    output reg         [LLR_W+AW:0] cand_score,
    output reg         [N_BITS-1:0] cand_cw,
    output wire        [   AW-1:0] sys_addr,
    input  wire        [K_BITS-1:0] sys_row,
    input  wire        [   AW-1:0] ord_col
);
    reg signed [LLR_W-1:0] llr[0:N_BITS-1];
    reg run;
    reg [AW-1:0] p, p1, p2;
    reg v1, v2;
    reg signed [LLR_W-1:0] l_q;
    reg [AW-1:0] col_q;
    reg [K_BITS-1:0] row_q, info, mask;

    assign pat_ready = ~run & ~v1 & ~v2;
    assign sys_addr  = p;

    wire is_info = p2 < K_BITS;
    wire hard = l_q[LLR_W-1];
    wire bit_n = is_info ? hard ^ mask[p2] : ^(row_q & info);
    wire [LLR_W-1:0] mag = hard ? -l_q : l_q;

    always @(posedge clk) begin
        if (llr_we && pat_ready) llr[llr_addr] <= llr_in;
        // p -> osd_basis answers (v1) -> LLR of that bit (v2)
        p1    <= p;
        p2    <= p1;
        l_q   <= llr[ord_col];
        col_q <= ord_col;
        row_q <= sys_row;
        cand_valid <= 1'b0;
        if (rst) begin
            run <= 1'b0;
            v1  <= 1'b0;
            v2  <= 1'b0;
            p   <= {AW{1'b0}};
        end else begin
            v1 <= run;
            v2 <= v1;
            if (pat_valid && pat_ready) begin
                run        <= 1'b1;
                p          <= {AW{1'b0}};
                mask       <= pat_mask;
                cand_score <= {(LLR_W + AW + 1) {1'b0}};
            end else if (run) begin
                p <= p + 1'b1;
                if (p == N_BITS - 1) run <= 1'b0;
            end
            if (v2) begin
                if (is_info) info[p2] <= bit_n;
                cand_cw[col_q] <= bit_n;
                if (bit_n != hard) cand_score <= cand_score + mag;
                cand_valid <= p2 == N_BITS - 1;
            end
        end
    end
endmodule
