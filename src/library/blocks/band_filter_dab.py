from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_0P5_0402_C0G,
    CAP_22P_0402_C0G,
    CAP_39P_0402_C0G,
    CAP_51P_0402_C0G,
    IND_33N_0402,
    IND_68N_0402,
)
from parts.supplies import global_

__doc__ = (
    "VHF-III DAB+ band filter 174-230 MHz with FM broadcast trap (88-108 MHz), 50 Ohm."
)
IN = Port("input, 50 Ohm")
OUT = Port("output, 50 Ohm")
n1 = Junction("filter node 1")
trap_n1 = Junction("FM trap node")
n2 = Junction("filter node 2")
C1 = CAP_51P_0402_C0G("IN - C1 51pF - n1")
L1 = IND_68N_0402("FM trap inductor")
C2 = CAP_39P_0402_C0G("FM trap capacitor")
L2 = IND_33N_0402("n1 - L2 33nH - n2")
C3 = CAP_22P_0402_C0G("n2 - C3 22pF - GND")
L3 = IND_33N_0402("n2 - L3 33nH - OUT")
C4 = CAP_0P5_0402_C0G("OUT - C4 0.5pF - GND")
in_c1_n1 = Chain("IN - C1 51pF - n1", IN - C1 - n1)
fm_trap = Chain("FM trap to ground", n1 - L1 - trap_n1 - C2 - global_.GND)
n1_l2_n2 = Chain("n1 - L2 33nH - n2", n1 - L2 - n2)
n2_c3_gnd = Chain("n2 - C3 22pF - GND", n2 - C3 - global_.GND)
n2_l3_out = Chain("n2 - L3 33nH - OUT", n2 - L3 - OUT)
out_c4_gnd = Chain("OUT - C4 0.5pF - GND", OUT - C4 - global_.GND)
