// requant: narrow a signed word by an arithmetic right shift, then round and limit it to OUT_W bits (combinational).
// Twin of requant_jit, requant_exp_jit and the inline roundings in domain/maths_core.py.
//
// ROUND  0  half away from zero          FixedPointSpec.convergent_round = False
//        1  half to even                 FixedPointSpec.convergent_round = True
//        2  half up                      fixed_complex_fir
//        3  half up, odd quotients one input step early   fixed_complex_mul (acc + half + lsb, see rtl/README.md)
// SAT    1  saturate, 0 wrap             FixedPointSpec.saturate
// SYM    1  saturate to +-(2**(OUT_W-1)-1), 0 use the full two's complement range
// ovf is high when the rounded value does not fit (FixedPointSpec.strict_overflow raises there).
// A constant sh costs no shifter: synthesis folds it.
module requant #(
    parameter IN_W  = 48,
    parameter OUT_W = 18,
    parameter SH_W  = 6,
    parameter ROUND = 1,
    parameter SAT   = 1,
    parameter SYM   = 0
) (
    input  wire signed [ IN_W-1:0] a,
    input  wire        [ SH_W-1:0] sh,
    output wire signed [OUT_W-1:0] y,
    output wire                    ovf
);
    localparam W = (IN_W > OUT_W ? IN_W : OUT_W) + 2;

    wire signed [W-1:0] ax = {{(W - IN_W) {a[IN_W-1]}}, a};
    wire signed [W-1:0] fl = ax >>> sh;
    wire        [W-1:0] ones = {W{1'b1}};
    wire        [W-1:0] frac_mask = ~(ones << sh);
    wire        [W-1:0] frac = ax & frac_mask;
    wire        [W-1:0] low_mask = frac_mask >> 1;
    wire        [W-1:0] half = frac_mask ^ low_mask;
    wire                half_bit = |(frac & half);
    wire                sticky = |(frac & low_mask);

    wire                up =
        (sh == 0)    ? 1'b0 :
        (ROUND == 0) ? (half_bit & (sticky | ~a[IN_W-1])) :
        (ROUND == 1) ? (half_bit & (sticky | fl[0])) :
        (ROUND == 2) ? half_bit :
                       (half_bit | (fl[0] & (frac == low_mask)));

    wire signed [W-1:0] q = fl + $signed({{(W - 1) {1'b0}}, up});

    localparam signed [W-1:0] HI = ({{(W - 1) {1'b0}}, 1'b1} << (OUT_W - 1)) - 1;
    localparam signed [W-1:0] LO = (SYM != 0) ? -HI : -HI - 1;

    wire over = q > HI;
    wire under = q < LO;
    assign ovf = over | under;
    assign y = (SAT != 0 && over)  ? HI[OUT_W-1:0] :
               (SAT != 0 && under) ? LO[OUT_W-1:0] : q[OUT_W-1:0];
endmodule
