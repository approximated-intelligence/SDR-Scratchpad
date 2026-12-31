`default_nettype none
// rs_decoder: Reed-Solomon decoder over GF(256) or GF(64). Corrects up to n_par / 2 wrong symbols.
//
// n_par: check symbols, even, up to 2 * T_MAX. first_root: power of the first root of the generator polynomial. Symbols come in
// transmission order, in_last with the last one; a shortened code simply has fewer. The whole word comes out in the same order.
// uncorr belongs to the word that comes out: too many errors, it is passed on as it was received.
// DVB-T (204, 188): 16, root 0. DAB+ (120, 110): 10, root 0. FX.25: root 1. JT65 (63, 12): gf64, 50 of the 51, root 3.
module rs_decoder #(
    parameter T_MAX = 8,
    parameter TW    = $clog2(2 * T_MAX + 1)
) (
    input  wire          clk,
    input  wire          rst,
    input  wire          gf64,
    input  wire [TW-1:0] n_par,
    input  wire [   7:0] first_root,
    input  wire          in_valid,
    output wire          in_ready,
    input  wire [   7:0] in_data,
    input  wire          in_last,
    output wire          out_valid,
    input  wire          out_ready,
    output reg  [   7:0] out_data,
    output wire          out_last,
    output reg           uncorr,
    output reg  [TW-1:0] err_count
);
    localparam [3:0] ROOT = 0, LOAD = 1, SYNDROME = 2, DISCREPANCY = 3, UPDATE = 4, OMEGA = 5, SEARCH = 6, ODD = 7, INVERT = 8,
        VALUE = 9, STORE = 10, NEXT = 11, READ = 12, OUT = 13;
    reg [3:0] st;

    function [7:0] times_alpha;
        input g64;
        input [7:0] a;
        times_alpha = g64 ? {2'b00, a[4:0], 1'b0} ^ (a[5] ? 8'h03 : 8'h00) : {a[6:0], 1'b0} ^ (a[7] ? 8'h1D : 8'h00);
    endfunction
    function [7:0] over_alpha;
        input g64;
        input [7:0] a;
        over_alpha = {1'b0, a[7:1]} ^ (a[0] ? (g64 ? 8'h21 : 8'h8E) : 8'h00);
    endfunction

    reg [7:0] word[0:255];
    reg [7:0] syn[0:2*T_MAX-1];
    reg [7:0] lam[0:T_MAX], prv[0:T_MAX], omg[0:T_MAX];
    reg [7:0] fix_pos[0:T_MAX-1], fix_val[0:T_MAX-1];

    reg [7:0] last, pos, data, root_cnt;
    reg [7:0] base, base_inv;  // alpha ** first_root and its inverse
    reg [7:0] power, x_inv, scale, disc, gamma, sum, sum2, sq;
    reg [TW-1:0] k, i, len, found;
    reg first;
    wire [TW-1:0] t = n_par >> 1;
    wire [TW-1:0] d = k - i;

    // two multipliers do all the work, one after the other
    reg [7:0] ma, mb, na, nb;
    wire [7:0] mp, np;
    gf_mul u_m (.gf64(gf64), .a(ma), .b(mb), .p(mp));
    gf_mul u_n (.gf64(gf64), .a(na), .b(nb), .p(np));
    wire [7:0] prv_below = (i == 0) ? 8'd0 : prv[i-1'b1];
    always @* begin
        {ma, mb, na, nb} = 32'd0;
        case (st)
            SYNDROME: {ma, mb} = {syn[i], power};
            DISCREPANCY, OMEGA: {ma, mb} = {lam[i], syn[d]};
            UPDATE: {ma, mb, na, nb} = {gamma, lam[i], disc, prv_below};
            SEARCH, ODD: {ma, mb, na, nb} = {sum, x_inv, sum2, x_inv};
            INVERT: {ma, mb, na, nb} = {sq, sq, sum, sq};
            VALUE: {ma, mb} = {sum2, scale};
            STORE: {ma, mb} = {sum2, sum};
            NEXT: {ma, mb} = {scale, base_inv};
            default: ;
        endcase
    end

    // the settings may change between two words
    reg field;
    wire stale = first & (root_cnt != first_root | field != gf64);
    assign in_ready  = (st == LOAD) & ~stale & ~rst;
    assign out_valid = (st == OUT);
    assign out_last  = (pos == last);
    wire hit = (found != 0) && (fix_pos[found-1'b1] == pos);
    wire [7:0] lam_at = mp ^ lam[i];

    integer j;
    always @(posedge clk)
        if (rst) begin
            st       <= ROOT;
            root_cnt <= 8'd0;
            base     <= 8'd1;
            base_inv <= 8'd1;
            field    <= gf64;
            uncorr   <= 1'b0;
            err_count <= {TW{1'b0}};
        end else
            case (st)
                ROOT: begin
                    pos   <= 8'd0;
                    first <= 1'b1;
                    if (root_cnt == first_root) st <= LOAD;
                    else begin
                        root_cnt <= root_cnt + 1'b1;
                        base     <= times_alpha(gf64, base);
                        base_inv <= over_alpha(gf64, base_inv);
                    end
                end
                LOAD: if (stale) begin
                    root_cnt <= 8'd0;
                    base     <= 8'd1;
                    base_inv <= 8'd1;
                    field    <= gf64;
                    st       <= ROOT;
                end else if (in_valid) begin
                    word[pos] <= in_data;
                    data      <= in_data;
                    last      <= in_last ? pos : 8'd255;
                    i         <= {TW{1'b0}};
                    power     <= base;
                    st        <= SYNDROME;
                end
                SYNDROME: begin
                    syn[i] <= (first ? 8'd0 : mp) ^ data;
                    power  <= times_alpha(gf64, power);
                    i      <= i + 1'b1;
                    if (i == n_par - 1'b1) begin
                        first <= 1'b0;
                        pos   <= pos + 1'b1;
                        i     <= {TW{1'b0}};
                        k     <= {TW{1'b0}};
                        disc  <= 8'd0;
                        len   <= {TW{1'b0}};
                        gamma <= 8'd1;
                        for (j = 0; j <= T_MAX; j = j + 1) begin
                            lam[j] <= (j == 0);
                            prv[j] <= (j == 0);
                            omg[j] <= 8'd0;
                        end
                        st <= (pos == last) ? DISCREPANCY : LOAD;
                    end
                end
                // Berlekamp-Massey without division
                DISCREPANCY: begin
                    disc <= disc ^ mp;
                    if (i == k || i == T_MAX) begin
                        i  <= T_MAX;
                        st <= UPDATE;
                    end else i <= i + 1'b1;
                end
                UPDATE: begin
                    lam[i] <= mp ^ np;
                    prv[i] <= (disc != 0 && {len, 1'b0} <= k) ? lam[i] : prv_below;
                    i      <= i - 1'b1;
                    if (i == 0) begin
                        if (disc != 0 && {len, 1'b0} <= k) begin
                            len   <= k + 1'b1 - len;
                            gamma <= disc;
                        end
                        i    <= {TW{1'b0}};
                        disc <= 8'd0;
                        k    <= (k == n_par - 1'b1) ? {TW{1'b0}} : k + 1'b1;
                        st   <= (k == n_par - 1'b1) ? OMEGA : DISCREPANCY;
                    end
                end
                OMEGA: begin
                    omg[k] <= omg[k] ^ mp;
                    if (i != k) i <= i + 1'b1;
                    else begin
                        i <= {TW{1'b0}};
                        k <= k + 1'b1;
                        if (k == t - 1'b1) begin
                            i     <= T_MAX;
                            pos   <= last;
                            found <= {TW{1'b0}};
                            x_inv <= 8'd1;
                            scale <= 8'd1;
                            sum   <= 8'd0;
                            sum2  <= 8'd0;
                            st    <= SEARCH;
                        end
                    end
                end
                // both polynomials at the inverse of the place, highest power first
                SEARCH: begin
                    sum  <= lam_at;
                    sum2 <= np ^ omg[i];
                    i    <= i - 1'b1;
                    if (i == 0) begin
                        i   <= T_MAX;
                        sum <= 8'd0;
                        st  <= (lam_at == 0 && len <= t && found < t) ? ODD : NEXT;
                    end
                end
                ODD: begin
                    sum  <= mp ^ (i[0] ? lam[i] : 8'd0);
                    i    <= i - 1'b1;
                    if (i == 0) begin
                        sq  <= mp;
                        sum <= 8'd1;
                        st  <= INVERT;
                    end
                end
                INVERT: begin
                    // the square of the last round is one factor of the inverse
                    sq <= mp;
                    if (i != 0) sum <= np;
                    i <= i + 1'b1;
                    if (i == (gf64 ? 5 : 7)) st <= VALUE;
                end
                VALUE: begin
                    sum2 <= mp;
                    st   <= STORE;
                end
                STORE: begin
                    fix_pos[found] <= pos;
                    fix_val[found] <= mp;
                    found          <= found + 1'b1;
                    st             <= NEXT;
                end
                NEXT: begin
                    scale <= mp;
                    x_inv <= over_alpha(gf64, x_inv);
                    sum   <= 8'd0;
                    sum2  <= 8'd0;
                    i     <= T_MAX;
                    if (pos != 0) begin
                        pos <= pos - 1'b1;
                        st  <= SEARCH;
                    end else begin
                        uncorr    <= (found != len);
                        err_count <= found;
                        if (found != len) found <= {TW{1'b0}};
                        st <= READ;
                    end
                end
                READ: begin
                    out_data <= word[pos] ^ (hit ? fix_val[found-1'b1] : 8'd0);
                    if (hit) found <= found - 1'b1;
                    st <= OUT;
                end
                default:
                if (out_ready) begin
                    pos <= pos + 1'b1;
                    st  <= READ;
                    if (out_last) begin
                        st       <= ROOT;
                        root_cnt <= 8'd0;
                        base     <= 8'd1;
                        base_inv <= 8'd1;
                    end
                end
            endcase
endmodule
