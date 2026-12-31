`default_nettype none
// tap_bank_ctrl: which of the two tap banks of fir_complex filters the next sample, and when the processor
// may write the other one. The sample stream never waits for the processor.
//
// Loading: while load_ready is high the processor writes taps 0 to N_TAPS - 1 in this order and one gain word, then raises commit
// for one clock with the number of the block the taps were solved from. A commit after any other number of writes is
// refused, and so is every write while load_ready is low; load_err marks both.
// Switching: AT_BORDER = 1 changes the bank with the first sample of the next block, 0 with the next sample.
// If the processor is late the old taps stay in use: act_tag says which ones filter the sample accepted now.
//
// DRAIN: clocks after a switch until the last sample of the old bank has left the filter.
module tap_bank_ctrl #(
    parameter N_TAPS    = 128,
    parameter TAG_W     = 16,
    parameter DRAIN     = 32,
    parameter AT_BORDER = 1
) (
    input  wire             clk,
    input  wire             rst,
    input  wire             take,
    input  wire             border,
    output wire             bank,
    output wire [TAG_W-1:0] act_tag,
    output wire             act_live,
    input  wire             coef_we,
    input  wire [     15:0] coef_addr,
    input  wire             gain_we,
    input  wire             commit,
    input  wire [TAG_W-1:0] commit_tag,
    output wire             load_ready,
    output wire             load_bank,
    output wire             coef_en,
    output wire             gain_en,
    output reg              load_err
);
    localparam CW = $clog2(N_TAPS + 2);
    localparam DW = $clog2(DRAIN + 1);
    localparam [CW-1:0] N_C = N_TAPS;
    localparam [DW-1:0] DRAIN_C = DRAIN;

    reg active, pending, live, have_gain;
    reg [CW-1:0] n_coef;
    reg [DW-1:0] drain;
    reg [TAG_W-1:0] tag_a, tag_p;

    wire swap = pending & take & (border | (AT_BORDER == 0));
    assign bank       = active ^ swap;
    assign act_tag    = swap ? tag_p : tag_a;
    assign act_live   = live | swap;
    assign load_ready = ~pending & (drain == 0);
    assign load_bank  = ~active;
    wire [CW-1:0] n_now = (coef_addr == 0) ? {CW{1'b0}} : n_coef;
    wire in_order = (coef_addr == n_now) & (coef_addr < N_TAPS);
    assign coef_en    = coef_we & load_ready & in_order;
    assign gain_en    = gain_we & load_ready;
    wire full = (n_coef == N_C) & have_gain & ~coef_we & ~gain_we;
    wire commit_ok = commit & load_ready & full;

    initial active = 1'b0;
    always @(posedge clk) begin
        if (rst) begin
            // the bank in use stays: a sample may still be in the filter
            pending   <= 1'b0;
            live      <= 1'b0;
            have_gain <= 1'b0;
            n_coef    <= {CW{1'b0}};
            drain     <= DRAIN_C;
            load_err  <= 1'b0;
            tag_a     <= {TAG_W{1'b0}};
        end else begin
            if (swap) begin
                active  <= ~active;
                tag_a   <= tag_p;
                live    <= 1'b1;
                pending <= 1'b0;
                drain   <= DRAIN_C;
            end else if (drain != 0) drain <= drain - 1'b1;
            if (coef_en) n_coef <= n_now + 1'b1;
            if (gain_en) have_gain <= 1'b1;
            if (commit & load_ready) begin
                n_coef    <= {CW{1'b0}};
                have_gain <= 1'b0;
            end
            if (commit_ok) begin
                pending <= 1'b1;
                tag_p   <= commit_tag;
            end
            load_err <= ((coef_we | gain_we) & ~load_ready) | (coef_we & ~in_order) | (commit & ~commit_ok);
        end
    end
endmodule
