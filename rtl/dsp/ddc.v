`default_nettype none
// ddc: mixes the IF stream to baseband with a periodic LO table and resamples it by UP / DOWN.
// Twin of the integer part of _fixed_lo_mix_decimate (fixed_complex_mul, then fixed_resample_conv).
//
// The LO repeats after LO_PERIOD samples (6.25 MHz at 50 MS/s: 8, 17.5 MHz: 20), so it is a small table.
// Load lo[0], lo[1], ... with lo_we (lo_addr is the index). in_start restarts the LO phase at lo[0].
// DOWN2 > 1 adds a second filter behind the first one that changes the rate by UP2 / DOWN2. Close to the width of the signal, as with 50 to 25/3 MS/s,
// two short filters (27 taps by 3, 95 taps by 2) do what one of 300 taps would. DOWN2 = 1 leaves it out.
// FOLD = 1: symmetric taps, half the lanes for the same speed, see resample_poly. A filter with UP2 > 1 cannot do that.
// LUT = 1: the LO table and the samples of the filters go to LUT RAM, see ram_sdp.
// Real IF: tie in_im to zero. The input can't wait: overrun pulses if a sample was lost.
module ddc #(
    parameter LO_PERIOD = 8,
    parameter LO_W      = 16,
    parameter MIX_W     = 16,
    parameter UP        = 1,
    parameter DOWN      = 5,
    parameter N_TAPS    = 315,
    parameter PAR       = 20,
    parameter X_W       = 16,
    parameter COEF_W    = 18,
    parameter ACC_W     = 54,
    parameter MID_W     = 18,
    parameter MULT_W    = 18,
    parameter SH2_W     = 5,
    parameter OUT_W     = 16,
    parameter ROUND     = 1,
    parameter SAT       = 1,
    parameter MIX_ROUND = 3,
    parameter UP2       = 1,
    parameter DOWN2     = 1,
    parameter N_TAPS2   = 95,
    parameter PAR2      = 5,
    parameter FOLD      = 0,
    parameter LUT       = 0
) (
    input  wire                     clk,
    input  wire                     rst,
    input  wire        [     7:0] lo_period,
    input  wire                     lo_we,
    input  wire        [      15:0] lo_addr,
    input  wire signed [  LO_W-1:0] lo_re,
    input  wire signed [  LO_W-1:0] lo_im,
    input  wire                     coef_we,
    input  wire        [      15:0] coef_addr,
    output wire                     table_err,
    input  wire signed [COEF_W-1:0] coef,
    input  wire signed [MULT_W-1:0] gain_mult,
    input  wire        [ SH2_W-1:0] gain_sh,
    input  wire                     coef2_we,
    input  wire signed [MULT_W-1:0] gain2_mult,
    input  wire        [ SH2_W-1:0] gain2_sh,
    input  wire                     in_valid,
    input  wire                     in_start,
    input  wire                     in_last,
    input  wire signed [   X_W-1:0] in_re,
    input  wire signed [   X_W-1:0] in_im,
    output wire                     out_valid,
    output wire signed [ OUT_W-1:0] out_re,
    output wire signed [ OUT_W-1:0] out_im,
    output wire                     frame_done,
    output reg                      overrun,
    output wire                     ovf
);
    localparam AW = (LO_PERIOD > 1) ? $clog2(LO_PERIOD) : 1;
    // lo_period = 0: the whole table. A period longer than the table is refused and reported.
    wire per_ok = lo_period <= LO_PERIOD;
    wire [AW-1:0] last_p = (per_ok && lo_period != 8'd0) ? (lo_period[AW-1:0] - 1'b1) : (LO_PERIOD - 1);

    reg [AW-1:0] ph;
    wire lo_ok = lo_addr < LO_PERIOD;
    wire [AW-1:0] ph_now = in_start ? {AW{1'b0}} : ph;
    wire signed [LO_W-1:0] w_re, w_im;
    ram_sdp #(.W(2 * LO_W), .DEPTH(LO_PERIOD), .AW(AW), .LUT(LUT)) u_lo (
        .clk(clk), .we(lo_we & lo_ok), .waddr(lo_addr[AW-1:0]), .wdata({lo_re, lo_im}),
        .re(in_valid), .raddr(ph_now), .rdata({w_re, w_im})
    );

    wire m_valid, r_ready, m_ovf, r_ovf;
    reg v_q;
    reg signed [X_W-1:0] x_re, x_im;
    reg [4:0] last_q;
    wire lost2;
    always @(posedge clk) begin
        if (rst) begin
            ph      <= {AW{1'b0}};
            v_q     <= 1'b0;
            last_q  <= 5'b0;
            overrun <= 1'b0;
        end else begin
            if (in_valid) ph <= (ph_now >= last_p) ? {AW{1'b0}} : ph_now + 1'b1;
            v_q     <= in_valid;
            last_q  <= {last_q[3:0], in_valid & in_last};
            overrun <= (m_valid & ~r_ready) | lost2;
        end
        x_re <= in_re;
        x_im <= in_im;
    end

    wire signed [MIX_W-1:0] m_re, m_im;
    complex_mul_round #(
        .X_W(X_W), .W_W(LO_W), .OUT_W(MIX_W), .SH(LO_W - 1), .ROUND(MIX_ROUND), .SAT(1), .SYM(1)
    ) u_mix (
        .clk(clk), .rst(rst), .in_valid(v_q), .x_re(x_re), .x_im(x_im), .w_re(w_re), .w_im(w_im),
        .out_valid(m_valid), .y_re(m_re), .y_im(m_im), .ovf(m_ovf)
    );
    wire d_valid, d_done, c1_err, c2_err;
    assign table_err = c1_err | c2_err | (lo_we & ~lo_ok) | ~per_ok;
    wire signed [OUT_W-1:0] d_re, d_im;
    resample_poly #(
        .UP(UP), .DOWN(DOWN), .N_TAPS(N_TAPS), .PAR(PAR), .X_W(MIX_W), .COEF_W(COEF_W), .ACC_W(ACC_W),
        .MID_W(MID_W), .MULT_W(MULT_W), .SH2_W(SH2_W), .OUT_W(OUT_W), .ROUND(ROUND), .SAT(SAT), .SYM(0), .FOLD(FOLD), .LUT(LUT)
    ) u_dec (
        .clk(clk), .rst(rst), .coef_we(coef_we), .coef_addr(coef_addr), .coef_err(c1_err), .coef(coef),
        .gain_mult(gain_mult), .gain_sh(gain_sh),
        .in_valid(m_valid), .in_ready(r_ready), .in_last(last_q[4]), .in_re(m_re), .in_im(m_im),
        .out_valid(d_valid), .out_re(d_re), .out_im(d_im), .frame_done(d_done), .ovf(r_ovf)
    );
    generate
        if (DOWN2 > 1) begin : second
            wire t_ready, t_ovf;
            // the frame mark comes one clock after the last sample, too late for in_last: streams only
            resample_poly #(
                .UP(UP2), .DOWN(DOWN2), .N_TAPS(N_TAPS2), .PAR(PAR2), .X_W(OUT_W), .COEF_W(COEF_W), .ACC_W(ACC_W),
                .MID_W(MID_W), .MULT_W(MULT_W), .SH2_W(SH2_W), .OUT_W(OUT_W), .ROUND(ROUND), .SAT(SAT), .SYM(0), .FOLD(FOLD && UP2 == 1), .LUT(LUT)
            ) u_dec2 (
                .clk(clk), .rst(rst), .coef_we(coef2_we), .coef_addr(coef_addr), .coef_err(c2_err), .coef(coef), .gain_mult(gain2_mult),
                .gain_sh(gain2_sh), .in_valid(d_valid), .in_ready(t_ready), .in_last(1'b0), .in_re(d_re), .in_im(d_im),
                .out_valid(out_valid), .out_re(out_re), .out_im(out_im), .frame_done(frame_done), .ovf(t_ovf)
            );
            assign lost2 = d_valid & ~t_ready;
            assign ovf   = m_ovf | r_ovf | t_ovf;
        end else begin : single
            assign out_valid  = d_valid;
            assign out_re     = d_re;
            assign out_im     = d_im;
            assign frame_done = d_done;
            assign lost2      = 1'b0;
            assign c2_err     = coef2_we;
            assign ovf        = m_ovf | r_ovf;
        end
    endgenerate
endmodule
