`default_nettype none
// dab_remod: DAB mode I receiver that also builds the transmitted signal again.
//
// in: 2.048 MS/s, the first sample after run belongs to the phase reference symbol. A frame has 76 symbols of 2552 samples and then
// the null symbol. Each symbol is transformed, every carrier compared with its own reference h (channel, kept over the frames),
// turned by the phase it had one symbol before: that gives two soft bits. The nearest of the allowed phases goes back through the
// transform: out is the clean signal, zero in the null symbol. Sample m of out belongs to sample m - 5104 of in; it can come up to
// 168 samples later than 5104 samples after it, because the null symbol is longer than the others.
//
// pr: phase reference symbol, 2 bits (quarter turns) per carrier, carrier -768 first. Without it the bits are right all the same, but
// out has unknown carrier phases and track_clock must stay 0. nco: carrier offset, one turn = 2**32 per sample, to be known to 50 Hz;
// track_nco then holds it. track_clock moves the window at the null symbol, so that the mean of all
// echoes sits in the middle of the guard interval; frame_shift tells by how many samples. The clean signal has that mean delay.
// It needs 63 clocks per sample.
// soft_*: positive = 0. soft_n is the QPSK symbol after frequency deinterleaving: bit soft_n and bit soft_n + 1536 of the OFDM symbol.
module dab_remod #(
    parameter SYMBOLS = 76
) (
    input  wire               clk,
    input  wire               rst,
    input  wire               run,
    input  wire        [31:0] nco,
    input  wire               track_nco,
    input  wire               track_clock,
    input  wire               tw_we,
    input  wire               pr_we,
    input  wire        [15:0] tab_addr,
    input  wire        [17:0] tab_a,
    input  wire        [17:0] tab_b,
    output wire               table_err,
    input  wire               in_valid,
    input  wire signed [15:0] in_re,
    input  wire signed [15:0] in_im,
    output reg                out_valid,
    output reg signed  [15:0] out_re,
    output reg signed  [15:0] out_im,
    output reg                soft_valid,
    output reg         [ 6:0] soft_sym,
    output reg         [10:0] soft_n,
    output reg signed  [ 3:0] soft_re,
    output reg signed  [ 3:0] soft_im,
    output reg                sym_valid,
    output reg         [ 6:0] sym_no,
    output reg signed  [31:0] sym_freq,
    output reg signed  [ 7:0] frame_shift,
    output reg         [47:0] sym_size,
    output reg         [47:0] sym_apart,
    output reg                late,
    output reg                ovf
);
    localparam SYM = 2552;
    localparam NULL_LEN = 2656;
    localparam NULL_SYM = SYMBOLS;
    localparam FROM = 248;  // the window begins 256 samples before the useful part
    localparam signed [17:0] AMP = 18'sd3000, AMP45 = 18'sd2121;
    assign table_err = (tw_we & (tab_addr >= 512)) | (pr_we & (tab_addr >= 1536));

    // --- place in the frame ---
    wire off = rst | ~run;
    reg [11:0] c;
    reg [6:0] l, l1, l2;
    reg [1:0] seen;
    reg fill_b;
    reg signed [7:0] shift;
    wire signed [12:0] null_len = NULL_LEN + shift;
    wire is_null = (l == NULL_SYM);
    wire take = in_valid & ~off;
    wire turn = take & (is_null ? ({1'b0, c} == null_len - 1) : (c == SYM - 1));
    wire out_null = (seen != 2) | (l2 == NULL_SYM);
    reg [31:0] acc_in, acc_out, f0, f1, f_out, base1, base2;
    // phi: phase of the symbol against the reference, omega: its change per symbol
    reg signed [31:0] f_fix, phi, omega;
    wire [31:0] f_new = nco + f_fix;
    always @(posedge clk)
        if (off) begin
            c       <= 12'd0;
            l       <= 7'd0;
            l1      <= NULL_SYM;
            l2      <= NULL_SYM;
            seen    <= 2'd0;
            fill_b  <= 1'b0;
            acc_in  <= 32'd0;
            acc_out <= 32'd0;
            base1   <= 32'd0;
            base2   <= 32'd0;
            f0      <= nco;
            f1      <= nco;
            f_out   <= nco;
        end else if (take) begin
            c       <= turn ? 12'd0 : c + 1'b1;
            acc_in  <= acc_in + f0;
            acc_out <= acc_out + f_out;
            if (turn) begin
                l       <= is_null ? 7'd0 : l + 1'b1;
                l1      <= l;
                l2      <= l1;
                fill_b  <= ~fill_b;
                if (seen != 2) seen <= seen + 1'b1;
                f0      <= f_new;
                f1      <= f0;
                f_out   <= f1;
                base1   <= acc_in + f0;
                base2   <= base1;
                acc_out <= base2 + phi;
            end
        end

    // --- samples in and out share one CORDIC, the angles of sums use its free clocks ---
    reg [8:0] owe;
    reg [1:0] gap;
    wire feed = in_valid & ~rst;
    wire extra = (off | out_null) & (owe != 0) & ~in_valid & (gap == 0);
    wire emit = (feed & (off | out_null | (c < SYM))) | extra;
    always @(posedge clk)
        if (rst) begin
            owe <= 9'd0;
            gap <= 2'd0;
        end else begin
            owe <= owe + feed - emit;
            gap <= emit ? 2'd3 : (gap != 0) ? gap - 1'b1 : 2'd0;
        end

    reg [10:0] s_adr, side_adr;
    reg t0, t0_fill, t0_emit, t0_live, t0_side, t0_tail, t1, t1_live, t1_side, t1_tail;
    reg [7:0] side_a, side_a1;
    reg signed [15:0] z_re, z_im;
    reg [31:0] ph_in, ph_out, ph_out_1;
    wire [35:0] side_q, d_mem;
    wire [35:0] d_word = t1_tail ? side_q : d_mem;
    always @(posedge clk) begin
        t0       <= take;
        t0_fill  <= take & ~is_null & (c >= FROM) & (c < FROM + 2048);
        t0_emit  <= emit;
        t0_live  <= feed & ~off & ~out_null & (c < SYM);
        t0_side  <= take & (c >= FROM) & (c < FROM + 256);
        t0_tail  <= (c >= FROM + 2048);
        side_a   <= c[7:0] - FROM;
        s_adr    <= c - FROM;
        z_re     <= in_re;
        z_im     <= in_im;
        ph_in    <= -acc_in;
        ph_out   <= acc_out;
        t1       <= t0_emit & ~rst;
        t1_live  <= t0_live;
        t1_side  <= t0_side;
        t1_tail  <= t0_tail;
        side_a1  <= side_a;
        ph_out_1 <= ph_out;
    end
    // the end of a symbol is the same as its guard interval, but there the next one has already been written
    ram_sdp #(.W(36), .DEPTH(256), .AW(8)) u_side (
        .clk(clk), .we(t1_side), .waddr(side_a1), .wdata(d_mem), .re(1'b1), .raddr(side_a), .rdata(side_q)
    );
    reg ask, ask_vec;
    reg [31:0] ask_ph;
    reg signed [17:0] ask_re, ask_im;
    wire ask_now = ask & ~t0 & ~t1;
    wire signed [17:0] zx_re = z_re, zx_im = z_im;
    wire signed [21:0] cs_x, cs_y;
    wire signed [23:0] cs_z;
    cordic_unscaled u_smp (
        .clk(clk), .rst(rst), .in_valid(1'b1), .out_valid(), .in_vec(ask_now & ask_vec), .in_x(t1 ? d_word[35:18] : t0 ? zx_re : ask_re),
        .in_y(t1 ? d_word[17:0] : t0 ? zx_im : ask_im), .in_phase(t1 ? ph_out_1 : t0 ? ph_in : ask_ph), .out_x(cs_x), .out_y(cs_y), .out_z(cs_z)
    );
    wire cs_fill, cs_emit, cs_live, cs_ang;
    wire [10:0] cs_adr;
    delay_line #(.W(15), .D(16)) u_cst (
        .clk(clk), .en(1'b1), .d({t0_fill & ~rst, t1, t1_live, ask_now, s_adr}), .q({cs_fill, cs_emit, cs_live, cs_ang, cs_adr})
    );
    wire [17:0] fi_re, fi_im;
    wire [15:0] ou_re, ou_im;
    wire [3:0] cs_o;
    requant #(.IN_W(22), .OUT_W(18), .SH_W(2)) u_fre (.a(cs_x), .sh(2'd2), .y(fi_re), .ovf(cs_o[0]));
    requant #(.IN_W(22), .OUT_W(18), .SH_W(2)) u_fim (.a(cs_y), .sh(2'd2), .y(fi_im), .ovf(cs_o[1]));
    requant #(.IN_W(22), .OUT_W(16), .SH_W(2)) u_ore (.a(cs_x), .sh(2'd3), .y(ou_re), .ovf(cs_o[2]));
    requant #(.IN_W(22), .OUT_W(16), .SH_W(2)) u_oim (.a(cs_y), .sh(2'd3), .y(ou_im), .ovf(cs_o[3]));
    always @(posedge clk) begin
        out_valid <= cs_emit & ~rst;
        if (cs_emit) begin
            out_re <= cs_live ? ou_re : 16'd0;
            out_im <= cs_live ? ou_im : 16'd0;
        end
    end

    // --- one buffer takes samples and gives the rebuilt ones, the other one is worked on ---
    localparam [2:0] IDLE = 0, FWD = 1, TURNS = 2, CARRIERS = 3, NORM = 4, ANGLE = 5, SLOPES = 6, INV = 7;
    reg [2:0] st;
    reg go, slopes, w_we, again;
    reg [10:0] w_adr;
    reg [35:0] w_data;
    wire [10:0] r_adr;
    wire [1:0] f_busy, f_ovf;
    wire [35:0] q[0:1];
    genvar g;
    generate
        for (g = 0; g < 2; g = g + 1) begin : buffer
            wire filling = (fill_b == g);
            fft_unsorted #(.LOG2_N(11), .W(18)) u_fft (
                .clk(clk), .rst(off), .tw_we(tw_we), .tw_addr(tab_addr), .tw_cos(tab_a), .tw_sin(tab_b), .start(go & ~filling),
                .inverse(st == INV), .busy(f_busy[g]), .we(filling ? cs_fill : w_we), .waddr(filling ? cs_adr : w_adr),
                .wdata(filling ? {fi_re, fi_im} : w_data), .raddr(filling ? s_adr : r_adr), .rdata(q[g]), .ovf(f_ovf[g])
            );
        end
    endgenerate
    assign d_mem = q[fill_b];
    wire [35:0] x_word = q[~fill_b];
    wire busy = f_busy[~fill_b];

    // --- the carriers in the order of the frequency interleaver: d = 13 d + 511 modulo 2048 ---
    reg [10:0] d, i, n;
    reg [5:0] u;
    wire on = (d >= 256) & (d <= 1792) & (d != 1024);
    wire [10:0] bin = d - 11'd1024;
    wire [10:0] idx = d - ((d > 1024) ? 11'd257 : 11'd256);
    function [10:0] reversed;
        input [10:0] v;
        integer b;
        for (b = 0; b < 11; b = b + 1) reversed[b] = v[10-b];
    endfunction
    assign r_adr = reversed(bin);
    wire first = (l1 == 0);
    reg fresh;  // no reference yet
    reg moved;  // the window has moved: the reference shows the carrier phase in the middle of the band only
    wire renew = fresh | (moved & first);
    wire middle = (bin < 128) | (bin > 1920);
    reg h_we;
    reg [38:0] h_d;
    wire [38:0] h_q;
    wire [1:0] pr_q;
    ram_sdp #(.W(39), .DEPTH(1536), .AW(11)) u_h (.clk(clk), .we(h_we), .waddr(idx), .wdata(h_d), .re(1'b1), .raddr((st == SLOPES) ? i : idx), .rdata(h_q));
    ram_sdp #(.W(2), .DEPTH(1536), .AW(11)) u_pr (
        .clk(clk), .we(pr_we & ~table_err), .waddr(tab_addr[10:0]), .wdata(tab_b[1:0]), .re(1'b1), .raddr(idx), .rdata(pr_q)
    );
    wire [2:0] turned = first ? {pr_q, 1'b0} : h_q[2:0];
    reg [2:0] now;

    // phi and the eighths of a turn after it
    reg [35:0] eighth[0:7];
    reg [2:0] got;
    reg [3:0] sent;
    function signed [17:0] level;
        input [2:0] a;
        case (a)
            3'd0: level = AMP;
            3'd1, 3'd7: level = AMP45;
            3'd2, 3'd6: level = 18'sd0;
            3'd3, 3'd5: level = -AMP45;
            default: level = -AMP;
        endcase
    endfunction
    wire signed [19:0] tu_re = (cs_x + 22'sd2) >>> 2, tu_im = (cs_y + 22'sd2) >>> 2;
    reg m_go, m_conj;
    reg signed [17:0] ma_re, ma_im, mb_re, mb_im;
    wire signed [36:0] m_re, m_im;
    cmul_serial #(.W(18)) u_mul (
        .clk(clk), .start(m_go), .conj_b(m_conj), .a_re(ma_re), .a_im(ma_im), .b_re(mb_re), .b_im(mb_im), .done(), .y_re(m_re), .y_im(m_im)
    );
    wire signed [19:0] unit_re = (m_re + 37'sd65536) >>> 17, unit_im = (m_im + 37'sd65536) >>> 17;
    function signed [17:0] clip;
        input signed [19:0] v;
        clip = (v > 131071) ? 18'sd131071 : (v < -131071) ? -18'sd131071 : v[17:0];
    endfunction
    reg signed [17:0] h_re, h_im, y_re, y_im;
    wire signed [18:0] far_re = y_re - h_re, far_im = y_im - h_im;
    wire signed [17:0] h_new_re = h_re + ((far_re + 19'sd4) >>> 3), h_new_im = h_im + ((far_im + 19'sd4) >>> 3);
    // the cell to send, turned for the early window
    wire [2:0] cell_a = now - bin[2:0];
    wire signed [17:0] cell_re = level(cell_a), cell_im = level(cell_a - 3'd2);
    wire signed [36:0] a_re = m_re[36] ? -m_re : m_re, a_im = m_im[36] ? -m_im : m_im;
    // the decided phase, relative to the last symbol
    wire [2:0] quad = first ? 3'd0 : m_im[36] ? (m_re[36] ? 3'd5 : 3'd7) : (m_re[36] ? 3'd3 : 3'd1);
    wire [2:0] quad_now = now + quad;
    reg signed [47:0] e_re, e_im;
    reg [47:0] size, apart;
    reg [5:0] soft_sh, size_top;
    wire signed [36:0] half_step = (37'sd1 <<< soft_sh) >>> 1;
    wire signed [36:0] so_re = (m_re + half_step) >>> soft_sh, so_im = (m_im + half_step) >>> soft_sh;
    integer b;
    always @* begin
        size_top = 6'd0;
        for (b = 14; b < 48; b = b + 1) if (size[b]) size_top = b - 13;
    end
    wire normal = ~|{e_re, e_im} | (e_re[47] != e_re[46]) | (e_im[47] != e_im[46]);
    wire signed [31:0] angle = {cs_z, 8'd0};
    // samples that the window is late; it should show 256 samples = 1/8 turn from carrier to carrier
    wire signed [11:0] slip = $signed(angle[31:20] + 12'd1) >>> 1;
    wire signed [11:0] window = slip + 12'sd256;

    always @(posedge clk) begin
        go         <= 1'b0;
        m_go       <= 1'b0;
        w_we       <= 1'b0;
        h_we       <= 1'b0;
        soft_valid <= 1'b0;
        sym_valid  <= 1'b0;
        if (ask_now) ask <= 1'b0;
        late <= turn & (st != IDLE);
        ovf  <= |f_ovf | (cs_fill & |cs_o[1:0]) | (cs_live & |cs_o[3:2]);
        if (off) begin
            st      <= IDLE;
            fresh   <= 1'b1;
            ask     <= 1'b0;
            shift   <= 8'sd0;
            moved   <= 1'b0;
            phi     <= 32'sd0;
            omega   <= 32'sd0;
            f_fix   <= 32'sd0;
            soft_sh <= 6'd0;
            frame_shift <= 8'sd0;
        end else if (turn) begin
            if (is_null) begin
                shift       <= 8'sd0;
                moved       <= (shift != 0);
                frame_shift <= shift;
            end
            st    <= is_null ? IDLE : FWD;
            sent  <= 4'd0;
            got   <= 3'd0;
            phi   <= phi + omega;
            go    <= ~is_null;
        end else
            case (st)
                FWD: begin
                    again  <= fresh;
                    slopes <= 1'b0;
                    if (~go & ~busy) st <= TURNS;
                end
                TURNS: begin
                    d     <= 11'd0;
                    i     <= 11'd0;
                    n     <= 11'd0;
                    u     <= 6'd0;
                    e_re  <= 48'sd0;
                    e_im  <= 48'sd0;
                    size  <= 48'd0;
                    apart <= 48'd0;
                    if (~ask & ~sent[3]) begin
                        ask     <= 1'b1;
                        ask_vec <= 1'b0;
                        ask_re  <= 18'sd79591;
                        ask_im  <= 18'sd0;
                        ask_ph  <= phi + {sent[2:0], 29'd0};
                        sent    <= sent + 1'b1;
                    end
                    if (cs_ang) begin
                        eighth[got] <= {clip(tu_re), clip(tu_im)};
                        got         <= got + 1'b1;
                        if (&got) st <= CARRIERS;
                    end
                end
                CARRIERS: begin
                    u <= u + 1'b1;
                    case (u)
                        6'd1: begin
                            // reference as it should look now
                            now            <= turned;
                            {h_re, h_im}   <= h_q[38:3];
                            {ma_re, ma_im} <= h_q[38:3];
                            {mb_re, mb_im} <= eighth[turned];
                            m_conj         <= 1'b0;
                            m_go           <= 1'b1;
                        end
                        6'd11: begin
                            mb_re          <= clip(unit_re);
                            mb_im          <= clip(unit_im);
                            {ma_re, ma_im} <= x_word;
                            m_conj         <= 1'b1;
                            m_go           <= 1'b1;
                        end
                        6'd21: begin
                            now            <= now + quad;
                            {mb_re, mb_im} <= eighth[quad_now];
                            m_go           <= again;
                            if (~again) u  <= 6'd33;
                            soft_re    <= (so_re > 7) ? 4'sd7 : (so_re < -7) ? -4'sd7 : so_re[3:0];
                            soft_im    <= (so_im > 7) ? 4'sd7 : (so_im < -7) ? -4'sd7 : so_im[3:0];
                            soft_n     <= n;
                            soft_sym   <= l1;
                            soft_valid <= on & ~first & again;
                            if (on) begin
                                n     <= n + 1'b1;
                                size  <= size + a_re + a_im;
                                apart <= apart + ((a_re > a_im) ? a_re - a_im : a_im - a_re);
                                if (middle | ~moved) case (quad)
                                    3'd0: {e_re, e_im} <= {e_re + m_re, e_im + m_im};
                                    3'd1: {e_re, e_im} <= {e_re + m_re + m_im, e_im + m_im - m_re};
                                    3'd3: {e_re, e_im} <= {e_re - m_re + m_im, e_im - m_re - m_im};
                                    3'd5: {e_re, e_im} <= {e_re - m_re - m_im, e_im + m_re - m_im};
                                    default: {e_re, e_im} <= {e_re + m_re - m_im, e_im + m_re + m_im};
                                endcase
                            end
                        end
                        6'd31: begin
                            y_re <= clip(unit_re);
                            y_im <= clip(unit_im);
                        end
                        6'd32: begin
                            h_we   <= on;
                            h_d    <= {renew ? {y_re, y_im} : {h_new_re, h_new_im}, now};
                            w_we   <= 1'b1;
                            w_adr  <= r_adr;
                            w_data <= on ? {cell_re, cell_im} : 36'd0;
                        end
                        6'd33: begin
                            u <= 6'd0;
                            d <= {d[7:0], 3'd0} + {d[8:0], 2'd0} + d + 11'd511;
                            i <= i + 1'b1;
                            if (&i & ~again) st <= NORM;
                            if (&i & again) begin
                                st        <= (first & track_clock) ? SLOPES : INV;
                                u         <= 6'd0;
                                e_re      <= 48'sd0;
                                e_im      <= 48'sd0;
                                fresh     <= 1'b0;
                                moved     <= 1'b0;
                                soft_sh   <= size_top;
                                sym_valid <= 1'b1;
                                sym_no    <= l1;
                                sym_freq  <= f1;
                                sym_size  <= size;
                                sym_apart <= apart;
                            end
                        end
                        default: ;
                    endcase
                end
                NORM:
                if (normal) begin
                    ask     <= 1'b1;
                    ask_vec <= 1'b1;
                    ask_ph  <= 32'd0;
                    ask_re  <= $signed(e_re[47:30]) >>> 1;
                    ask_im  <= $signed(e_im[47:30]) >>> 1;
                    st      <= ANGLE;
                end else {e_re, e_im} <= {e_re <<< 1, e_im <<< 1};
                ANGLE:
                if (cs_ang) begin
                    sent <= 4'd0;
                    if (slopes) begin
                        shift <= (window > 64) ? -8'sd64 : (window < -64) ? 8'sd64 : (window > 1 || window < -1) ? -window[7:0] : 8'sd0;
                        st    <= INV;
                    end else begin
                        phi   <= phi + angle;
                        again <= 1'b1;
                        st    <= TURNS;
                        // after the null symbol the angle tells nothing about the frequency
                        if (~first) omega <= omega + (angle >>> 2);
                    end
                end
                SLOPES: begin
                    // every reference times the conjugate of its neighbour; at 768 the empty carrier lies between
                    slopes <= 1'b1;
                    u      <= (u == 12) ? 6'd0 : u + 1'b1;
                    if (u == 1) begin
                        {ma_re, ma_im} <= h_q[38:3];
                        {mb_re, mb_im} <= {ma_re, ma_im};
                        m_conj         <= 1'b1;
                        m_go           <= 1'b1;
                    end
                    if (u == 12) begin
                        i <= i + 1'b1;
                        if (i != 0 && i != 768) {e_re, e_im} <= {e_re + m_re, e_im + m_im};
                        if (i == 1535) st <= NORM;
                    end
                end
                INV: begin
                    if (~sent[0]) go <= 1'b1;
                    sent <= 4'd1;
                    if (sent[0] & ~go & ~busy) begin
                        st   <= IDLE;
                        sent <= 4'd0;
                        // once per frame the change per symbol goes to the oscillator: omega / 2552
                        if (l1 == SYMBOLS - 1 && track_nco) begin
                            f_fix <= f_fix + (omega >>> 12) + (omega >>> 13);
                            omega <= 32'sd0;
                        end
                    end
                end
                default: ;
            endcase
    end
endmodule
