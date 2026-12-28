

module dvbt_remod #
(
  parameter LOG2_N = 13,
  parameter LEVELS = 8,
  parameter TAG_W = 16,
  parameter RW = LOG2_N - 3,
  parameter EXT_MEM = 0,
  parameter TELEM = 0
)
(
  input wire clk,
  input wire rst,
  input wire run,
  input wire [31:0] nco,
  input wire [1:0] sp0,
  input wire dc_zero,
  input wire track_clock,
  input wire tw_we,
  input wire tw_first,
  input wire eq_we,
  input wire eq_first,
  input wire [17:0] tab_a,
  input wire [17:0] tab_b,
  input wire in_valid,
  input wire signed [15:0] in_re,
  input wire signed [15:0] in_im,
  output reg out_valid,
  output reg signed [15:0] out_re,
  output reg signed [15:0] out_im,
  input wire [3:0] row_first,
  input wire row_auto,
  input wire row_done,
  output reg row_valid,
  output reg [TAG_W-1:0] row_tag,
  input wire [RW-1:0] row_adr,
  output wire [35:0] row_data,
  output reg sym_valid,
  output reg [TAG_W-1:0] sym_tag,
  output reg [31:0] sym_phase,
  output reg [31:0] sym_slope,
  output reg [1:0] sym_stretch,
  output reg sym_tps_neg,
  output reg [39:0] sym_distance,
  output reg late,
  output reg ovf,
  output wire qam_valid,
  output wire [29:0] qam_word,
  output wire [47:0] mer_err_pwr,
  output wire [47:0] mer_ref_pwr
);

  assign is_inv = st == INV;
  wire f_busy0;wire f_busy1;wire f_ovf0;wire f_ovf1;
  wire [35:0] q0;wire [35:0] q1;

  fft_engine
  #(
    .LOG2_N(LOG2_N),
    .W(18),
    .HALV_F((LOG2_N - 1) / 2),
    .HALV_I((LOG2_N + 3) / 2),
    .EXT_MEM(EXT_MEM)
  )
  u_buf0
  (
    .clk(clk),
    .rst(off),
    .tw_we(tw_we),
    .tw_first(tw_first),
    .tw_cos(tab_a),
    .tw_sin(tab_b),
    .start(f_go & fill_b),
    .inverse(is_inv),
    .busy(f_busy0),
    .we((~fill_b)? fw_we : w_we),
    .waddr((~fill_b)? fw_adr : w_adr),
    .wdata((~fill_b)? fw_data : w_data),
    .raddr((~fill_b)? s_adr : r_adr),
    .rev_raddr(1'b0),
    .rdata(q0),
    .ovf(f_ovf0)
  );


  fft_engine
  #(
    .LOG2_N(LOG2_N),
    .W(18),
    .HALV_F((LOG2_N - 1) / 2),
    .HALV_I((LOG2_N + 3) / 2),
    .EXT_MEM(EXT_MEM)
  )
  u_buf1
  (
    .clk(clk),
    .rst(off),
    .tw_we(tw_we),
    .tw_first(tw_first),
    .tw_cos(tab_a),
    .tw_sin(tab_b),
    .start(f_go & ~fill_b),
    .inverse(is_inv),
    .busy(f_busy1),
    .we((fill_b)? fw_we : w_we),
    .waddr((fill_b)? fw_adr : w_adr),
    .wdata((fill_b)? fw_data : w_data),
    .raddr((fill_b)? s_adr : r_adr),
    .rev_raddr(1'b0),
    .rdata(q1),
    .ovf(f_ovf1)
  );

  assign f_busy = (fill_b)? f_busy0 : f_busy1;
  assign f_ovf = f_ovf0 | f_ovf1;
  assign d_word_mem = (fill_b)? q1 : q0;
  assign m_word = (fill_b)? q0 : q1;
  localparam N = 1 << LOG2_N;
  localparam GUARD = N / 8;
  localparam EARLY = N / 32;
  localparam SYM = N + GUARD;
  localparam CENTRE = GUARD - EARLY + N / 2;
  localparam HALF = 852 * (N / 2048);
  localparam AW = LOG2_N - 1;
  localparam CW = LOG2_N + 1;
  localparam EW = LOG2_N - 5;
  localparam KW = LOG2_N;
  localparam US = 32 - LOG2_N;
  localparam UNIT = 1 << US;
  localparam signed [31:0] MOVE = 3 * (UNIT / 4);
  localparam [17:0] RECIP = (LOG2_N == 13)? 18'd39383 : 18'd157533;
  localparam LC = 17;
  localparam signed [17:0] PILOT = (LEVELS == 8)? 18'sd17697 : 
  (LEVELS == 4)? 18'sd8635 : 18'sd3862;
  localparam signed [17:0] TPS = (LEVELS == 8)? 18'sd13273 : 
  (LEVELS == 4)? 18'sd6476 : 18'sd2896;

  function [1:0] carrier;
    input [10:0] k;
    case(k)
      11'd0, 11'd48, 11'd54, 11'd87, 11'd141, 11'd156, 11'd192, 11'd201, 11'd255, 11'd279, 11'd282, 11'd333, 11'd432, 11'd450, 11'd483, 11'd525, 11'd531, 11'd618, 11'd636, 11'd714, 11'd759, 11'd765, 11'd780, 11'd804, 11'd873, 11'd888, 11'd918, 11'd939, 11'd942, 11'd969, 11'd984, 11'd1050, 11'd1101, 11'd1107, 11'd1110, 11'd1137, 11'd1140, 11'd1146, 11'd1206, 11'd1269, 11'd1323, 11'd1377, 11'd1491, 11'd1683: carrier = 2'b01;
      11'd34, 11'd50, 11'd209, 11'd346, 11'd413, 11'd569, 11'd595, 11'd688, 11'd790, 11'd901, 11'd1073, 11'd1219, 11'd1262, 11'd1286, 11'd1469, 11'd1594, 11'd1687: carrier = 2'b10;
      default: carrier = 2'b00;
    endcase
  endfunction

  wire off;assign off = rst | ~run;
  reg [CW-1:0] c;
  reg [TAG_W-1:0] p;
  reg signed [1:0] stretch;reg signed [1:0] stretch_1;
  reg [31:0] f0;reg [31:0] f1;reg [31:0] f_out;reg [31:0] base0;reg [31:0] base1;reg [31:0] acc_in;reg [31:0] acc_out;
  reg signed [31:0] th;reg signed [31:0] th_1;reg signed [31:0] step;
  reg signed [2:0] delay;
  reg signed [31:0] th_out;reg signed [31:0] step_out;reg signed [31:0] phi;
  wire signed [CW:0] c_x;assign c_x = { 1'b0, c };
  wire at_last;assign at_last = c_x == SYM - 1 + stretch;
  wire take;assign take = in_valid & ~off;
  wire turn;assign turn = take & at_last;
  wire signed [31:0] f1_s;assign f1_s = f1;
  wire signed [31:0] moved;assign moved = delay * f1_s;

  always @(posedge clk) if(off) begin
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
    c <= (at_last)? { CW{ 1'b0 } } : c + 1'b1;
    acc_in <= acc_in + f0;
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
      phi <= th_1 + step(LOG2_N - 1) + step(LOG2_N - 5);
    end else begin
      acc_out <= acc_out + f_out;
      phi <= (c == CENTRE - 1)? th_out : phi + ((c < CENTRE)? step_out : step);
    end
  end 

  wire fill_b;assign fill_b = p[0];
  reg [LOG2_N-1:0] s_adr;
  reg [LOG2_N-1:0] r_adr;
  reg fw_we;reg w_we;
  reg [LOG2_N-1:0] fw_adr;reg [LOG2_N-1:0] w_adr;
  reg [35:0] fw_data;reg [35:0] w_data;
  genvar g;genvar h;
  assign rd_fill = (fill_b)? rd[143:72] : rd[71:0];
  assign rd_work = (fill_b)? rd[71:0] : rd[143:72];
  wire [LOG2_N-1:0] c_adr;assign c_adr = (c < GUARD)? c + (N - GUARD) : 
                 (c >= SYM)? N - 1 : c - GUARD;
  reg t0;reg t1;reg t0_on;reg t1_on;reg t0_fill;reg t0_early;reg t1_early;reg t0_tail;reg t1_tail;reg t1_par;
  reg signed [15:0] z_re;reg signed [15:0] z_im;
  reg [31:0] ph_in;reg [31:0] ph_out;reg [31:0] ph_out_1;
  reg [EW-1:0] side_a;reg [EW-1:0] side_a1;
  wire [35:0] side_q;
  wire [35:0] d_word;assign d_word = (t1_tail)? side_q : 
                  (t1_par)? rd_fill[71:36] : rd_fill[35:0];

  always @(posedge clk) begin
    t0 <= in_valid & ~rst;
    t0_on <= take & |p[TAG_W-1:1];
    t0_fill <= take & (c >= GUARD - EARLY) & (c < SYM - EARLY);
    t0_early <= take & (c >= GUARD - EARLY) & (c < GUARD);
    t0_tail <= c >= SYM - EARLY;
    side_a <= (c >= SYM)? { EW{ 1'b1 } } : c[EW-1:0];
    z_re <= in_re;
    z_im <= in_im;
    s_adr <= c_adr;
    ph_in <= -acc_in;
    ph_out <= acc_out + phi;
    t1 <= t0 & ~rst;
    t1_on <= t0_on;
    t1_early <= t0_early;
    t1_tail <= t0_tail;
    t1_par <= ^s_adr;
    ph_out_1 <= ph_out;
    side_a1 <= side_a;
  end


  ram_sdp
  #(
    .W(36),
    .DEPTH(EARLY),
    .AW(EW)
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

  cordic
  u_smp
  (
    .clk(clk),
    .in_vec(1'b0),
    .in_x((t1)? d_word[35:18] : zx_re),
    .in_y((t1)? d_word[17:0] : zx_im),
    .in_phase((t1)? ph_out_1 : ph_in),
    .out_x(cs_x),
    .out_y(cs_y),
    .out_z(cs_z)
  );

  wire [2:0] cs_t;
  wire [LOG2_N-1:0] cs_adr;
  reg [LC-1:0] cs_v;

  always @(posedge clk) if(rst) cs_v <= { LC{ 1'b0 } }; 
  else cs_v <= { cs_v[LC-2:0], t0 & t0_fill | t1 };


  delay_line
  #(
    .W(3 + LOG2_N),
    .D(LC - 1)
  )
  u_cst
  (
    .clk(clk),
    .en(1'b1),
    .d({ t0 & t0_fill, t1, t1_on, s_adr }),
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
    fw_we <= cs_v[LC - 1] & cs_t[2] & ~off;
    fw_adr <= cs_adr;
    fw_data <= { fi_re, fi_im };
    out_valid <= cs_v[LC - 1] & cs_t[1] & ~rst;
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
  reg [1:0] sp;
  reg f_go;
  reg [31:0] slope;
  reg signed [31:0] d_phase;reg signed [31:0] d_slope;reg signed [31:0] now;
  reg signed [2:0] delay_n;
  reg [3:0] m12;
  reg [10:0] m1704;
  reg [10:0] prbs;
  reg [KW-1:0] kn;
  reg signed [31:0] ph_a;reg signed [31:0] ph_b;reg signed [31:0] inc_a;reg signed [31:0] inc_b;
  wire b_top;assign b_top = b == N / 2 - 1;
  wire b_low;assign b_low = b == N - HALF - 1;

  function [LOG2_N-1:0] reversed;
    input [LOG2_N-1:0] v;
    integer i;
    for(i=0; i<LOG2_N; i=i+1) reversed[i] = v[LOG2_N - 1 - i];
  endfunction

  reg a_vld;reg a_vec;
  reg a_act;reg a_pos;reg a_neg;reg a_known;reg a_tps;reg a_sgn;reg a_row;
  reg [KW-1:0] a_k;
  reg [31:0] a_pha;reg [31:0] a_phb;reg [31:0] a_pha_1;
  reg par_1;
  wire [1:0] kind;assign kind = carrier(m1704);
  wire act;assign act = (b <= HALF) | (b >= N - HALF);
  wire scattered;assign scattered = m12 == { sp, 1'b0 } + sp;
  wire [3:0] row_want;assign row_want = (row_auto)? { 1'b0, sp, 1'b0 } + sp : row_first;

  always @(posedge clk) begin
    a_vld <= issue & ~off;
    r_adr <= reversed(b);
    a_act <= act;
    a_pos <= act & ~b[LOG2_N - 1] & (b != 0);
    a_neg <= act & b[LOG2_N - 1];
    a_known <= act & (kind[0] | scattered);
    a_tps <= act & kind[1];
    a_sgn <= prbs[10];
    a_row <= m12 == row_want;
    a_k <= kn;
    a_pha <= ph_a;
    a_phb <= ph_b;
    a_pha_1 <= a_pha;
    par_1 <= ^r_adr;
    if(go) begin
      b <= { LOG2_N{ 1'b0 } };
      m12 <= 4'd0;
      m1704 <= (LOG2_N == 13)? 11'd0 : 11'd852;
      prbs <= (LOG2_N == 13)? 11'b11111101111 : 11'b11010101110;
      kn <= HALF;
    end else if(issue) begin
      b <= b + 1'b1;
      m12 <= (b_top)? 4'd8 : 
             (m12 == 4'd11)? 4'd0 : m12 + 1'b1;
      m1704 <= (b_low | (m1704 == 11'd1703))? 11'd0 : m1704 + 1'b1;
      prbs <= (b_low)? 11'h7FF : { prbs[9:0], prbs[10] ^ prbs[8] };
      kn <= (b_low)? { KW{ 1'b0 } } : kn + 1'b1;
      ph_a <= ph_a + inc_a - ((b_top)? inc_aLOG2_N : 32'sd0);
      ph_b <= ph_b + inc_b - ((b_top)? inc_bLOG2_N : 32'sd0);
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
  assign m_word = (par_1)? rd_work[71:36] : rd_work[35:0];
  wire signed [21:0] ca_x;wire signed [21:0] ca_y;
  wire signed [23:0] ca_z;

  cordic
  u_car
  (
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

  wire [6:0] fl_17;
  wire [KW-1:0] k_17;

  delay_line
  #(
    .W(7 + KW),
    .D(16)
  )
  u_fl
  (
    .clk(clk),
    .en(1'b1),
    .d({ a_act, a_pos, a_neg, a_known, a_tps, a_sgn, a_row, a_k }),
    .q({ fl_17, k_17 })
  );

  reg [KW-1:0] k_18;
  reg [6:0] fl_18;reg [6:0] fl_19;reg [6:0] fl_20;reg [6:0] fl_21;reg [6:0] fl_22;reg [6:0] fl_23;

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

  reg [KW-1:0] eq_a;
  wire [35:0] eq_q;

  always @(posedge clk) if(eq_we) eq_a <= ((eq_first)? { KW{ 1'b0 } } : eq_a) + 1'b1; 


  ram_big
  #(
    .EXT_MEM(EXT_MEM),
    .W(36),
    .DEPTH(2 * HALF + 1),
    .AW(KW)
  )
  u_eq
  (
    .clk(clk),
    .we(eq_we),
    .waddr((eq_first)? { KW{ 1'b0 } } : eq_a),
    .wdata({ tab_a, tab_b }),
    .re(1'b1),
    .raddr(k_18),
    .rdata(eq_q)
  );

  wire signed [17:0] e_re;wire signed [17:0] e_im;
  wire e_vld;wire e_ovf;

  complex_mul
  #(
    .X_W(21),
    .W_W(18),
    .OUT_W(18),
    .SH(17),
    .ROUND(1),
    .SAT(1),
    .SYM(0)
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

  reg signed [31:0] s_re [0:2];
  reg signed [31:0] s_im [0:2];
  wire signed [31:0] es_re;assign es_re = (fl_23[1])? -e_re : e_re;
  wire signed [31:0] es_im;assign es_im = (fl_23[1])? -e_im : e_im;
  integer i;

  always @(posedge clk) if(go) begin
    for(i=0; i<3; i=i+1) begin
      s_re[i] <= 32'sd0;
      s_im[i] <= 32'sd0;
    end
  end else if(e_vld) for(i=0; i<3; i=i+1) if((i == 0)? fl_23[3] & fl_23[4] : 
  (i == 1)? fl_23[3] & fl_23[5] : fl_23[2]) begin
    s_re[i] <= s_re[i] + es_re;
    s_im[i] <= s_im[i] + es_im;
  end 

  wire signed [17:0] lv_re;wire signed [17:0] lv_im;wire signed [17:0] id_re;wire signed [17:0] id_im;

  dvbt_slice
  #(
    .LEVELS(LEVELS)
  )
  u_sre
  (
    .x(y_re),
    .cell_v(lv_re),
    .ideal(id_re)
  );


  dvbt_slice
  #(
    .LEVELS(LEVELS)
  )
  u_sim
  (
    .x(y_im),
    .cell_v(lv_im),
    .ideal(id_im)
  );

  reg signed [17:0] l_re;reg signed [17:0] l_im;reg signed [17:0] x_re;reg signed [17:0] x_im;
  reg signed [18:0] m_re;reg signed [18:0] m_im;
  reg tps_neg;
  wire signed [17:0] amp;assign amp = (fl_20[3])? PILOT : TPS;
  wire minus;assign minus = fl_20[1] ^ tps_neg & ~fl_20[3];
  wire hole;assign hole = ~fl_20[6] | dc_zero & ~fl_20[5] & ~fl_20[4];

  always @(posedge clk) begin
    l_re <= lv_re;
    l_im <= lv_im;
    m_re <= y_re - id_re;
    m_im <= y_im - id_im;
    if(hole) { x_re, x_im } <= 36'd0; 
    else if(fl_20[3] | fl_20[2]) begin
      x_re <= (minus)? -amp : amp;
      x_im <= 18'd0;
    end else begin
      x_re <= l_re;
      x_im <= l_im;
    end
  end

  wire [18:0] am_re;assign am_re = (m_re[18])? -m_re : m_re;
  wire [18:0] am_im;assign am_im = (m_im[18])? -m_im : m_im;
  reg [39:0] apart;

  always @(posedge clk) if(go) apart <= 40'd0; 
  else if(second & v[19] & fl_20[6] & ~fl_20[3] & ~fl_20[2]) apart <= apart + am_re + am_im; 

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

  cordic
  u_new
  (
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
  reg [1:0] vi;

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

  reg [2:0] none;
  reg signed [23:0] an [0:2];
  wire signed [23:0] across;assign across = an[1] - an[0];
  wire signed [31:0] across_half;assign across_half = $signed({ across, 8'd0 }) >>> 1;
  wire signed [31:0] an_tps;assign an_tps = { an[2], 8'd0 } - d_phase;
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
    mu_b <= RECIP;
    mu_p <= 51'sd0;
  end else if((st == SLOPE) & mu_done) begin
    mu_a <= d_phase;
    mu_b <= 18'd3641;
    mu_p <= 51'sd0;
  end else begin
    if(mu_b[0]) mu_p <= mu_p + mu_a; 
    mu_a <= mu_a1;
    mu_b <= mu_b >> 1;
  end

  wire drained;assign drained = w == 6'd63;

  always @(posedge clk) begin
    go <= 1'b0;
    sym_valid <= 1'b0;
    a_vec <= 1'b0;
    late <= turn & (st != IDLE);
    ovf <= f_ovf | e_vld & e_ovf | |cs_o[3:2] & cs_v[LC - 1] & cs_t[1] & cs_t[0];
    if(off) begin
      st <= IDLE;
      issue <= 1'b0;
      th <= 32'sd0;
      th_1 <= 32'sd0;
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
        sp <= sp0 + p[1:0];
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
            vi <= 2'd0;
            if(row_on) begin
              row_valid <= 1'b1;
              row_tag <= q;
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
          if(vi == 2'd2) st <= ANGLE; 
        end
        ANGLE: begin
          w <= w + 1'b1;
          if(w == 6'd15) an[0] <= (none[0])? 24'd0 : ca_z; 
          if(w == 6'd16) an[1] <= (none[1])? 24'd0 : ca_z; 
          if(w == 6'd17) an[2] <= (none[2])? 24'd0 : ca_z; 
          d_phase <= { an[0], 8'd0 } + across_half;
          if(drained) st <= SLOPE; 
        end
        SLOPE: if(mu_done) begin
          d_slope <= mu_p >>> 19;
          st <= STEP;
        end 
        STEP: if(mu_done) begin
          step <= mu_p >>> 12 + LOG2_N;
          th <= th + d_phase;
          th_1 <= th;
          tps_neg <= an_tps[31] ^ an_tps[30];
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
            sym_tps_neg <= tps_neg;
            sym_distance <= apart;
          end 
        end 
        INV: if(~go & ~f_go & ~f_busy) st <= IDLE; 
        default: @(*);
      endcase
    end
  end


  always @(posedge clk) f_go <= go & ~off;

  reg [29:0] qam_pack;reg [29:0] qam_w_r;
  reg [2:0] qam_cnt;
  reg qam_vld_r;
  assign qam_valid = qam_vld_r;
  assign qam_word = qam_w_r;
  wire [5:0] qam_sym6;assign qam_sym6 = { ou_re[15], ou_re[13], ou_re[11], ou_im[15], ou_im[13], ou_im[11] };
  reg [47:0] mer_err_acc;reg [47:0] mer_ref_acc;reg [47:0] mer_err_lat;reg [47:0] mer_ref_lat;
  assign mer_err_pwr = mer_err_lat;
  assign mer_ref_pwr = mer_ref_lat;
  wire [33:0] mer_e2;assign mer_e2 = m_re[18:2] * m_re[18:2] + m_im[18:2] * m_im[18:2];
  wire [31:0] mer_r2;assign mer_r2 = x_re[17:2] * x_re[17:2] + x_im[17:2] * x_im[17:2];

  always @(posedge clk) begin
    qam_vld_r <= 1'b0;
    if(off) begin
      qam_cnt <= 3'd0;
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
      end else if(second && v[19] && fl_20[6] && ~fl_20[3] && ~fl_20[2]) begin
        mer_err_acc <= mer_err_acc + { 14'd0, mer_e2 };
        mer_ref_acc <= mer_ref_acc + { 16'd0, mer_r2 };
      end 
      if(cs_v[LC - 1] && cs_t[1] && cs_t[0]) begin
        qam_pack <= { qam_pack[23:0], qam_sym6 };
        if(qam_cnt == 3'd4) begin
          qam_cnt <= 3'd0;
          qam_vld_r <= 1'b1;
          qam_w_r <= { qam_pack[23:0], qam_sym6 };
        end else qam_cnt <= qam_cnt + 3'd1;
      end 
    end
  end


endmodule



module dvbt_slice #
(
  parameter LEVELS = 8
)
(
  input wire signed [17:0] x,
  output reg signed [17:0] cell_v,
  output reg signed [17:0] ideal
);

  integer h;
  reg signed [31:0] t;

  always @(*) begin
    cell_v = (1 - LEVELS) * 2048;
    ideal = -((LEVELS - 1) * 863377 + 128 >>> 8);
    for(h=2-LEVELS; h<LEVELS; h=h+2) begin
      t = h * 863377 + 128 >>> 8;
      if(x >= t) begin
        cell_v = (h + 1) * 2048;
        ideal = (h + 1 > 0)? (h + 1) * 863377 + 128 >>> 8 : -(-(h + 1) * 863377 + 128 >>> 8);
      end 
    end
  end


endmodule

