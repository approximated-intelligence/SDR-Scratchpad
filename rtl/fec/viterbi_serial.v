`default_nettype none
// viterbi_serial: viterbi_conv for slow signals. The same ports, codes and output bits, but one state per clock and the paths in block RAM.
//
// A data bit takes 2**(K_LEN-1) + TB_LEN + 9 clocks; at the end of a frame each of the last bits takes up to TB_LEN + 2.
// Wait for ~busy before the next symbol or flush.
module viterbi_serial #(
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
    localparam BM_W  = SOFT_W + $clog2(N_OUT) + 1;
    localparam MET_W = BM_W + $clog2(K_LEN) + 2;
    localparam TW    = $clog2(TB_LEN);
    localparam CW    = $clog2(TB_LEN + 1);

    localparam [1:0] IDLE = 2'd0, TRACE = 2'd1, SCAN = 2'd2;
    reg [1:0] at;
    reg ending, waiting;
    reg [CW-1:0] fill, depth;
    reg [TW-1:0] now;                          // place of the newest symbol in the path memory
    reg bank;                                  // the half of the metric memory that holds the newest metrics
    reg [N_OUT*SOFT_W-1:0] levels;
    reg [ST_W:0] g;
    reg [3:0] on;                              // steps of the pipeline that are at work
    assign busy = (at != IDLE) | (on != 4'd0) | ending;

    // --- one state per clock: read both predecessors, cost of the two branches, add, compare ---
    wire scan = (at == SCAN) & ~g[ST_W];
    reg [ST_W-1:0] g1, g2, g3, g4;
    wire [MET_W-1:0] old0, old1;
    wire put = on[3];
    reg [MET_W-1:0] m0, m1;
    wire [MET_W-1:0] diff = m1 - m0;
    wire take1 = diff[MET_W-1];                // the metrics wrap around, only their difference counts
    wire [MET_W-1:0] best = take1 ? m1 : m0;
    ram_sdp #(.W(MET_W), .DEPTH(1 << ST_W)) u_low (
        .clk(clk), .we(put & ~g4[ST_W-1]), .waddr({~bank, g4[ST_W-2:0]}), .wdata(best), .re(1'b1), .raddr({bank, g[ST_W-1:1]}), .rdata(old0)
    );
    ram_sdp #(.W(MET_W), .DEPTH(1 << ST_W)) u_high (
        .clk(clk), .we(put & g4[ST_W-1]), .waddr({~bank, g4[ST_W-2:0]}), .wdata(best), .re(1'b1), .raddr({bank, g[ST_W-1:1]}), .rdata(old1)
    );

    // a coded one costs +levels, a zero -levels
    function signed [BM_W-1:0] cost;
        input [N_OUT-1:0] code;
        input [N_OUT*SOFT_W-1:0] s;
        integer b;
        reg signed [BM_W-1:0] v;
        begin
            cost = {BM_W{1'b0}};
            for (b = 0; b < N_OUT; b = b + 1) begin
                v    = {{(BM_W - SOFT_W) {s[b*SOFT_W+SOFT_W-1]}}, s[b*SOFT_W+:SOFT_W]};
                cost = code[b] ? cost + v : cost - v;
            end
        end
    endfunction
    wire [N_OUT-1:0] code0, code1;
    reg [N_OUT-1:0] k0, k1;
    genvar i;
    generate
        for (i = 0; i < N_OUT; i = i + 1) begin : coded
            assign code0[i] = ^({1'b0, g1} & poly[i*K_LEN+:K_LEN]);
            assign code1[i] = ^({1'b1, g1} & poly[i*K_LEN+:K_LEN]);
        end
    endgenerate
    reg signed [BM_W-1:0] c0, c1;
    reg [MET_W-1:0] o0, o1, p0, p1;
    wire fresh = (fill == 0);                  // a frame starts in state 0
    localparam [MET_W-1:0] FAR = 1 << (MET_W - 2);
    always @(posedge clk) begin
        g1 <= g[ST_W-1:0];
        g2 <= g1;
        g3 <= g2;
        g4 <= g3;
        k0 <= code0;
        k1 <= code1;
        c0 <= cost(k0, levels);
        c1 <= cost(k1, levels);
        o0 <= ~fresh ? old0 : (g1[ST_W-1:1] == 0) ? {MET_W{1'b0}} : FAR;
        o1 <= ~fresh ? old1 : FAR;
        p0 <= o0;
        p1 <= o1;
        m0 <= p0 + {{(MET_W - BM_W) {c0[BM_W-1]}}, c0};
        m1 <= p1 + {{(MET_W - BM_W) {c1[BM_W-1]}}, c1};
    end

    // --- walk back from state 0: depth - 1 steps, then the lowest bit of the state is the data bit ---
    reg first;
    reg [ST_W-1:0] was;
    reg [TW-1:0] t;
    reg [CW-1:0] steps;
    wire came;
    wire [ST_W-1:0] state = first ? {ST_W{1'b0}} : {came, was[ST_W-1:1]};
    wire [TW-1:0] place = (now == TB_LEN - 1) ? {TW{1'b0}} : now + 1'b1;
    ram_sdp #(.W(1), .DEPTH(1 << (TW + ST_W))) u_path (
        .clk(clk), .we(put), .waddr({place, g4}), .wdata(take1), .re(1'b1), .raddr({t, state}), .rdata(came)
    );

    always @(posedge clk) begin
        bit_valid <= 1'b0;
        on        <= {on[2:0], scan};
        if (rst | clr) begin
            at      <= IDLE;
            on      <= 4'd0;
            waiting <= 1'b0;
            fill   <= {CW{1'b0}};
            now    <= {TW{1'b0}};
            bank   <= 1'b0;
            ending <= 1'b0;
        end else
            case (at)
                IDLE: begin
                    g     <= {(ST_W + 1) {1'b0}};
                    first <= 1'b1;
                    t     <= now;
                    steps <= fill;
                    if (ending) begin
                        if (fill != 0) at <= TRACE;
                        else ending <= 1'b0;
                    end else begin
                        if (sym_valid) begin
                            levels    <= llr;
                            waiting <= 1'b1;
                            at      <= (fill == TB_LEN) ? TRACE : SCAN;
                        end
                        ending <= flush;
                    end
                end
                TRACE: begin
                    first <= 1'b0;
                    was   <= state;
                    steps <= steps - 1'b1;
                    t     <= (t == 0) ? TB_LEN - 1 : t - 1'b1;
                    if (steps == 1) begin
                        bit_valid <= 1'b1;
                        bit_out   <= state[0];
                        at        <= waiting ? SCAN : IDLE;
                        fill      <= fill - 1'b1;
                    end
                end
                default: begin
                    if (~g[ST_W]) g <= g + 1'b1;
                    if (g[ST_W] && on == 4'd0) begin
                        at      <= IDLE;
                        waiting <= 1'b0;
                        now     <= place;
                        bank <= ~bank;
                        fill <= fill + 1'b1;
                    end
                end
            endcase
    end
endmodule
