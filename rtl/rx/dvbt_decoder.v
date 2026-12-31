`default_nettype none
// dvbt_decoder: from the cells of dvbt_remod to the transport stream: soft bits, inner deinterleaver, Viterbi, packet search, outer
// deinterleaver, Reed-Solomon, energy dispersal. Non-hierarchical modes. rate: see dvbt_depuncture.
// locked: the packets are found. packets and errors count what left the Reed-Solomon decoder and wrap around; corrected counts
// the bytes it repaired. lost pulses when data came faster than the clock allows.
module dvbt_decoder #(
    parameter LOG2_N = 13,
    parameter TB_LEN = 96
) (
    input  wire               clk,
    input  wire               rst,
    input  wire        [ 1:0] qam,
    input  wire        [ 2:0] rate,
    input  wire               cell_valid,
    input  wire               cell_low,
    input  wire signed [17:0] cell_re,
    input  wire signed [17:0] cell_im,
    input  wire               sym_end,
    input  wire               sym_odd,
    output wire               locked,
    output wire               ts_valid,
    output wire               ts_first,
    output wire               ts_error,
    output wire        [ 7:0] ts_data,
    output reg         [31:0] packets,
    output reg         [31:0] errors,
    output reg         [31:0] corrected,
    output wire               lost
);
    wire [23:0] llr;
    dvbt_demap u_demap (.qam(qam), .re(cell_re), .im(cell_im), .llr(llr));
    // the bits wait while Reed-Solomon is behind, so its work spreads over the symbol
    wire [9:0] waiting;
    wire b_ready = (waiting < 256);
    wire b_valid, b_first, i_lost;
    wire signed [3:0] b_soft;
    dvbt_deinterleave #(.LOG2_N(LOG2_N)) u_inner (
        .clk(clk), .rst(rst), .qam(qam), .in_valid(cell_valid), .in_low(cell_low), .in_soft(llr), .in_end(sym_end), .in_odd(sym_odd),
        .out_valid(b_valid), .out_ready(b_ready), .out_first(b_first), .out_soft(b_soft), .lost(i_lost)
    );
    wire p_valid;
    wire signed [3:0] x, y;
    dvbt_depuncture u_punct (
        .clk(clk), .rst(rst), .rate(rate), .in_valid(b_valid & b_ready), .in_first(b_first), .in_soft(b_soft), .out_valid(p_valid), .x(x), .y(y)
    );
    wire v_valid, v_bit;
    viterbi_conv #(.K_LEN(7), .N_OUT(2), .SOFT_W(4), .TB_LEN(TB_LEN)) u_vit (
        .clk(clk), .rst(rst), .clr(1'b0), .poly({7'h6D, 7'h4F}), .sym_valid(p_valid), .llr({y, x}), .flush(1'b0), .busy(),
        .bit_valid(v_valid), .bit_out(v_bit)
    );
    wire s_valid, s_first;
    wire [7:0] s_data;
    ts_sync u_sync (
        .clk(clk), .rst(rst), .in_valid(v_valid), .in_bit(v_bit), .locked(locked), .out_valid(s_valid), .out_first(s_first),
        .out_data(s_data)
    );
    wire f_valid, f_first;
    wire [7:0] f_data;
    forney_deinterleave u_outer (
        .clk(clk), .rst(rst | ~locked), .in_valid(s_valid), .in_first(s_first), .in_data(s_data), .out_valid(f_valid),
        .out_first(f_first), .out_data(f_data)
    );
    // the decoder takes a word in one go and then works on it: a word and a half may wait
    reg [7:0] f_n;
    wire f_last = (f_n == 203);
    always @(posedge clk)
        if (rst | ~locked) f_n <= 8'd0;
        else if (f_valid) f_n <= f_first ? 8'd1 : f_last ? 8'd0 : f_n + 1'b1;
    wire q_valid, q_ready, q_last, q_lost;
    wire [7:0] q_data;
    stream_fifo #(.W(9), .AW(9)) u_wait (
        .clk(clk), .rst(rst | ~locked), .in_valid(f_valid), .in_ready(), .in_data({f_last & ~f_first, f_data}), .out_valid(q_valid),
        .out_ready(q_ready), .out_data({q_last, q_data}), .count(waiting), .lost(q_lost)
    );
    wire r_valid, r_last, r_bad;
    wire [7:0] r_data;
    wire [4:0] r_count;
    rs_decoder #(.T_MAX(8)) u_rs (
        .clk(clk), .rst(rst | ~locked), .gf64(1'b0), .n_par(5'd16), .first_root(8'd0), .in_valid(q_valid), .in_ready(q_ready),
        .in_data(q_data), .in_last(q_last), .out_valid(r_valid), .out_ready(1'b1), .out_data(r_data), .out_last(r_last),
        .uncorr(r_bad), .err_count(r_count)
    );
    ts_descramble u_spread (
        .clk(clk), .rst(rst | ~locked), .in_valid(r_valid), .in_last(r_last), .in_error(r_bad), .in_data(r_data),
        .out_valid(ts_valid), .out_first(ts_first), .out_error(ts_error), .out_data(ts_data)
    );
    assign lost = i_lost | q_lost;
    always @(posedge clk)
        if (rst) begin
            packets   <= 32'd0;
            errors    <= 32'd0;
            corrected <= 32'd0;
        end else if (r_valid & r_last) begin
            packets <= packets + 1'b1;
            if (r_bad) errors <= errors + 1'b1;
            else corrected <= corrected + r_count;
        end
endmodule
