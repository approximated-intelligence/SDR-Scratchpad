`default_nettype none
// dvbt2_remod: receiver for the OFDM symbols of DVB-T2 (EN 302 755, SISO) that also builds the transmitted signal again.
//
// in: 64/7 MS/s for 8 MHz channels, the first sample after run belongs to the guard interval of the first P2 symbol. A frame has frame_len
// symbols, the first n_p2 of them P2, then gap samples that are not looked at (2048 for P1). Every symbol is transformed, equalised with
// a table (eq, one word per carrier) and turned back by the phase and slope of its pilots. Then every cell is decided and the ideal
// cells are transformed back: out is the clean signal, two symbols later. tick: one for every sample that came in, with tick_on for those since run; out_valid: a sample of a
// symbol; out_end: the last one of a frame, gap samples are missing behind it.
// Cells of P2 symbols, of the last symbol of a frame with closing = 1 and reserved tones are not decided: they go out as received and
// equalised. All other cells have to use the same constellation, not rotated. qam: 0 QPSK, 1 16-QAM, 2 64-QAM, 3 256-QAM.
// guard: guard interval in 1/256 of the useful time: 2, 8, 16, 19, 32, 38 or 64. half: carriers on each side of the middle one.
// recip = 2**26 / half. dx, dy: pilot pattern. m_mid, m_low: (carrier - K_ext) mod dx*dy of the middle and the lowest carrier. prbs_mid,
// prbs_low: state of the pilot sequence there. amp_sp, amp_cp: 13273 * size of scattered and continual pilots.
// kind table, one word per carrier from the lowest up: bit 0 continual pilot, bit 1 reserved tone, as
// listed in the standard. pn table: 16 bits of the frame
// sequence per word, the first one in bit 0.
// cell_valid: cell before the decision, 21859 = 1; first the carriers from the middle up, then with cell_low those below it.
// sym_valid ends the symbol, sym_parity is its number modulo 2, sym_no its place in the frame, like row_no for the row. row: the scattered pilots of one symbol, or with row_auto = 0 the carriers
// with remainder row_first of dx*dy, for the processor. Of symbols that are not decided: every 12th carrier (dx = 24: every 24th).
// A symbol takes 2 passes of N + 100 clocks and 2 transforms: 91000 clocks for N = 16384, 198000 for 32768. The shortest symbol of
// 16384 has 289000 clocks of 160 MHz, that of 32768 578000. Smaller ones are for the test bench.
module dvbt2_remod #
(
  parameter LOG2_N = 14,
  parameter TAG_W = 16,
  parameter MUL3 = 0,
  parameter RW = LOG2_N - 3
)
(
  input wire clk,
  input wire rst,
  input wire run,
  input wire [31:0] nco,
  input wire [1:0] qam,
  input wire [6:0] guard,
  input wire [11:0] frame_len,
  input wire [12:0] gap,
  input wire [3:0] n_p2,
  input wire closing,
  input wire [LOG2_N-1:0] half,
  input wire [17:0] recip,
  input wire [4:0] dx,
  input wire [4:0] dy,
  input wire [6:0] m_mid,
  input wire [6:0] m_low,
  input wire [10:0] prbs_mid,
  input wire [10:0] prbs_low,
  input wire [17:0] amp_sp,
  input wire [17:0] amp_cp,
  input wire dc_zero,
  input wire track_clock,
  input wire tw_we,
  input wire [15:0] tw_addr,
  input wire eq_we,
  input wire [15:0] eq_addr,
  input wire kind_we,
  input wire pn_we,
  input wire [17:0] tab_a,
  input wire [17:0] tab_b,
  input wire in_valid,
  input wire signed [15:0] in_re,
  input wire signed [15:0] in_im,
  output reg tick,
  output reg tick_on,
  output reg out_valid,
  output reg out_end,
  output reg signed [15:0] out_re,
  output reg signed [15:0] out_im,
  input wire [6:0] row_first,
  input wire row_auto,
  input wire row_done,
  output reg row_valid,
  output reg [TAG_W-1:0] row_tag,
  output reg [11:0] row_no,
  input wire [RW-1:0] row_adr,
  output wire [35:0] row_data,
  output reg sym_valid,
  output reg [TAG_W-1:0] sym_tag,
  output reg [31:0] sym_phase,
  output reg [31:0] sym_slope,
  output reg [1:0] sym_stretch,
  output reg [11:0] sym_no,
  output reg [39:0] sym_distance,
  output reg late,
  output reg ovf,
  output wire cell_valid,
  output wire cell_low,
  output reg signed [17:0] cell_re,
  output reg signed [17:0] cell_im,
  output wire sym_parity,
  output wire [47:0] mer_err_pwr,
  output wire [47:0] mer_ref_pwr
);

  localparam N = 1 << LOG2_N;
  localparam N_CAR = 435 * (N / 512) + 1;
  localparam SW = LOG2_N - 4;
  wire [LOG2_N-1:0] g_len;assign g_len = guard << (LOG2_N - 8);
  reg [LOG2_N:0] sym_len;reg [LOG2_N:0] centre;reg [LOG2_N-1:0] g_reg;reg [LOG2_N-1:0] early;
  always @(posedge clk) begin
    g_reg <= g_len;
    early <= g_len >> 2;
    sym_len <= N + g_len;
    centre <= g_len - (g_len >> 2) + N / 2;
  end
  localparam AW = LOG2_N - 1;
  localparam CW = LOG2_N + 1;
  localparam KW = LOG2_N;
  localparam US = 32 - LOG2_N;
  localparam UNIT = 1 << US;
  localparam signed [31:0] MOVE = 3 * (UNIT / 4);
  localparam LC = 17;
  wire off;assign off = rst | ~run;
  reg [CW-1:0] c;
  reg [TAG_W-1:0] p;
  reg signed [1:0] stretch;reg signed [1:0] stretch_1;
  reg [31:0] f0;reg [31:0] f1;reg [31:0] f_out;reg [31:0] base0;reg [31:0] base1;reg [31:0] acc_in;reg [31:0] acc_out;
  reg in_gap;reg [12:0] g_cnt;
  reg [11:0] l_f;reg [11:0] l_q;reg [4:0] y_f;reg [6:0] sp_f;reg [6:0] sp;
  reg last_a;reg last_b;
  wire l_last;assign l_last = l_f == frame_len - 1'b1;
  reg signed [31:0] th;reg signed [31:0] step;reg signed [31:0] step_c;
  reg signed [2:0] delay;
  reg signed [31:0] th_out;reg signed [31:0] step_out;reg signed [31:0] phi;
  wire signed [CW:0] c_x;assign c_x = { 1'b0, c };
  wire at_last;assign at_last = c_x == $signed({ 1'b0, sym_len }) - 1 + stretch;
  wire take;assign take = in_valid & ~off;
  wire fill;assign fill = take & ~in_gap;
  wire turn;assign turn = fill & at_last;
  wire signed [31:0] f1_s;assign f1_s = f1;
  wire signed [31:0] moved;assign moved = (delay[0] ? f1_s : 32'sd0) + (delay[1] ? f1_s <<< 1 : 32'sd0) - (delay[2] ? f1_s <<< 2 : 32'sd0);

  always @(posedge clk) if(off) begin
    in_gap <= 1'b0;
    g_cnt <= 13'd0;
    l_f <= 12'd0;
    l_q <= 12'd0;
    y_f <= 5'd0;
    sp_f <= 7'd0;
    sp <= 7'd0;
    last_a <= 1'b0;
    last_b <= 1'b0;
    c <= { CW{ 1'b0 } };
    p <= { TAG_W{ 1'b0 } };
    acc_in <= 32'd0;
    base0 <= 32'd0;
    base1 <= 32'd0;
    f0 <= nco;
    f1 <= 32'd0;
    f_out <= 32'd0;
    acc_out <= 32'd0;
    phi <= 32'd0;
    th_out <= 32'd0;
    step_out <= 32'd0;
  end else if(take) begin
    acc_in <= acc_in + f0;
    if(in_gap) begin
      base0 <= acc_in + f0;
      g_cnt <= g_cnt - 1'b1;
      if(g_cnt == 13'd1) in_gap <= 1'b0;
    end else begin
      c <= (at_last)? { CW{ 1'b0 } } : c + 1'b1;
      if(at_last) begin
        p <= p + 1'b1;
        f0 <= nco;
        f1 <= f0;
        f_out <= f1;
        base0 <= acc_in + f0;
        base1 <= base0;
        acc_out <= base1 + moved;
        th_out <= th;
        step_out <= step;
        phi <= th - step_c;
        in_gap <= l_last & (gap != 13'd0);
        g_cnt <= gap;
        l_q <= l_f;
        sp <= sp_f;
        last_a <= l_last;
        last_b <= last_a;
        l_f <= (l_last)? 12'd0 : l_f + 1'b1;
        y_f <= (l_last | (y_f == dy - 1'b1))? 5'd0 : y_f + 1'b1;
        sp_f <= (l_last | (y_f == dy - 1'b1))? 7'd0 : sp_f + dx;
      end else begin
        acc_out <= acc_out + f_out;
        phi <= (c == centre - 1'b1)? th_out : phi + ((c < centre)? step_out : step);
      end
    end
  end

  wire fill_b;assign fill_b = p[0];
  reg [LOG2_N-1:0] s_adr;
  reg [LOG2_N-1:0] r_adr;
  reg fw_we;reg w_we;
  reg [LOG2_N-1:0] fw_adr;reg [LOG2_N-1:0] w_adr;
  reg [35:0] fw_data;reg [35:0] w_data;
  wire [35:0] d_word_mem;
  wire [LOG2_N-1:0] c_adr;assign c_adr = (c < g_reg)? c - g_reg :
                 (c >= sym_len)? N - 1 : c - g_reg;
  reg t0;reg t1;reg t0_run;reg t1_run;reg t0_out;reg t1_out;reg t0_end;reg t1_end;reg t0_on;reg t1_on;reg t0_fill;reg t0_early;reg t1_early;reg t0_tail;reg t1_tail;
  reg signed [15:0] z_re;reg signed [15:0] z_im;
  reg [31:0] ph_in;reg [31:0] ph_out;reg [31:0] ph_out_1;
  reg [SW-1:0] side_a;reg [SW-1:0] side_a1;
  wire [CW-1:0] c_side;assign c_side = c - (g_reg - early);
  wire [35:0] side_q;
  wire [35:0] d_word;assign d_word = (t1_tail)? side_q : d_word_mem;

  always @(posedge clk) begin
    t0 <= in_valid & ~rst;
    t0_run <= take;
    t0_out <= fill;
    t0_on <= fill & |p[TAG_W-1:1];
    t0_end <= turn & last_b;
    t0_fill <= fill & (c >= g_reg - early) & (c < sym_len - early);
    t0_early <= fill & (c >= g_reg - early) & (c < g_reg);
    t0_tail <= c >= sym_len - early;
    // the same place for a word that comes too early and for the end of the symbol that needs it
    side_a <= (c >= sym_len)? early - 1'b1 : (c >= sym_len - early)? c - (sym_len - early) : c_side[SW-1:0];
    z_re <= in_re;
    z_im <= in_im;
    s_adr <= c_adr;
    ph_in <= -acc_in;
    ph_out <= acc_out + phi;
    t1 <= t0 & ~rst;
    t1_on <= t0_on;
    t1_run <= t0_run;
    t1_out <= t0_out;
    t1_end <= t0_end;
    t1_early <= t0_early;
    t1_tail <= t0_tail;
    ph_out_1 <= ph_out;
    side_a1 <= side_a;
  end


  ram_sdp
  #(
    .W(36),
    .DEPTH(1 << SW),
    .AW(SW)
  )
  u_side
  (
    .clk(clk),
    .we(t1_early),
    .waddr(side_a1),
    .wdata(d_word),
    .re(1'b1),
    .raddr(side_a),
    .rdata(side_q)
  );

  wire signed [17:0] zx_re;assign zx_re = z_re;
  wire signed [17:0] zx_im;assign zx_im = z_im;
  wire signed [21:0] cs_x;wire signed [21:0] cs_y;
  wire signed [23:0] cs_z;
  wire cs_vld;

  cordic_unscaled
  u_smp (
    .rst(rst),
    .in_valid(t0 & t0_fill | t1),
    .out_valid(cs_vld),
    .clk(clk),
    .in_vec(1'b0),
    .in_x((t1)? d_word[35:18] : zx_re),
    .in_y((t1)? d_word[17:0] : zx_im),
    .in_phase((t1)? ph_out_1 : ph_in),
    .out_x(cs_x),
    .out_y(cs_y),
    .out_z(cs_z)
  );

  wire [5:0] cs_t;
  wire [LOG2_N-1:0] cs_adr;



  delay_line
  #(
    .W(6 + LOG2_N),
    .D(LC - 1)
  )
  u_cst
  (
    .clk(clk),
    .en(1'b1),
    .d({ t1_run, t1_out, t1_end, t0 & t0_fill, t1, t1_on, s_adr }),
    .q({ cs_t, cs_adr })
  );

  wire [17:0] fi_re;wire [17:0] fi_im;
  wire [15:0] ou_re;wire [15:0] ou_im;
  wire [3:0] cs_o;

  requant
  #(
    .IN_W(22),
    .OUT_W(18),
    .SH_W(2)
  )
  u_fre
  (
    .a(cs_x),
    .sh(2'd2),
    .y(fi_re),
    .ovf(cs_o[0])
  );


  requant
  #(
    .IN_W(22),
    .OUT_W(18),
    .SH_W(2)
  )
  u_fim
  (
    .a(cs_y),
    .sh(2'd2),
    .y(fi_im),
    .ovf(cs_o[1])
  );


  requant
  #(
    .IN_W(22),
    .OUT_W(16),
    .SH_W(2)
  )
  u_ore
  (
    .a(cs_x),
    .sh(2'd3),
    .y(ou_re),
    .ovf(cs_o[2])
  );


  requant
  #(
    .IN_W(22),
    .OUT_W(16),
    .SH_W(2)
  )
  u_oim
  (
    .a(cs_y),
    .sh(2'd3),
    .y(ou_im),
    .ovf(cs_o[3])
  );


  always @(posedge clk) begin
    fw_we <= cs_vld & cs_t[2] & ~off;
    fw_adr <= cs_adr;
    fw_data <= { fi_re, fi_im };
    tick <= cs_vld & cs_t[1] & ~rst;
    tick_on <= cs_t[5];
    out_valid <= cs_vld & cs_t[1] & cs_t[4] & ~off;
    out_end <= cs_t[3];
    if(cs_t[1]) begin
      out_re <= (cs_t[0] & ~off)? ou_re : 16'd0;
      out_im <= (cs_t[0] & ~off)? ou_im : 16'd0;
    end
  end

  localparam [3:0] IDLE = 0;localparam [3:0] FWD = 1;localparam [3:0] PASS1 = 2;localparam [3:0] SUMS = 3;localparam [3:0] ANGLE = 4;localparam [3:0] SLOPE = 5;localparam [3:0] STEP = 6;localparam [3:0] MOVES = 7;localparam [3:0] PASS2 = 8;localparam [3:0] INV = 9;
  reg [3:0] st;
  reg go;
  reg [TAG_W-1:0] q;
  reg [LOG2_N-1:0] b;
  reg issue;
  reg [5:0] w;
  wire second;assign second = st == PASS2;
  reg f_go;
  reg [31:0] slope;
  reg signed [31:0] d_phase;reg signed [31:0] d_slope;reg signed [31:0] now;
  reg signed [2:0] delay_n;
  reg [6:0] m;reg [4:0] md;
  reg open_sym;reg p2;reg pn;
  reg [10:0] prbs;
  reg [KW-1:0] kn;
  reg signed [31:0] ph_a;reg signed [31:0] ph_b;reg signed [31:0] inc_a;reg signed [31:0] inc_b;
  wire b_top;assign b_top = b == N / 2 - 1;
  wire b_low;assign b_low = b == N - 1'b1 - half;

  function [LOG2_N-1:0] reversed;
    input [LOG2_N-1:0] v;
    integer i;
    for(i=0; i<LOG2_N; i=i+1) reversed[i] = v[LOG2_N - 1 - i];
  endfunction

  reg a_vld;reg a_vec;
  reg a_act;reg a_pos;reg a_neg;reg a_known;reg a_sp;reg a_sgn;reg a_row;
  reg [KW-1:0] a_k;
  reg [31:0] a_pha;reg [31:0] a_phb;reg [31:0] a_pha_1;
  wire act;assign act = (b <= half) | (b >= N - half);
  reg [6:0] per;reg [4:0] md_per;
  wire scattered;assign scattered = (open_sym)? md == 5'd0 : m == sp;
  wire edges;assign edges = ~open_sym & ((kn == { KW{ 1'b0 } }) | (kn == { half[KW-2:0], 1'b0 }));
  wire [6:0] row_want;assign row_want = (row_auto)? sp : row_first;
  wire a_cont;wire a_resv;
  // reserved tones move like the scattered pilots, counted from the lowest carrier
  reg [6:0] resv_shift;
  always @(posedge clk) resv_shift <= (sp >= m_low)? sp - m_low : sp - m_low + per;

  ram_sdp
  #(
    .W(1),
    .DEPTH(N_CAR),
    .AW(KW)
  )
  u_cont
  (
    .clk(clk),
    .we(kind_we & (eq_addr < N_CAR)),
    .waddr(eq_addr[KW-1:0]),
    .wdata(tab_b[0]),
    .re(1'b1),
    .raddr(kn),
    .rdata(a_cont)
  );


  ram_sdp
  #(
    .W(1),
    .DEPTH(N_CAR),
    .AW(KW)
  )
  u_resv
  (
    .clk(clk),
    .we(kind_we & (eq_addr < N_CAR)),
    .waddr(eq_addr[KW-1:0]),
    .wdata(tab_b[1]),
    .re(1'b1),
    .raddr(kn - resv_shift),
    .rdata(a_resv)
  );

  wire [15:0] pn_q;

  ram_sdp
  #(
    .W(16),
    .DEPTH(256),
    .AW(8)
  )
  u_pn
  (
    .clk(clk),
    .we(pn_we & ~|eq_addr[15:8]),
    .waddr(eq_addr[7:0]),
    .wdata(tab_b[15:0]),
    .re(1'b1),
    .raddr(l_q[11:4]),
    .rdata(pn_q)
  );

  always @(posedge clk) begin
    p2 <= l_q < n_p2;
    open_sym <= (l_q < n_p2) | closing & (l_q == frame_len - 1'b1);
    pn <= pn_q[l_q[3:0]];
    per <= (dy[0] ? dx : 7'd0) + (dy[1] ? dx << 1 : 7'd0) + (dy[2] ? dx << 2 : 7'd0) + (dy[3] ? dx << 3 : 7'd0) + (dy[4] ? dx << 4 : 7'd0);
    md_per <= (~p2 & (dx == 5'd24))? 5'd24 : 5'd12;
  end

  always @(posedge clk) begin
    a_vld <= issue & ~off;
    r_adr <= reversed(b);
    a_act <= act;
    a_pos <= act & ~b[LOG2_N - 1] & (b != 0);
    a_neg <= act & b[LOG2_N - 1];
    a_known <= act & (scattered | edges);
    a_sp <= scattered | edges;
    a_sgn <= prbs[10] ^ pn;
    a_row <= act & ((open_sym & row_auto)? scattered : m == row_want);
    a_k <= kn;
    a_pha <= ph_a;
    a_phb <= ph_b;
    a_pha_1 <= a_pha;
    if(go) begin
      b <= { LOG2_N{ 1'b0 } };
      m <= m_mid;
      md <= 5'd0;
      prbs <= prbs_mid;
      kn <= half;
    end else if(issue) begin
      b <= b + 1'b1;
      m <= (b_low)? m_low :
           (m == per - 1'b1)? 7'd0 : m + 1'b1;
      md <= (b_low | (md == md_per - 1'b1))? 5'd0 : md + 1'b1;
      prbs <= (b_low)? prbs_low : { prbs[9:0], prbs[10] ^ prbs[8] };
      kn <= (b_low)? { KW{ 1'b0 } } : kn + 1'b1;
      ph_a <= ph_a + inc_a - ((b_top)? (inc_a <<< LOG2_N) : 32'sd0);
      ph_b <= ph_b + inc_b - ((b_top)? (inc_b <<< LOG2_N) : 32'sd0);
    end
    if(st == FWD) begin
      ph_a <= -th;
      inc_a <= -slope;
    end
    if(st == MOVES) begin
      ph_a <= -d_phase;
      inc_a <= -d_slope;
      ph_b <= 32'sd0;
      inc_b <= now + delay_n * UNIT;
    end
  end

  reg signed [17:0] v_re;reg signed [17:0] v_im;
  wire is_inv;assign is_inv = st == INV;
  wire f_busy;wire f_ovf;
  wire [35:0] m_word;

  dvbt2_mem
  #(
    .LOG2_N(LOG2_N),
    .HALV_F((LOG2_N - 1) / 2),
    .HALV_I((LOG2_N + 3) / 2),
    .MUL3(MUL3)
  )
  u_mem
  (
    .clk(clk),
    .rst(off),
    .tw_we(tw_we),
    .tw_addr(tw_addr),
    .tw_cos(tab_a),
    .tw_sin(tab_b),
    .swap(fill_b),
    .start(f_go),
    .inverse(is_inv),
    .busy(f_busy),
    .ovf(f_ovf),
    .io_we(fw_we),
    .io_wadr(fw_adr),
    .io_wdata(fw_data),
    .io_radr(s_adr),
    .io_rdata(d_word_mem),
    .we(w_we),
    .wadr(w_adr),
    .wdata(w_data),
    .radr(r_adr),
    .rdata(m_word)
  );

  wire signed [21:0] ca_x;wire signed [21:0] ca_y;
  wire signed [23:0] ca_z;

  cordic_unscaled
  u_car (
    .rst(1'b1),
    .in_valid(1'b0),
    .out_valid(),
    .clk(clk),
    .in_vec(a_vec),
    .in_x((a_vec)? v_re : m_word[35:18]),
    .in_y((a_vec)? v_im : m_word[17:0]),
    .in_phase((a_vec)? 32'd0 : a_pha_1),
    .out_x(ca_x),
    .out_y(ca_y),
    .out_z(ca_z)
  );

  wire [17:0] ca_re;wire [17:0] ca_im;
  wire [1:0] ca_o;

  requant
  #(
    .IN_W(22),
    .OUT_W(18),
    .SH_W(2)
  )
  u_cre
  (
    .a(ca_x),
    .sh(2'd2),
    .y(ca_re),
    .ovf(ca_o[0])
  );


  requant
  #(
    .IN_W(22),
    .OUT_W(18),
    .SH_W(2)
  )
  u_cim
  (
    .a(ca_y),
    .sh(2'd2),
    .y(ca_im),
    .ovf(ca_o[1])
  );

  reg signed [17:0] y_re;reg signed [17:0] y_im;

  always @(posedge clk) begin
    y_re <= ca_re;
    y_im <= ca_im;
  end

  reg [38:0] v;

  always @(posedge clk) if(off) v <= 39'd0;
  else v <= { v[37:0], a_vld };

  wire a_pilot;assign a_pilot = a_known | a_act & a_cont & ~open_sym;
  wire a_as_is;assign a_as_is = open_sym | ~a_pilot & a_resv;
  wire [7:0] fl_17;
  wire [KW-1:0] k_17;

  delay_line
  #(
    .W(8 + KW),
    .D(16)
  )
  u_fl
  (
    .clk(clk),
    .en(1'b1),
    .d({ a_as_is, a_act, a_pos, a_neg, a_pilot, a_sp, a_sgn, a_row, a_k }),
    .q({ fl_17, k_17 })
  );

  reg [KW-1:0] k_18;
  reg [7:0] fl_18;reg [7:0] fl_19;reg [7:0] fl_20;reg [7:0] fl_21;reg [7:0] fl_22;reg [7:0] fl_23;

  always @(posedge clk) begin
    k_18 <= k_17;
    fl_18 <= fl_17;
    fl_19 <= fl_18;
    fl_20 <= fl_19;
    fl_21 <= fl_20;
    fl_22 <= fl_21;
    fl_23 <= fl_22;
  end

  wire [LOG2_N-1:0] adr_23;wire [LOG2_N-1:0] adr_38;

  delay_line
  #(
    .W(LOG2_N),
    .D(22)
  )
  u_a23
  (
    .clk(clk),
    .en(1'b1),
    .d(r_adr),
    .q(adr_23)
  );


  delay_line
  #(
    .W(LOG2_N),
    .D(14)
  )
  u_a38
  (
    .clk(clk),
    .en(1'b1),
    .d(adr_23),
    .q(adr_38)
  );

  reg row_on;
  reg [RW-1:0] row_wa;

  ram_sdp
  #(
    .W(36),
    .DEPTH(1 << RW),
    .AW(RW)
  )
  u_row
  (
    .clk(clk),
    .we(v[18] & fl_19[0] & row_on),
    .waddr(row_wa),
    .wdata({ y_re, y_im }),
    .re(1'b1),
    .raddr(row_adr),
    .rdata(row_data)
  );

  wire [35:0] eq_q;



  ram_big
  #(
    .W(36),
    .DEPTH(N_CAR),
    .AW(KW)
  )
  u_eq
  (
    .clk(clk),
    .we(eq_we & (eq_addr < N_CAR)),
    .waddr(eq_addr[KW-1:0]),
    .wdata({ tab_a, tab_b }),
    .re(1'b1),
    .raddr(k_18),
    .rdata(eq_q)
  );

  wire signed [17:0] e_re;wire signed [17:0] e_im;
  wire e_vld;wire e_ovf;

  complex_mul_round
  #(
    .X_W(21),
    .W_W(18),
    .OUT_W(18),
    .SH(17),
    .ROUND(1),
    .SAT(1),
    .SYM(0),
    .MUL3(MUL3)
  )
  u_eqm
  (
    .clk(clk),
    .rst(off),
    .in_valid(v[18] & ~second),
    .x_re({ y_re, 3'b000 }),
    .x_im({ y_im, 3'b000 }),
    .w_re(eq_q[35:18]),
    .w_im(eq_q[17:0]),
    .out_valid(e_vld),
    .y_re(e_re),
    .y_im(e_im),
    .ovf(e_ovf)
  );

  reg signed [31:0] s_re [0:1];
  reg signed [31:0] s_im [0:1];
  wire signed [31:0] es_re;assign es_re = (fl_23[1])? -e_re : e_re;
  wire signed [31:0] es_im;assign es_im = (fl_23[1])? -e_im : e_im;
  integer i;

  always @(posedge clk) if(go) begin
    for(i=0; i<2; i=i+1) begin
      s_re[i] <= 32'sd0;
      s_im[i] <= 32'sd0;
    end
  end else if(e_vld) for(i=0; i<2; i=i+1) if(fl_23[3] & fl_23[4 + i]) begin
    s_re[i] <= s_re[i] + es_re;
    s_im[i] <= s_im[i] + es_im;
  end

  wire signed [17:0] lv_re;wire signed [17:0] lv_im;wire signed [17:0] id_re;wire signed [17:0] id_im;

  dvbt2_slice
  u_sre
  (
    .qam(qam),
    .x(y_re),
    .cell_v(lv_re),
    .ideal(id_re)
  );


  dvbt2_slice
  u_sim
  (
    .qam(qam),
    .x(y_im),
    .cell_v(lv_im),
    .ideal(id_im)
  );

  // undecided cells on the scale of the ideal ones: 311 / 512 = 13273 / 21859
  // * 311
  wire signed [27:0] ps_re;assign ps_re = (y_re <<< 8) + (y_re <<< 6) - (y_re <<< 3) - y_re;
  wire signed [27:0] ps_im;assign ps_im = (y_im <<< 8) + (y_im <<< 6) - (y_im <<< 3) - y_im;
  reg signed [17:0] l_re;reg signed [17:0] l_im;reg signed [17:0] x_re;reg signed [17:0] x_im;
  reg signed [17:0] w_re;reg signed [17:0] w_im;
  reg signed [18:0] m_re;reg signed [18:0] m_im;
  wire signed [17:0] amp;assign amp = (fl_20[2])? amp_sp : amp_cp;
  wire minus;assign minus = fl_20[1];
  wire hole;assign hole = ~fl_20[6] | dc_zero & ~fl_20[5] & ~fl_20[4];

  always @(posedge clk) begin
    cell_re <= y_re;
    cell_im <= y_im;
    l_re <= (fl_19[7])? ps_re >>> 9 : lv_re;
    l_im <= (fl_19[7])? ps_im >>> 9 : lv_im;
    w_re <= id_re;
    w_im <= id_im;
    m_re <= cell_re - w_re;
    m_im <= cell_im - w_im;
    if(hole) { x_re, x_im } <= 36'd0;
    else if(fl_20[3] & ~open_sym) begin
      x_re <= (minus)? -amp : amp;
      x_im <= 18'd0;
    end else begin
      x_re <= l_re;
      x_im <= l_im;
    end
  end

  assign cell_valid = second & v[19] & fl_20[6] & ~fl_20[3] & (open_sym | ~fl_20[7]);
  wire apart_on;assign apart_on = second & v[20] & fl_21[6] & ~fl_21[3] & ~fl_21[7];
  assign cell_low = fl_20[4];
  assign sym_parity = q[0];
  wire [18:0] am_re;assign am_re = (m_re[18])? -m_re : m_re;
  wire [18:0] am_im;assign am_im = (m_im[18])? -m_im : m_im;
  reg [39:0] apart;

  always @(posedge clk) if(go) apart <= 40'd0;
  else if(apart_on) apart <= apart + am_re + am_im;

  wire [31:0] phb_21;

  delay_line
  #(
    .W(32),
    .D(20)
  )
  u_phb
  (
    .clk(clk),
    .en(1'b1),
    .d(a_phb),
    .q(phb_21)
  );

  wire signed [21:0] cb_x;wire signed [21:0] cb_y;
  wire signed [23:0] cb_z;

  cordic_unscaled
  u_new (
    .rst(1'b1),
    .in_valid(1'b0),
    .out_valid(),
    .clk(clk),
    .in_vec(1'b0),
    .in_x(x_re),
    .in_y(x_im),
    .in_phase(phb_21),
    .out_x(cb_x),
    .out_y(cb_y),
    .out_z(cb_z)
  );

  wire [17:0] n_re;wire [17:0] n_im;
  wire [1:0] n_o;

  requant
  #(
    .IN_W(22),
    .OUT_W(18),
    .SH_W(2)
  )
  u_nre
  (
    .a(cb_x),
    .sh(2'd2),
    .y(n_re),
    .ovf(n_o[0])
  );


  requant
  #(
    .IN_W(22),
    .OUT_W(18),
    .SH_W(2)
  )
  u_nim
  (
    .a(cb_y),
    .sh(2'd2),
    .y(n_im),
    .ovf(n_o[1])
  );


  always @(posedge clk) begin
    w_we <= ((second)? v[37] : e_vld) & ~off;
    w_adr <= (second)? adr_38 : adr_23;
    w_data <= (second)? { n_re, n_im } : { e_re, e_im };
  end

  wire signed [17:0] r_re;wire signed [17:0] r_im;
  wire [1:0] r_o;
  reg vi;

  requant
  #(
    .IN_W(32),
    .OUT_W(18),
    .SH_W(4)
  )
  u_rre
  (
    .a(s_re[vi]),
    .sh(4'd8),
    .y(r_re),
    .ovf(r_o[0])
  );


  requant
  #(
    .IN_W(32),
    .OUT_W(18),
    .SH_W(4)
  )
  u_rim
  (
    .a(s_im[vi]),
    .sh(4'd8),
    .y(r_im),
    .ovf(r_o[1])
  );

  reg [1:0] none;
  reg signed [23:0] an [0:1];
  wire signed [23:0] across;assign across = an[1] - an[0];
  wire signed [31:0] across_half;assign across_half = $signed({ across, 8'd0 }) >>> 1;
  // 4096 * N / symbol
  reg [17:0] share;
  always @(posedge clk) case(guard)
    7'd2: share <= 18'd4064;
    7'd8: share <= 18'd3972;
    7'd16: share <= 18'd3855;
    7'd19: share <= 18'd3813;
    7'd32: share <= 18'd3641;
    7'd38: share <= 18'd3567;
    default: share <= 18'd3277;
  endcase
  reg [8:0] g3;
  always @(posedge clk) begin
    g3 <= (guard << 1) + guard;
    step_c <= (step <<< (LOG2_N - 1)) + (((step * $signed({ 1'b0, g3 })) <<< (LOG2_N - 8)) >>> 2);
  end
  wire signed [31:0] now_n;assign now_n = slope + d_slope;
  wire signed [31:0] slope_n;assign slope_n = now_n + stretch_1 * UNIT;
  wire signed [1:0] stretch_n;assign stretch_n = (~track_clock)? 2'sd0 :
                     (slope_n < -MOVE)? 2'sd1 :
                     (slope_n > MOVE)? -2'sd1 : 2'sd0;
  reg signed [50:0] mu_a;reg signed [50:0] mu_p;
  reg [17:0] mu_b;
  wire mu_done;assign mu_done = mu_b == 18'd0;

  always @(posedge clk) if((st == ANGLE) & (w == 6'd63)) begin
    mu_a <= across;
    mu_b <= recip;
    mu_p <= 51'sd0;
  end else if((st == SLOPE) & mu_done) begin
    mu_a <= d_phase;
    mu_b <= share;
    mu_p <= 51'sd0;
  end else begin
    if(mu_b[0]) mu_p <= mu_p + mu_a;
    mu_a <= mu_a <<< 1;
    mu_b <= mu_b >> 1;
  end

  wire drained;assign drained = w == 6'd63;

  always @(posedge clk) begin
    go <= 1'b0;
    sym_valid <= 1'b0;
    a_vec <= 1'b0;
    late <= turn & (st != IDLE);
    ovf <= f_ovf | e_vld & e_ovf & fl_23[6] | |cs_o[3:2] & cs_vld & cs_t[1] & cs_t[0];
    if(off) begin
      st <= IDLE;
      issue <= 1'b0;
      th <= 32'sd0;
      step <= 32'sd0;
      slope <= 32'd0;
      stretch <= 2'sd0;
      stretch_1 <= 2'sd0;
      delay <= 3'sd0;
      row_valid <= 1'b0;
      row_on <= 1'b0;
    end else begin
      if(row_done) row_valid <= 1'b0;
      if(issue & &b) issue <= 1'b0;
      if(v[18] & fl_19[0] & row_on) row_wa <= row_wa + 1'b1;
      if(turn) begin
        stretch_1 <= stretch;
        stretch <= 2'sd0;
        q <= p;
        st <= FWD;
        go <= 1'b1;
      end else case(st)
        FWD: if(~go & ~f_go & ~f_busy) begin
          st <= PASS1;
          issue <= 1'b1;
          w <= 6'd0;
          row_on <= ~row_valid | row_done;
          row_wa <= { RW{ 1'b0 } };
        end
        PASS1: if(~issue) begin
          w <= w + 1'b1;
          if(drained) begin
            st <= SUMS;
            vi <= 1'b0;
            if(row_on) begin
              row_valid <= 1'b1;
              row_tag <= q;
              row_no <= l_q;
            end
            row_on <= 1'b0;
          end
        end
        SUMS: begin
          a_vec <= 1'b1;
          v_re <= r_re;
          v_im <= r_im;
          none[vi] <= ~|{ s_re[vi][31:8], s_im[vi][31:8] };
          vi <= vi + 1'b1;
          w <= 6'd0;
          if(vi) st <= ANGLE;
        end
        ANGLE: begin
          w <= w + 1'b1;
          if(w == 6'd16) an[0] <= (none[0])? 24'd0 : ca_z;
          if(w == 6'd17) an[1] <= (none[1])? 24'd0 : ca_z;
          d_phase <= { an[0], 8'd0 } + across_half;
          if(drained) st <= SLOPE;
        end
        SLOPE: if(mu_done) begin
          d_slope <= mu_p >>> 18;
          st <= STEP;
        end
        STEP: if(mu_done) begin
          step <= mu_p >>> 12 + LOG2_N;
          th <= th + d_phase;
          now <= now_n;
          slope <= slope_n;
          stretch <= stretch_n;
          delay_n <= stretch_1 + stretch_n;
          st <= MOVES;
        end
        MOVES: begin
          delay <= delay_n;
          issue <= 1'b1;
          w <= 6'd0;
          st <= PASS2;
        end
        PASS2: if(~issue) begin
          w <= w + 1'b1;
          if(drained) begin
            st <= INV;
            go <= 1'b1;
            sym_valid <= 1'b1;
            sym_tag <= q;
            sym_phase <= th;
            sym_slope <= now;
            sym_stretch <= stretch;
            sym_no <= l_q;
            sym_distance <= apart;
          end
        end
        INV: if(~go & ~f_go & ~f_busy) st <= IDLE;
        default: ;
      endcase
    end
  end


  always @(posedge clk) f_go <= go & ~off;

  reg [47:0] mer_err_acc;reg [47:0] mer_ref_acc;reg [47:0] mer_err_lat;reg [47:0] mer_ref_lat;
  assign mer_err_pwr = mer_err_lat;
  assign mer_ref_pwr = mer_ref_lat;
  wire [33:0] mer_e2;assign mer_e2 = $signed(m_re[18:2]) * $signed(m_re[18:2]) + $signed(m_im[18:2]) * $signed(m_im[18:2]);
  // the ideal cell on the scale of y
  reg signed [17:0] w1_re;reg signed [17:0] w1_im;
  always @(posedge clk) { w1_re, w1_im } <= { w_re, w_im };
  wire [31:0] mer_r2;assign mer_r2 = $signed(w1_re[17:2]) * $signed(w1_re[17:2]) + $signed(w1_im[17:2]) * $signed(w1_im[17:2]);

  always @(posedge clk) begin
    if(off) begin
      mer_err_acc <= 48'd0;
      mer_ref_acc <= 48'd0;
      mer_err_lat <= 48'd0;
      mer_ref_lat <= 48'd0;
    end else begin
      if(sym_valid) begin
        mer_err_lat <= mer_err_acc;
        mer_ref_lat <= mer_ref_acc;
        mer_err_acc <= 48'd0;
        mer_ref_acc <= 48'd0;
      end else if(apart_on) begin
        mer_err_acc <= mer_err_acc + { 14'd0, mer_e2 };
        mer_ref_acc <= mer_ref_acc + { 16'd0, mer_r2 };
      end
    end
  end


endmodule
