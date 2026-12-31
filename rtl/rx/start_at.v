`default_nettype none
// start_at: counts samples since reset and raises running when the count reaches at, which arm has taken over.
// run = 0 stops at once and forgets the order. running goes up together with the sample number at (the first one is 0).
module start_at (
    input  wire        clk,
    input  wire        rst,
    input  wire        in_valid,
    input  wire        run,
    input  wire        arm,
    input  wire [31:0] at,
    output reg  [31:0] count,
    output reg         running
);
    reg armed;
    reg [31:0] at_r;
    always @(posedge clk)
        if (rst) begin
            count   <= 32'd0;
            armed   <= 1'b0;
            running <= 1'b0;
        end else begin
            if (in_valid) count <= count + 1'b1;
            if (arm) begin
                at_r  <= at;
                armed <= 1'b1;
            end
            if (~run) begin
                armed   <= 1'b0;
                running <= 1'b0;
            end else if (armed && count == at_r) begin
                armed   <= 1'b0;
                running <= 1'b1;
            end
        end
endmodule
