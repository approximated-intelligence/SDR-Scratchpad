`default_nettype none
module fht_engine #(
    parameter LOG2_N = 6,
    parameter IN_W   = 16,
    parameter OUT_W  = IN_W + LOG2_N,
    parameter N      = 1 << LOG2_N,
    parameter AW     = LOG2_N,
    parameter SW     = $clog2(LOG2_N + 1)
) (
    input  wire                     clk,
    input  wire                     rst,
    input  wire                     in_valid,
    input  wire        [    AW-1:0] in_addr,
    input  wire signed [  IN_W-1:0] in_data,
    input  wire                     start,
    output wire                     busy,
    output reg                      done,
    input  wire        [    AW-1:0] out_addr,
    output wire signed [ OUT_W-1:0] out_data
);
    reg signed [OUT_W-1:0] mem[0:N-1];
    reg running;
    reg [SW-1:0] stage;
    reg [AW-1:0] idx;
    wire [AW-1:0] mask  = {{(AW-1){1'b0}}, 1'b1} << stage;
    wire [AW-1:0] idx_b = idx | mask;
    wire signed [OUT_W-1:0] va = mem[idx];
    wire signed [OUT_W-1:0] vb = mem[idx_b];
    assign busy     = running;
    assign out_data = mem[out_addr];
    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) begin running <= 1'b0; stage <= {SW{1'b0}}; idx <= {AW{1'b0}}; end
        else if (in_valid && !running) mem[in_addr] <= {{(OUT_W-IN_W){in_data[IN_W-1]}}, in_data};
        else if (start && !running) begin running <= 1'b1; stage <= {SW{1'b0}}; idx <= {AW{1'b0}}; end
        else if (running) begin
            if ((idx & mask) == {AW{1'b0}}) begin mem[idx] <= va + vb; mem[idx_b] <= va - vb; end
            if (idx == N - 1) begin
                idx <= {AW{1'b0}};
                if (stage == LOG2_N - 1) begin running <= 1'b0; done <= 1'b1; end
                else stage <= stage + 1'b1;
            end else idx <= idx + 1'b1;
        end
    end
endmodule
