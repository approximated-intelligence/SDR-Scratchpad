from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_3P9_0402_C0G,
    CAP_4P7_0402_C0G,
    CAP_5P_0402_C0G,
    CAP_8P_0402_C0G,
    CAP_12P_0402_C0G,
    CAP_15P_0402_C0G,
    CAP_22P_0402_C0G,
    CAP_51P_0402_C0G,
    IND_13N_0402,
    IND_20N_0402,
    IND_27N_0402,
)
from parts.supplies import global_

__doc__ = "Wide input filter 470-694 MHz: high-pass with two traps against VHF broadcast and FM, then fifth-order low-pass. Same parts in all antenna paths, 1 percent coils and capacitors."
IN = Port("input, 50 Ohm")
OUT = Port("output, 50 Ohm")
n1 = Junction("filter node 1")
trap_n1 = Junction("middle of the series trap")
n2 = Junction("filter node 2")
trap_n2 = Junction("middle of the series trap")
n3 = Junction("filter node 3")
n4 = Junction("filter node 4")
C1 = CAP_3P9_0402_C0G("IN - C1 3.9pF - n1")
L1 = IND_20N_0402("trap to ground")
C2 = CAP_51P_0402_C0G("trap to ground")
C3 = CAP_4P7_0402_C0G("n1 - C3 4.7pF - n2")
L2 = IND_27N_0402("trap to ground")
C4 = CAP_22P_0402_C0G("trap to ground")
C5 = CAP_15P_0402_C0G("n2 - C5 15pF - n3")
C6 = CAP_8P_0402_C0G("n3 - C6 8pF - GND")
L3 = IND_13N_0402("n3 - L3 13nH - n4")
C7 = CAP_12P_0402_C0G("n4 - C7 12pF - GND")
L4 = IND_13N_0402("n4 - L4 13nH - OUT")
C8 = CAP_5P_0402_C0G("OUT - C8 5pF - GND")
in_c1_3_9pf_n1 = Chain("IN - C1 3.9pF - n1", IN - C1 - n1)
trap_to_ground = Chain("trap to ground", n1 - L1 - trap_n1 - C2 - global_.GND)
n1_c3_4_7pf_n2 = Chain("n1 - C3 4.7pF - n2", n1 - C3 - n2)
trap_to_ground_2 = Chain("trap to ground", n2 - L2 - trap_n2 - C4 - global_.GND)
n2_c5_15pf_n3 = Chain("n2 - C5 15pF - n3", n2 - C5 - n3)
n3_c6_8pf_gnd = Chain("n3 - C6 8pF - GND", n3 - C6 - global_.GND)
n3_l3_13nh_n4 = Chain("n3 - L3 13nH - n4", n3 - L3 - n4)
n4_c7_12pf_gnd = Chain("n4 - C7 12pF - GND", n4 - C7 - global_.GND)
n4_l4_13nh_out = Chain("n4 - L4 13nH - OUT", n4 - L4 - OUT)
out_c8_5pf_gnd = Chain("OUT - C8 5pF - GND", OUT - C8 - global_.GND)
