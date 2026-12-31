`default_nettype none
// max_tree: largest of N unsigned words, one register per level, latency $clog2(N) clocks (0 for N = 1).
module max_tree #(
    parameter N = 8,
    parameter W = 36
) (
    input  wire           clk,
    input  wire [N*W-1:0] x,
    output wire [  W-1:0] y
);
    localparam L = $clog2(N);
    localparam M = 1 << L;

    genvar i;
    generate
        for (i = 2 * M - 1; i > 0; i = i - 1) begin : node
            wire [W-1:0] v;
            if (i >= M) begin : leaf
                if (i - M < N) begin : used
                    assign v = x[(i-M)*W+:W];
                end else begin : pad
                    assign v = {W{1'b0}};
                end
            end else begin : pick
                reg [W-1:0] s;
                always @(posedge clk) s <= (node[2*i].v > node[2*i+1].v) ? node[2*i].v : node[2*i+1].v;
                assign v = s;
            end
        end
    endgenerate
    assign y = node[1].v;
endmodule
