from netlist_lang import Chain, Junction, Port, Role, Rule, description
from parts.ic_spf5043z import IC_SPF5043Z
from parts.passives import (
    CAP_1N_0402,
    CAP_1U_0402,
    CAP_10N_0402,
    CAP_100P_0402_C0G,
    FB_100R_100M_0603,
    IND_220N_0603,
)
from parts.supplies import global_

__doc__ = "SPF5043Z amplifier from 3.3 V, about 28 mA: about 22 dB at 159 MHz, 20 dB at 600 MHz."
IN = Port("input, 50 Ohm")
OUT = Port("output, 50 Ohm")
VDD = Port("3.3 V")
a_in = Junction("amplifier input")
a_out = Junction("amplifier output and supply")
vdd_l = Junction("supply behind the ferrite")
C1 = CAP_1N_0402("IN - C1 1nF - a_in")
C2 = CAP_1N_0402("a_out - C2 1nF - OUT")
FB1 = FB_100R_100M_0603("keeps this stage apart from others on the same rail")
L1 = IND_220N_0603("supply choke")
C3 = CAP_1U_0402("vdd_l decoupling")
C4 = CAP_10N_0402("vdd_l decoupling")
C5 = CAP_100P_0402_C0G("vdd_l decoupling")


@description("SPF5043Z low-noise amplifier")
class U1(IC_SPF5043Z):
    RF_OUT = a_out.pinout("RF Out", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF_IN = a_in.pinout("RF In", Role.SIGNAL)


in_c1_1nf_a_in = Chain("IN - C1 1nF - a_in", IN - C1 - a_in)
a_out_c2_1nf_out = Chain("a_out - C2 1nF - OUT", a_out - C2 - OUT)
keeps_this_stage_apart_from_others_on_the_sa = Chain(
    "keeps this stage apart from others on the same rail", VDD - FB1 - vdd_l
)
supply_choke = Chain("supply choke", vdd_l - L1 - a_out)
vdd_l_decoupling = Chain("vdd_l decoupling", vdd_l - C3 - global_.GND)
vdd_l_decoupling_2 = Chain("vdd_l decoupling", vdd_l - C4 - global_.GND)
vdd_l_decoupling_3 = Chain("vdd_l decoupling", vdd_l - C5 - global_.GND)
place_coupling = Rule(applies_to=(C1, C2), max_mm={U1: 3.7})
place_choke = Rule(applies_to=(L1,), max_mm={U1: 4.0})
place_supply_trap = Rule(applies_to=(C5,), max_mm={L1: 3.0})
