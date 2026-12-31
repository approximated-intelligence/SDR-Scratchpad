`default_nettype none
// ddc_serial: ddc with one filter and UP = 1 for slow signals, with a single multiplier. The same tables, settings and output words.
//
// A sample may come every 2 * N_TAPS + 30 clocks; overrun pulses if one came too early and was lost.
module ddc_serial #(
    parameter LO_PERIOD = 32,
    parameter DOWN      = 5,
    parameter N_TAPS    = 75,
    parameter ACC_W     = 44
) (
    input  wire               clk,
    input  wire               rst,
    input  wire        [ 7:0] lo_period,
    input  wire               lo_we,
    input  wire               coef_we,
    input  wire        [15:0] tab_addr,
    input  wire signed [15:0] lo_re,
    input  wire signed [15:0] lo_im,
    input  wire signed [17:0] coef,
    output wire               table_err,
    input  wire signed [17:0] gain_mult,
    input  wire        [ 4:0] gain_sh,
    input  wire               in_valid,
    input  wire signed [15:0] in_re,
    input  wire signed [15:0] in_im,
    output reg                out_valid,
    output reg signed  [15:0] out_re,
    output reg signed  [15:0] out_im,
    output reg                overrun,
    output reg                ovf
);
    localparam PW = (LO_PERIOD > 1) ? $clog2(LO_PERIOD) : 1;
    localparam AW = $clog2(N_TAPS);
    localparam NW = $clog2(N_TAPS + DOWN + 1);
    localparam [2:0] IDLE = 3'd0, MIX = 3'd1, STORE = 3'd2, FIR = 3'd3, GAIN = 3'd4;

    wire per_ok = lo_period <= LO_PERIOD;
    wire [PW-1:0] last_p = (per_ok && lo_period != 8'd0) ? lo_period[PW-1:0] - 1'b1 : LO_PERIOD - 1;
    wire lo_ok = tab_addr < LO_PERIOD;
    wire coef_ok = tab_addr < (1 << AW);
    assign table_err = (lo_we & ~lo_ok) | (coef_we & ~coef_ok) | ~per_ok;

    // a step of the running job goes: memories, factors, product, sum
    reg [2:0] job;
    reg issue;
    reg [AW:0] i;
    reg [5:1] v, end_q;
    reg [AW:0] i1, i2, i3;
    reg i4, i5;
    wire [AW:0] i_end = (job == FIR) ? 2 * N_TAPS - 1 : (job == MIX) ? 3 : 1;
    reg finished;

    reg [PW-1:0] ph;
    reg signed [15:0] x_re, x_im, m_re;
    reg [AW-1:0] wp;
    reg [NW-1:0] need, have;
    wire signed [15:0] w_re, w_im, h_re, h_im;
    wire signed [17:0] tap;
    wire signed [15:0] mixed;
    ram_sdp #(.W(32), .DEPTH(LO_PERIOD), .AW(PW)) u_lo (
        .clk(clk), .we(lo_we & lo_ok), .waddr(tab_addr[PW-1:0]), .wdata({lo_re, lo_im}), .re(1'b1), .raddr(ph), .rdata({w_re, w_im})
    );
    ram_sdp #(.W(18), .DEPTH(1 << AW)) u_tap (
        .clk(clk), .we(coef_we & coef_ok), .waddr(tab_addr[AW-1:0]), .wdata(coef), .re(1'b1), .raddr(i[AW:1]), .rdata(tap)
    );
    ram_sdp #(.W(32), .DEPTH(1 << AW)) u_x (
        .clk(clk), .we((job == STORE) & i[1]), .waddr(wp), .wdata({m_re, mixed}), .re(1'b1), .raddr(wp - i[AW:1]), .rdata({h_re, h_im})
    );

    reg signed [ACC_W-1:0] acc_re, acc_im;
    // which sum a product belongs to, and whether it starts it
    reg to_im, load, minus;
    wire signed [ACC_W-1:0] acc = to_im ? acc_im : acc_re;
    reg signed [ACC_W-1:0] acc_q;
    wire signed [17:0] mid;
    wire o_mix, o_mid, o_out;
    requant #(.IN_W(33), .OUT_W(16), .SH_W(6), .ROUND(3), .SAT(1), .SYM(1)) u_mixed (.a(acc_q[32:0]), .sh(6'd15), .y(mixed), .ovf(o_mix));
    requant #(.IN_W(ACC_W), .OUT_W(18), .SH_W(6), .ROUND(1), .SAT(1), .SYM(0)) u_mid (.a(acc_q), .sh(6'd17), .y(mid), .ovf(o_mid));

    reg signed [17:0] mid_q, fa, fb;
    reg signed [35:0] p;
    wire signed [ACC_W-1:0] p_x = p;
    wire signed [15:0] out;
    wire signed [37:0] fl;
    reg signed [37:0] fl_q;
    wire up;
    reg up_q;
    round_shift #(.IN_W(36), .W(38), .SH_W(5), .ROUND(1)) u_shift (.a(p), .sh(gain_sh), .fl(fl), .up(up));
    round_limit #(.W(38), .OUT_W(16), .SAT(1), .SYM(0)) u_out (.fl(fl_q), .up(up_q), .y(out), .ovf(o_out));
    wire live = (i1[AW:1] < have);
    wire signed [ACC_W-1:0] sum = (load ? {ACC_W{1'b0}} : acc) + (minus ? ~p_x : p_x) + $signed({1'b0, minus});

    always @(posedge clk) begin
        i1    <= i;
        mid_q <= mid;
        i2 <= i1;
        i3 <= i2;
        to_im <= (job == MIX) ? i2[1] : i2[0];
        load  <= (job == MIX) ? ~i2[0] : (i2[AW:1] == 0);
        minus <= (job == MIX) & (i2[1:0] == 2'd1);
        i4 <= i3[0];
        i5 <= i4;
        acc_q <= i[0] ? acc_im : acc_re;
        case (job)
            MIX: begin
                fa <= i1[0] ? x_im : x_re;
                fb <= (i1[1] ^ i1[0]) ? w_im : w_re;
            end
            FIR: begin
                fa <= ~live ? 18'sd0 : i1[0] ? h_im : h_re;
                fb <= tap;
            end
            default: begin
                fa <= mid_q;
                fb <= gain_mult;
            end
        endcase
        p    <= fa * fb;
        fl_q <= fl;
        up_q <= up;
        if (v[3] && (job == MIX || job == FIR)) begin
            if (to_im) acc_im <= sum;
            else acc_re <= sum;
        end
        out_valid <= 1'b0;
        overrun   <= in_valid & (job != IDLE);
        ovf       <= 1'b0;
        if (rst) begin
            job      <= IDLE;
            issue    <= 1'b0;
            v        <= 5'd0;
            end_q    <= 5'd0;
            finished <= 1'b0;
            overrun  <= 1'b0;
            i        <= 0;
            ph       <= 0;
            wp       <= 0;
            have     <= 0;
            need     <= (N_TAPS - 1) / 2 + 1;
        end else begin
            v        <= finished ? {4'd0, issue} : {v[4:1], issue};
            end_q    <= finished ? 5'd0 : {end_q[4:1], issue & (i == i_end)};
            finished <= (job == GAIN) ? end_q[5] : end_q[3];
            if (issue) begin
                i <= i + 1'b1;
                if (i == i_end) {issue, i} <= 0;
            end
            case (job)
                IDLE:
                if (in_valid) begin
                    wp    <= wp + 1'b1;
                    x_re  <= in_re;
                    x_im  <= in_im;
                    issue <= 1'b1;
                    job   <= MIX;
                end
                MIX:
                if (finished) begin
                    job <= STORE;
                    ph  <= (ph >= last_p) ? 0 : ph + 1'b1;
                end
                STORE: begin
                    // acc_q follows i one clock later
                    if (i[0]) m_re <= mixed;
                    ovf    <= o_mix & (i[0] | i[1]);
                    i[1:0] <= i[1] ? 2'd0 : i[1:0] + 1'b1;
                    if (i[1]) begin
                        if (have < N_TAPS) have <= have + 1'b1;
                        need  <= (need == 1) ? DOWN : need - 1'b1;
                        issue <= (need == 1);
                        job   <= (need == 1) ? FIR : IDLE;
                    end
                end
                FIR:
                if (finished) begin
                    issue <= 1'b1;
                    job   <= GAIN;
                end
                default: begin
                    if (v[1] & o_mid) ovf <= 1'b1;
                    if (v[5]) begin
                        if (o_out) ovf <= 1'b1;
                        if (i5) out_im <= out;
                        else out_re <= out;
                        out_valid <= i5;
                    end
                    if (finished) job <= IDLE;
                end
            endcase
        end
    end
endmodule
