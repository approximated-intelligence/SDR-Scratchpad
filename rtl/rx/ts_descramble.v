`default_nettype none
// ts_descramble: removes the energy dispersal of a DVB transport stream. Input: whole words from the Reed-Solomon decoder,
// in_last ends each of them. Output: the first 188 bytes, the first one always 47 hex. Generator 1 + x^14 + x^15; an inverted first
// byte (B8 hex) starts it again. Nothing comes out before the first such packet.
// A packet with too many errors comes with out_error on all its bytes and has its transport error bit set.
module ts_descramble (
    input  wire       clk,
    input  wire       rst,
    input  wire       in_valid,
    input  wire       in_last,
    input  wire       in_error,
    input  wire [7:0] in_data,
    output reg        out_valid,
    output reg        out_first,
    output reg        out_error,
    output reg  [7:0] out_data
);
    // sr[0] is stage 1; stage 14 xor stage 15 is the output and goes back in
    localparam [14:0] START = 15'b000000010101001;
    reg [14:0] sr;
    reg [7:0] n;
    reg live;
    reg [14:0] next;
    reg [7:0] prbs;
    integer i;
    always @* begin
        next = sr;
        prbs = 8'd0;
        for (i = 7; i >= 0; i = i - 1) begin
            prbs[i] = next[13] ^ next[14];
            next    = {next[13:0], next[13] ^ next[14]};
        end
    end
    wire head = (n == 0);
    wire restart = head & (in_data == 8'hB8);
    always @(posedge clk) begin
        out_valid <= 1'b0;
        if (rst) begin
            n    <= 8'd0;
            live <= 1'b0;
        end else if (in_valid) begin
            n <= in_last ? 8'd0 : n + 1'b1;
            if (restart) begin
                live <= 1'b1;
                sr   <= START;
            end else if (n < 188) sr <= next;
            out_valid <= (n < 188) & (live | restart);
            out_first <= head;
            out_error <= in_error;
            out_data  <= head ? 8'h47 : in_data ^ prbs ^ ((n == 1 && in_error) ? 8'h80 : 8'h00);
        end
    end
endmodule
