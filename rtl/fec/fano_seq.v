// fano_seq: parameterized K-bit constraint-length sequential Fano convolutional decoder (WSPR K=32).
module fano_seq #(
    parameter K_LEN   = 32,
    parameter N_BITS  = 81,
    parameter [K_LEN-1:0] POLY0 = 32'hF2D05351,
    parameter [K_LEN-1:0] POLY1 = 32'hE4613C47,
    parameter SOFT_W  = 4,
    parameter MAX_STEPS = 4096,
    parameter BW      = $clog2(N_BITS + 1),
    parameter MET_W   = SOFT_W + 10
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    sym_we,
    input  wire        [   BW-1:0] sym_addr,
    input  wire signed [SOFT_W-1:0] s0_in,
    input  wire signed [SOFT_W-1:0] s1_in,
    input  wire                    start,
    output wire                    busy,
    output reg                     done,
    output reg                     timeout,
    output reg         [N_BITS-1:0] bits_out
);
    reg signed [SOFT_W-1:0] rx0[0:N_BITS-1], rx1[0:N_BITS-1];
    reg [K_LEN-1:0] sr;
    reg [BW-1:0] depth;
    reg [1:0] branch_try[0:N_BITS-1];
    reg signed [MET_W-1:0] path_m[0:N_BITS];
    reg signed [MET_W-1:0] thresh;
    reg [15:0] steps;
    reg [1:0] st;

    wire try_b = branch_try[depth][0];
    wire [K_LEN-1:0] next_sr = {sr[K_LEN-2:0], try_b};
    wire exp0 = ^(next_sr & POLY0);
    wire exp1 = ^(next_sr & POLY1);
    wire signed [MET_W-1:0] m0 = exp0 ? -{{(MET_W-SOFT_W){rx0[depth][SOFT_W-1]}}, rx0[depth]} : {{(MET_W-SOFT_W){rx0[depth][SOFT_W-1]}}, rx0[depth]};
    wire signed [MET_W-1:0] m1 = exp1 ? -{{(MET_W-SOFT_W){rx1[depth][SOFT_W-1]}}, rx1[depth]} : {{(MET_W-SOFT_W){rx1[depth][SOFT_W-1]}}, rx1[depth]};
    wire signed [MET_W-1:0] cand_m = path_m[depth] + m0 + m1 - $signed({{(MET_W-SOFT_W){1'b0}}, {(SOFT_W-1){1'b1}}});

    assign busy = (st != 2'd0);

    integer i;
    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) begin
            st <= 2'd0; timeout <= 1'b0; bits_out <= {N_BITS{1'b0}};
        end else if (sym_we && !busy) begin
            rx0[sym_addr] <= s0_in; rx1[sym_addr] <= s1_in;
        end else case (st)
            2'd0: if (start) begin
                sr <= {K_LEN{1'b0}}; depth <= {BW{1'b0}}; thresh <= {MET_W{1'b0}}; steps <= 16'd0; timeout <= 1'b0;
                path_m[0] <= {MET_W{1'b0}};
                for (i = 0; i < N_BITS; i = i + 1) branch_try[i] <= 2'd0;
                st <= 2'd1;
            end
            2'd1: begin
                steps <= steps + 1'b1;
                if (steps == MAX_STEPS[15:0]) begin timeout <= 1'b1; done <= 1'b1; st <= 2'd0; end
                else if (branch_try[depth] < 2'd2 && cand_m >= thresh) begin
                    bits_out[depth] <= try_b;
                    path_m[depth + 1'b1] <= cand_m;
                    sr <= next_sr;
                    if (depth + 1'b1 == N_BITS[BW-1:0]) begin done <= 1'b1; st <= 2'd0; end
                    else begin
                        // tighten only on the first visit, and only as far as the new metric allows
                        if (path_m[depth] < thresh + $signed(16'd16) && cand_m >= thresh + $signed(16'd16)) thresh <= thresh + $signed(16'd16);
                        depth <= depth + 1'b1; branch_try[depth + 1'b1] <= 2'd0;
                    end
                end else if (branch_try[depth] == 2'd0) begin
                    branch_try[depth] <= 2'd1;
                end else if (depth > {BW{1'b0}} && path_m[depth - 1'b1] >= thresh) begin
                    depth <= depth - 1'b1; sr <= {1'b0, sr[K_LEN-1:1]};
                    branch_try[depth - 1'b1] <= branch_try[depth - 1'b1] + 2'd1;
                end else begin
                    thresh <= thresh - $signed(16'd16); branch_try[depth] <= 2'd0;
                end
            end
            default: st <= 2'd0;
        endcase
    end
endmodule
