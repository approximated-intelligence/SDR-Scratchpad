from netlist_lang import Chain, Port
from parts.passives import (
    CAP_3P3_0402_C0G,
    CAP_6P8_0402_C0G,
    IND_20N_0402,
    RES_100R_0402,
)
from parts.supplies import global_

__doc__ = "Two-way splitter, lumped Wilkinson, 474-690 MHz. Calculated with coil quality 50: 3.2 to 3.5 dB from IN to each output, 3.0 dB of it because the power is shared. At least 15 dB between the outputs."
IN = Port("signal")
OUT_A = Port("half of the signal")
OUT_B = Port("half of the signal")
C1 = CAP_6P8_0402_C0G("IN - C1 6.8pF - GND")
L1 = IND_20N_0402("IN - L1 20nH - OUT_A")
C2 = CAP_3P3_0402_C0G("OUT_A - C2 3.3pF - GND")
L2 = IND_20N_0402("IN - L2 20nH - OUT_B")
C3 = CAP_3P3_0402_C0G("OUT_B - C3 3.3pF - GND")
R1 = RES_100R_0402("isolation between the outputs")
in_c1_6_8pf_gnd = Chain("IN - C1 6.8pF - GND", IN - C1 - global_.GND)
in_l1_20nh_out_a = Chain("IN - L1 20nH - OUT_A", IN - L1 - OUT_A)
out_a_c2_3_3pf_gnd = Chain("OUT_A - C2 3.3pF - GND", OUT_A - C2 - global_.GND)
in_l2_20nh_out_b = Chain("IN - L2 20nH - OUT_B", IN - L2 - OUT_B)
out_b_c3_3_3pf_gnd = Chain("OUT_B - C3 3.3pF - GND", OUT_B - C3 - global_.GND)
isolation = Chain("isolation between the outputs", OUT_A - R1 - OUT_B)
