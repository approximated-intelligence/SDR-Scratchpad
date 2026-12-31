`default_nettype none
// ts_sync: finds the packets of N_BYTE bytes in a bit stream by their first byte, 47 or inverted B8 hex, and sends them as bytes.
// LOCK_N of them in a row lock it, LOSE_N wrong ones in a row unlock it. Bytes come out while locked only, from a first byte on.
module ts_sync #(
    parameter N_BYTE = 204,
    parameter LOCK_N = 5,
    parameter LOSE_N = 8
) (
    input  wire       clk,
    input  wire       rst,
    input  wire       in_valid,
    input  wire       in_bit,
    output reg        locked,
    output reg        out_valid,
    output reg        out_first,
    output reg  [7:0] out_data
);
    localparam NW = $clog2(8 * N_BYTE);
    reg [7:0] sr;
    reg [NW-1:0] n;
    reg [3:0] run;
    reg start;
    wire [7:0] now = {sr[6:0], in_bit};
    wire good = (now == 8'h47) | (now == 8'hB8);
    wire head = (n == 7);
    always @(posedge clk) begin
        out_valid <= 1'b0;
        if (rst) begin
            n      <= {NW{1'b0}};
            run    <= 4'd0;
            locked <= 1'b0;
            start  <= 1'b0;
        end else if (in_valid) begin
            sr <= now;
            n  <= (n == 8 * N_BYTE - 1) ? {NW{1'b0}} : n + 1'b1;
            if (head) begin
                start <= locked;
                if (~locked) begin
                    // wrong place: look one bit later
                    if (~good) n <= n;
                    run <= good ? run + 1'b1 : 4'd0;
                    if (good && run == LOCK_N - 1) begin
                        locked <= 1'b1;
                        start  <= 1'b1;
                        run    <= 4'd0;
                    end
                end else begin
                    run <= good ? 4'd0 : run + 1'b1;
                    if (~good && run == LOSE_N - 1) begin
                        locked <= 1'b0;
                        start  <= 1'b0;
                        run    <= 4'd0;
                    end
                end
            end
            if (n[2:0] == 7 && (head ? (locked | (good && run == LOCK_N - 1)) : start)) begin
                out_valid <= 1'b1;
                out_first <= head;
                out_data  <= now;
            end
        end
    end
endmodule
