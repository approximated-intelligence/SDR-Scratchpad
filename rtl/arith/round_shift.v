`default_nettype none
// round_shift: arithmetic right shift, first half of requant (combinational). fl: the shifted word, up: 1 if rounding adds one to it.
// ROUND as in requant.
module round_shift #(
    parameter IN_W  = 48,
    parameter W     = 50,
    parameter SH_W  = 6,
    parameter ROUND = 1
) (
    input  wire signed [IN_W-1:0] a,
    input  wire        [SH_W-1:0] sh,
    output wire signed [   W-1:0] fl,
    output wire                   up
);
    wire signed [W-1:0] ax = {{(W - IN_W) {a[IN_W-1]}}, a};
    assign fl = ax >>> sh;
    wire        [W-1:0] ones = {W{1'b1}};
    wire        [W-1:0] frac_mask = ~(ones << sh);
    wire        [W-1:0] frac = ax & frac_mask;
    wire        [W-1:0] low_mask = frac_mask >> 1;
    wire        [W-1:0] half = frac_mask ^ low_mask;
    wire                half_bit = |(frac & half);
    wire                sticky = |(frac & low_mask);

    assign up =
        (sh == 0)    ? 1'b0 :
        (ROUND == 0) ? (half_bit & (sticky | ~a[IN_W-1])) :
        (ROUND == 1) ? (half_bit & (sticky | fl[0])) :
        (ROUND == 2) ? half_bit :
                       (half_bit | (fl[0] & (frac == low_mask)));
endmodule
