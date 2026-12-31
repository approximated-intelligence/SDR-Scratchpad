`default_nettype none
// fft_mixed_235: FFT of any length 2**a 3**b 5**c, one butterfly at a time, with the ROMs of tools/gen_dsp_tables.py.
//
// Load N_FFT complex words in natural order, pulse start, wait for done, read in natural order one clock after out_addr. The loaded
// words stay, so the same block can be transformed again. inverse = 1 conjugates every factor. Both directions divide by N_FFT:
// each stage divides by its radix, so no stage can grow beyond the size of the largest input word.
// STAGE_ROM: {radix[3:0], stride[13:0], tw_base[13:0]}. TW_ROM: {cos, sin}, 1.0 = 2**(W-2) - 1. REV_ROM: input order.
// KERN_ROM: {cos, sin} of k/r turns divided by r, 1.0 = 2**(W-1), 2 words for radix 2, then 3 for radix 3, then 5 for radix 5.
// Another length: write the tables (tab_sel = 0: STAGE_ROM, 1: TW_ROM as {cos, sin} of 16 bits, 2: REV_ROM) and set n_fft and
// n_stages, 0 stands for the parameters, which are the largest sizes. KERN_ROM fits every length. tab_err: a word has no place.
// One complex multiplier. A radix-r butterfly takes r**2 + r + 12 clocks. Loads during busy are ignored.
module fft_mixed_235 #(
    parameter N_FFT     = 288,
    parameter N_STAGES  = 7,
    parameter STAGE_ROM = "fft_288_stages.hex",
    parameter TW_ROM    = "fft_288_tw.hex",
    parameter REV_ROM   = "fft_288_rev.hex",
    parameter KERN_ROM  = "fft_288_kernel.hex",
    parameter W         = 18,
    parameter AW        = $clog2(N_FFT)
) (
    input  wire                clk,
    input  wire                rst,
    input  wire        [  AW:0] n_fft,
    input  wire        [   3:0] n_stages,
    input  wire                tab_we,
    input  wire        [   1:0] tab_sel,
    input  wire        [  15:0] tab_addr,
    input  wire        [  31:0] tab_data,
    output wire                tab_err,
    input  wire                in_valid,
    input  wire        [AW-1:0] in_addr,
    input  wire signed [ W-1:0] in_re,
    input  wire signed [ W-1:0] in_im,
    input  wire                start,
    input  wire                inverse,
    output wire                busy,
    output reg                 done,
    input  wire        [AW-1:0] out_addr,
    output wire signed [ W-1:0] out_re,
    output wire signed [ W-1:0] out_im
);
    localparam SW = $clog2(N_STAGES + 1);
    localparam AM = 2 * W + 4;
    localparam [2:0] IDLE = 0, SETUP = 1, LOAD = 2, DRAIN = 3, CALC = 4, FLUSH = 5, STEP = 6;

    reg [2:0] st;
    reg [31:0] stage_rom[0:N_STAGES-1];
    reg [2*W-1:0] tw_rom[0:N_FFT-2];
    reg [AW-1:0] rev_rom[0:N_FFT-1];
    reg [2*W-1:0] kern_rom[0:9];
    initial begin
        $readmemh(STAGE_ROM, stage_rom);
        $readmemh(TW_ROM, tw_rom);
        $readmemh(REV_ROM, rev_rom);
        $readmemh(KERN_ROM, kern_rom);
    end

    localparam [W-17:0] HALF = 1 << (W - 17);
    wire tab_ok = (st == IDLE) & ((tab_sel == 2'd0) ? tab_addr < N_STAGES : (tab_sel == 2'd1) ? tab_addr < N_FFT - 1 : (tab_sel == 2'd2) & (tab_addr < N_FFT));
    assign tab_err = tab_we & ~tab_ok;
    always @(posedge clk) begin
        if (tab_we & tab_ok & (tab_sel == 2'd0)) stage_rom[tab_addr] <= tab_data;
        if (tab_we & tab_ok & (tab_sel == 2'd1)) tw_rom[tab_addr] <= {tab_data[31:16], HALF, tab_data[15:0], HALF};
        if (tab_we & tab_ok & (tab_sel == 2'd2)) rev_rom[tab_addr] <= tab_data[AW-1:0];
    end
    wire [AW:0] length = (n_fft != 0 && n_fft < N_FFT) ? n_fft : N_FFT;
    wire [SW-1:0] last_stage = ((n_stages != 0 && n_stages < N_STAGES) ? n_stages : N_STAGES) - 1'b1;

    reg [2*W-1:0] src[0:N_FFT-1];
    reg [2*W-1:0] work[0:N_FFT-1];

    reg [2:0] w;
    reg inv;
    reg [SW-1:0] stage;
    reg [2:0] radix;
    reg [AW:0] stride, base, j;
    reg [13:0] tw_a;
    reg [31:0] stage_q;
    wire first = stage == 0;

    assign busy = st != IDLE;

    // LOAD sends r reads, CALC r*r products; tags travel with them through the multiplier
    reg [2:0] m, q;
    reg [3:0] kidx;
    reg [AW:0] ra, wa;
    wire [3:0] kbase = radix == 2 ? 4'd0 : radix == 3 ? 4'd2 : 4'd5;
    wire [3:0] kstep = kidx + {1'b0, q};
    wire last_m = m == radix - 1'b1;
    wire last_q = q == radix - 1'b1;

    // read path: rev ROM / delay, memories, operands
    reg [AW-1:0] ra_rev, ra_d;
    reg [2*W-1:0] src_q, work_q, tw_q, kern_q;
    reg signed [W-1:0] t_re[0:4], t_im[0:4];
    reg signed [W-1:0] x_re, x_im, f_re, f_im;
    reg [2:0] m1, m2, m3, m4, m5;
    reg l1, l2, l3, l4, l5;
    reg c2, c3, c4, c5, z2, z3, z4, z5, e2, e3, e4, e5;
    reg [13:0] tw_a1;
    reg [2:0] tm;
    reg [2*W-1:0] one_d4, one_d5;

    always @(posedge clk) begin
        if (in_valid && st == IDLE) src[in_addr] <= {in_re, in_im};
        stage_q <= stage_rom[stage];
        ra_rev  <= rev_rom[ra[AW-1:0]];
        ra_d    <= ra[AW-1:0];
        src_q   <= src[ra_rev];
        work_q  <= work[st == IDLE ? out_addr : ra_d];
        tw_a1   <= tw_a;
        tw_q    <= tw_rom[tw_a1];
        kern_q  <= kern_rom[kbase + kidx];
    end
    assign {out_re, out_im} = work_q;

    // the multiplier: x * twiddle while loading, t * kernel while calculating
    wire signed [W-1:0] s_tw = tw_q[0+:W], s_k = kern_q[0+:W];
    reg signed [2*W-1:0] p_rr, p_ii, p_ri, p_ir;
    reg signed [2*W:0] y_re, y_im;
    always @(posedge clk) begin
        if (l2) begin
            {x_re, x_im} <= first ? src_q : work_q;
            f_re <= tw_q[W+:W];
            f_im <= inv ? -s_tw : s_tw;
        end else begin
            x_re <= t_re[tm];
            x_im <= t_im[tm];
            f_re <= kern_q[W+:W];
            f_im <= inv ? -s_k : s_k;
        end
        tm   <= m;
        p_rr <= x_re * f_re;
        p_ii <= x_im * f_im;
        p_ri <= x_re * f_im;
        p_ir <= x_im * f_re;
        y_re <= p_rr - p_ii;
        y_im <= p_ri + p_ir;
        // the word with factor 1 goes around the multiplier
        one_d4 <= {x_re, x_im};
        one_d5 <= one_d4;
    end

    function signed [W-1:0] sat;
        input signed [AM-1:0] v;
        sat = v > $signed({{(AM - W + 1) {1'b0}}, {(W - 1) {1'b1}}}) ? {1'b0, {(W - 1) {1'b1}}} :
              v < $signed({{(AM - W + 1) {1'b1}}, {(W - 1) {1'b0}}}) ? {1'b1, {(W - 1) {1'b0}}} : v[W-1:0];
    endfunction
    wire signed [AM-1:0] y_re_x = y_re, y_im_x = y_im;
    localparam signed [AM-1:0] HALF_T = 1 <<< (W - 3);
    localparam signed [AM-1:0] HALF_K = 1 <<< (W - 2);
    wire signed [W-1:0] tr = sat((y_re_x + HALF_T) >>> (W - 2));
    wire signed [W-1:0] ti = sat((y_im_x + HALF_T) >>> (W - 2));
    reg signed [AM-1:0] a_re, a_im;
    wire signed [AM-1:0] s_re = (z5 ? HALF_K : a_re) + y_re_x;
    wire signed [AM-1:0] s_im = (z5 ? HALF_K : a_im) + y_im_x;
    reg o_we;
    reg [2*W-1:0] o_d;
    always @(posedge clk) begin
        if (l5) begin
            t_re[m5] <= m5 == 0 ? $signed(one_d5[W+:W]) : tr;
            t_im[m5] <= m5 == 0 ? $signed(one_d5[0+:W]) : ti;
        end
        if (c5) begin
            a_re <= s_re;
            a_im <= s_im;
        end
        o_we <= c5 & e5 & ~rst;
        o_d  <= {sat(s_re >>> (W - 1)), sat(s_im >>> (W - 1))};
        if (o_we) work[wa[AW-1:0]] <= o_d;
    end

    // what the multiplier pipeline holds: l = word being loaded, c = product of a sum, z = first of a sum, e = last of a sum
    always @(posedge clk) begin
        {m5, m4, m3, m2, m1} <= {m4, m3, m2, m1, m};
        if (rst) begin
            {l5, l4, l3, l2, l1} <= 5'd0;
            {c5, c4, c3, c2} <= 4'd0;
        end else begin
            {l5, l4, l3, l2, l1} <= {l4, l3, l2, l1, st == LOAD};
            {c5, c4, c3, c2} <= {c4, c3, c2, st == CALC};
        end
        {z5, z4, z3, z2} <= {z4, z3, z2, m == 0};
        {e5, e4, e3, e2} <= {e4, e3, e2, last_m};
    end

    always @(posedge clk) begin
        done <= 1'b0;
        if (o_we) wa <= wa + stride;
        if (rst) begin
            st <= IDLE;
        end else
            case (st)
                IDLE:
                if (start) begin
                    inv   <= inverse;
                    stage <= {SW{1'b0}};
                    w     <= 3'd0;
                    st    <= SETUP;
                end
                SETUP: begin
                    w <= w + 1'b1;
                    if (w == 2) begin
                        radix  <= stage_q[30:28];
                        stride <= stage_q[14+:AW+1];
                        base   <= {(AW + 1) {1'b0}};
                        j      <= {(AW + 1) {1'b0}};
                        ra     <= {(AW + 1) {1'b0}};
                        wa     <= {(AW + 1) {1'b0}};
                        tw_a   <= stage_q[13:0];
                        m      <= 3'd0;
                        st     <= LOAD;
                    end
                end
                LOAD: begin
                    m  <= m + 1'b1;
                    ra <= ra + stride;
                    if (m != 0) tw_a <= tw_a + 1'b1;
                    if (last_m) begin
                        w  <= 3'd0;
                        st <= DRAIN;
                    end
                end
                DRAIN: begin
                    w    <= w + 1'b1;
                    m    <= 3'd0;
                    q    <= 3'd0;
                    kidx <= 4'd0;
                    if (w == 4) st <= CALC;
                end
                // kidx = q m mod radix
                CALC: begin
                    m    <= m + 1'b1;
                    kidx <= kstep >= radix ? kstep - radix : kstep;
                    if (last_m) begin
                        m    <= 3'd0;
                        kidx <= 4'd0;
                        q    <= q + 1'b1;
                        if (last_q) begin
                            w  <= 3'd0;
                            st <= FLUSH;
                        end
                    end
                end
                FLUSH: begin
                    w <= w + 1'b1;
                    if (w == 5) st <= STEP;
                end
                // next butterfly: j walks the stride, base the groups
                STEP: begin
                    m  <= 3'd0;
                    st <= LOAD;
                    if (j + 1'b1 != stride) begin
                        j  <= j + 1'b1;
                        ra <= base + j + 1'b1;
                        wa <= base + j + 1'b1;
                    end else begin
                        // ra and wa stand at the last word of the group plus one stride
                        j    <= {(AW + 1) {1'b0}};
                        base <= wa - j;
                        ra   <= wa - j;
                        wa   <= wa - j;
                        tw_a <= stage_q[13:0];
                        if (wa - j == length) begin
                            stage <= stage + 1'b1;
                            w     <= 3'd0;
                            st    <= SETUP;
                            if (stage == last_stage) begin
                                done <= 1'b1;
                                st   <= IDLE;
                            end
                        end
                    end
                end
                default: st <= IDLE;
            endcase
    end
endmodule
