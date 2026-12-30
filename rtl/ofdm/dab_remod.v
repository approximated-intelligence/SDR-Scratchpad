

module dab_remod #
(
  parameter LOG2_N = 11,
  parameter LEVELS = 4,
  parameter TAG_W = 16,
  parameter RW = LOG2_N - 3,
  parameter EXT_MEM = 0
)
(
  input wire clk,
  input rst,
  input run,
  input wire [31:0] nco,
  input wire [23:0] null_thresh,
  input wire [1:0] sp0,
  input wire dc_zero,
  input track_clock,
  input wire tw_we,
  input tw_first,
  input eq_we,
  input eq_first,
  input wire [17:0] tab_a,
  input [17:0] tab_b,
  input wire in_valid,
  input wire signed [15:0] in_re,
  input wire signed [15:0] in_im,
  output reg out_valid,
  output reg signed [15:0] out_re,
  output reg [15:0] out_im,
  input wire [3:0] row_first,
  input wire row_auto,
  input row_done,
  output wire row_valid,
  output wire [TAG_W-1:0] row_tag,
  input wire [RW-1:0] row_adr,
  output wire [35:0] row_data,
  output reg sym_valid,
  output reg [TAG_W-1:0] sym_tag,
  output wire [31:0] sym_phase,
  output wire [31:0] sym_slope,
  output wire [1:0] sym_stretch,
  output wire sym_tps_neg,
  output wire [39:0] sym_distance,
  output reg late,
  output reg ovf,
  output reg dqpsk_valid,
  output reg [29:0] dqpsk_word,
  output wire [47:0] mer_err_pwr,
  output wire [47:0] mer_ref_pwr
);


  localparam N = 1 << LOG2_N;localparam GUARD = 504;localparam SYM_LEN = N + GUARD;localparam HALF = 768;localparam AW = LOG2_N - 1;

  function [LOG2_N-1:0] bitrev;
    input [LOG2_N-1:0] v;
    integer b;
    for(b=0; b<LOG2_N; b=b+1) bitrev[b] = v[LOG2_N - 1 - b];
  endfunction

  wire f_busy;wire f_ovf;
  reg f_start;reg f_inv;reg p_we;reg prev_we;reg out_we;
  reg [LOG2_N-1:0] p_adr;reg [LOG2_N-1:0] prev_adr;
  reg [35:0] p_wd;reg [35:0] prev_wd;
  reg [11:0] scnt;reg [11:0] ocnt;reg [11:0] out_wa;reg [11:0] null_cnt;
  reg [23:0] env_acc;
  reg in_null;
  wire [15:0] ax;assign ax = (in_re[15])? -in_re : in_re;
  wire [15:0] ay;assign ay = (in_im[15])? -in_im : in_im;
  reg [31:0] out_wd;
  wire [35:0] prev_rd;
  wire [31:0] out_rd;
  wire in_u;assign in_u = run && in_valid && (scnt >= GUARD) && (scnt < SYM_LEN);
  wire [LOG2_N-1:0] u_adr;assign u_adr = scnt - GUARD;

  ram_big
  #(
    .EXT_MEM(EXT_MEM),
    .W(36),
    .DEPTH(N),
    .AW(LOG2_N)
  )
  u_prev
  (
    .clk(clk),
    .we(prev_we),
    .waddr(prev_adr),
    .wdata(prev_wd),
    .re(1'b1),
    .raddr(p_adr),
    .rdata(prev_rd)
  );


  ram_big
  #(
    .W(32),
    .DEPTH(SYM_LEN),
    .AW(12)
  )
  u_obuf
  (
    .clk(clk),
    .we(out_we),
    .waddr(out_wa),
    .wdata(out_wd),
    .re(1'b1),
    .raddr(ocnt),
    .rdata(out_rd)
  );

  reg [2:0] st;
  reg [11:0] k;
  reg [6:0] sym_cnt;
  reg [29:0] pack;
  reg [3:0] pcnt;
  reg [47:0] mer_err_acc;reg [47:0] mer_ref_acc;reg [47:0] mer_err_lat;reg [47:0] mer_ref_lat;
  assign mer_err_pwr = mer_err_lat;
  assign mer_ref_pwr = mer_ref_lat;
  wire [LOG2_N-1:0] k_rev;assign k_rev = bitrev(k[LOG2_N-1:0]);
  wire is_act;assign is_act = (k_rev >= 11'd1) && (k_rev <= HALF) || (k_rev >= N - HALF);
  wire [35:0] cur;

  fft_engine
  #(
    .LOG2_N(LOG2_N),
    .W(18),
    .HALV_F(5),
    .HALV_I(6),
    .EXT_MEM(EXT_MEM)
  )
  u_fft
  (
    .clk(clk),
    .rst(rst),
    .tw_we(tw_we),
    .tw_first(tw_first),
    .tw_cos(tab_a),
    .tw_sin(tab_b),
    .start(f_start),
    .inverse(f_inv),
    .busy(f_busy),
    .we(in_u | p_we),
    .waddr((in_u)? u_adr : p_adr),
    .wdata((in_u)? { in_re, 2'b00, in_im, 2'b00 } : p_wd),
    .raddr(p_adr),
    .rev_raddr(1'b0),
    .rdata(cur),
    .ovf(f_ovf)
  );

  wire signed [17:0] cr_i;assign cr_i = cur[35:18];
  wire signed [17:0] ci_i;assign ci_i = cur[17:0];
  wire signed [17:0] pr;assign pr = prev_rd[35:18];
  wire signed [17:0] pi;assign pi = prev_rd[17:0];
  wire signed [35:0] dr;assign dr = cr_i * pr + ci_i * pi;
  wire signed [35:0] di;assign di = ci_i * pr - cr_i * pi;
  wire [1:0] db;assign db = { di[35], dr[35] };
  wire signed [17:0] rr;assign rr = (db == 2'b00)? pr : 
              (db == 2'b01)? -pi : 
              (db == 2'b11)? -pr : pi;
  wire signed [17:0] ri;assign ri = (db == 2'b00)? pi : 
              (db == 2'b01)? pr : 
              (db == 2'b11)? -pi : -pr;
  wire signed [16:0] mer_de;assign mer_de = { cr_i[17], cr_i[17:2] } - { rr[17], rr[17:2] };
  wire signed [16:0] mer_dq;assign mer_dq = { ci_i[17], ci_i[17:2] } - { ri[17], ri[17:2] };
  wire [33:0] mer_e2;assign mer_e2 = mer_de * mer_de + mer_dq * mer_dq;
  wire [31:0] mer_r2;assign mer_r2 = rr[17:2] * rr[17:2] + ri[17:2] * ri[17:2];
  assign row_valid = 1'b0;
  assign row_tag = 0;
  assign row_data = 0;
  assign sym_phase = 0;
  assign sym_slope = 0;
  assign sym_stretch = 0;
  assign sym_tps_neg = 0;
  assign sym_distance = 0;

  always @(posedge clk) begin
    f_start <= 1'b0;
    p_we <= 1'b0;
    prev_we <= 1'b0;
    out_we <= 1'b0;
    out_valid <= 1'b0;
    sym_valid <= 1'b0;
    dqpsk_valid <= 1'b0;
    late <= 1'b0;
    ovf <= f_ovf;
    if(rst || !run) begin
      scnt <= 0;
      env_acc <= 0;
      null_cnt <= 0;
      in_null <= 0;
      ocnt <= 0;
      sym_cnt <= 0;
      st <= 0;
      pcnt <= 0;
      mer_err_acc <= 0;
      mer_ref_acc <= 0;
      mer_err_lat <= 0;
      mer_ref_lat <= 0;
    end else begin
      if(in_valid) begin
        out_valid <= 1'b1;
        out_re <= out_rd[31:16];
        out_im <= out_rd[15:0];
        ocnt <= (ocnt == SYM_LEN - 1)? 12'd0 : ocnt + 12'd1;
        if(scnt == SYM_LEN - 1) begin
          scnt <= 0;
          if(st != 0) late <= 1'b1; 
          else begin
            f_start <= 1'b1;
            f_inv <= 1'b0;
            st <= 3'd1;
          end
        end else scnt <= scnt + 12'd1;
      end 
      case(st)
        3'd0: ;  // waits for a full symbol, started above
        3'd1: if(!f_start && !f_busy) begin
          k <= 0;
          p_adr <= 0;
          st <= 3'd2;
        end 
        3'd2: begin
          p_adr <= k[10:0] + 11'd1;
          if((k >= 12'd2) && (k < N + 2)) begin
            prev_we <= 1'b1;
            prev_adr <= bitrev((k[10:0] - 11'd2));
            prev_wd <= (is_act)? (sym_cnt == 0)? cur : { rr, ri } : 36'd0;
            p_we <= 1'b1;
            p_wd <= (is_act)? (sym_cnt == 0)? cur : { rr, ri } : 36'd0;
            if(is_act && (sym_cnt != 0)) begin
              mer_err_acc <= mer_err_acc + { 14'd0, mer_e2 };
              mer_ref_acc <= mer_ref_acc + { 16'd0, mer_r2 };
              pack <= { pack[27:0], db };
              if(pcnt == 4'd14) begin
                pcnt <= 0;
                dqpsk_valid <= 1'b1;
                dqpsk_word <= { pack[27:0], db };
              end else pcnt <= pcnt + 4'd1;
            end 
          end 
          k <= k + 12'd1;
          if(k == N + 2) begin
            f_start <= 1'b1;
            f_inv <= 1'b1;
            st <= 3'd3;
          end 
        end
        3'd3: if(!f_start && !f_busy) begin
          k <= 0;
          p_adr <= 0;
          st <= 3'd4;
        end 
        3'd4: begin
          p_adr <= (k < GUARD)? k[10:0] + (N - GUARD) : k[10:0] - GUARD;
          if((k >= 12'd2) && (k < SYM_LEN + 2)) begin
            out_we <= 1'b1;
            out_wa <= k - 12'd2;
            out_wd <= { cur[35:20], cur[17:2] };
          end 
          k <= k + 12'd1;
          if(k == SYM_LEN + 2) begin
            st <= 0;
            sym_valid <= 1'b1;
            sym_tag <= { 9'd0, sym_cnt };
            mer_err_lat <= mer_err_acc;
            mer_ref_lat <= mer_ref_acc;
            mer_err_acc <= 0;
            mer_ref_acc <= 0;
            sym_cnt <= (sym_cnt == 7'd75)? 7'd0 : sym_cnt + 7'd1;
          end 
        end
        default: st <= 0;
      endcase
    end
  end


endmodule

