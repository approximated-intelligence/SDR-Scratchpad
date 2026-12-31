`default_nettype none
// golay24: extended Golay code (24, 12, 8), encoder and decoder.
//
// A code word is {12 data bits, 12 check bits}. cw_enc is the code word of the data in cw_in. The decoder corrects up to three
// wrong bits anywhere in the word; four wrong bits are always reported in uncorr. A word takes 1 to 25 clocks.
module golay24 #(
    parameter P_ROM = "golay24_p.hex"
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

    function [3:0] weight;
        input [11:0] v;
        integer b;
        begin
            weight = 4'd0;
            for (b = 0; b < 12; b = b + 1) weight = weight + v[b];
        end
    endfunction

    localparam [1:0] IDLE = 2'd0, ONE_DATA_BIT = 2'd1, ONE_CHECK_BIT = 2'd2;
    reg [1:0] st;
    reg [3:0] idx;
    reg [11:0] data, syn;
    assign busy = (st != IDLE);

    integer r, c;
    reg [11:0] check_in, column, syn_t;
    always @* begin
        for (r = 0; r < 12; r = r + 1) check_in[r] = ^(cw_in[23:12] & p_row[r]);
        // P is orthogonal: P transposed times the syndrome is the syndrome as the data bits see it
        for (c = 0; c < 12; c = c + 1) begin
            syn_t[c] = 1'b0;
            for (r = 0; r < 12; r = r + 1) syn_t[c] = syn_t[c] ^ (syn[r] & p_row[r][c]);
        end
        for (r = 0; r < 12; r = r + 1) column[r] = p_row[r][idx];
    end
    wire [11:0] data_err = (idx == 4'd12) ? syn_t : syn_t ^ p_row[idx];

    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) begin
            st     <= IDLE;
            uncorr <= 1'b0;
        end else
            case (st)
                IDLE:
                if (in_valid) begin
                    data   <= cw_in[23:12];
                    syn    <= cw_in[11:0] ^ check_in;
                    cw_enc <= {cw_in[23:12], check_in};
                    idx    <= 4'd0;
                    if (weight(cw_in[11:0] ^ check_in) <= 4'd3) begin
                        data_out <= cw_in[23:12];
                        uncorr   <= 1'b0;
                        done     <= 1'b1;
                    end else st <= ONE_DATA_BIT;
                end
                ONE_DATA_BIT:
                if (weight(syn ^ column) <= 4'd2) begin
                    data_out <= data ^ (12'd1 << idx);
                    uncorr   <= 1'b0;
                    done     <= 1'b1;
                    st       <= IDLE;
                end else if (idx == 4'd11) begin
                    idx <= 4'd12;
                    st  <= ONE_CHECK_BIT;
                end else idx <= idx + 1'b1;
                // idx 12: no wrong check bit. Then one wrong check bit after the other.
                default:
                if (weight(data_err) <= ((idx == 4'd12) ? 4'd3 : 4'd2)) begin
                    data_out <= data ^ data_err;
                    uncorr   <= 1'b0;
                    done     <= 1'b1;
                    st       <= IDLE;
                end else if (idx == 4'd11) begin
                    data_out <= data;
                    uncorr   <= 1'b1;
                    done     <= 1'b1;
                    st       <= IDLE;
                end else idx <= (idx == 4'd12) ? 4'd0 : idx + 1'b1;
            endcase
    end
endmodule
