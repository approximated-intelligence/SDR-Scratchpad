`default_nettype none
// viterbi_conv: soft decision Viterbi decoder for every convolutional code up to constraint length K_LEN and rate 1/4.
//
// poly: one generator per coded bit, bit 0 = newest data bit, coded bit 0 in the lowest K_LEN bits. A shorter code leaves the
// upper bits of its generators at 0. llr: one signed value per coded bit, positive = 0. Zero tells nothing: use it for
// punctured bits and for the outputs that a code does not have.
// One data bit per sym_valid. A bit comes out TB_LEN symbols after it went in. flush: the frame ended with K_LEN - 1 zeros, also for a shorter code; the last
// TB_LEN bits come out one per clock while busy; the next frame then starts by itself. Wait for ~busy before the next symbol.
module viterbi_conv #(
    parameter K_LEN  = 7,
    parameter N_OUT  = 4,
    parameter SOFT_W = 4,
    parameter TB_LEN = 96
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    clr,
    input  wire [ N_OUT*K_LEN-1:0] poly,
    input  wire                    sym_valid,
    input  wire [N_OUT*SOFT_W-1:0] llr,
    input  wire                    flush,
    output wire                    busy,
    output reg                     bit_valid,
    output reg                     bit_out
);
    localparam ST_W  = K_LEN - 1;
    localparam N_ST  = 1 << ST_W;
    localparam BM_W  = SOFT_W + $clog2(N_OUT) + 1;
    localparam MET_W = BM_W + $clog2(K_LEN) + 2;
    localparam CW    = $clog2(TB_LEN + 1);

    // state: the last ST_W data bits, bit 0 = newest
    reg [MET_W-1:0] metric[0:N_ST-1];
    reg [TB_LEN-1:0] path[0:N_ST-1];
    reg [CW-1:0] fill, left;
    assign busy = (left != 0);

    // cost of every combination of coded bits: a one costs +soft, a zero costs -soft
    wire signed [BM_W-1:0] cost[0:(1<<N_OUT)-1];
    genvar g, b;
    generate
        for (g = 0; g < (1 << N_OUT); g = g + 1) begin : combo
            wire signed [BM_W-1:0] part[0:N_OUT];
            assign part[0] = {BM_W{1'b0}};
            for (b = 0; b < N_OUT; b = b + 1) begin : add
                wire signed [SOFT_W-1:0] s = llr[b*SOFT_W+:SOFT_W];
                assign part[b+1] = ((g >> b) & 1) ? part[b] + s : part[b] - s;
            end
            assign cost[g] = part[N_OUT];
        end
        for (g = 0; g < N_ST; g = g + 1) begin : state
            localparam [ST_W-1:0] FROM0 = g >> 1;
            localparam [ST_W-1:0] FROM1 = FROM0 | (1 << (ST_W - 1));
            localparam [K_LEN-1:0] WORD0 = g;
            localparam [K_LEN-1:0] WORD1 = g | (1 << ST_W);
            wire [N_OUT-1:0] code0, code1;
            for (b = 0; b < N_OUT; b = b + 1) begin : coded
                assign code0[b] = ^(WORD0 & poly[b*K_LEN+:K_LEN]);
                assign code1[b] = ^(WORD1 & poly[b*K_LEN+:K_LEN]);
            end
            wire signed [BM_W-1:0] cost0 = cost[code0], cost1 = cost[code1];
            wire [MET_W-1:0] m0 = metric[FROM0] + {{(MET_W - BM_W) {cost0[BM_W-1]}}, cost0};
            wire [MET_W-1:0] m1 = metric[FROM1] + {{(MET_W - BM_W) {cost1[BM_W-1]}}, cost1};
            // metrics wrap around, only their difference counts
            wire [MET_W-1:0] diff = m1 - m0;
            wire take1 = diff[MET_W-1];
            always @(posedge clk)
                if (rst | clr | (left == 1)) metric[g] <= (g == 0) ? {MET_W{1'b0}} : {2'b01, {(MET_W - 2) {1'b0}}};
                else if (sym_valid & ~busy) begin
                    metric[g] <= take1 ? m1 : m0;
                    path[g]   <= {take1 ? path[FROM1][TB_LEN-2:0] : path[FROM0][TB_LEN-2:0], (g % 2) == 1};
                end else if (busy && g == 0) path[g] <= path[g] << 1;
        end
    endgenerate

    always @(posedge clk) begin
        bit_valid <= 1'b0;
        if (rst | clr) begin
            fill <= {CW{1'b0}};
            left <= {CW{1'b0}};
        end else if (busy) begin
            left <= left - 1'b1;
            // a frame shorter than TB_LEN leaves the upper places of the path empty
            if (left <= fill) begin
                bit_valid <= 1'b1;
                bit_out   <= path[0][TB_LEN-1];
            end
            if (left == 1) fill <= {CW{1'b0}};
        end else begin
            if (sym_valid) begin
                if (fill == TB_LEN) begin
                    bit_valid <= 1'b1;
                    bit_out   <= path[0][TB_LEN-1];
                end else fill <= fill + 1'b1;
            end
            if (flush) left <= TB_LEN;
        end
    end
endmodule
