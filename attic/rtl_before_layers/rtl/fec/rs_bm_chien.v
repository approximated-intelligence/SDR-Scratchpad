// rs_bm_chien: parameterized GF(2^M) Berlekamp-Massey + Chien search Reed-Solomon decoder (Q65 / JT65 / CCSDS).
module rs_bm_chien #(
    parameter M_BITS   = 6,
    parameter N_SYM    = 63,
    parameter K_SYM    = 12,
    parameter T_MAX    = (N_SYM - K_SYM) / 2,
    parameter N_ROOTS  = N_SYM - K_SYM,
    parameter EXP_ROM  = "data/rom/gf64_exp.hex",
    parameter LOG_ROM  = "data/rom/gf64_log.hex",
    parameter SW       = $clog2(N_SYM + 1)
) (
    input  wire              clk,
    input  wire              rst,
    input  wire              syn_we,
    input  wire [SW-1:0]     syn_addr,
    input  wire [M_BITS-1:0] syn_in,
    input  wire              start,
    output wire              busy,
    output reg               done,
    output reg               uncorr,
    output reg  [SW-1:0]     err_count,
    input  wire [SW-1:0]     err_addr,
    output wire [M_BITS-1:0] err_loc
);
    localparam [M_BITS-1:0] INF = {M_BITS{1'b1}};
    reg [M_BITS-1:0] gf_exp[0:2*N_SYM-1];
    reg [M_BITS-1:0] gf_log[0:N_SYM];
    initial begin
        $readmemh(EXP_ROM, gf_exp);
        $readmemh(LOG_ROM, gf_log);
    end

    function [M_BITS-1:0] gf_mul;
        input [M_BITS-1:0] a, b;
        begin
            gf_mul = (a == 0 || b == 0) ? {M_BITS{1'b0}} : gf_exp[{1'b0, gf_log[a]} + {1'b0, gf_log[b]}];
        end
    endfunction

    function [M_BITS-1:0] gf_inv;
        input [M_BITS-1:0] a;
        begin
            gf_inv = (a == 0) ? {M_BITS{1'b0}} : gf_exp[N_SYM - gf_log[a]];
        end
    endfunction

    reg [M_BITS-1:0] syn[0:N_ROOTS-1];
    reg [M_BITS-1:0] lam[0:T_MAX], b_poly[0:T_MAX], t_poly[0:T_MAX];
    reg [SW-1:0] locs[0:T_MAX-1];
    reg [2:0] st;
    reg [SW-1:0] k, i, l_deg, pos, found;
    reg [M_BITS-1:0] disc, delta, acc;

    assign busy    = (st != 3'd0);
    assign err_loc = locs[err_addr];

    integer j;
    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) begin
            st <= 3'd0; uncorr <= 1'b0; err_count <= {SW{1'b0}};
        end else if (syn_we && !busy) begin
            syn[syn_addr] <= syn_in;
        end else case (st)
            3'd0: if (start) begin
                for (j = 0; j <= T_MAX; j = j + 1) begin
                    lam[j]    <= (j == 0) ? {{(M_BITS-1){1'b0}}, 1'b1} : {M_BITS{1'b0}};
                    b_poly[j] <= (j == 0) ? {{(M_BITS-1){1'b0}}, 1'b1} : {M_BITS{1'b0}};
                end
                k <= {SW{1'b0}}; l_deg <= {SW{1'b0}}; delta <= {{(M_BITS-1){1'b0}}, 1'b1}; st <= 3'd1;
            end
            3'd1: begin
                disc <= syn[k]; i <= {{(SW-1){1'b0}}, 1'b1}; st <= 3'd2;
            end
            3'd2: begin
                if (i <= l_deg && i <= k) disc <= disc ^ gf_mul(lam[i], syn[k - i]);
                if (i >= l_deg || i >= k) st <= 3'd3;
                else i <= i + 1'b1;
            end
            3'd3: begin
                for (j = T_MAX; j > 0; j = j - 1) t_poly[j] <= b_poly[j - 1];
                t_poly[0] <= {M_BITS{1'b0}};
                if (disc != {M_BITS{1'b0}}) begin
                    for (j = 0; j <= T_MAX; j = j + 1)
                        lam[j] <= lam[j] ^ gf_mul(gf_mul(disc, gf_inv(delta)), (j == 0) ? {M_BITS{1'b0}} : b_poly[j - 1]);
                    if (2 * l_deg <= k) begin
                        l_deg <= k + 1'b1 - l_deg;
                        delta <= disc;
                        for (j = 0; j <= T_MAX; j = j + 1) b_poly[j] <= lam[j];
                    end else begin
                        for (j = 0; j <= T_MAX; j = j + 1) b_poly[j] <= (j == 0) ? {M_BITS{1'b0}} : b_poly[j - 1];
                    end
                end else begin
                    for (j = 0; j <= T_MAX; j = j + 1) b_poly[j] <= (j == 0) ? {M_BITS{1'b0}} : b_poly[j - 1];
                end
                if (k + 1'b1 == N_ROOTS) begin
                    pos <= {SW{1'b0}}; found <= {SW{1'b0}}; i <= {SW{1'b0}}; acc <= {M_BITS{1'b0}}; st <= 3'd4;
                end else begin
                    k <= k + 1'b1; st <= 3'd1;
                end
            end
            3'd4: begin
                acc <= acc ^ gf_mul(lam[i], gf_exp[(i * (N_SYM - pos)) % N_SYM]);
                if (i == l_deg) st <= 3'd5;
                else i <= i + 1'b1;
            end
            3'd5: begin
                if (acc == {M_BITS{1'b0}} && found < T_MAX) begin
                    locs[found] <= pos;
                    found       <= found + 1'b1;
                end
                i <= {SW{1'b0}}; acc <= {M_BITS{1'b0}};
                if (pos == N_SYM - 1) begin
                    err_count <= (acc == {M_BITS{1'b0}}) ? (found + 1'b1) : found;
                    uncorr    <= (l_deg > T_MAX) || (((acc == {M_BITS{1'b0}}) ? (found + 1'b1) : found) != l_deg);
                    done      <= 1'b1;
                    st        <= 3'd0;
                end else begin
                    pos <= pos + 1'b1; st <= 3'd4;
                end
            end
            default: st <= 3'd0;
        endcase
    end
endmodule
