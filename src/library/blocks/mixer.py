from netlist_lang import Chain, Junction, Port, Role, Rule, description
from parts.ic_ltc5562 import IC_LTC5562
from parts.passives import (
    CAP_1N_0402,
    CAP_1U_0402,
    CAP_10N_0402,
    CAP_100P_0402_C0G,
    RES_18R_0402,
)
from parts.supplies import global_
from parts.t_etc1_1_13 import T_ETC1_1_13

__doc__ = "LTC5562 active mixer with input balun, 25 mA with 18 Ohm at LGND. LO -4 to +2 dBm, driven on one side only."
IN = Port("input, 50 Ohm")
LO = Port("local oscillator")
OUT_P = Port("output +, needs a DC path to VDD")
OUT_N = Port("output -, needs a DC path to VDD")
VDD = Port("3.3 V")
bal_p = Junction("balun output +")
bal_n = Junction("balun output -")
C1 = CAP_1N_0402("bal_p - C1 1nF - U1.IN_P")
C2 = CAP_1N_0402("bal_n - C2 1nF - U1.IN_N")
C3 = CAP_1N_0402("LO - C3 1nF - U1.LO_P")
C4 = CAP_1N_0402("U1.LO_N - C4 1nF - GND")
R1 = RES_18R_0402("sets the current")
C5 = CAP_1U_0402("VDD decoupling")
C6 = CAP_10N_0402("VDD decoupling")
C7 = CAP_100P_0402_C0G("VDD decoupling")


@description("ETC1-1-13 1:1 balun 4.5-3000 MHz")
class T1(T_ETC1_1_13):
    PRI_DOT = global_.GND
    PRI = IN
    SEC = bal_n
    NC4 = global_.GND
    SEC_DOT = bal_p


@description("LTC5562 active mixer, DC to 7 GHz, 3.3 V")
class U1(IC_LTC5562):
    EN = VDD.pinout("EN", Role.SIGNAL)
    OUT_P = OUT_P.pinout("OUT+", Role.SIGNAL)
    OUT_N = OUT_N.pinout("OUT-", Role.SIGNAL)
    VCC = VDD.pinout("VCC", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    EP = global_.GND.pinout("EP", Role.GND)


bal_p_c1_1nf_u1_in_p = Chain(
    "bal_p - C1 1nF - U1.IN_P", bal_p - C1 - U1.IN_P.pinout("IN+", Role.SIGNAL)
)
bal_n_c2_1nf_u1_in_n = Chain(
    "bal_n - C2 1nF - U1.IN_N", bal_n - C2 - U1.IN_N.pinout("IN-", Role.SIGNAL)
)
lo_c3_1nf_u1_lo_p = Chain(
    "LO - C3 1nF - U1.LO_P", LO - C3 - U1.LO_P.pinout("LO+", Role.SIGNAL)
)
u1_lo_n_c4_1nf_gnd = Chain(
    "U1.LO_N - C4 1nF - GND", U1.LO_N.pinout("LO-", Role.SIGNAL) - C4 - global_.GND
)
sets_the_current = Chain(
    "sets the current", U1.LGND.pinout("LGND", Role.SIGNAL) - R1 - global_.GND
)
vdd_decoupling = Chain("VDD decoupling", VDD - C5 - global_.GND)
vdd_decoupling_2 = Chain("VDD decoupling", VDD - C6 - global_.GND)
vdd_decoupling_3 = Chain("VDD decoupling", VDD - C7 - global_.GND)
place_supply_trap = Rule(applies_to=(C7,), max_mm={U1: 3.0})
place_at_the_pins = Rule(applies_to=(C1, C2, C3, C4, R1), max_mm={U1: 4.4})
place_decoupling = Rule(applies_to=(C6,), max_mm={U1: 5.0})
place_balun = Rule(applies_to=(T1,), max_mm={U1: 6.0})
