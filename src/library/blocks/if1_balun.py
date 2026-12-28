from netlist_lang import Chain, Junction, Port
from parts.passives import (
    CAP_1N_0402,
    CAP_6P8_0402_C0G,
    CAP_100N_0402,
    IND_150N_0603,
    IND_560N_0805,
)
from parts.supplies import global_

__doc__ = "Lumped balun at 159 MHz: 440 Ohm between the mixer outputs to 50 Ohm. Its coils also carry the supply current of the mixer."
IN_P = Port("mixer output +")
IN_N = Port("mixer output -")
OUT = Port("50 Ohm, no DC")
VDD = Port("3.3 V")
sum = Junction("common point, on the supply voltage")
L1 = IND_150N_0603("VDD - L1 150nH - IN_P")
C1 = CAP_6P8_0402_C0G("IN_P - C1 6.8pF - sum")
L2 = IND_150N_0603("sum - L2 150nH - IN_N")
C2 = CAP_6P8_0402_C0G("IN_N - C2 6.8pF - GND")
L3 = IND_560N_0805("supply choke")
C3 = CAP_1N_0402("sum - C3 1nF - OUT")
C4 = CAP_1N_0402("VDD decoupling")
C5 = CAP_100N_0402("VDD decoupling")
vdd_l1_150nh_in_p = Chain("VDD - L1 150nH - IN_P", VDD - L1 - IN_P)
in_p_c1_6_8pf_sum = Chain("IN_P - C1 6.8pF - sum", IN_P - C1 - sum)
sum_l2_150nh_in_n = Chain("sum - L2 150nH - IN_N", sum - L2 - IN_N)
in_n_c2_6_8pf_gnd = Chain("IN_N - C2 6.8pF - GND", IN_N - C2 - global_.GND)
supply_choke = Chain("supply choke", VDD - L3 - sum)
sum_c3_1nf_out = Chain("sum - C3 1nF - OUT", sum - C3 - OUT)
vdd_decoupling = Chain("VDD decoupling", VDD - C4 - global_.GND)
vdd_decoupling_2 = Chain("VDD decoupling", VDD - C5 - global_.GND)
