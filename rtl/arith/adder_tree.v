`default_nettype none
// adder_tree: sum of N signed words, one register per level, latency $clog2(N) clocks (0 for N = 1).
module adder_tree #(
    parameter N     = 8,
    parameter IN_W  = 36,
    parameter OUT_W = IN_W + $clog2(N)
) (
    input  wire                    clk,
    input  wire        [N*IN_W-1:0] x,
    output wire signed [ OUT_W-1:0] y
);
    localparam L = $clog2(N);
    localparam M = 1 << L;

    genvar i;
    generate
        for (i = 2 * M - 1; i > 0; i = i - 1) begin : node
            wire signed [OUT_W-1:0] v;
            if (i >= M) begin : leaf
                if (i - M < N) begin : used
                    wire signed [IN_W-1:0] xi = x[(i-M)*IN_W+:IN_W];
                    assign v = xi;
                end else begin : pad
                    assign v = {OUT_W{1'b0}};
                end
            end else begin : add
                reg signed [OUT_W-1:0] s;
                always @(posedge clk) s <= node[2*i].v + node[2*i+1].v;
                assign v = s;
            end
        end
    endgenerate
    assign y = node[1].v;
endmodule
