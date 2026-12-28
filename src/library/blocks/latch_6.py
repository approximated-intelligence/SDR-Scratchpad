from netlist_lang import Chain, Port, Role, Rule, description
from parts.ic_74hc595pw import IC_74HC595PW
from parts.passives import CAP_100N_0402
from parts.supplies import global_

__doc__ = "6 latched control bits from 1 74HC595. All outputs change together on LATCH; off until OE_N goes low."
SDI = Port("serial data in")
SCK = Port("serial clock")
LATCH = Port("rising edge: shift register to outputs")
OE_N = Port("output enable, low active")
SDO = Port("serial data out, to the next latch")
Q0 = Port("output bit 0")
Q1 = Port("output bit 1")
Q2 = Port("output bit 2")
Q3 = Port("output bit 3")
Q4 = Port("output bit 4")
Q5 = Port("output bit 5")
C1 = CAP_100N_0402("V3V3A decoupling")


@description("74HC595 shift register with output latch")
class U1(IC_74HC595PW):
    Q0 = Q0.pinout("Q0", Role.SIGNAL)
    Q1 = Q1.pinout("Q1", Role.SIGNAL)
    Q2 = Q2.pinout("Q2", Role.SIGNAL)
    Q3 = Q3.pinout("Q3", Role.SIGNAL)
    Q4 = Q4.pinout("Q4", Role.SIGNAL)
    Q5 = Q5.pinout("Q5", Role.SIGNAL)
    Q6 = global_.NC
    Q7 = global_.NC
    GND = global_.GND.pinout("GND", Role.GND)
    Q7S = SDO.pinout("Q7S", Role.SIGNAL)
    MR_N = global_.V3V3A.pinout("MR", Role.PWR)
    SHCP = SCK.pinout("SHCP", Role.SIGNAL)
    STCP = LATCH.pinout("STCP", Role.SIGNAL)
    OE_N = OE_N.pinout("OE", Role.SIGNAL)
    DS = SDI.pinout("DS", Role.SIGNAL)
    VCC = global_.V3V3A.pinout("VCC", Role.PWR)


v3v3a_decoupling = Chain("V3V3A decoupling", global_.V3V3A - C1 - global_.GND)
place_bottom = Rule(applies_to=(U1, C1), side="bottom")
