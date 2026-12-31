// viterbi_conv: parameterized rate-1/2 constraint-length K_LEN soft-decision Viterbi decoder.
module viterbi_conv #(
    parameter K_LEN   = 5,
    parameter [K_LEN-1:0] G0 = 5'h19,
    parameter [K_LEN-1:0] G1 = 5'h17,
    parameter SOFT_W  = 4,
    parameter TB_LEN  = 32,
    parameter N_ST    = 1 << (K_LEN - 1),
    parameter ST_W    = K_LEN - 1,
    parameter MET_W   = SOFT_W + 6,
    parameter TB_W    = $clog2(TB_LEN)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    clr,
    input  wire                    sym_valid,
    input  wire signed [SOFT_W-1:0] s0,
    input  wire signed [SOFT_W-1:0] s1,
    output reg                     bit_valid,
    output reg                     bit_out
);
    reg [MET_W-1:0] pm[0:N_ST-1], pm_next[0:N_ST-1];
    reg [N_ST-1:0] tb_mem[0:TB_LEN-1];
    reg [TB_W-1:0] wp;

    function [1:0] branch_bits;
        input [ST_W-1:0] prev_s;
        input in_b;
        reg [K_LEN-1:0] full_s;
        begin
            full_s = {in_b, prev_s};
            branch_bits = {^(full_s & G0), ^(full_s & G1)};
        end
    endfunction

    function [MET_W-1:0] branch_dist;
        input [1:0] exp_b;
        input signed [SOFT_W-1:0] r0, r1;
        reg [SOFT_W:0] u0, u1, d0, d1;
        begin
            u0 = {~r0[SOFT_W-1], r0[SOFT_W-2:0]};
            u1 = {~r1[SOFT_W-1], r1[SOFT_W-2:0]};
            d0 = exp_b[1] ? ({1'b0, {SOFT_W{1'b1}}} - u0) : u0;
            d1 = exp_b[0] ? ({1'b0, {SOFT_W{1'b1}}} - u1) : u1;
            branch_dist = {{(MET_W-SOFT_W-1){1'b0}}, d0} + {{(MET_W-SOFT_W-1){1'b0}}, d1};
        end
    endfunction

    integer s, t;
    reg [N_ST-1:0] dec_row;
    reg [ST_W-1:0] best_s, tr_s;
    reg [MET_W-1:0] best_m, m0, m1;
    always @* begin
        for (s = 0; s < N_ST; s = s + 1) begin
            m0 = pm[{s[ST_W-2:0], 1'b0}] + branch_dist(branch_bits({s[ST_W-2:0], 1'b0}, s[ST_W-1]), s0, s1);
            m1 = pm[{s[ST_W-2:0], 1'b1}] + branch_dist(branch_bits({s[ST_W-2:0], 1'b1}, s[ST_W-1]), s0, s1);
            if (m0 <= m1) begin pm_next[s] = m0; dec_row[s] = 1'b0; end
            else begin pm_next[s] = m1; dec_row[s] = 1'b1; end
        end
        best_s = {ST_W{1'b0}}; best_m = pm_next[0];
        for (s = 1; s < N_ST; s = s + 1) if (pm_next[s] < best_m) begin best_m = pm_next[s]; best_s = s[ST_W-1:0]; end
    end

    always @(posedge clk) begin
        bit_valid <= 1'b0;
        if (rst || clr) begin
            wp <= {TB_W{1'b0}};
            for (s = 0; s < N_ST; s = s + 1) pm[s] <= (s == 0) ? {MET_W{1'b0}} : {1'b0, {(MET_W-1){1'b1}}};
            for (t = 0; t < TB_LEN; t = t + 1) tb_mem[t] <= {N_ST{1'b0}};
        end else if (sym_valid) begin
            for (s = 0; s < N_ST; s = s + 1) pm[s] <= pm_next[s];
            tb_mem[wp] <= dec_row;
            wp <= (wp == TB_LEN - 1) ? {TB_W{1'b0}} : wp + 1'b1;
            tr_s = best_s;
            for (t = 0; t < TB_LEN - 1; t = t + 1)
                tr_s = {tr_s[ST_W-2:0], tb_mem[(wp + TB_LEN - t) % TB_LEN][tr_s]};
            bit_out <= tr_s[ST_W-1]; bit_valid <= 1'b1;
        end
    end
endmodule
