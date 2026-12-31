`default_nettype none
module div_signed #(
    parameter W = 64
) (
    input  wire                clk,
    input  wire                rst,
    input  wire                start,
    input  wire signed [W-1:0] num,
    input  wire signed [W-1:0] den,
    output reg                 busy,
    output reg                 done,
    output reg  signed [W-1:0] quo
);
    localparam CW = $clog2(W + 1);
    reg neg;
    reg [CW-1:0] cnt;
    reg [W-1:0] n_mag, d_mag, q_acc;
    reg [W:0] rem;
    wire [W:0] rem_sh  = {rem[W-1:0], n_mag[W-1]};
    wire [W:0] rem_sub = rem_sh - {1'b0, d_mag};

    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) busy <= 1'b0;
        else if (start) begin
            neg   <= num[W-1] ^ den[W-1];
            n_mag <= num[W-1] ? -num : num;
            d_mag <= den[W-1] ? -den : den;
            rem   <= {(W + 1){1'b0}};
            q_acc <= {W{1'b0}};
            cnt   <= {CW{1'b0}};
            busy  <= 1'b1;
        end else if (busy) begin
            if (cnt == W[CW-1:0]) begin
                busy <= 1'b0;
                done <= 1'b1;
                quo  <= neg ? -$signed(q_acc) : $signed(q_acc);
            end else begin
                n_mag <= {n_mag[W-2:0], 1'b0};
                if (!rem_sub[W]) begin
                    rem   <= rem_sub;
                    q_acc <= {q_acc[W-2:0], 1'b1};
                end else begin
                    rem   <= rem_sh;
                    q_acc <= {q_acc[W-2:0], 1'b0};
                end
                cnt <= cnt + 1'b1;
            end
        end
    end
endmodule
