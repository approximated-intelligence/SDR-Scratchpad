// golay24: parameterized (24, 12, 8) extended Golay encoder/decoder (zero hardcoded generator table).
module golay24 #(
    parameter P_ROM = "data/rom/golay24_p.hex"
) (
    input  wire        clk,
    input  wire        rst,
    input  wire        in_valid,
    input  wire [23:0] cw_in,
    output wire        busy,
    output reg         done,
    output reg         uncorr,
    output reg  [11:0] data_out,
    output reg  [23:0] cw_enc
);
    reg [11:0] p_row[0:11];
    initial $readmemh(P_ROM, p_row);

    reg [1:0] st;
    reg [3:0] idx;
    reg [11:0] syn;
    reg [23:0] cw_q;

    function [3:0] pop12;
        input [11:0] v;
        integer b;
        begin
            pop12 = 4'd0;
            for (b = 0; b < 12; b = b + 1) pop12 = pop12 + v[b];
        end
    endfunction

    wire [11:0] syn_p = syn ^ p_row[idx];
    assign busy = (st != 2'd0);

    integer r;
    reg [11:0] s_comb;
    always @* begin
        for (r = 0; r < 12; r = r + 1) s_comb[r] = cw_in[r] ^ (^(cw_in[23:12] & p_row[r]));
    end

    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) begin
            st <= 2'd0; uncorr <= 1'b0;
        end else case (st)
            2'd0: if (in_valid) begin
                cw_q <= cw_in; syn <= s_comb; idx <= 4'd0;
                for (r = 0; r < 12; r = r + 1) cw_enc[r] <= ^(cw_in[23:12] & p_row[r]);
                cw_enc[23:12] <= cw_in[23:12];
                if (pop12(s_comb) <= 4'd3) begin
                    data_out <= cw_in[23:12]; uncorr <= 1'b0; done <= 1'b1;
                end else st <= 2'd1;
            end
            2'd1: begin
                if (pop12(syn_p) <= 4'd2) begin
                    data_out <= cw_q[23:12] ^ (12'd1 << idx); uncorr <= 1'b0; done <= 1'b1; st <= 2'd0;
                end else if (idx == 4'd11) begin
                    data_out <= cw_q[23:12]; uncorr <= 1'b1; done <= 1'b1; st <= 2'd0;
                end else idx <= idx + 1'b1;
            end
            default: st <= 2'd0;
        endcase
    end
endmodule
