from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_100P_0402_C0G,
    CAP_680P_0402_C0G,
    IND_1U0_0805_HN,
    IND_160N_0603_CN,
)
from parts.supplies import global_

__doc__ = "IF slot around 16 MHz for one 8 MHz channel, 12.2-19.8 MHz. Calculated for coils with a quality of 25"
IN = Port("from the mixer, 50 Ohm")
OUT = Port("to the attenuator, 50 Ohm")
n1 = Junction("filter node 1")
L1 = IND_160N_0603_CN("IN - L1 - GND")
C1 = CAP_680P_0402_C0G("IN - C1 - GND")
L2 = IND_1U0_0805_HN("IN - L2 - n1")
C2 = CAP_100P_0402_C0G("n1 - C2 - OUT")
L3 = IND_160N_0603_CN("OUT - L3 - GND")
C3 = CAP_680P_0402_C0G("OUT - C3 - GND")
ch_l1 = Chain("IN - L1 - GND", IN - L1 - global_.GND)
ch_c1 = Chain("IN - C1 - GND", IN - C1 - global_.GND)
ch_l2 = Chain("IN - L2 - n1", IN - L2 - n1)
ch_c2 = Chain("n1 - C2 - OUT", n1 - C2 - OUT)
ch_l3 = Chain("OUT - L3 - GND", OUT - L3 - global_.GND)
ch_c3 = Chain("OUT - C3 - GND", OUT - C3 - global_.GND)
