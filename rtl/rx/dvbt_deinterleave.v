`default_nettype none
// dvbt_deinterleave: puts the soft bits of a DVB-T symbol back in the order of the coder (inner interleaver of EN 300 744).
//
// Cells come in as dvbt_remod sends them: the carriers from the middle up, then those below it (in_low). in_end ends the symbol,
// in_odd is its number modulo 2. Then all bits of the symbol leave one by one, out_first with the first one, while out_ready.
// The cells of the next symbol must not begin within 2**LOG2_N clocks after in_end.
// lost pulses when a symbol ends before the one before it has left.
module dvbt_deinterleave #(
    parameter LOG2_N = 13
) (
    input  wire               clk,
    input  wire               rst,
    input  wire        [ 1:0] qam,
    input  wire               in_valid,
    input  wire               in_low,
    input  wire        [23:0] in_soft,
    input  wire               in_end,
    input  wire               in_odd,
    output reg                out_valid,
    input  wire               out_ready,
    output reg                out_first,
    output wire signed [ 3:0] out_soft,
    output reg                lost
);
    localparam CELLS = 1512 << (LOG2_N - 11);
    localparam NR = LOG2_N;
    localparam [1:0] IDLE = 0, SORT = 1, SEND = 2;

    reg [NR-1:0] wp, upper;
    reg [1:0] st;
    reg odd;

    // the pseudo random address H(q)
    reg [NR-2:0] lfsr;
    reg [NR:0] i;
    reg [NR-1:0] q;
    wire [NR-1:0] h;
    generate
        if (LOG2_N == 11)
            assign h = {i[0], lfsr[2], lfsr[5], lfsr[8], lfsr[3], lfsr[7], lfsr[0], lfsr[1], lfsr[4], lfsr[6], lfsr[9]};
        else
            assign h = {
                i[0], lfsr[10], lfsr[7], lfsr[4], lfsr[6], lfsr[0], lfsr[5], lfsr[11], lfsr[2], lfsr[9], lfsr[3], lfsr[1], lfsr[8]
            };
    endgenerate
    wire tap = (LOG2_N == 11) ? lfsr[0] ^ lfsr[3] : lfsr[0] ^ lfsr[1] ^ lfsr[4] ^ lfsr[6];
    wire h_ok = (h < CELLS);
    // data cell n of the symbol, counted from the lowest carrier, was number n - lower of the upper half or came after it
    wire [NR-1:0] lower = CELLS - upper;
    wire [NR-1:0] n = odd ? q : h;
    wire [23:0] a_q, b_q;
    reg copy;
    reg [NR-1:0] copy_to;
    ram_sdp #(.W(24), .DEPTH(CELLS), .AW(NR)) u_in (
        .clk(clk), .we(in_valid & (wp < CELLS)), .waddr(wp), .wdata(in_soft), .re(1'b1), .raddr((n < lower) ? n + upper : n - lower),
        .rdata(a_q)
    );

    // blocks of 126 cells; every bit of the cell was turned by its own number of places
    reg [NR-1:0] base;
    reg [6:0] j;
    reg [2:0] d, e_q;
    reg vld, first;
    wire [2:0] last_d = {qam, 1'b1};
    wire [2:0] e = (qam == 2'd0) ? d : (qam == 2'd1) ? {1'b0, d[0], d[1]} : (d < 3) ? {d[1:0], 1'b0} : (d == 3) ? 3'd1 : (d == 4) ? 3'd3 : 3'd5;
    wire [6:0] turned = (e == 1) ? 7'd63 : (e == 2) ? 7'd21 : (e == 3) ? 7'd84 : (e == 4) ? 7'd105 : (e == 5) ? 7'd42 : 7'd0;
    wire [7:0] w = j + turned;  // j minus the offset, modulo 126
    wire [6:0] w_m = (w >= 126) ? w - 8'd126 : w;
    wire move = ~out_valid | out_ready;
    ram_sdp #(.W(24), .DEPTH(CELLS), .AW(NR)) u_out (
        .clk(clk), .we(copy), .waddr(copy_to), .wdata(a_q), .re(move), .raddr(base + w_m), .rdata(b_q)
    );
    assign out_soft = b_q[4*e_q+:4];

    always @(posedge clk) begin
        lost <= in_end & (st != IDLE) & ~rst;
        copy <= (st == SORT) & h_ok & ~rst;
        copy_to <= odd ? h : q;
        if (rst) begin
            wp        <= {NR{1'b0}};
            upper     <= {NR{1'b0}};
            st        <= IDLE;
            out_valid <= 1'b0;
        end else begin
            if (in_valid) begin
                wp <= wp + 1'b1;
                if (~in_low) upper <= wp + 1'b1;
            end
            if (in_end) wp <= {NR{1'b0}};
            if (out_ready) out_valid <= 1'b0;
            case (st)
                IDLE: begin
                    i    <= 0;
                    q    <= 0;
                    lfsr <= 0;
                    odd  <= in_odd;
                    if (in_end) st <= SORT;
                end
                SORT: begin
                    i <= i + 1'b1;
                    if (h_ok) q <= q + 1'b1;
                    lfsr <= (i == 0) ? 0 : (i == 1) ? 1 : {tap, lfsr[NR-2:1]};
                    base <= 0;
                    j    <= 0;
                    d    <= 0;
                    if (h_ok && q == CELLS - 1) st <= SEND;
                end
                default:
                if (~copy & move) begin
                    out_valid <= 1'b1;
                    out_first <= (base == 0) & (j == 0) & (d == 0);
                    e_q       <= e;
                    d         <= (d == last_d) ? 3'd0 : d + 1'b1;
                    if (d == last_d) begin
                        j <= (j == 125) ? 7'd0 : j + 1'b1;
                        if (j == 125) begin
                            base <= base + 126;
                            if (base == CELLS - 126) st <= IDLE;
                        end
                    end
                end
            endcase
        end
    end
endmodule
