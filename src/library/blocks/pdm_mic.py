from netlist_lang import Chain, Port, Role, description
from parts.ic_md_lra371_h20 import IC_MD_LRA371_H20
from parts.passives import CAP_100N_0402
from parts.supplies import global_

__doc__ = (
    "PDM MEMS mic (pins as in today's netlist: 1 DATA, 2 VDD, 3 CLK, 4 SELECT, 5 GND)."
)
CLK = Port("PDM clock from the MCU")
DATA = Port("PDM data to the MCU")
C1 = CAP_100N_0402("100nF decoupling at U1 VDD")


@description("MD-LRA371-H20 PDM MEMS microphone")
class U1(IC_MD_LRA371_H20):
    DATA = DATA.pinout("DATA", Role.SIGNAL)
    VDD = global_.RAIL.pinout("VDD", Role.PWR)
    DVDD = global_.RAIL.pinout("DVDD", Role.PWR)
    CLK = CLK.pinout("CLK", Role.SIGNAL)
    SELECT = global_.GND.pinout("SELECT", Role.GND)
    GND = global_.GND.pinout("GND", Role.GND)


u1_vdd_decoupling = Chain("100nF decoupling at U1 VDD", U1.VDD - C1 - U1.SELECT)
