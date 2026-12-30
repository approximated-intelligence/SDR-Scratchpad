// sync_correlator: parameterized Costas / PN tone-energy sync correlator (FT8 / FT4 / FST4 / Q65 / JT65).
module sync_correlator #(
    parameter FRAME_LEN = 79,
    parameter N_SYNC    = 21,
    parameter N_TONES   = 8,
    parameter PWR_W     = 24,
    parameter POS_ROM   = "data/rom/ft8_sync_pos.hex",
    parameter TONE_ROM  = "data/rom/ft8_sync_tone.hex",
    parameter FW        = $clog2(FRAME_LEN),
    parameter TW        = $clog2(N_TONES),
    parameter SW        = $clog2(N_SYNC + 1),
    parameter ACC_W     = PWR_W + $clog2(N_SYNC) + 1
) (
    input  wire               clk,
    input  wire               rst,
    input  wire               sym_valid,
    input  wire [TW-1:0]      tone_idx,
    input  wire [PWR_W-1:0]   tone_pwr,
    input  wire               sym_last,
    output reg                frame_valid,
    output reg  [FW-1:0]      best_offset,
    output reg  [ACC_W-1:0]   best_score
);
    reg [FW-1:0] sync_pos[0:N_SYNC-1];
    reg [TW-1:0] sync_tone[0:N_SYNC-1];
    initial begin
        $readmemh(POS_ROM, sync_pos);
        $readmemh(TONE_ROM, sync_tone);
    end

    reg [ACC_W-1:0] score_ring[0:FRAME_LEN-1];
    reg [FW-1:0] sym_cnt;
    reg [SW-1:0] k;
    reg scanning;
    reg [TW-1:0] cur_tone;
    reg [PWR_W-1:0] cur_pwr;

    wire [FW-1:0] cand_off = (sym_cnt >= sync_pos[k]) ? (sym_cnt - sync_pos[k]) : (FRAME_LEN[FW-1:0] + sym_cnt - sync_pos[k]);
    wire tone_hit = (cur_tone == sync_tone[k]);

    integer i;
    always @(posedge clk) begin
        frame_valid <= 1'b0;
        if (rst) begin
            sym_cnt <= {FW{1'b0}}; scanning <= 1'b0; best_score <= {ACC_W{1'b0}}; best_offset <= {FW{1'b0}};
            for (i = 0; i < FRAME_LEN; i = i + 1) score_ring[i] <= {ACC_W{1'b0}};
        end else if (sym_valid && !scanning) begin
            cur_tone <= tone_idx; cur_pwr <= tone_pwr; k <= {SW{1'b0}}; scanning <= 1'b1;
            if (sym_cnt == 0) begin
                // a frame is searched circularly: scores start over with its first symbol
                best_score <= {ACC_W{1'b0}}; best_offset <= {FW{1'b0}};
                for (i = 0; i < FRAME_LEN; i = i + 1) score_ring[i] <= {ACC_W{1'b0}};
            end
        end else if (scanning) begin
            if (tone_hit) begin
                score_ring[cand_off] <= score_ring[cand_off] + {{(ACC_W-PWR_W){1'b0}}, cur_pwr};
                if (score_ring[cand_off] + {{(ACC_W-PWR_W){1'b0}}, cur_pwr} >= best_score) begin
                    best_score  <= score_ring[cand_off] + {{(ACC_W-PWR_W){1'b0}}, cur_pwr};
                    best_offset <= cand_off;
                end
            end
            if (k == N_SYNC - 1) begin
                scanning <= 1'b0;
                if (sym_cnt == FRAME_LEN - 1) begin
                    sym_cnt <= {FW{1'b0}}; frame_valid <= 1'b1;
                end else sym_cnt <= sym_cnt + 1'b1;
            end else k <= k + 1'b1;
        end
    end
endmodule
