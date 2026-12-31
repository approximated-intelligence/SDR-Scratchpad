from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_1N_0402_C0G,
    CAP_220P_0402_C0G,
    CAP_680P_0402_C0G,
    IND_650N_0603_CN,
)
from parts.supplies import global_

__doc__ = "IF slot around 7 MHz for one DAB block, 6.2-7.8 MHz. Calculated for coils with a quality of 25"
IN = Port("from the mixer, 50 Ohm")
OUT = Port("to the attenuator, 50 Ohm")
n1 = Junction("filter node 1")
L1 = IND_650N_0603_CN("IN - L1 - n1")
C1 = CAP_1N_0402_C0G("n1 - C1 - GND")
L2 = IND_650N_0603_CN("n1 - L2 - OUT")
C2 = CAP_220P_0402_C0G("n1 - C2 - OUT")
C3 = CAP_680P_0402_C0G("OUT - C3 - GND")
ch_l1 = Chain("IN - L1 - n1", IN - L1 - n1)
ch_c1 = Chain("n1 - C1 - GND", n1 - C1 - global_.GND)
ch_l2 = Chain("n1 - L2 - OUT", n1 - L2 - OUT)
ch_c2 = Chain("n1 - C2 - OUT", n1 - C2 - OUT)
ch_c3 = Chain("OUT - C3 - GND", OUT - C3 - global_.GND)
