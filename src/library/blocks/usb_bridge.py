from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, Rule, description
from parts.ic_ch347f import IC_CH347F
from parts.passives import (
    CAP_10U_0603,
    CAP_18P_0402_C0G,
    CAP_100N_0402,
    RES_1K_0402,
    RES_33R_0402,
)
from parts.supplies import global_
from parts.y_8m_3225 import Y_8M_3225

__doc__ = "CH347F: one USB 2.0 port carries the serial port of the processor, a fast serial port and SPI for the logic, and JTAG. SPI up to 60 MHz takes the power maps. openFPGALoader can load the logic through it."
DP = Port("USB data +")
DN = Port("USB data -")
UTX = Port("serial data from the processor")
URX = Port("serial data to the processor")
TX = Port("fast serial data from the logic")
RX = Port("fast serial data to the logic")
SCK = Port("SPI clock")
CS_N = Port("SPI select")
MOSI = Port("SPI data to the logic")
MISO = Port("SPI data from the logic")
TMS = Port("JTAG")
TCK = Port("JTAG")
TDI = Port("JTAG")
TDO = Port("JTAG")
x1 = Junction("crystal")
x2 = Junction("crystal")
C1 = CAP_18P_0402_C0G("x1 - C1 18pF - GND")
C2 = CAP_18P_0402_C0G("x2 - C2 18pF - GND")
R1 = RES_33R_0402("series termination")
R2 = RES_33R_0402("series termination")
R3 = RES_33R_0402("series termination")
R4 = RES_33R_0402("series termination")
R5 = RES_33R_0402("series termination")
R6 = RES_1K_0402("an external programmer wins")
R7 = RES_1K_0402("an external programmer wins")
R8 = RES_1K_0402("an external programmer wins")
C3 = CAP_100N_0402("U1.RST_N - C3 100nF - GND")
C4 = CAP_100N_0402("V3V3 decoupling")
C5 = CAP_100N_0402("V3V3 decoupling")
C6 = CAP_10U_0603("V3V3 decoupling")


@description("8 MHz crystal, 12 pF")
class Y1(Y_8M_3225):
    P_1 = x1
    P_3 = x2
    G = global_.GND


@description("CH347F USB 2.0 to serial, SPI and JTAG")
class U1(IC_CH347F):
    XI = x1.pinout("XI", Role.SIGNAL)
    XO = x2.pinout("XO", Role.SIGNAL)
    VIO = global_.V3V3.pinout("VIO", Role.PWR)
    VCC = global_.V3V3.pinout("VCC", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    EP = global_.GND.pinout("GND", Role.GND)
    UD_P = DP.pinout("UD+", Role.SIGNAL)
    UD_N = DN.pinout("UD-", Role.SIGNAL)
    RXD0 = UTX.pinout("RXD0", Role.SIGNAL)
    RXD1 = TX.pinout("RXD1", Role.SIGNAL)
    MISO = MISO.pinout("MISO", Role.SIGNAL)
    TDO = TDO.pinout("TDO", Role.SIGNAL)
    SCS1 = global_.NC
    SRST = global_.NC
    TRST = global_.NC
    DTR0 = global_.NC
    CTS1 = global_.NC
    RTS1 = global_.NC
    CTS0 = global_.NC
    RTS0 = global_.NC


x1_c1_18pf_gnd = Chain("x1 - C1 18pF - GND", x1 - C1 - global_.GND)
x2_c2_18pf_gnd = Chain("x2 - C2 18pF - GND", x2 - C2 - global_.GND)
series_termination = Chain(
    "series termination", U1.TXD0.pinout("TXD0", Role.SIGNAL) - R1 - URX
)
series_termination_2 = Chain(
    "series termination", U1.TXD1.pinout("TXD1", Role.SIGNAL) - R2 - RX
)
series_termination_3 = Chain(
    "series termination", U1.SCK.pinout("SCK", Role.SIGNAL) - R3 - SCK
)
series_termination_4 = Chain(
    "series termination", U1.SCS0.pinout("SCS0", Role.SIGNAL) - R4 - CS_N
)
series_termination_5 = Chain(
    "series termination", U1.MOSI.pinout("MOSI", Role.SIGNAL) - R5 - MOSI
)
an_external_programmer_wins = Chain(
    "an external programmer wins", U1.TMS.pinout("TMS", Role.SIGNAL) - R6 - TMS
)
an_external_programmer_wins_2 = Chain(
    "an external programmer wins", U1.TCK.pinout("TCK", Role.SIGNAL) - R7 - TCK
)
an_external_programmer_wins_3 = Chain(
    "an external programmer wins", U1.TDI.pinout("TDI", Role.SIGNAL) - R8 - TDI
)
u1_rst_n_c3_100nf_gnd = Chain(
    "U1.RST_N - C3 100nF - GND", U1.RST_N.pinout("RST#", Role.SIGNAL) - C3 - global_.GND
)
v3v3_decoupling = Chain("V3V3 decoupling", global_.V3V3 - C4 - global_.GND)
v3v3_decoupling_2 = Chain("V3V3 decoupling", global_.V3V3 - C5 - global_.GND)
v3v3_decoupling_3 = Chain("V3V3 decoupling", global_.V3V3 - C6 - global_.GND)
usb_bridge_grp = Macro(
    C1,
    C2,
    R1,
    R2,
    R3,
    R4,
    R5,
    R6,
    R7,
    R8,
    C3,
    C4,
    C5,
    C6,
    Y1,
    U1,
    domain=Domain.DIGITAL,
    emit=(Domain.DIGITAL,),
    cluster="Digital",
)
place_usb_bridge = Rule(applies_to=(usb_bridge_grp,), attracted_to="E")
