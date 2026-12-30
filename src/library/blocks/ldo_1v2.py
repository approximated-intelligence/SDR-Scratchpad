from netlist_lang import Chain, Port, Role, description
from parts.ic_tps7a2012 import IC_TPS7A2012
from parts.passives import CAP_2U2_0402, CAP_10U_0603
from parts.supplies import global_

__doc__ = "TPS7A2012: low-noise 1.2 V next to its load"
OUT = Port("1.2 V output")
C1 = CAP_2U2_0402("input capacitor")
C2 = CAP_2U2_0402("output capacitor")
C3 = CAP_10U_0603("output capacitor")


@description("TPS7A2012 low-noise LDO 1.2 V, 300 mA")
class U1(IC_TPS7A2012):
    IN = global_.RAIL.pinout("IN", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    EN = global_.RAIL.pinout("EN", Role.PWR)
    OUT = OUT.pinout("OUT", Role.PWR)
    NC = global_.NC


input_capacitor = Chain("input capacitor", global_.RAIL - C1 - global_.GND)
output_capacitor = Chain("output capacitor", OUT - C2 - global_.GND)
output_capacitor_2 = Chain("output capacitor", OUT - C3 - global_.GND)
