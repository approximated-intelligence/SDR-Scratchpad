`default_nettype none
// stream_fifo: small first-in first-out buffer, one clock, output valid in the clock after the write.
// lost pulses when a word arrives while the buffer is full; the word is dropped.
// The memory is read with a clock, so it can be block RAM, the only memory of the iCE40.
module stream_fifo #(
    parameter W  = 32,
    parameter AW = 3
) (
    input  wire          clk,
    input  wire          rst,
    input  wire          in_valid,
    output wire          in_ready,
    input  wire [ W-1:0] in_data,
    output wire          out_valid,
    input  wire          out_ready,
    output wire [ W-1:0] out_data,
    output reg  [  AW:0] count,
    output reg           lost
);
    reg [W-1:0] mem[0:(1<<AW)-1];
    reg [AW-1:0] wp, rp;
    wire put = in_valid & in_ready;
    wire get = out_valid & out_ready;
    assign in_ready  = ~count[AW];
    assign out_valid = (count != 0);
    wire [AW-1:0] rp_next = rp + get;
    // a word written to the place that is read comes past the memory
    reg past;
    reg [W-1:0] mem_q, in_q;
    assign out_data = past ? in_q : mem_q;
    always @(posedge clk) begin
        if (put) mem[wp] <= in_data;
        mem_q <= mem[rp_next];
        in_q  <= in_data;
        past  <= put & (wp == rp_next);
    end
    always @(posedge clk)
        if (rst) begin
            wp    <= {AW{1'b0}};
            rp    <= {AW{1'b0}};
            count <= {(AW + 1) {1'b0}};
            lost  <= 1'b0;
        end else begin
            if (put) wp <= wp + 1'b1;
            if (get) rp <= rp + 1'b1;
            if (put & ~get) count <= count + 1'b1;
            else if (get & ~put) count <= count - 1'b1;
            lost <= in_valid & ~in_ready;
        end
endmodule
