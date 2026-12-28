from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_51P_0402_C0G,
    CAP_100P_0402_C0G,
    IND_150N_0603,
    IND_220N_0603,
)
from parts.supplies import global_

__doc__ = "5th-order 52 MHz 50-Ohm C0G anti-aliasing & LO-strip lowpass filter for 125 MSPS IF-FDM."
IN = Port("IF input, 50 Ohm")
OUT = Port("filtered IF output (6-50 MHz passband), 50 Ohm")
n1 = Junction("filter node 1")
n2 = Junction("filter node 2")
C1 = CAP_51P_0402_C0G("IN - C1 51pF - GND")
L1 = IND_150N_0603("IN - L1 150nH - n1")
C2 = CAP_100P_0402_C0G("n1 - C2 100pF - GND")
L2 = IND_220N_0603("n1 - L2 220nH - n2")
C3 = CAP_100P_0402_C0G("n2 - C3 100pF - GND")
L3 = IND_150N_0603("n2 - L3 150nH - OUT")
C4 = CAP_51P_0402_C0G("OUT - C4 51pF - GND")
shunt_c1 = Chain("IN shunt 51pF", IN - C1 - global_.GND)
series_l1 = Chain("IN - L1 - n1", IN - L1 - n1)
shunt_c2 = Chain("n1 shunt 100pF", n1 - C2 - global_.GND)
series_l2 = Chain("n1 - L2 - n2", n1 - L2 - n2)
shunt_c3 = Chain("n2 shunt 100pF", n2 - C3 - global_.GND)
series_l3 = Chain("n2 - L3 - OUT", n2 - L3 - OUT)
shunt_c4 = Chain("OUT shunt 51pF", OUT - C4 - global_.GND)
