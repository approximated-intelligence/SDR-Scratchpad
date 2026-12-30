from netlist_lang import Chain, Domain, Macro, Role, description
from parts.ic_tps7a2033pdbvr import IC_TPS7A2033PDBVR
from parts.passives import CAP_2U2_0402, CAP_10U_0603, TP_PAD_D1_5
from parts.supplies import global_

__doc__ = (
    "TPS7A2033: low-noise 3.3 V for up to three amplifiers in front of the first mixer"
)
C1 = CAP_2U2_0402("input capacitor")
C2 = CAP_2U2_0402("output capacitor")
C3 = CAP_10U_0603("output capacitor")
TP1 = TP_PAD_D1_5("test point on V3V3L").silkscreen("V3V3L")


@description("TPS7A2033 low-noise LDO 3.3 V, 300 mA")
class U1(IC_TPS7A2033PDBVR):
    IN = global_.V3V6.pinout("IN", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    EN = global_.V3V6.pinout("EN", Role.PWR)
    OUT = global_.V3V3L.pinout("OUT", Role.PWR)
    NC = global_.NC


input_capacitor = Chain("input capacitor", global_.V3V6 - C1 - global_.GND)
output_capacitor = Chain("output capacitor", global_.V3V3L - C2 - global_.GND)
output_capacitor_2 = Chain("output capacitor", global_.V3V3L - C3 - global_.GND)
probe_v3v3l = Chain("test point V3V3L", global_.V3V3L - TP1.P1)
ldo_3v3l_grp = Macro(C1, C2, C3, TP1, U1, domain=Domain.HF, cluster="Power")
