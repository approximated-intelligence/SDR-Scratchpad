from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_2P2_0402_C0G,
    CAP_9P_0402_C0G,
    CAP_15P_0402_C0G,
    CAP_33P_0402_C0G,
    IND_5N1_0402,
    IND_10N_0402,
    IND_68N_0402,
)
from parts.supplies import global_

__doc__ = "Sub-1 GHz LTE band filter 758-960 MHz (downlinks of B28/B20/B8) with DVB-T/VHF rejection, 50 Ohm."
IN = Port("input, 50 Ohm")
OUT = Port("output, 50 Ohm")
n1 = Junction("filter node 1")
n2 = Junction("filter node 2")
n3 = Junction("filter node 3")
C1 = CAP_33P_0402_C0G("IN - C1 33pF - n1")
L1 = IND_68N_0402("n1 - L1 68nH - GND")
C2 = CAP_2P2_0402_C0G("n1 - C2 2.2pF - n2")
L2 = IND_10N_0402("n2 - L2 10nH - n3")
C3 = CAP_9P_0402_C0G("n3 - C3 9pF - GND")
L3 = IND_5N1_0402("n3 - L3 5.1nH - OUT")
C4 = CAP_15P_0402_C0G("OUT - C4 15pF - GND")
in_c1_n1 = Chain("IN - C1 33pF - n1", IN - C1 - n1)
n1_l1_gnd = Chain("n1 - L1 68nH - GND", n1 - L1 - global_.GND)
n1_c2_n2 = Chain("n1 - C2 2.2pF - n2", n1 - C2 - n2)
n2_l2_n3 = Chain("n2 - L2 10nH - n3", n2 - L2 - n3)
n3_c3_gnd = Chain("n3 - C3 9pF - GND", n3 - C3 - global_.GND)
n3_l3_out = Chain("n3 - L3 5.1nH - OUT", n3 - L3 - OUT)
out_c4_gnd = Chain("OUT - C4 15pF - GND", OUT - C4 - global_.GND)
