from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_3P3_0402_C0G,
    CAP_10P_0402_C0G,
    IND_24N_0402,
    RES_49R9_0402,
)
from parts.supplies import global_

__doc__ = "Three-way combiner, lumped Wilkinson, 474-690 MHz. The null forms at OUT."
IN_A = Port("antenna path 1")
IN_B = Port("antenna path 2")
IN_C = Port("antenna path 3")
OUT = Port("sum")
star = Junction("isolation star point")
C1 = CAP_3P3_0402_C0G("IN_A - C1 3.3pF - GND")
L1 = IND_24N_0402("IN_A - L1 24nH - OUT")
R1 = RES_49R9_0402("IN_A - R1 49.9R - star")
C2 = CAP_3P3_0402_C0G("IN_B - C2 3.3pF - GND")
L2 = IND_24N_0402("IN_B - L2 24nH - OUT")
R2 = RES_49R9_0402("IN_B - R2 49.9R - star")
C3 = CAP_3P3_0402_C0G("IN_C - C3 3.3pF - GND")
L3 = IND_24N_0402("IN_C - L3 24nH - OUT")
R3 = RES_49R9_0402("IN_C - R3 49.9R - star")
C4 = CAP_10P_0402_C0G("OUT - C4 10pF - GND")


in_a_c1_3_3pf_gnd = Chain("IN_A - C1 3.3pF - GND", IN_A - C1 - global_.GND)
in_a_l1_24nh_out = Chain("IN_A - L1 24nH - OUT", IN_A - L1 - OUT)
in_a_r1_49_9r_star = Chain("IN_A - R1 49.9R - star", IN_A - R1 - star)
in_b_c2_3_3pf_gnd = Chain("IN_B - C2 3.3pF - GND", IN_B - C2 - global_.GND)
in_b_l2_24nh_out = Chain("IN_B - L2 24nH - OUT", IN_B - L2 - OUT)
in_b_r2_49_9r_star = Chain("IN_B - R2 49.9R - star", IN_B - R2 - star)
in_c_c3_3_3pf_gnd = Chain("IN_C - C3 3.3pF - GND", IN_C - C3 - global_.GND)
in_c_l3_24nh_out = Chain("IN_C - L3 24nH - OUT", IN_C - L3 - OUT)
in_c_r3_49_9r_star = Chain("IN_C - R3 49.9R - star", IN_C - R3 - star)
out_c4_10pf_gnd = Chain("OUT - C4 10pF - GND", OUT - C4 - global_.GND)
