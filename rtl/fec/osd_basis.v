`default_nettype none
// osd_basis: the most reliable basis of a linear code, for ordered-statistics decoding (osd_reencode).
//
// G_ROM holds the generator matrix as K_BITS binary lines, code bit 0 first. Load N_BITS log-likelihood ratios (positive = bit 0),
// pulse start, wait for done. The bits are ranked by |LLR|, ties by bit number, and Gauss-Jordan elimination makes the K_BITS most
// reliable independent ones the information bits. Positions 0..K_BITS-1 are then these, most reliable first, and the rest follow
// in order of reliability. For position sys_addr, one clock later: ord_col is its bit number, hard_bit its hard decision, and
// sys_row the information bits that add up to it, so code bit = ^(sys_row & information bits).
// About N (K + 32) + K (N + 2 K) clocks. The matrices sit in block RAM. Loads during busy are ignored.
module osd_basis #(
    parameter N_BITS = 174,
    parameter K_BITS = 91,
    parameter G_ROM  = "ft8_174_91_g.hex",
    parameter LLR_W  = 6,
    parameter AW     = $clog2(N_BITS)
) (
    input  wire                    clk,
    input  wire                    rst,
    input  wire                    llr_we,
    input  wire        [   AW-1:0] llr_addr,
    input  wire signed [LLR_W-1:0] llr_in,
    input  wire                    start,
    output wire                    busy,
    output reg                     done,
    input  wire        [   AW-1:0] sys_addr,
    output reg         [K_BITS-1:0] sys_row,
    output reg                     hard_bit,
    output reg         [   AW-1:0] ord_col
);
    localparam KW = $clog2(K_BITS + 1);
    localparam MW = LLR_W - 1;
    localparam [3:0] IDLE = 0, COPY = 1, SORT = 2, PICK = 3, FIND = 4, ELIM = 5, REST = 6, TURN = 7, STORE = 8;

    reg [0:N_BITS-1] g_rom[0:K_BITS-1];
    initial $readmemb(G_ROM, g_rom);

    reg [0:N_BITS-1] mat[0:K_BITS-1];
    reg [K_BITS-1:0] turned[0:N_BITS-1];
    reg [MW-1:0] mag[0:N_BITS-1];
    reg [N_BITS-1:0] hard;
    reg [AW-1:0] rank[0:N_BITS-1];
    reg [AW-1:0] place[0:N_BITS-1];
    reg [KW-1:0] piv_row[0:K_BITS-1];
    reg [K_BITS-1:0] used;
    reg [N_BITS-1:0] basis;

    reg [3:0] st;
    reg [MW-1:0] lvl;
    reg [AW:0] n, i;
    reg [KW-1:0] r, r_q, r_qq, found, p_row;
    reg v, v_q;
    reg [0:N_BITS-1] g_q, m_q, piv;
    reg [AW-1:0] c;
    reg [MW-1:0] mag_q;
    reg [K_BITS-1:0] acc;

    assign busy = st != IDLE;
    wire [MW:0] neg = -{llr_in[LLR_W-1], llr_in[MW-1:0]};
    wire [MW-1:0] mag_in = ~llr_in[LLR_W-1] ? llr_in[MW-1:0] : neg[MW] ? {MW{1'b1}} : neg[MW-1:0];
    wire m_bit = m_q[c];
    wire last_n = n == N_BITS - 1;
    wire last_rq = r_q == K_BITS - 1;

    // one write port and one read port per memory
    reg m_we;
    reg [KW-1:0] m_wa;
    reg [0:N_BITS-1] m_wd;
    always @(*) begin
        m_we = 1'b0;
        m_wa = r_q;
        m_wd = g_q;
        if (st == COPY) m_we = v;
        if (st == ELIM) begin
            m_we = v && m_bit && r_q != p_row;
            m_wd = m_q ^ piv;
        end
    end
    wire [KW-1:0] m_ra = st == TURN ? p_row : r;
    always @(posedge clk) begin
        if (st == IDLE && llr_we) mag[llr_addr] <= mag_in;
        if (st == IDLE && llr_we) hard[llr_addr] <= llr_in[LLR_W-1];
        if (m_we) mat[m_wa] <= m_wd;
        if (st == STORE) turned[n] <= acc;
        m_q      <= mat[m_ra];
        g_q      <= g_rom[r];
        mag_q    <= mag[n];
        sys_row  <= turned[sys_addr];
        ord_col  <= place[sys_addr];
        hard_bit <= hard[place[sys_addr]];
    end

    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) st <= IDLE;
        else
            case (st)
                IDLE:
                if (start) begin
                    r  <= {KW{1'b0}};
                    v  <= 1'b0;
                    st <= COPY;
                end
                COPY: begin
                    r   <= r + 1'b1;
                    r_q <= r;
                    v   <= 1'b1;
                    if (v && last_rq) begin
                        lvl <= {MW{1'b1}};
                        n   <= {(AW + 1) {1'b0}};
                        i   <= {(AW + 1) {1'b0}};
                        v   <= 1'b0;
                        st  <= SORT;
                    end
                end
                // one pass over all bits per magnitude, largest first
                SORT: begin
                    v <= ~v;
                    if (v) begin
                        if (mag_q == lvl) begin
                            rank[i] <= n;
                            i       <= i + 1'b1;
                        end
                        n <= n + 1'b1;
                        if (last_n) begin
                            n   <= {(AW + 1) {1'b0}};
                            lvl <= lvl - 1'b1;
                            if (lvl == 0) begin
                                found <= {KW{1'b0}};
                                used  <= {K_BITS{1'b0}};
                                basis <= {N_BITS{1'b0}};
                                st    <= PICK;
                            end
                        end
                    end
                end
                PICK: begin
                    c <= rank[n];
                    n <= n + 1'b1;
                    r <= {KW{1'b0}};
                    v <= 1'b0;
                    if (found == K_BITS || n == N_BITS) begin
                        n  <= {(AW + 1) {1'b0}};
                        i  <= K_BITS;
                        st <= REST;
                    end else st <= FIND;
                end
                // a row without a pivot that has this bit; none: the bit depends on the ones before it
                FIND: begin
                    r   <= r + 1'b1;
                    r_q <= r;
                    v   <= 1'b1;
                    if (v && m_bit && ~used[r_q]) begin
                        piv            <= m_q;
                        p_row          <= r_q;
                        used[r_q]      <= 1'b1;
                        piv_row[found] <= r_q;
                        place[found]   <= c;
                        basis[c]       <= 1'b1;
                        found          <= found + 1'b1;
                        r              <= {KW{1'b0}};
                        v              <= 1'b0;
                        st             <= ELIM;
                    end else if (v && last_rq) st <= PICK;
                end
                ELIM: begin
                    r   <= r + 1'b1;
                    r_q <= r;
                    v   <= 1'b1;
                    if (v && last_rq) st <= PICK;
                end
                // the remaining bits behind the basis
                REST: begin
                    n <= n + 1'b1;
                    if (~basis[rank[n]]) begin
                        place[i] <= rank[n];
                        i        <= i + 1'b1;
                    end
                    if (last_n) begin
                        n   <= {(AW + 1) {1'b0}};
                        r   <= {KW{1'b0}};
                        v   <= 1'b0;
                        v_q <= 1'b0;
                        st  <= TURN;
                    end
                end
                // columns of the reduced matrix as words: rows arrive in pivot order, two clocks after their number
                TURN: begin
                    c     <= place[n];
                    p_row <= piv_row[r];
                    r     <= r + 1'b1;
                    r_q   <= r;
                    r_qq  <= r_q;
                    v     <= r < K_BITS;
                    v_q   <= v;
                    if (v_q) acc[r_qq] <= m_bit;
                    if (v_q && r_qq == K_BITS - 1) st <= STORE;
                end
                STORE: begin
                    n   <= n + 1'b1;
                    r   <= {KW{1'b0}};
                    v   <= 1'b0;
                    v_q <= 1'b0;
                    st  <= TURN;
                    if (last_n) begin
                        done <= 1'b1;
                        st   <= IDLE;
                    end
                end
                default: st <= IDLE;
            endcase
    end
endmodule
