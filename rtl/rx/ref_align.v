`default_nettype none
// ref_align: puts a received signal and the clean copy that a receiver has built of it side by side again.
//
// Sample m of ref_* belongs to sample m - delay of in_*; it may come any time up to SLACK samples after sample m. delay is constant while
// rst = 0 and at most DELAY. Each ref_valid gives one pair: s = received, r = clean (or s as well while use_ref = 0). The first delay pairs are zero.
// old_valid: a new sample together with the one LAG samples before it, for guard_corr. The first LAG old samples are zero.
// lost pulses when the reference comes faster than one sample in 3 clocks. The memory can be outside, see ram_big.
module ref_align #(
    parameter DELAY   = 20160,
    parameter SLACK   = 128,
    parameter LAG     = 8960,
    parameter EXT_MEM = 0,
    parameter DEPTH   = DELAY + SLACK,
    parameter AW      = $clog2(DEPTH)
) (
    input  wire          clk,
    input  wire          rst,
    input  wire [  31:0] delay,
    input  wire          use_ref,
    input  wire          in_valid,
    input  wire [  31:0] in_word,
    input  wire          ref_valid,
    input  wire [  31:0] ref_word,
    output reg           out_valid,
    output reg  [  31:0] s,
    output reg  [  31:0] r,
    output reg           old_valid,
    output reg  [  31:0] new_word,
    output wire [  31:0] old_word,
    output reg           lost,
    output wire          ext_we,
    output wire [AW-1:0] ext_waddr,
    output wire [  31:0] ext_wdata,
    output wire          ext_re,
    output wire [AW-1:0] ext_raddr,
    input  wire [  31:0] ext_rdata
);
    reg [AW-1:0] wp, rp, lp, lead, seen;
    reg pend, old_req, old_ok, old_ok_1, new_1, early_1;
    reg [31:0] ref_q, ref_1;
    wire [31:0] m_q;
    wire read_ref = pend & ~old_req;
    wire early = (lead != delay[AW-1:0]);
    assign old_word = old_ok_1 ? m_q : 32'd0;
    ram_big #(.W(32), .DEPTH(DEPTH), .AW(AW), .EXT_MEM(EXT_MEM)) u_mem (
        .clk(clk), .we(in_valid), .waddr(wp), .wdata(in_word), .re(1'b1), .raddr(old_req ? lp : rp), .rdata(m_q), .ext_we(ext_we),
        .ext_waddr(ext_waddr), .ext_wdata(ext_wdata), .ext_re(ext_re), .ext_raddr(ext_raddr), .ext_rdata(ext_rdata)
    );
    function [AW-1:0] next;
        input [AW-1:0] a;
        next = (a == DEPTH - 1) ? {AW{1'b0}} : a + 1'b1;
    endfunction
    always @(posedge clk) begin
        if (rst) begin
            wp        <= {AW{1'b0}};
            rp        <= {AW{1'b0}};
            lp        <= {AW{1'b0}};
            lead      <= {AW{1'b0}};
            seen      <= {AW{1'b0}};
            pend      <= 1'b0;
            old_req   <= 1'b0;
            old_valid <= 1'b0;
            new_1     <= 1'b0;
            out_valid <= 1'b0;
            lost      <= 1'b0;
        end else begin
            old_req   <= in_valid;
            old_valid <= old_req;
            if (in_valid) begin
                wp <= next(wp);
                if (seen != LAG) seen <= seen + 1'b1;
            end
            if (old_req & old_ok) lp <= next(lp);
            pend <= ref_valid | (pend & ~read_ref);
            if (read_ref) begin
                if (early) lead <= lead + 1'b1;
                else rp <= next(rp);
            end
            new_1     <= read_ref;
            out_valid <= new_1;
            lost      <= ref_valid & pend & ~read_ref;
        end
        if (in_valid) begin
            new_word <= in_word;
            old_ok   <= (seen == LAG);
        end
        old_ok_1 <= old_ok;
        if (ref_valid) ref_q <= ref_word;
        ref_1   <= ref_q;
        early_1 <= early;
        s       <= early_1 ? 32'd0 : m_q;
        r       <= use_ref ? ref_1 : early_1 ? 32'd0 : m_q;
    end
endmodule
