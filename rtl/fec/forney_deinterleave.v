`default_nettype none
// forney_deinterleave: convolutional deinterleaver, branch j of BRANCHES waits (BRANCHES - 1 - j) * CELLS of its own bytes.
// in_first marks a byte of branch 0. The first BRANCHES * (BRANCHES - 1) * CELLS bytes after reset are not sent, they are
// incomplete. out_first goes with the byte that came with in_first.
module forney_deinterleave #(
    parameter W        = 8,
    parameter BRANCHES = 12,
    parameter CELLS    = 17
) (
    input  wire         clk,
    input  wire         rst,
    input  wire         in_valid,
    input  wire         in_first,
    input  wire [W-1:0] in_data,
    output reg          out_valid,
    output reg          out_first,
    output wire [W-1:0] out_data
);
    localparam DEPTH = CELLS * BRANCHES * (BRANCHES - 1) / 2;
    localparam AW = $clog2(DEPTH);
    localparam BW = $clog2(BRANCHES);
    localparam SKIP = BRANCHES * (BRANCHES - 1) * CELLS;
    localparam SW = $clog2(SKIP + 1);
    reg [BW-1:0] j_r;
    wire [BW-1:0] j = in_first ? {BW{1'b0}} : j_r;
    wire last_j = (j == BRANCHES - 1);
    reg [AW-1:0] place[0:BRANCHES-1];
    reg [SW-1:0] skip;

    function [AW-1:0] first_of;
        input integer b;
        integer k, n;
        begin
            n = 0;
            for (k = 0; k < b; k = k + 1) n = n + CELLS * (BRANCHES - 1 - k);
            first_of = n;
        end
    endfunction
    reg [AW-1:0] lo[0:BRANCHES-1];
    integer i;
    initial for (i = 0; i < BRANCHES; i = i + 1) lo[i] = first_of(i);

    // the byte that has waited longest leaves its place to the new one; the last branch does not wait
    reg [W-1:0] mem[0:DEPTH-1];
    reg [W-1:0] old, data;
    reg direct;
    assign out_data = direct ? data : old;
    wire [AW-1:0] at = place[j];
    wire at_end = (at == lo[j] + CELLS * (BRANCHES - 1 - j) - 1);
    always @(posedge clk) begin
        if (in_valid) begin
            old    <= mem[at];
            data   <= in_data;
            direct <= last_j;
            if (~last_j) mem[at] <= in_data;
        end
        out_valid <= in_valid & (skip == SKIP) & ~rst;
        out_first <= in_first;
        if (rst) begin
            j_r  <= {BW{1'b0}};
            skip <= {SW{1'b0}};
            for (i = 0; i < BRANCHES; i = i + 1) place[i] <= first_of(i);
        end else if (in_valid) begin
            j_r <= last_j ? {BW{1'b0}} : j + 1'b1;
            if (~last_j) place[j] <= at_end ? lo[j] : at + 1'b1;
            if (skip != SKIP) skip <= skip + 1'b1;
        end
    end
endmodule
