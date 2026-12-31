`default_nettype none
// sample_recorder: converter words without a break into a FIFO chip for the PC. For bench builds only.
//
// Every in_word goes out as {00, in_word}. The converter cannot wait. If the PC pauses for longer than the buffer lasts, words
// are dropped until the buffer is half empty, then one word {01, n[29:0]} says that n words are missing here (all ones: that
// many or more). So the time of every word in the recording is known.
// While nobody reads, the buffer keeps its oldest samples: throw away what comes before the first {01, n} word.
//
// tx_* is the write side of a 245 synchronous FIFO (FT601): the chip takes the word at every rising edge of tx_clk with
// tx_wr_n = 0 and tx_txe_n = 0. The word stays when tx_txe_n = 1. tx_clk may start late or stop, it needs no reset.
module sample_recorder #(
    parameter AW = 17
) (
    input  wire        in_clk,
    input  wire        in_valid,
    input  wire [29:0] in_word,
    input  wire        tx_clk,
    input  wire        tx_txe_n,
    output wire        tx_wr_n,
    (* IOB = "TRUE" *) output reg [31:0] tx_data
);
    localparam [AW:0] FULL = (1 << AW) - 2;
    localparam [AW:0] HALF = 1 << (AW - 1);
    function [AW:0] from_gray(input [AW:0] g);
        integer i;
        begin
            from_gray[AW] = g[AW];
            for (i = AW - 1; i >= 0; i = i - 1) from_gray[i] = from_gray[i+1] ^ g[i];
        end
    endfunction

    (* ram_style = "block" *) reg [31:0] mem[0:(1<<AW)-1];

    // converter side
    reg [AW:0] wb, wg, r_bin;
    (* ASYNC_REG = "TRUE" *) reg [AW:0] rg1, rg2;
    reg [AW:0] rb, rg;
    reg full;
    reg [29:0] n_lost;
    wire [AW:0] fill = wb - r_bin;
    wire note = in_valid & full & (fill < HALF);
    wire put = in_valid & (~full | note);
    wire [29:0] n_next = (&n_lost) ? n_lost : n_lost + 1'b1;
    wire [AW:0] wb_n = wb + 1'b1;
    initial begin
        wb     = 0;
        wg     = 0;
        r_bin  = 0;
        rg1    = 0;
        rg2    = 0;
        full   = 1'b0;
        n_lost = 30'd0;
    end
    always @(posedge in_clk) begin
        rg1   <= rg;
        rg2   <= rg1;
        r_bin <= from_gray(rg2);
        if (put) begin
            // the word of this clock is not stored either when the note is written
            mem[wb[AW-1:0]] <= full ? {2'b01, n_next} : {2'b00, in_word};
            wb              <= wb_n;
            wg              <= wb_n ^ (wb_n >> 1);
        end
        if (~full & (fill >= FULL)) full <= 1'b1;
        if (note) full <= 1'b0;
        if (~full | note) n_lost <= 30'd0;
        else if (in_valid) n_lost <= n_next;
    end

    // PC side: memory with two registers, then a small buffer that takes what is on its way
    (* ASYNC_REG = "TRUE" *) reg [AW:0] wg1, wg2;
    reg [AW:0] w_bin;
    reg [31:0] q1, q2;
    reg [1:0] on_way;
    wire [3:0] waiting;
    wire get = (w_bin != rb) & (waiting < 4'd5);
    wire [AW:0] rb_n = rb + 1'b1;
    initial begin
        rb     = 0;
        rg     = 0;
        wg1    = 0;
        wg2    = 0;
        w_bin  = 0;
        on_way = 2'b00;
    end
    always @(posedge tx_clk) begin
        wg1   <= wg;
        wg2   <= wg1;
        w_bin <= from_gray(wg2);
        if (get) begin
            rb <= rb_n;
            rg <= rb_n ^ (rb_n >> 1);
        end
        q1     <= mem[rb[AW-1:0]];
        q2     <= q1;
        on_way <= {on_way[0], get};
    end

    // stream_fifo starts empty after one clock of reset
    reg start;
    initial start = 1'b1;
    always @(posedge tx_clk) start <= 1'b0;
    wire b_vld;
    wire [31:0] b_data;
    reg full_out;
    wire next = ~full_out | ~tx_txe_n;
    stream_fifo #(.W(32), .AW(3)) u_out (
        .clk(tx_clk), .rst(start), .in_valid(on_way[1]), .in_ready(), .in_data(q2), .out_valid(b_vld), .out_ready(next),
        .out_data(b_data), .count(waiting), .lost()
    );
    // tx_wr_n and tx_data are registers in the I/O cells
    (* IOB = "TRUE" *) reg wr_n;
    assign tx_wr_n = wr_n;
    initial begin
        full_out = 1'b0;
        wr_n     = 1'b1;
    end
    always @(posedge tx_clk)
        if (next) begin
            full_out <= b_vld;
            wr_n     <= ~b_vld;
            tx_data  <= b_data;
        end
endmodule
