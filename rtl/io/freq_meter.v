`default_nettype none
// freq_meter: compares clk with an external 10 MHz and a pulse per second, for the processor that corrects sample rate and LO.
// t runs freely with clk. pps_t is t at the last rising edge of pps, ref_t at every 2**LOG2_N-th edge of ref_10m; the counts say
// how many of them there were. With 160 MHz and LOG2_N = 23 two ref_t are 2**27 = 134217728 clocks apart if clk is right, one
// clock more or less is 7.5e-9. Both inputs are asynchronous, high and low for at least two clocks.
module freq_meter #(
    parameter LOG2_N = 23
) (
    input  wire        clk,
    input  wire        rst,
    input  wire        ref_10m,
    input  wire        pps,
    output reg  [31:0] pps_t,
    output reg  [31:0] ref_t,
    output reg  [15:0] pps_count,
    output reg  [15:0] ref_count
);
    (* ASYNC_REG = "TRUE" *) reg [2:0] sr, sp;
    reg [31:0] t;
    reg [LOG2_N-1:0] n;
    always @(posedge clk) begin
        sr <= {sr[1:0], ref_10m};
        sp <= {sp[1:0], pps};
        if (rst) begin
            t         <= 32'd0;
            n         <= {LOG2_N{1'b0}};
            pps_t     <= 32'd0;
            ref_t     <= 32'd0;
            pps_count <= 16'd0;
            ref_count <= 16'd0;
        end else begin
            t <= t + 1'b1;
            if (sp[1] & ~sp[2]) begin
                pps_t     <= t;
                pps_count <= pps_count + 1'b1;
            end
            if (sr[1] & ~sr[2]) begin
                n <= n + 1'b1;
                if (&n) begin
                    ref_t     <= t;
                    ref_count <= ref_count + 1'b1;
                end
            end
        end
    end
endmodule
