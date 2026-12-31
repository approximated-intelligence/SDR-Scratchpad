`default_nettype none
// dab_decoder: from the soft bits of dab_remod (transmission mode I) to bytes: the fast information channel and one sub-channel.
// Time deinterleaver, depuncturing, Viterbi, energy dispersal.
//
// The sub-channel starts at capacity unit cu_first and has cu_count units of 64 bits, at most MAX_CU. Its first bytes come after
// 16 frames of 24 ms. on = 0 forgets them; change the numbers only then.
// Protection, written with set_we, set_addr bit 4 = 1 for the fast information channel:
//   0..3 number of blocks (128 coded bits each) of part 1..4, 4..7 puncturing vector of that part, 8 vector of the 24 tail bits.
//   The first coded bit is the highest bit of a vector (bit 31, tail: bit 23), 1 = sent.
// Bytes: out_fic tells the channel, out_first and out_last the frame. Every fast information frame has 96 bytes (3 blocks with
// CRC), there are 4 per DAB frame. lost pulses when a frame was ready before the last one had been decoded.
module dab_decoder #(
    parameter MAX_CU = 128,
    parameter TB_LEN = 96
) (
    input  wire               clk,
    input  wire               rst,
    input  wire               on,
    input  wire        [ 9:0] cu_first,
    input  wire        [ 9:0] cu_count,
    input  wire               set_we,
    input  wire        [ 4:0] set_addr,
    input  wire        [31:0] set_data,
    input  wire               soft_valid,
    input  wire        [ 6:0] soft_sym,
    input  wire        [10:0] soft_n,
    input  wire signed [ 3:0] soft_re,
    input  wire signed [ 3:0] soft_im,
    output reg                out_valid,
    output reg                out_fic,
    output reg                out_first,
    output reg                out_last,
    output reg         [ 7:0] out_data,
    output reg                lost
);
    localparam BITS = 64 * MAX_CU;
    localparam BW = $clog2(BITS);

    // --- two soft bits per cell go to their places ---
    reg [6:0] in_cif;  // symbol within the frame of 24 ms
    reg v0, v1, end0, end1, end2, fend0, fend1, fend2;
    reg [16:0] place;
    reg signed [3:0] bit_a, bit_b;
    reg fic0;
    wire is_fic = (soft_sym <= 3);
    always @*
        if (soft_sym < 22) in_cif = soft_sym - 7'd4;
        else if (soft_sym < 40) in_cif = soft_sym - 7'd22;
        else if (soft_sym < 58) in_cif = soft_sym - 7'd40;
        else in_cif = soft_sym - 7'd58;
    wire last_n = (soft_n == 1535);
    wire [6:0] row = is_fic ? soft_sym - 7'd1 : in_cif;
    wire [16:0] first_bit = {1'b0, cu_first, 6'd0};
    wire [16:0] offset = place - first_bit;
    wire wanted = (place >= first_bit) & (offset < {1'b0, cu_count, 6'd0}) & (offset < BITS) & on;
    reg [3:0] slot;
    reg [4:0] have;
    always @(posedge clk) begin
        v0    <= soft_valid & ~rst;
        v1    <= v0 & ~rst;
        end0  <= soft_valid & last_n & ~is_fic & (in_cif == 17);
        fend0 <= soft_valid & last_n & (soft_sym == 3);
        {end1, end2, fend1, fend2} <= {end0, end1, fend0, fend1};
        if (soft_valid) begin
            place <= {row, 11'd0} + {row, 10'd0} + soft_n;  // 3072 per symbol
            fic0  <= is_fic;
            bit_a <= soft_re;
            bit_b <= soft_im;
        end else if (v0) begin
            // the imaginary part is the bit 1536 places later
            place <= place + 17'd1536;
            bit_a <= bit_b;
        end
    end
    wire wr = v0 | v1;
    wire [BW+3:0] r_adr;
    wire signed [3:0] m_q, f_q;
    ram_big #(.W(4), .DEPTH(16 * BITS), .AW(BW + 4)) u_time (
        .clk(clk), .we(wr & ~fic0 & wanted), .waddr({slot, offset[BW-1:0]}), .wdata(bit_a), .re(1'b1), .raddr(r_adr), .rdata(m_q),
        .ext_we(), .ext_waddr(), .ext_wdata(), .ext_re(), .ext_raddr(), .ext_rdata(4'd0)
    );
    reg [13:0] at;
    ram_big #(.W(4), .DEPTH(9216), .AW(14)) u_fic (
        .clk(clk), .we(wr & fic0), .waddr(place[13:0]), .wdata(bit_a), .re(1'b1), .raddr(at), .rdata(f_q),
        .ext_we(), .ext_waddr(), .ext_wdata(), .ext_re(), .ext_raddr(), .ext_rdata(4'd0)
    );

    // --- protection ---
    reg [9:0] blocks[0:7];
    reg [31:0] vector[0:7];
    reg [23:0] tail[0:1];
    always @(posedge clk)
        if (set_we) begin
            if (set_addr[3]) tail[set_addr[4]] <= set_data[23:0];
            else if (set_addr[2]) vector[{set_addr[4], set_addr[1:0]}] <= set_data;
            else blocks[{set_addr[4], set_addr[1:0]}] <= set_data[9:0];
        end

    // --- one frame after the other through one Viterbi decoder ---
    localparam [2:0] IDLE = 0, PART = 1, BITS_IN = 2, STEP = 3, TAIL = 4, FLUSH = 5, DRAIN = 6;
    reg [2:0] st;
    reg want_msc, want_fic, fic;
    reg [1:0] fic_left;
    reg [3:0] oldest;
    reg [1:0] part;
    reg [9:0] left;
    reg [31:0] pat;
    reg [6:0] c;  // coded bits of the block
    reg [15:0] llr;
    reg get, in_tail, sym_valid, flush;
    reg [15:0] info, n_out;  // data bits that went in without the tail, and that came out
    // bit i was sent delay(i) frames after the first one: 0 8 4 12 2 10 6 14 1 9 5 13 3 11 7 15
    wire [3:0] late = {at[0], at[1], at[2], at[3]};
    assign r_adr = {oldest + late, at[BW-1:0]};
    wire signed [3:0] now = ~get ? 4'd0 : fic ? f_q : m_q;
    reg pause;
    wire v_busy, v_valid, v_bit;
    viterbi_conv #(.K_LEN(7), .N_OUT(4), .SOFT_W(4), .TB_LEN(TB_LEN)) u_vit (
        .clk(clk), .rst(rst), .clr(st == IDLE), .poly({7'h6D, 7'h53, 7'h4F, 7'h6D}), .sym_valid(sym_valid), .llr(llr), .flush(flush),
        .busy(v_busy), .bit_valid(v_valid), .bit_out(v_bit)
    );
    reg [8:0] prbs;
    reg [7:0] sr;
    wire data_bit = v_bit ^ prbs[8] ^ prbs[4];
    wire keep = v_valid & (n_out < info);
    always @(posedge clk) begin
        sym_valid <= 1'b0;
        flush     <= 1'b0;
        out_valid <= 1'b0;
        lost      <= 1'b0;
        if (rst) begin
            st       <= IDLE;
            want_msc <= 1'b0;
            want_fic <= 1'b0;
            slot     <= 4'd0;
            have     <= 5'd0;
            fic_left <= 2'd0;
        end else begin
            // the memory of 16 frames turns; the frame that has just become complete is the one after the newest slot
            if (end2) begin
                slot <= slot + 1'b1;
                if (have != 16) have <= have + 1'b1;
                if (have >= 15) begin
                    want_msc <= 1'b1;
                    lost     <= want_msc;
                end
            end
            if (~on) begin
                have     <= 5'd0;
                want_msc <= 1'b0;
            end
            if (fend2) begin
                want_fic <= 1'b1;
                lost     <= want_fic;
                fic_left <= 2'd3;
            end
            if (keep) begin
                n_out     <= n_out + 1'b1;
                prbs      <= {prbs[7:0], prbs[8] ^ prbs[4]};
                sr        <= {sr[6:0], data_bit};
                out_valid <= &n_out[2:0];
                out_first <= (n_out == 7);
                out_last  <= (n_out == info - 1'b1);
                out_fic   <= fic;
                out_data  <= {sr[6:0], data_bit};
            end
            case (st)
                IDLE: begin
                    part    <= 2'd0;
                    info    <= 16'd0;
                    n_out   <= 16'd0;
                    prbs    <= 9'h1FF;
                    in_tail <= 1'b0;
                    pause   <= 1'b1;
                    if (want_msc) begin
                        fic    <= 1'b0;
                        oldest <= slot;
                        at     <= 14'd0;
                        st     <= PART;
                    end else if (want_fic) begin
                        fic <= 1'b1;
                        case (fic_left)
                            2'd3: at <= 14'd0;
                            2'd2: at <= 14'd2304;
                            2'd1: at <= 14'd4608;
                            default: at <= 14'd6912;
                        endcase
                        st <= PART;
                    end
                end
                PART: begin
                    left <= blocks[{fic, part}];
                    pat  <= vector[{fic, part}];
                    c    <= 7'd0;
                    if (blocks[{fic, part}] != 0) st <= BITS_IN;
                    else if (part == 3) st <= TAIL;
                    part <= part + 1'b1;
                end
                TAIL: begin
                    pat     <= {tail[fic], 8'd0};
                    in_tail <= 1'b1;
                    c       <= 7'd0;
                    st      <= BITS_IN;
                end
                // a coded bit takes two clocks: address, data
                BITS_IN: begin
                    pause <= ~pause;
                    if (pause) get <= pat[31];
                    else begin
                        if (get) at <= at + 1'b1;
                        pat <= {pat[30:0], pat[31]};
                        llr <= {now, llr[15:4]};
                        c   <= c + 1'b1;
                        if (c[1:0] == 3) begin
                            sym_valid <= 1'b1;
                            if (~in_tail) info <= info + 1'b1;
                        end
                        if (in_tail) begin
                            if (c == 23) st <= FLUSH;
                        end else if (&c) begin
                            left <= left - 1'b1;
                            if (left == 1) st <= (part == 0) ? TAIL : PART;
                        end
                    end
                end
                FLUSH: begin
                    flush <= ~sym_valid;
                    if (~sym_valid) st <= STEP;
                end
                STEP: st <= DRAIN;
                DRAIN:
                if (~v_busy & ~v_valid) begin
                    st <= IDLE;
                    if (~fic) want_msc <= 1'b0;
                    else begin
                        fic_left <= fic_left - 1'b1;
                        if (fic_left == 0) want_fic <= 1'b0;
                    end
                end
                default: st <= IDLE;
            endcase
        end
    end
endmodule
