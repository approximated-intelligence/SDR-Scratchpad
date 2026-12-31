from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, Rule, description
from parts.conn_usbc_16p_hro import CONN_USBC_16P_HRO
from parts.d_smaj12a import D_SMAJ12A
from parts.d_usblc6_2sc6 import D_USBLC6_2SC6
from parts.ic_tps259535dsgt import IC_TPS259535DSGT
from parts.passives import (
    CAP_1U_0402,
    CAP_22N_0402,
    CAP_22U_0805,
    CAP_100N_0402,
    CMC_90R_3A,
    FB_100R_100M_0603,
    RES_1K_0402,
    RES_5K1_0402,
    RES_22K_0402,
    RES_100K_0402,
    TP_PAD_D1_5,
)
from parts.supplies import global_

__doc__ = "USB-C for supply and data. 5 V through ferrite and eFuse to V5USB: limit 2 A, slow turn-on, off below 3.9 V. The two 5.1 kOhm resistors ask any USB-C source for 5 V."
DP = Port("USB 2.0 data +")
DN = Port("USB 2.0 data -")
CC_LEVEL = Port(
    "half the CC voltage: 0.21 V default USB, 0.46 V for 1.5 A, 0.84 V for 3 A"
)
vbus_usb = Junction("VBUS at the USB-C receptacle")
gnd_usb = Junction("GND at the USB-C receptacle")
vbus = Junction("VBUS at the connector")
vbus_f = Junction("VBUS after the ferrite")
uvlo = Junction("tap of the divider for the turn-on voltage")
uv_low = Junction("between the two lower divider resistors")
cc1 = Junction("USB-C CC1")
cc2 = Junction("USB-C CC2")
R1 = RES_5K1_0402("cc1 - R1 5.1k - GND")
R2 = RES_5K1_0402("cc2 - R2 5.1k - GND")
FB1 = FB_100R_100M_0603("vbus - FB1 100R - vbus_f")
C1 = CAP_1U_0402("vbus_f decoupling")
C2 = CAP_22N_0402("slow turn-on, limits the inrush current")
R3 = RES_1K_0402("current limit 2.0 A")
R4 = RES_100K_0402("upper divider resistor")
R5 = RES_22K_0402("lower divider resistors")
R6 = RES_22K_0402("lower divider resistors")
R7 = RES_100K_0402("CC1 to CC_LEVEL")
R8 = RES_100K_0402("CC2 to CC_LEVEL")
C3 = CAP_22U_0805("V5USB decoupling")
C4 = CAP_100N_0402("V5USB decoupling")
TP1 = TP_PAD_D1_5("test point on V5USB").silkscreen("5V")


@description("USB-C 16-pin")
class J1(CONN_USBC_16P_HRO):
    GND = gnd_usb
    SHIELD = global_.GND
    VBUS = vbus_usb
    CC1 = cc1
    CC2 = cc2
    DP1 = DP
    DP2 = DP
    DN1 = DN
    DN2 = DN
    SBU1 = global_.NC
    SBU2 = global_.NC


@description("USB-C common-mode choke 90R @100MHz, 3A")
class CMC1(CMC_90R_3A):
    P1 = vbus_usb
    P4 = vbus
    P2 = gnd_usb
    P3 = global_.GND


@description("SMAJ12A")
class D1(D_SMAJ12A):
    K = vbus
    A = global_.GND


@description("USBLC6-2SC6")
class D2(D_USBLC6_2SC6):
    I_O1_P1 = DP
    I_O1_P6 = DP
    I_O2_P3 = DN
    I_O2_P4 = DN
    GND = global_.GND
    VBUS = vbus


@description("TPS259535DSGT eFuse")
class U1(IC_TPS259535DSGT):
    IN = vbus_f.pinout("IN", Role.PWR)
    OUT = global_.V5USB.pinout("OUT", Role.PWR)
    EN_UVLO = uvlo.pinout("EN/UVLO", Role.SIGNAL)
    QOD = global_.V5USB.pinout("QOD", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    PAD = global_.GND.pinout("PAD", Role.GND)


cc1_r1_5_1k_gnd = Chain("cc1 - R1 5.1k - GND", cc1 - R1 - global_.GND)
cc2_r2_5_1k_gnd = Chain("cc2 - R2 5.1k - GND", cc2 - R2 - global_.GND)
cc_levels = Chain("half the CC voltage", cc1 - R7 - CC_LEVEL - R8 - cc2)
vbus_fb1_100r_vbus_f = Chain("vbus - FB1 100R - vbus_f", vbus - FB1 - vbus_f)
vbus_f_decoupling = Chain("vbus_f decoupling", vbus_f - C1 - global_.GND)
slow_turn_on_limits_the_inrush_current = Chain(
    "slow turn-on, limits the inrush current",
    U1.dVdt.pinout("dVdt", Role.SIGNAL) - C2 - global_.GND,
)
current_limit_2_0_a = Chain(
    "current limit 2.0 A", U1.ILIM.pinout("ILM", Role.SIGNAL) - R3 - global_.GND
)
upper_divider_resistor = Chain("upper divider resistor", vbus_f - R4 - uvlo)
lower_divider_resistors = Chain(
    "lower divider resistors", uvlo - R5 - uv_low - R6 - global_.GND
)
v5usb_decoupling = Chain("V5USB decoupling", global_.V5USB - C3 - global_.GND)
v5usb_decoupling_2 = Chain("V5USB decoupling", global_.V5USB - C4 - global_.GND)
probe_5v = Chain("test point 5V", global_.V5USB - TP1.P1)
usb_in_grp = Macro(
    R1,
    R2,
    FB1,
    C1,
    C2,
    R3,
    R4,
    R5,
    R6,
    C3,
    C4,
    TP1,
    J1,
    D1,
    D2,
    U1,
    CMC1,
    R7,
    R8,
    domain=Domain.SWITCHING,
    cluster="Power",
)
place_usb = Rule(applies_to=(J1,), edge="E", rot=90, priority=10)
