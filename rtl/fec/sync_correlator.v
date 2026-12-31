`default_nettype none
// sync_correlator: finds where a frame starts from the strongest tone of every symbol.
//
// The sync symbols of a frame, their place and their tone, come from two ROMs or are written (tab_sel = 0: place, 1: tone).
// frame_len and n_sync choose the length and the number of sync symbols, 0 stands for the parameters.
// A frame of symbols is searched circularly and ends after frame_len symbols or with sym_last. Then frame_valid pulses and
// best_offset, best_score hold the result until the next frame ends. A symbol takes n_sync + 1 clocks, busy is high meanwhile;
// lost pulses for a symbol that came too early.
module sync_correlator #(
    parameter FRAME_LEN = 79,
    parameter N_SYNC    = 21,
    parameter N_TONES   = 8,
    parameter PWR_W     = 24,
    parameter POS_ROM   = "ft8_sync_pos.hex",
    parameter TONE_ROM  = "ft8_sync_tone.hex",
    parameter FW        = $clog2(FRAME_LEN + 1),
    parameter TW        = $clog2(N_TONES),
    parameter SW        = $clog2(N_SYNC + 1),
    parameter ACC_W     = PWR_W + SW
) (
    input  wire               clk,
    input  wire               rst,
    input  wire [     FW-1:0] frame_len,
    input  wire [     SW-1:0] n_sync,
    input  wire               tab_we,
    input  wire               tab_sel,
    input  wire [       15:0] tab_addr,
    input  wire [       15:0] tab_data,
    output wire               tab_err,
    input  wire               sym_valid,
    input  wire [     TW-1:0] tone_idx,
    input  wire [  PWR_W-1:0] tone_pwr,
    input  wire               sym_last,
    output wire               busy,
    output wire               lost,
    output reg                frame_valid,
    output reg  [     FW-1:0] best_offset,
    output reg  [  ACC_W-1:0] best_score
);
    reg [FW-1:0] sync_pos[0:N_SYNC-1];
    reg [TW-1:0] sync_tone[0:N_SYNC-1];
    initial begin
        $readmemh(POS_ROM, sync_pos);
        $readmemh(TONE_ROM, sync_tone);
    end
    wire tab_ok = tab_addr < N_SYNC;
    assign tab_err = tab_we & ~tab_ok;
    always @(posedge clk) begin
        if (tab_we & tab_ok & ~tab_sel) sync_pos[tab_addr] <= tab_data[FW-1:0];
        if (tab_we & tab_ok & tab_sel) sync_tone[tab_addr] <= tab_data[TW-1:0];
    end

    wire [FW-1:0] len = (frame_len != 0 && frame_len < FRAME_LEN) ? frame_len : FRAME_LEN;
    wire [SW-1:0] last_sync = ((n_sync != 0 && n_sync < N_SYNC) ? n_sync : N_SYNC) - 1'b1;

    // a score counts only if it was written in this frame
    reg [ACC_W-1:0] score[0:FRAME_LEN-1];
    reg [FRAME_LEN-1:0] written;
    reg [FW-1:0] sym;
    reg [SW-1:0] k;
    reg scanning, ends;
    reg [TW-1:0] tone;
    reg [PWR_W-1:0] pwr;
    reg [ACC_W-1:0] top;
    reg [FW-1:0] top_at;
    assign busy = scanning;
    assign lost = sym_valid & scanning;

    wire [FW-1:0] place = sync_pos[k];
    wire [FW-1:0] offset = (sym >= place) ? sym - place : len + sym - place;
    wire [ACC_W-1:0] sum = (written[offset] ? score[offset] : {ACC_W{1'b0}}) + pwr;
    wire hit = (tone == sync_tone[k]);
    wire better = hit & (sum > top);

    always @(posedge clk) begin
        frame_valid <= 1'b0;
        if (rst) begin
            sym         <= {FW{1'b0}};
            scanning    <= 1'b0;
            written     <= {FRAME_LEN{1'b0}};
            top         <= {ACC_W{1'b0}};
            top_at      <= {FW{1'b0}};
            best_score  <= {ACC_W{1'b0}};
            best_offset <= {FW{1'b0}};
        end else if (!scanning) begin
            tone     <= tone_idx;
            pwr      <= tone_pwr;
            ends     <= sym_last | (sym >= len - 1'b1);
            k        <= {SW{1'b0}};
            scanning <= sym_valid;
        end else begin
            if (hit) begin
                score[offset]   <= sum;
                written[offset] <= 1'b1;
            end
            if (better) begin
                top    <= sum;
                top_at <= offset;
            end
            k <= k + 1'b1;
            if (k == last_sync) begin
                scanning <= 1'b0;
                sym      <= sym + 1'b1;
                if (ends) begin
                    sym         <= {FW{1'b0}};
                    written     <= {FRAME_LEN{1'b0}};
                    top         <= {ACC_W{1'b0}};
                    top_at      <= {FW{1'b0}};
                    frame_valid <= 1'b1;
                    best_score  <= better ? sum : top;
                    best_offset <= better ? offset : top_at;
                end
            end
        end
    end
endmodule
