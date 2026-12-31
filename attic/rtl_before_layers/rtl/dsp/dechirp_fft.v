

module dechirp_fft #
(
  parameter LOG2_N = 6,
  parameter X_W = 16,
  parameter N_FFT = 1 << LOG2_N,
  parameter BIN_W = LOG2_N,
  parameter AW = LOG2_N - 1,
  parameter PW = 2 * (X_W + 2) + 1
)
(
  input wire clk,
  input wire rst,
  input wire tw_we,
  input wire tw_first,
  input wire [X_W+1:0] tw_cos,
  input wire [X_W+1:0] tw_sin,
  input wire sym_start,
  input wire [31:0] chirp_f0,
  input wire [31:0] chirp_mu,
  input wire in_valid,
  input wire signed [X_W-1:0] in_re,
  input wire signed [X_W-1:0] in_im,
  output reg sym_valid,
  output reg [BIN_W-1:0] peak_bin,
  output reg [PW-1:0] peak_pwr
);

  wire fft_busy;
  wire [2*(X_W+2)-1:0] bin_w;

  fft_engine
  #(
    .LOG2_N(LOG2_N),
    .W(X_W + 2),
    .HALV_F(LOG2_N / 2),
    .HALV_I(LOG2_N / 2)
  )
  u_fft
  (
    .clk(clk),
    .rst(rst),
    .tw_we(tw_we),
    .tw_first(tw_first),
    .tw_cos(tw_cos),
    .tw_sin(tw_sin),
    .start(fft_go),
    .inverse(1'b0),
    .busy(fft_busy),
    .we(cap_we),
    .waddr(wr_cnt[BIN_W-1:0]),
    .wdata(cap_d),
    .raddr(rd_cnt[BIN_W-1:0]),
    .rev_raddr(1'b1),
    .rdata(bin_w),
    .ovf()
  );

  reg [31:0] ph_acc;
  reg [31:0] f_acc;

  always @(posedge clk) begin
    if(rst || sym_start) begin
      ph_acc <= 32'd0;
      f_acc <= chirp_f0;
    end else if(in_valid) begin
      ph_acc <= ph_acc + f_acc;
      f_acc <= f_acc + chirp_mu;
    end 
  end

  wire signed [X_W+3:0] rot_re;
  wire signed [X_W+3:0] rot_im;

  cordic
  #(
    .X_W(X_W),
    .ZW(24)
  )
  u_rot
  (
    .clk(clk),
    .in_vec(1'b0),
    .in_x(in_re),
    .in_y(in_im),
    .in_phase(-ph_acc),
    .out_x(rot_re),
    .out_y(rot_im),
    .out_z()
  );

  reg [16:0] v_pipe;

  always @(posedge clk) v_pipe <= (rst)? 17'd0 : { v_pipe[15:0], in_valid };

  reg [BIN_W:0] wr_cnt;
  reg [1:0] st;
  reg fft_go;
  wire cap_we;
  assign cap_we = v_pipe[16] && (st == 2'd0);
  wire [2*(X_W+2)-1:0] cap_d;
  assign cap_d = { rot_re[X_W+3:2], rot_im[X_W+3:2] };
  reg [BIN_W:0] rd_cnt;
  wire scan_en;
  assign scan_en = st == 2'd2;
  reg scan_v_q;
  reg [BIN_W-1:0] scan_idx_q;
  wire signed [X_W+1:0] bin_re;
  assign bin_re = bin_w[2*(X_W+2)-1:X_W+2];
  wire signed [X_W+1:0] bin_im;
  assign bin_im = bin_w[X_W+1:0];
  wire [PW-1:0] bin_pwr;
  assign bin_pwr = $signed(bin_re) * $signed(bin_re) + $signed(bin_im) * $signed(bin_im);
  reg [BIN_W-1:0] cur_bin;
  reg [PW-1:0] cur_max;

  always @(posedge clk) begin
    fft_go <= 1'b0;
    sym_valid <= 1'b0;
    scan_v_q <= scan_en;
    scan_idx_q <= rd_cnt[BIN_W-1:0];
    if(rst || sym_start) begin
      st <= 2'd0;
      wr_cnt <= 0;
      rd_cnt <= 0;
      cur_max <= 0;
      cur_bin <= 0;
    end else case(st)
      2'd0: if(cap_we) begin
        if(wr_cnt[BIN_W-1:0] == N_FFT - 1) begin
          wr_cnt <= 0;
          fft_go <= 1'b1;
          st <= 2'd1;
        end else wr_cnt <= wr_cnt + 1'b1;
      end 
      2'd1: if(!fft_go && !fft_busy) begin
        rd_cnt <= 0;
        cur_max <= 0;
        cur_bin <= 0;
        st <= 2'd2;
      end 
      2'd2: begin
        if(rd_cnt[BIN_W-1:0] == N_FFT - 1) st <= 2'd3; 
        else rd_cnt <= rd_cnt + 1'b1;
      end
      2'd3: begin
        sym_valid <= 1'b1;
        peak_bin <= cur_bin;
        peak_pwr <= cur_max;
        st <= 2'd0;
      end
    endcase
    if(scan_v_q && (bin_pwr >= cur_max)) begin
      cur_max <= bin_pwr;
      cur_bin <= scan_idx_q;
    end 
  end


endmodule

