`default_nettype none
// fano_seq: Fano sequential decoder for a rate 1/2 code with a long constraint length (WSPR: K = 32).
//
// soft values: positive = 0. bit 0 of a generator = newest data bit. bits_out[0] is the first data bit.
// The last K_LEN - 1 data bits are known to be zero. timeout: MAX_STEPS were not enough, bits_out is a guess.
module fano_seq #(
    parameter K_LEN     = 32,
    parameter N_BITS    = 81,
    parameter [K_LEN-1:0] POLY0 = 32'hF2D05351,
    parameter [K_LEN-1:0] POLY1 = 32'hE4613C47,
    parameter SOFT_W    = 4,
    parameter MAX_STEPS = 1000000,
    parameter STEP      = 16,
    parameter BW        = $clog2(N_BITS + 1),
    parameter MET_W     = SOFT_W + 10
) (
    input  wire                     clk,
    input  wire                     rst,
    input  wire                     sym_we,
    input  wire        [    BW-1:0] sym_addr,
    input  wire signed [SOFT_W-1:0] s0_in,
    input  wire signed [SOFT_W-1:0] s1_in,
    input  wire                     start,
    output wire                     busy,
    output reg                      done,
    output reg                      timeout,
    output reg         [N_BITS-1:0] bits_out
);
    localparam CW = $clog2(MAX_STEPS + 1);
    reg signed [SOFT_W-1:0] rx0[0:N_BITS-1], rx1[0:N_BITS-1];
    reg signed [MET_W-1:0] path_m[0:N_BITS];
    reg [N_BITS-1:0] second;  // the worse branch was taken here
    reg [K_LEN-2:0] sr;  // the last data bits, bit 0 = newest
    reg [BW-1:0] depth;
    reg signed [MET_W-1:0] thresh;
    reg [CW-1:0] steps;
    reg running, back;
    assign busy = running;

    wire signed [MET_W-1:0] r0 = rx0[depth];
    wire signed [MET_W-1:0] r1 = rx1[depth];
    wire tail = (depth > N_BITS - K_LEN);
    // metric of the branch with data bit 0
    wire signed [MET_W-1:0] m_zero = (^({sr, 1'b0} & POLY0) ? -r0 : r0) + (^({sr, 1'b0} & POLY1) ? -r1 : r1);
    wire signed [MET_W-1:0] m_one = (^({sr, 1'b1} & POLY0) ? -r0 : r0) + (^({sr, 1'b1} & POLY1) ? -r1 : r1);
    wire better = ~tail & (m_one > m_zero);
    wire try_b = better ^ second[depth];
    wire signed [MET_W-1:0] cand = path_m[depth] + (try_b ? m_one : m_zero) - ((1 << (SOFT_W - 1)) - 1);
    wire first_visit = path_m[depth] < thresh + STEP;
    wire [BW-1:0] prev = depth - 1'b1;
    wire old_bit = (depth >= K_LEN) & bits_out[depth-K_LEN];

    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) begin
            running  <= 1'b0;
            timeout  <= 1'b0;
            bits_out <= {N_BITS{1'b0}};
        end else if (!running) begin
            if (sym_we) begin
                rx0[sym_addr] <= s0_in;
                rx1[sym_addr] <= s1_in;
            end
            if (start) begin
                running   <= 1'b1;
                back      <= 1'b0;
                sr        <= {(K_LEN - 1) {1'b0}};
                depth     <= {BW{1'b0}};
                thresh    <= {MET_W{1'b0}};
                steps     <= {CW{1'b0}};
                timeout   <= 1'b0;
                second    <= {N_BITS{1'b0}};
                path_m[0] <= {MET_W{1'b0}};
            end
        end else begin
            steps <= steps + 1'b1;
            if (steps == MAX_STEPS) begin
                timeout <= 1'b1;
                done    <= 1'b1;
                running <= 1'b0;
            end else if (!back) begin
                if (cand >= thresh) begin
                    bits_out[depth]    <= try_b;
                    path_m[depth+1'b1] <= cand;
                    sr                 <= {sr[K_LEN-3:0], try_b};
                    if (first_visit && cand >= thresh + STEP) thresh <= cand & ~(STEP - 1);
                    depth <= depth + 1'b1;
                    if (depth == N_BITS - 1) begin
                        done    <= 1'b1;
                        running <= 1'b0;
                    end else second[depth+1'b1] <= 1'b0;
                end else back <= 1'b1;
            end else if (depth == 0 || path_m[prev] < thresh) begin
                thresh        <= thresh - STEP;
                second[depth] <= 1'b0;
                back          <= 1'b0;
            end else begin
                depth <= prev;
                sr    <= {old_bit, sr[K_LEN-2:1]};
                if (!second[prev] && prev <= N_BITS - K_LEN) begin
                    second[prev] <= 1'b1;
                    back         <= 1'b0;
                end
            end
        end
    end
endmodule
