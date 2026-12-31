`default_nettype none
// dvbt_depuncture: gives back pairs of soft bits for the rate 1/2 decoder, 0 for the bits that were not sent.
// rate: 0 = 1/2, 1 = 2/3, 2 = 3/4, 3 = 5/6, 4 = 7/8. in_first starts the pattern. x belongs to generator 171, y to 133 octal.
module dvbt_depuncture (
    input  wire              clk,
    input  wire              rst,
    input  wire        [2:0] rate,
    input  wire              in_valid,
    input  wire              in_first,
    input  wire signed [3:0] in_soft,
    output reg               out_valid,
    output reg signed  [3:0] x,
    output reg signed  [3:0] y
);
    // bit 0 = first pair of the pattern
    reg [6:0] has_x, has_y;
    reg [2:0] last;
    always @*
        case (rate)
            3'd0: {has_x, has_y, last} = {7'b0000001, 7'b0000001, 3'd0};
            3'd1: {has_x, has_y, last} = {7'b0000001, 7'b0000011, 3'd1};
            3'd2: {has_x, has_y, last} = {7'b0000101, 7'b0000011, 3'd2};
            3'd3: {has_x, has_y, last} = {7'b0010101, 7'b0001011, 3'd4};
            default: {has_x, has_y, last} = {7'b1010001, 7'b0101111, 3'd6};
        endcase
    reg [2:0] step;
    reg have_x;
    wire [2:0] now = in_first ? 3'd0 : step;
    wire is_x = has_x[now] & (in_first | ~have_x);
    always @(posedge clk) begin
        out_valid <= 1'b0;
        if (rst) begin
            step   <= 3'd0;
            have_x <= 1'b0;
        end else if (in_valid) begin
            step   <= now;
            have_x <= is_x;
            if (is_x) x <= in_soft;
            else if (~has_x[now]) x <= 4'd0;
            y <= is_x ? 4'd0 : in_soft;
            if (~is_x | ~has_y[now]) begin
                out_valid <= 1'b1;
                have_x    <= 1'b0;
                step      <= (now == last) ? 3'd0 : now + 1'b1;
            end
        end
    end
endmodule
