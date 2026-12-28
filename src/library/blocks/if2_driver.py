from netlist_lang import Chain, Junction, Port, Role, description
from parts.ic_ths4541rgt import IC_THS4541RGT
from parts.passives import (
    CAP_10P_0402_C0G,
    CAP_10U_0603,
    CAP_33P_0402_C0G,
    CAP_39P_0402_C0G,
    CAP_100N_0402,
    FB_100R_100M_0603,
    IND_1U2_0805,
    IND_2U7_0805,
    IND_6U8_0805,
    RES_33R_0402,
    RES_200R_0402,
    RES_301R_0402,
)
from parts.supplies import global_

__doc__ = "Filter for 8.5-16.5 MHz behind the second mixer and driver for the converter. The filter has 27 dB at 33.6-41.4 MHz, which would fold onto the signal. Voltage gain of the driver 1.5."
IN_P = Port("mixer output +")
IN_N = Port("mixer output -")
OUT_P = Port("to the converter +")
OUT_N = Port("to the converter -")
VDD = Port("3.3 V")
vs = Junction("driver supply behind the ferrite")
m_p = Junction("middle of the filter +")
m_n = Junction("middle of the filter -")
e_p = Junction("end of the filter +")
e_n = Junction("end of the filter -")
ac_p = Junction("after the coupling capacitor +")
ac_n = Junction("after the coupling capacitor -")
sum_p = Junction("summing node at IN+")
sum_n = Junction("summing node at IN-")
o_p = Junction("driver output +")
o_n = Junction("driver output -")
f_p = Junction("after the series resistor +")
f_n = Junction("after the series resistor -")
L1 = IND_6U8_0805("supply coil of the mixer, part of the filter")
L2 = IND_6U8_0805("supply coil of the mixer, part of the filter")
C1 = CAP_39P_0402_C0G("filter C1")
C2 = CAP_33P_0402_C0G("filter C2")
L3 = IND_2U7_0805("filter coil 1")
L4 = IND_1U2_0805("filter coil 2")
C3 = CAP_100N_0402("e_p - C3 100nF - ac_p")
R1 = RES_200R_0402("input resistor, terminates the filter")
L5 = IND_2U7_0805("filter coil 1")
L6 = IND_1U2_0805("filter coil 2")
C4 = CAP_100N_0402("e_n - C4 100nF - ac_n")
R2 = RES_200R_0402("input resistor, terminates the filter")
FB1 = FB_100R_100M_0603("VDD - FB1 100R - vs")
C5 = CAP_10U_0603("vs decoupling")
C6 = CAP_100N_0402("vs decoupling")
C7 = CAP_100N_0402("vs decoupling")
C8 = CAP_100N_0402("VDD decoupling")
R3 = RES_301R_0402("feedback from OUT-")
R4 = RES_301R_0402("feedback from OUT+")
C9 = CAP_100N_0402("common mode, midsupply by default")
R5 = RES_33R_0402("o_p - R5 33R - f_p - C10 100nF - OUT_P")
C10 = CAP_100N_0402("o_p - R5 33R - f_p - C10 100nF - OUT_P")
R6 = RES_33R_0402("o_n - R6 33R - f_n - C11 100nF - OUT_N")
C11 = CAP_100N_0402("o_n - R6 33R - f_n - C11 100nF - OUT_N")
C12 = CAP_10P_0402_C0G("noise bandwidth")


@description("THS4541 fully differential amplifier")
class U1(IC_THS4541RGT):
    IN_P = sum_p.pinout("IN+", Role.SIGNAL)
    IN_N = sum_n.pinout("IN-", Role.SIGNAL)
    VS_P = vs.pinout("Vs+", Role.PWR)
    OUT_P = o_p.pinout("OUT+", Role.SIGNAL)
    OUT_N = o_n.pinout("OUT-", Role.SIGNAL)
    PD_N = vs.pinout("PD", Role.SIGNAL)
    VS_N = global_.GND.pinout("Vs-", Role.GND)
    EP = global_.GND.pinout("EP", Role.GND)


supply_coil_of_the_mixer_part_of_the_filter = Chain(
    "supply coil of the mixer, part of the filter", VDD - L1 - IN_P
)
supply_coil_of_the_mixer_part_of_the_filter_2 = Chain(
    "supply coil of the mixer, part of the filter", VDD - L2 - IN_N
)
filter_c1 = Chain("filter C1", IN_P - C1 - IN_N)
filter_c2 = Chain("filter C2", m_p - C2 - m_n)
filter_coil_1 = Chain("filter coil 1", IN_P - L3 - m_p)
filter_coil_2 = Chain("filter coil 2", m_p - L4 - e_p)
e_p_c3_100nf_ac_p = Chain("e_p - C3 100nF - ac_p", e_p - C3 - ac_p)
input_resistor_terminates_the_filter = Chain(
    "input resistor, terminates the filter", ac_p - R1 - sum_p
)
filter_coil_1_2 = Chain("filter coil 1", IN_N - L5 - m_n)
filter_coil_2_2 = Chain("filter coil 2", m_n - L6 - e_n)
e_n_c4_100nf_ac_n = Chain("e_n - C4 100nF - ac_n", e_n - C4 - ac_n)
input_resistor_terminates_the_filter_2 = Chain(
    "input resistor, terminates the filter", ac_n - R2 - sum_n
)
vdd_fb1_100r_vs = Chain("VDD - FB1 100R - vs", VDD - FB1 - vs)
vs_decoupling = Chain("vs decoupling", vs - C5 - global_.GND)
vs_decoupling_2 = Chain("vs decoupling", vs - C6 - global_.GND)
vs_decoupling_3 = Chain("vs decoupling", vs - C7 - global_.GND)
vdd_decoupling = Chain("VDD decoupling", VDD - C8 - global_.GND)
feedback_from_out = Chain(
    "feedback from OUT-", U1.FB_N.pinout("FB-", Role.SIGNAL) - R3 - sum_p
)
feedback_from_out_2 = Chain(
    "feedback from OUT+", U1.FB_P.pinout("FB+", Role.SIGNAL) - R4 - sum_n
)
common_mode_midsupply_by_default = Chain(
    "common mode, midsupply by default",
    U1.VOCM.pinout("Vocm", Role.SIGNAL) - C9 - global_.GND,
)
o_p_r5_33r_f_p_c10_100nf_out_p = Chain(
    "o_p - R5 33R - f_p - C10 100nF - OUT_P", o_p - R5 - f_p - C10 - OUT_P
)
o_n_r6_33r_f_n_c11_100nf_out_n = Chain(
    "o_n - R6 33R - f_n - C11 100nF - OUT_N", o_n - R6 - f_n - C11 - OUT_N
)
noise_bandwidth = Chain("noise bandwidth", f_p - C12 - f_n)
