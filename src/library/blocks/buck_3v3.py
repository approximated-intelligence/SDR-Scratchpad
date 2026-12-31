from netlist_lang import Chain, Domain, Junction, Macro, Role, Rule, description
from parts.ic_tps62933 import IC_TPS62933
from parts.passives import (
    CAP_10U_0805,
    CAP_22N_0402,
    CAP_22U_0805,
    CAP_100N_0402,
    IND_6U8_4X4,
    RES_9K53_0402,
    RES_10K_0402,
    RES_22K_0402,
    RES_100K_0402,
    TP_PAD_D1_5,
)
from parts.supplies import global_

__doc__ = (
    "TPS62933 buck, about 2.0 MHz, 3.3 V on V3V3. 0.8 V x (1 + 100k / 32k) = 3.30 V"
)
rt = Junction("RT frequency pin")
R_RT = RES_9K53_0402("sets about 2.0 MHz switching")
sw = Junction("switch node")
bst = Junction("bootstrap")
ss = Junction("soft-start")
fb = Junction("feedback tap")
fb_low = Junction("between the two lower divider resistors")
L1 = IND_6U8_4X4("output inductor")
C1 = CAP_100N_0402("bootstrap capacitor")
C2 = CAP_22N_0402("soft-start capacitor")
R1 = RES_100K_0402("upper divider resistor")
R2 = RES_22K_0402("lower divider resistors")
R3 = RES_10K_0402("lower divider resistors")
C3 = CAP_10U_0805("input capacitor")
C4 = CAP_100N_0402("input capacitor")
C5 = CAP_22U_0805("output capacitor")
C6 = CAP_22U_0805("output capacitor")
C7 = CAP_100N_0402("output capacitor")
TP1 = TP_PAD_D1_5("test point on V3V3").silkscreen("V3V3")


@description("TPS62933 3 A buck, 3.8-30 V input, 0.8 V reference")
class U1(IC_TPS62933):
    VIN = global_.V5USB.pinout("VIN", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    SW = sw.pinout("SW", Role.SIGNAL)
    BST = bst.pinout("BST", Role.SIGNAL)
    SS = ss.pinout("SS", Role.SIGNAL)
    FB = fb.pinout("FB", Role.SIGNAL)
    RT = rt.pinout("RT", Role.SIGNAL)
    EN = global_.NC


rt_freq = Chain("sets about 2.0 MHz switching", rt - R_RT - global_.GND)
output_inductor = Chain("output inductor", sw - L1 - global_.V3V3)
bootstrap_capacitor = Chain("bootstrap capacitor", bst - C1 - sw)
soft_start_capacitor = Chain("soft-start capacitor", ss - C2 - global_.GND)
upper_divider_resistor = Chain("upper divider resistor", global_.V3V3 - R1 - fb)
lower_divider_resistors = Chain(
    "lower divider resistors", fb - R2 - fb_low - R3 - global_.GND
)
input_capacitor = Chain("input capacitor", global_.V5USB - C3 - global_.GND)
input_capacitor_2 = Chain("input capacitor", global_.V5USB - C4 - global_.GND)
output_capacitor = Chain("output capacitor", global_.V3V3 - C5 - global_.GND)
output_capacitor_2 = Chain("output capacitor", global_.V3V3 - C6 - global_.GND)
output_capacitor_3 = Chain("output capacitor", global_.V3V3 - C7 - global_.GND)
probe_v3v3 = Chain("test point V3V3", global_.V3V3 - TP1.P1)
buck_3v3_grp = Macro(
    R_RT,
    L1,
    C1,
    C2,
    R1,
    R2,
    R3,
    C3,
    C4,
    C5,
    C6,
    C7,
    TP1,
    U1,
    domain=Domain.SWITCHING,
    emit=(Domain.SWITCHING,),
    cluster="Power",
)
place_buck_3v3 = Rule(applies_to=(buck_3v3_grp,), attracted_to="NE")
place_input_cap = Rule(applies_to=(C3,), max_mm={U1: 4.0})
