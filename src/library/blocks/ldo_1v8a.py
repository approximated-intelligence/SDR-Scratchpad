from netlist_lang import Chain, Domain, Macro, Role, description
from parts.ic_tps7a2018 import IC_TPS7A2018
from parts.passives import CAP_2U2_0402, CAP_10U_0603, TP_PAD_D1_5
from parts.supplies import global_

__doc__ = "TPS7A2018: low-noise 1.8 V for the analog supply of the ADC"
C1 = CAP_2U2_0402("input capacitor")
C2 = CAP_2U2_0402("output capacitor")
C3 = CAP_10U_0603("output capacitor")
TP1 = TP_PAD_D1_5("test point on V1V8A").silkscreen("V1V8A")


@description("TPS7A2018 low-noise LDO 1.8 V, 300 mA")
class U1(IC_TPS7A2018):
    IN = global_.V3V3.pinout("IN", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    EN = global_.V3V3.pinout("EN", Role.PWR)
    OUT = global_.V1V8A.pinout("OUT", Role.PWR)
    NC = global_.NC


input_capacitor = Chain("input capacitor", global_.V3V3 - C1 - global_.GND)
output_capacitor = Chain("output capacitor", global_.V1V8A - C2 - global_.GND)
output_capacitor_2 = Chain("output capacitor", global_.V1V8A - C3 - global_.GND)
probe_v1v8a = Chain("test point V1V8A", global_.V1V8A - TP1.P1)
ldo_1v8a_grp = Macro(C1, C2, C3, TP1, U1, domain=Domain.HF, cluster="Power")
