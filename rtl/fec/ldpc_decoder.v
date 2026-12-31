`default_nettype none
// ldpc_decoder: layered normalised min-sum (factor 3/4) for any parity-check matrix given as two ROMs.
//
// ROW_ROM holds, per check, the index one past its last edge; COL_ROM holds the bit number of every edge, check by check.
// Load N_BITS log-likelihood ratios (positive = bit 0), pulse start, wait for done. valid_cw = 1: every check is satisfied and
// out_bit is the codeword. Decoding stops at the first codeword or after MAX_ITER iterations; load again before the next start.
// Loads during busy are ignored. An iteration takes about 5 clocks per edge, the check after it 3 per edge. out_bit is
// combinational. Checks may have 2 to 2**DEG_W bits.
// Another code: write its tables (tab_sel = 0: ROW_ROM, 1: COL_ROM) and set n_chk. n_chk = 0 stands for N_CHK. The parameters are
// the largest sizes; tab_err pulses when a word has no place.
module ldpc_decoder #(
    parameter N_BITS   = 174,
    parameter N_CHK    = 83,
    parameter N_EDGE   = 522,
    parameter ROW_ROM  = "ft8_174_91_row_end.hex",
    parameter COL_ROM  = "ft8_174_91_edge_col.hex",
    parameter LLR_W    = 6,
    parameter POST_W   = 9,
    parameter MAX_ITER = 25,
    parameter DEG_W    = 5,
    parameter AW       = $clog2(N_BITS)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire [$clog2(N_CHK+1)-1:0] n_chk,
    input  wire                    tab_we,
    input  wire                    tab_sel,
    input  wire        [     15:0] tab_addr,
    input  wire        [     15:0] tab_data,
    output wire                    tab_err,
    input  wire                    llr_we,
    input  wire        [   AW-1:0] llr_addr,
    input  wire signed [LLR_W-1:0] llr_in,
    input  wire                    start,
    output wire                    busy,
    output reg                     done,
    output reg                     valid_cw,
    input  wire        [   AW-1:0] out_addr,
    output wire                    out_bit
);
    localparam EW = $clog2(N_EDGE + 1);
    localparam CW = $clog2(N_CHK + 1);
    localparam IW = $clog2(MAX_ITER + 1);
    localparam MW = LLR_W - 1;
    localparam XW = POST_W + 1;
    localparam signed [POST_W-1:0] P_MAX = {1'b0, {(POST_W - 1) {1'b1}}};
    localparam [2:0] IDLE = 0, FETCH = 1, READ = 2, TAKE = 3, NORM = 4, WRITE = 5, NEXT = 6;

    reg [EW-1:0] row_end[0:N_CHK-1];
    reg [AW-1:0] col[0:N_EDGE-1];
    initial begin
        $readmemh(ROW_ROM, row_end);
        $readmemh(COL_ROM, col);
    end

    wire tab_ok = ~busy & (tab_addr < (tab_sel ? N_EDGE : N_CHK));
    assign tab_err = tab_we & ~tab_ok;
    always @(posedge clk) begin
        if (tab_we & tab_ok & ~tab_sel) row_end[tab_addr] <= tab_data[EW-1:0];
        if (tab_we & tab_ok & tab_sel) col[tab_addr] <= tab_data[AW-1:0];
    end
    wire [CW-1:0] last_row = ((n_chk != 0 && n_chk < N_CHK) ? n_chk : N_CHK) - 1'b1;

    // posteriors, the message of every edge, and the hard decisions as flip-flops for the read port
    reg signed [POST_W-1:0] post[0:N_BITS-1];
    reg signed [LLR_W-1:0] msg[0:N_EDGE-1];
    reg [N_BITS-1:0] hard;
    // the bit-to-check values of the check in work
    reg signed [POST_W-1:0] q[0:(1<<DEG_W)-1];

    reg [2:0] st;
    reg check, first, parity, bad, sgn;
    reg [IW-1:0] iter;
    reg [CW-1:0] row;
    reg [EW-1:0] e, e0;
    reg [DEG_W-1:0] k, pos;
    reg [POST_W-1:0] min1, min2;
    reg [AW-1:0] c;
    reg [EW-1:0] stop;
    reg signed [POST_W-1:0] p_q, q_q;
    reg signed [LLR_W-1:0] m_q;

    assign busy    = st != IDLE;
    assign out_bit = hard[out_addr];

    function signed [POST_W-1:0] sat;
        input signed [XW-1:0] v;
        sat = v > P_MAX ? P_MAX : v < -P_MAX ? -P_MAX : v[POST_W-1:0];
    endfunction
    function [MW-1:0] norm;
        input [POST_W-1:0] v;
        reg [POST_W+1:0] t;
        begin
            t    = ({2'b00, v} + {1'b0, v, 1'b0}) >> 2;
            norm = |t[POST_W+1:MW] ? {MW{1'b1}} : t[MW-1:0];
        end
    endfunction

    wire last_edge = e + 1'b1 == stop;
    wire signed [XW-1:0] x = {p_q[POST_W-1], p_q} - (first ? {XW{1'b0}} : {{(XW - LLR_W) {m_q[LLR_W-1]}}, m_q});
    wire signed [POST_W-1:0] xs = sat(x);
    wire [POST_W-1:0] mag = xs[POST_W-1] ? -xs : xs;
    wire [MW-1:0] r_mag = k == pos ? min2[MW-1:0] : min1[MW-1:0];
    wire r_neg = sgn ^ q_q[POST_W-1];
    wire signed [LLR_W-1:0] r = r_neg ? -{1'b0, r_mag} : {1'b0, r_mag};
    wire signed [POST_W-1:0] p_new = sat({q_q[POST_W-1], q_q} + {{(XW - LLR_W) {r[LLR_W-1]}}, r});

    reg wr_phase, p_we, m_we;
    reg [AW-1:0] p_wa;
    reg signed [POST_W-1:0] p_wd;
    always @(*) begin
        m_we = st == WRITE && wr_phase;
        p_we = m_we || (st == IDLE && llr_we);
        p_wa = m_we ? c : llr_addr;
        p_wd = m_we ? p_new : {{(POST_W - LLR_W) {llr_in[LLR_W-1]}}, llr_in};
    end
    always @(posedge clk) begin
        if (p_we) post[p_wa] <= p_wd;
        if (p_we) hard[p_wa] <= p_wd[POST_W-1];
        if (m_we) msg[e] <= r;
        p_q  <= post[c];
        m_q  <= msg[e];
        c    <= col[e];
        stop <= row_end[row];
        q_q  <= q[k];
        if (st == TAKE) q[k] <= xs;
    end

    // FETCH: ROMs. READ: posterior and message. TAKE: use them. The check pass runs the same loop without writing back.
    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) begin
            st       <= IDLE;
            valid_cw <= 1'b0;
        end else
            case (st)
                IDLE:
                if (start) begin
                    check    <= 1'b1;
                    first    <= 1'b1;
                    iter     <= {IW{1'b0}};
                    valid_cw <= 1'b0;
                    bad      <= 1'b0;
                    row      <= {CW{1'b0}};
                    e        <= {EW{1'b0}};
                    e0       <= {EW{1'b0}};
                    k        <= {DEG_W{1'b0}};
                    st       <= FETCH;
                end
                FETCH: begin
                    if (k == 0) begin
                        parity <= 1'b0;
                        sgn    <= 1'b0;
                        min1   <= {POST_W{1'b1}};
                        min2   <= {POST_W{1'b1}};
                    end
                    st <= READ;
                end
                READ: st <= TAKE;
                TAKE: begin
                    parity <= parity ^ p_q[POST_W-1];
                    sgn    <= sgn ^ xs[POST_W-1];
                    if (mag < min1) begin
                        min2 <= min1;
                        min1 <= mag;
                        pos  <= k;
                    end else if (mag < min2) min2 <= mag;
                    k  <= k + 1'b1;
                    e  <= e + 1'b1;
                    st <= FETCH;
                    if (last_edge) begin
                        k  <= {DEG_W{1'b0}};
                        st <= check ? NEXT : NORM;
                        if (~check) e <= e0;
                    end
                end
                NORM: begin
                    min1     <= {{(POST_W - MW) {1'b0}}, norm(min1)};
                    min2     <= {{(POST_W - MW) {1'b0}}, norm(min2)};
                    wr_phase <= 1'b0;
                    st       <= WRITE;
                end
                // first clock: c and q_q arrive, second clock: write
                WRITE:
                if (~wr_phase) wr_phase <= 1'b1;
                else begin
                    wr_phase <= 1'b0;
                    k        <= k + 1'b1;
                    e        <= e + 1'b1;
                    if (last_edge) begin
                        k  <= {DEG_W{1'b0}};
                        st <= NEXT;
                    end
                end
                NEXT: begin
                    bad <= bad | (check & parity);
                    e0  <= e;
                    row <= row + 1'b1;
                    st  <= FETCH;
                    if (check && (bad || parity) && iter == MAX_ITER) begin
                        done <= 1'b1;
                        st   <= IDLE;
                    end else if (check && (bad || parity)) begin
                        check <= 1'b0;
                        iter  <= iter + 1'b1;
                        row   <= {CW{1'b0}};
                        e     <= {EW{1'b0}};
                        e0    <= {EW{1'b0}};
                    end else if (row == last_row) begin
                        check <= 1'b1;
                        first <= 1'b0;
                        bad   <= 1'b0;
                        row   <= {CW{1'b0}};
                        e     <= {EW{1'b0}};
                        e0    <= {EW{1'b0}};
                        if (check) begin
                            valid_cw <= 1'b1;
                            done     <= 1'b1;
                            st       <= IDLE;
                        end
                    end
                end
                default: st <= IDLE;
            endcase
    end
endmodule
