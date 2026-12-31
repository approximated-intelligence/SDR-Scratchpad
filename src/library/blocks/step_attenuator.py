from netlist_lang import Chain, Port, Role, Rule, description
from parts.ic_pe4312 import IC_PE4312
from parts.passives import CAP_100N_0402, CAP_100P_0402_C0G, RES_10K_0402
from parts.supplies import global_

__doc__ = "PE4312 step attenuator, 0-31.5 dB in 0.5 dB steps, parallel control. Pull-ups on all bits: starts at 31.5 dB while the control latch is off."
IN = Port("input, no DC allowed")
OUT = Port("output, no DC allowed")
D0_5 = Port("0.5 dB")
D1 = Port("1 dB")
D2 = Port("2 dB")
D4 = Port("4 dB")
D8 = Port("8 dB")
D16 = Port("16 dB")
C1 = CAP_100N_0402("V3V3A decoupling")
C2 = CAP_100P_0402_C0G("V3V3A decoupling")
R1 = RES_10K_0402("V3V3A - R1 10k - D8")
R2 = RES_10K_0402("V3V3A - R2 10k - D16")
R3 = RES_10K_0402("V3V3A - R3 10k - D0_5")
R4 = RES_10K_0402("V3V3A - R4 10k - D1")
R5 = RES_10K_0402("V3V3A - R5 10k - D2")
R6 = RES_10K_0402("V3V3A - R6 10k - D4")


@description("PE4312 6-bit step attenuator, 0.5 dB, 31.5 dB")
class U1(IC_PE4312):
    C16 = D16.pinout("C16", Role.SIGNAL)
    RF1 = IN.pinout("RF1", Role.SIGNAL)
    DATA = global_.GND.pinout("Data", Role.GND)
    CLOCK = global_.GND.pinout("Clock", Role.GND)
    LE = global_.V3V3A.pinout("LE", Role.PWR)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    PUP1 = global_.GND.pinout("PUP1", Role.GND)
    PUP2 = global_.GND.pinout("PUP2", Role.GND)
    GND = global_.GND.pinout("GND", Role.GND)
    VSS_EXT = global_.GND.pinout("VSS_EXT/GND", Role.GND)
    P_S = global_.GND.pinout("P/S", Role.GND)
    RF2 = OUT.pinout("RF2", Role.SIGNAL)
    C8 = D8.pinout("C8", Role.SIGNAL)
    C4 = D4.pinout("C4", Role.SIGNAL)
    C2 = D2.pinout("C2", Role.SIGNAL)
    C1 = D1.pinout("C1", Role.SIGNAL)
    C0_5 = D0_5.pinout("C0.5", Role.SIGNAL)
    EP = global_.GND.pinout("EP", Role.GND)


v3v3a_decoupling = Chain("V3V3A decoupling", global_.V3V3A - C1 - global_.GND)
v3v3a_decoupling_2 = Chain("V3V3A decoupling", global_.V3V3A - C2 - global_.GND)
v3v3a_r1_10k_d8 = Chain("V3V3A - R1 10k - D8", global_.V3V3A - R1 - D8)
v3v3a_r2_10k_d16 = Chain("V3V3A - R2 10k - D16", global_.V3V3A - R2 - D16)
v3v3a_r3_10k_d0_5 = Chain("V3V3A - R3 10k - D0_5", global_.V3V3A - R3 - D0_5)
v3v3a_r4_10k_d1 = Chain("V3V3A - R4 10k - D1", global_.V3V3A - R4 - D1)
v3v3a_r5_10k_d2 = Chain("V3V3A - R5 10k - D2", global_.V3V3A - R5 - D2)
v3v3a_r6_10k_d4 = Chain("V3V3A - R6 10k - D4", global_.V3V3A - R6 - D4)
place_supply_trap = Rule(applies_to=(C2,), max_mm={U1: 4.0})
place_decoupling = Rule(applies_to=(C1,), max_mm={U1: 4.8})
