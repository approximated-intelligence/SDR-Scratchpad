from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_4P7_0402_C0G,
    CAP_5P6_0402_C0G,
    CAP_6P8_0402_C0G,
    CAP_8P_0402_C0G,
    CAP_9P_0402_C0G,
    IND_27N_0402,
    IND_33N_0402,
)
from parts.supplies import global_

__doc__ = "High-pass in front of the first mixer against the image 318 MHz below the channel, 156-376 MHz: 23 dB alone, 40 dB together with the band filter. The same parts for every channel."
IN = Port("input, 50 Ohm")
OUT = Port("output, 50 Ohm")
n1 = Junction("filter node 1")
trap_n1 = Junction("middle of the series trap")
n2 = Junction("filter node 2")
trap_n2 = Junction("middle of the series trap")
C1 = CAP_9P_0402_C0G("IN - C1 9pF - n1")
L1 = IND_27N_0402("trap to ground")
C2 = CAP_8P_0402_C0G("trap to ground")
C3 = CAP_4P7_0402_C0G("n1 - C3 4.7pF - n2")
L2 = IND_33N_0402("trap to ground")
C4 = CAP_5P6_0402_C0G("trap to ground")
C5 = CAP_6P8_0402_C0G("n2 - C5 6.8pF - OUT")
in_c1_9pf_n1 = Chain("IN - C1 9pF - n1", IN - C1 - n1)
trap_to_ground = Chain("trap to ground", n1 - L1 - trap_n1 - C2 - global_.GND)
n1_c3_4_7pf_n2 = Chain("n1 - C3 4.7pF - n2", n1 - C3 - n2)
trap_to_ground_2 = Chain("trap to ground", n2 - L2 - trap_n2 - C4 - global_.GND)
n2_c5_6_8pf_out = Chain("n2 - C5 6.8pF - OUT", n2 - C5 - OUT)
