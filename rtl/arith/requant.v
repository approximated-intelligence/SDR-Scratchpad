`default_nettype none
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
// A constant sh costs no shifter: synthesis folds it. For a register in the middle use round_shift and round_limit.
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
    wire signed [W-1:0] fl;
    wire up;
    round_shift #(.IN_W(IN_W), .W(W), .SH_W(SH_W), .ROUND(ROUND)) u_shift (.a(a), .sh(sh), .fl(fl), .up(up));
    round_limit #(.W(W), .OUT_W(OUT_W), .SAT(SAT), .SYM(SYM)) u_limit (.fl(fl), .up(up), .y(y), .ovf(ovf));
endmodule
