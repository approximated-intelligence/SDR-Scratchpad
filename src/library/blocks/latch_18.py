from netlist_lang import Chain, Junction, Port, Role, Rule, description
from parts.ic_74hc595pw import IC_74HC595PW
from parts.passives import CAP_100N_0402
from parts.supplies import global_

__doc__ = "18 latched control bits from 3 74HC595. All outputs change together on LATCH; off until OE_N goes low."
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
Q6 = Port("output bit 6")
Q7 = Port("output bit 7")
Q8 = Port("output bit 8")
Q9 = Port("output bit 9")
Q10 = Port("output bit 10")
Q11 = Port("output bit 11")
Q12 = Port("output bit 12")
Q13 = Port("output bit 13")
Q14 = Port("output bit 14")
Q15 = Port("output bit 15")
Q16 = Port("output bit 16")
Q17 = Port("output bit 17")
chain1 = Junction("serial data, register 1 to 2")
chain2 = Junction("serial data, register 2 to 3")
C1 = CAP_100N_0402("V3V3A decoupling")
C2 = CAP_100N_0402("V3V3A decoupling")
C3 = CAP_100N_0402("V3V3A decoupling")


@description("74HC595 shift register with output latch")
class U1(IC_74HC595PW):
    QA = Q0.pinout("Q0", Role.SIGNAL)
    QB = Q1.pinout("Q1", Role.SIGNAL)
    QC = Q2.pinout("Q2", Role.SIGNAL)
    QD = Q3.pinout("Q3", Role.SIGNAL)
    QE = Q4.pinout("Q4", Role.SIGNAL)
    QF = Q5.pinout("Q5", Role.SIGNAL)
    QG = Q6.pinout("Q6", Role.SIGNAL)
    QH = Q7.pinout("Q7", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    QH_PRIME = chain1.pinout("Q7S", Role.SIGNAL)
    SRCLR = global_.V3V3A.pinout("MR", Role.PWR)
    SRCLK = SCK.pinout("SHCP", Role.SIGNAL)
    RCLK = LATCH.pinout("STCP", Role.SIGNAL)
    OE = OE_N.pinout("OE", Role.SIGNAL)
    SER = SDI.pinout("DS", Role.SIGNAL)
    VCC = global_.V3V3A.pinout("VCC", Role.PWR)


@description("74HC595 shift register with output latch")
class U2(IC_74HC595PW):
    QA = Q8.pinout("Q0", Role.SIGNAL)
    QB = Q9.pinout("Q1", Role.SIGNAL)
    QC = Q10.pinout("Q2", Role.SIGNAL)
    QD = Q11.pinout("Q3", Role.SIGNAL)
    QE = Q12.pinout("Q4", Role.SIGNAL)
    QF = Q13.pinout("Q5", Role.SIGNAL)
    QG = Q14.pinout("Q6", Role.SIGNAL)
    QH = Q15.pinout("Q7", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    QH_PRIME = chain2.pinout("Q7S", Role.SIGNAL)
    SRCLR = global_.V3V3A.pinout("MR", Role.PWR)
    SRCLK = SCK.pinout("SHCP", Role.SIGNAL)
    RCLK = LATCH.pinout("STCP", Role.SIGNAL)
    OE = OE_N.pinout("OE", Role.SIGNAL)
    SER = chain1.pinout("DS", Role.SIGNAL)
    VCC = global_.V3V3A.pinout("VCC", Role.PWR)


@description("74HC595 shift register with output latch")
class U3(IC_74HC595PW):
    QA = Q16.pinout("Q0", Role.SIGNAL)
    QB = Q17.pinout("Q1", Role.SIGNAL)
    QC = global_.NC
    QD = global_.NC
    QE = global_.NC
    QF = global_.NC
    QG = global_.NC
    QH = global_.NC
    GND = global_.GND.pinout("GND", Role.GND)
    QH_PRIME = SDO.pinout("Q7S", Role.SIGNAL)
    SRCLR = global_.V3V3A.pinout("MR", Role.PWR)
    SRCLK = SCK.pinout("SHCP", Role.SIGNAL)
    RCLK = LATCH.pinout("STCP", Role.SIGNAL)
    OE = OE_N.pinout("OE", Role.SIGNAL)
    SER = chain2.pinout("DS", Role.SIGNAL)
    VCC = global_.V3V3A.pinout("VCC", Role.PWR)


v3v3a_decoupling = Chain("V3V3A decoupling", global_.V3V3A - C1 - global_.GND)
v3v3a_decoupling_2 = Chain("V3V3A decoupling", global_.V3V3A - C2 - global_.GND)
v3v3a_decoupling_3 = Chain("V3V3A decoupling", global_.V3V3A - C3 - global_.GND)
place_bottom = Rule(applies_to=(U1, U2, U3, C1, C2, C3), side="bottom")
