from parts.ic_tps7a2033pdbvr import IC_TPS7A2033PDBVR
from netlist_lang import Chain, Port, Role, description
from parts.passives import CAP_2U2_0402, CAP_10U_0603
from parts.supplies import global_

__doc__ = "TPS7A2033: low-noise 3.3 V next to its load"
OUT = Port("3.3 V output")
C1 = CAP_2U2_0402("input capacitor")
C2 = CAP_2U2_0402("output capacitor")
C3 = CAP_10U_0603("output capacitor")


@description("TPS7A2033 low-noise LDO 3.3 V, 300 mA")
class U1(IC_TPS7A2033PDBVR):
    IN = global_.V3V6.pinout("IN", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    EN = global_.V3V6.pinout("EN", Role.PWR)
    OUT = OUT.pinout("OUT", Role.PWR)
    NC = global_.NC


input_capacitor = Chain("input capacitor", global_.V3V6 - C1 - global_.GND)
output_capacitor = Chain("output capacitor", OUT - C2 - global_.GND)
output_capacitor_2 = Chain("output capacitor", OUT - C3 - global_.GND)
