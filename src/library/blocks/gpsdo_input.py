from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, Rule, description
from parts.conn_ufl import CONN_UFL
from parts.ic_74lvc1g17 import IC_74LVC1G17
from parts.ic_74lvc1gu04 import IC_74LVC1GU04
from parts.passives import (
    CAP_100N_0402,
    D_ESD_0402,
    RES_1K_0402,
    RES_10K_0402,
    RES_33R_0402,
    RES_49R9_0402,
    RES_100K_0402,
)
from parts.supplies import global_

__doc__ = "Inputs for an external GPS-disciplined oscillator: 10 MHz sine or square, about 0 to 13 dBm, and one pulse per second, 3.3 or 5 V. The logic counts its own clock against them, the processor corrects the LO frequencies and the sample rate."
EXT10M = Port("10 MHz, 3.3 V logic")
PPS = Port("one pulse per second, 3.3 V logic")
in10 = Junction("10 MHz at the connector")
sq = Junction("inverter input, biased by itself")
in1 = Junction("pulse at the connector")
pps_i = Junction("pulse after the series resistor")
R1 = RES_49R9_0402("50 Ohm termination")
C1 = CAP_100N_0402("in10 - C1 100nF - sq")
R2 = RES_100K_0402("bias at the switching point")
R3 = RES_33R_0402("U1.Y - R3 33R - EXT10M")
R4 = RES_1K_0402("in1 - R4 1k - pps_i")
R5 = RES_10K_0402("in1 - R5 10k - GND")
D1 = D_ESD_0402("ESD clamp")
R6 = RES_33R_0402("U2.Y - R6 33R - PPS")
C2 = CAP_100N_0402("V3V3 decoupling")
C3 = CAP_100N_0402("V3V3 decoupling")


@description("10 MHz input")
class J1(CONN_UFL):
    SIG = in10
    GND = global_.GND


@description("pulse per second input")
class J2(CONN_UFL):
    SIG = in1
    GND = global_.GND


@description("74LVC1GU04 unbuffered inverter")
class U1(IC_74LVC1GU04):
    A = sq.pinout("A", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    VCC = global_.V3V3.pinout("VCC", Role.PWR)
    NC = global_.NC


@description("74LVC1G17 Schmitt-trigger buffer")
class U2(IC_74LVC1G17):
    A = pps_i.pinout("A", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    VCC = global_.V3V3.pinout("VCC", Role.PWR)
    NC = global_.NC


n_50_ohm_termination = Chain("50 Ohm termination", in10 - R1 - global_.GND)
in10_c1_100nf_sq = Chain("in10 - C1 100nF - sq", in10 - C1 - sq)
bias_at_the_switching_point = Chain(
    "bias at the switching point", sq - R2 - U1.Y.pinout("Y", Role.SIGNAL)
)
u1_y_r3_33r_ext10m = Chain("U1.Y - R3 33R - EXT10M", U1.Y - R3 - EXT10M)
in1_r4_1k_pps_i = Chain("in1 - R4 1k - pps_i", in1 - R4 - pps_i)
in1_r5_10k_gnd = Chain("in1 - R5 10k - GND", in1 - R5 - global_.GND)
esd_clamp = Chain("ESD clamp", in1 - D1 - global_.GND)
u2_y_r6_33r_pps = Chain("U2.Y - R6 33R - PPS", U2.Y.pinout("Y", Role.SIGNAL) - R6 - PPS)
v3v3_decoupling = Chain("V3V3 decoupling", global_.V3V3 - C2 - global_.GND)
v3v3_decoupling_2 = Chain("V3V3 decoupling", global_.V3V3 - C3 - global_.GND)
gpsdo_grp = Macro(
    R1,
    C1,
    R2,
    R3,
    R4,
    R5,
    D1,
    R6,
    C2,
    C3,
    J1,
    J2,
    U1,
    U2,
    domain=Domain.DIGITAL,
    cluster="Clocks",
)
place_gpsdo = Rule(applies_to=(J1, J2), edge="S")
place_top = Rule(applies_to=(J1, J2), side="top")
