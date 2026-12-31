from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_8P2_0402_C0G,
    CAP_12P_0402_C0G,
    CAP_22P_0402_C0G,
    CAP_27P_0402_C0G,
    IND_270N_0603_CN,
    IND_390N_0603_CN,
)
from parts.supplies import global_

__doc__ = "IF slot around 48 MHz for LTE up to 10 MHz or one 8 MHz channel, 43.5-52.5 MHz. The low-pass in front of the converter sets the upper end. Calculated for coils with a quality of 25"
IN = Port("from the mixer, 50 Ohm")
OUT = Port("to the attenuator, 50 Ohm")
n1 = Junction("filter node 1")
n2 = Junction("filter node 2")
n3 = Junction("filter node 3")
C1 = CAP_27P_0402_C0G("IN - C1 - n1")
L1 = IND_270N_0603_CN("n1 - L1 - GND")
C2 = CAP_12P_0402_C0G("n1 - C2 - n2")
L2 = IND_390N_0603_CN("n2 - L2 - GND")
C3 = CAP_8P2_0402_C0G("n2 - C3 - n3")
L3 = IND_390N_0603_CN("n3 - L3 - GND")
C4 = CAP_22P_0402_C0G("n3 - C4 - OUT")
ch_c1 = Chain("IN - C1 - n1", IN - C1 - n1)
ch_l1 = Chain("n1 - L1 - GND", n1 - L1 - global_.GND)
ch_c2 = Chain("n1 - C2 - n2", n1 - C2 - n2)
ch_l2 = Chain("n2 - L2 - GND", n2 - L2 - global_.GND)
ch_c3 = Chain("n2 - C3 - n3", n2 - C3 - n3)
ch_l3 = Chain("n3 - L3 - GND", n3 - L3 - global_.GND)
ch_c4 = Chain("n3 - C4 - OUT", n3 - C4 - OUT)
