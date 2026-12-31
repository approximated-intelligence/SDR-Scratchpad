from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_27P_0402_C0G,
    CAP_220P_0402_C0G,
    CAP_470P_0402_C0G,
    IND_1U0_0805_HN,
    IND_55N_0603_CN,
    IND_120N_0603_CN,
)
from parts.supplies import global_

__doc__ = "IF slot around 32 MHz for one 8 MHz channel, 28.2-35.8 MHz. Calculated for coils with a quality of 25"
IN = Port("from the mixer, 50 Ohm")
OUT = Port("to the attenuator, 50 Ohm")
n1 = Junction("filter node 1")
n2 = Junction("filter node 2")
n3 = Junction("filter node 3")
L1 = IND_120N_0603_CN("IN - L1 - GND")
C1 = CAP_220P_0402_C0G("IN - C1 - GND")
L2 = IND_1U0_0805_HN("IN - L2 - n1")
C2 = CAP_27P_0402_C0G("n1 - C2 - n2")
L3 = IND_55N_0603_CN("n2 - L3 - GND")
C3 = CAP_470P_0402_C0G("n2 - C3 - GND")
L4 = IND_1U0_0805_HN("n2 - L4 - n3")
C4 = CAP_27P_0402_C0G("n3 - C4 - OUT")
ch_l1 = Chain("IN - L1 - GND", IN - L1 - global_.GND)
ch_c1 = Chain("IN - C1 - GND", IN - C1 - global_.GND)
ch_l2 = Chain("IN - L2 - n1", IN - L2 - n1)
ch_c2 = Chain("n1 - C2 - n2", n1 - C2 - n2)
ch_l3 = Chain("n2 - L3 - GND", n2 - L3 - global_.GND)
ch_c3 = Chain("n2 - C3 - GND", n2 - C3 - global_.GND)
ch_l4 = Chain("n2 - L4 - n3", n2 - L4 - n3)
ch_c4 = Chain("n3 - C4 - OUT", n3 - C4 - OUT)
