from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, Rule, description
from parts.ic_ad9251 import IC_AD9251
from parts.passives import (
    CAP_1U_0402,
    CAP_10U_0603,
    CAP_100N_0402,
    FB_100R_100M_0603,
    RES_10K_0402,
    RES_33R_0402,
    RES_100R_0402,
    RES_511R_0402,
)
from parts.supplies import global_

__doc__ = "AD9251 at 50 MS/s, strapped for operation without SPI: two's complement, duty cycle stabilizer on. Channel A is receiver channel 1, channel B receiver channel 2."
IN1_P = Port("receiver channel 1, +")
IN1_N = Port("receiver channel 1, -")
IN2_P = Port("receiver channel 2, +")
IN2_N = Port("receiver channel 2, -")
CLK_P = Port("sample clock +, LVDS")
CLK_N = Port("sample clock -, LVDS")
D1_0 = Port("channel 1, bit 0")
D1_1 = Port("channel 1, bit 1")
D1_2 = Port("channel 1, bit 2")
D1_3 = Port("channel 1, bit 3")
D1_4 = Port("channel 1, bit 4")
D1_5 = Port("channel 1, bit 5")
D1_6 = Port("channel 1, bit 6")
D1_7 = Port("channel 1, bit 7")
D1_8 = Port("channel 1, bit 8")
D1_9 = Port("channel 1, bit 9")
D1_10 = Port("channel 1, bit 10")
D1_11 = Port("channel 1, bit 11")
D1_12 = Port("channel 1, bit 12")
D1_13 = Port("channel 1, bit 13")
D2_0 = Port("channel 2, bit 0")
D2_1 = Port("channel 2, bit 1")
D2_2 = Port("channel 2, bit 2")
D2_3 = Port("channel 2, bit 3")
D2_4 = Port("channel 2, bit 4")
D2_5 = Port("channel 2, bit 5")
D2_6 = Port("channel 2, bit 6")
D2_7 = Port("channel 2, bit 7")
D2_8 = Port("channel 2, bit 8")
D2_9 = Port("channel 2, bit 9")
D2_10 = Port("channel 2, bit 10")
D2_11 = Port("channel 2, bit 11")
D2_12 = Port("channel 2, bit 12")
D2_13 = Port("channel 2, bit 13")
DCO1 = Port("data clock, channel 1")
DCO2 = Port("data clock, channel 2")
OR1 = Port("overrange, channel 1")
OR2 = Port("overrange, channel 2")
drvdd = Junction("filtered 3.3 V for the output drivers")
vcm = Junction("0.9 V common mode")
vref = Junction("1.0 V reference")
C1 = CAP_100N_0402("CLK- coupling")
R1 = RES_10K_0402("bias current, 1 percent")
C2 = CAP_1U_0402("vref decoupling")
C3 = CAP_100N_0402("vref decoupling")
C4 = CAP_100N_0402("vcm decoupling")
R2 = RES_511R_0402("input bias")
R3 = RES_511R_0402("input bias")
R4 = RES_511R_0402("input bias")
R5 = RES_511R_0402("input bias")
FB1 = FB_100R_100M_0603("V3V3 - FB1 100R - drvdd")
C5 = CAP_10U_0603("drvdd decoupling")
C6 = CAP_100N_0402("drvdd decoupling")
C7 = CAP_100N_0402("drvdd decoupling")
C8 = CAP_100N_0402("drvdd decoupling")
C9 = CAP_100N_0402("drvdd decoupling")
C10 = CAP_10U_0603("V1V8A decoupling")
C11 = CAP_100N_0402("V1V8A decoupling")
C12 = CAP_100N_0402("V1V8A decoupling")
C13 = CAP_100N_0402("V1V8A decoupling")
C14 = CAP_100N_0402("V1V8A decoupling")
C15 = CAP_100N_0402("V1V8A decoupling")
C16 = CAP_100N_0402("V1V8A decoupling")
C17 = CAP_100N_0402("CLK+ coupling")
R6 = RES_33R_0402("U1.D0B - R6 33R - D2_0")
R7 = RES_33R_0402("U1.D1B - R7 33R - D2_1")
R8 = RES_33R_0402("U1.D2B - R8 33R - D2_2")
R9 = RES_33R_0402("U1.D3B - R9 33R - D2_3")
R10 = RES_33R_0402("U1.D4B - R10 33R - D2_4")
R11 = RES_33R_0402("U1.D5B - R11 33R - D2_5")
R12 = RES_33R_0402("U1.D6B - R12 33R - D2_6")
R13 = RES_33R_0402("U1.D7B - R13 33R - D2_7")
R14 = RES_33R_0402("U1.D8B - R14 33R - D2_8")
R15 = RES_33R_0402("U1.D9B - R15 33R - D2_9")
R16 = RES_33R_0402("U1.D10B - R16 33R - D2_10")
R17 = RES_33R_0402("U1.D11B - R17 33R - D2_11")
R18 = RES_33R_0402("U1.D12B - R18 33R - D2_12")
R19 = RES_33R_0402("U1.D13B - R19 33R - D2_13")
R20 = RES_33R_0402("U1.ORB - R20 33R - OR2")
R21 = RES_33R_0402("U1.DCOB - R21 33R - DCO2")
R22 = RES_33R_0402("U1.DCOA - R22 33R - DCO1")
R23 = RES_33R_0402("U1.D0A - R23 33R - D1_0")
R24 = RES_33R_0402("U1.D1A - R24 33R - D1_1")
R25 = RES_33R_0402("U1.D2A - R25 33R - D1_2")
R26 = RES_33R_0402("U1.D3A - R26 33R - D1_3")
R27 = RES_33R_0402("U1.D4A - R27 33R - D1_4")
R28 = RES_33R_0402("U1.D5A - R28 33R - D1_5")
R29 = RES_33R_0402("U1.D6A - R29 33R - D1_6")
R30 = RES_33R_0402("U1.D7A - R30 33R - D1_7")
R31 = RES_33R_0402("U1.D8A - R31 33R - D1_8")
R32 = RES_33R_0402("U1.D9A - R32 33R - D1_9")
R33 = RES_33R_0402("U1.D10A - R33 33R - D1_10")
R34 = RES_33R_0402("U1.D11A - R34 33R - D1_11")
R35 = RES_33R_0402("U1.D12A - R35 33R - D1_12")
R36 = RES_33R_0402("U1.D13A - R36 33R - D1_13")
R37 = RES_33R_0402("U1.ORA - R37 33R - OR1")
R38 = RES_100R_0402("LVDS clock termination")


@description("AD9251 dual 14-bit ADC, parallel CMOS")
class U1(IC_AD9251):
    SYNC = global_.GND.pinout("SYNC", Role.GND)
    DRVDD = drvdd.pinout("DRVDD", Role.PWR)
    SDIO_DCS = global_.V1V8A.pinout("SDIO/DCS", Role.PWR)
    SCLK_DFS = global_.V1V8A.pinout("SCLK/DFS", Role.PWR)
    CSB = global_.V1V8A.pinout("CSB", Role.PWR)
    OEB = global_.GND.pinout("OEB", Role.GND)
    PDWN = global_.GND.pinout("PDWN", Role.GND)
    AVDD = global_.V1V8A.pinout("AVDD", Role.PWR)
    VINA_P = IN1_P.pinout("VIN+A", Role.SIGNAL)
    VINA_N = IN1_N.pinout("VIN-A", Role.SIGNAL)
    VREF = vref.pinout("VREF", Role.SIGNAL)
    SENSE = global_.GND.pinout("SENSE", Role.GND)
    VCM = vcm.pinout("VCM", Role.SIGNAL)
    VINB_N = IN2_N.pinout("VIN-B", Role.SIGNAL)
    VINB_P = IN2_P.pinout("VIN+B", Role.SIGNAL)
    EP = global_.GND.pinout("EP", Role.GND)
    NC = global_.NC


clock_p = Chain("sample clock +", CLK_P - C17 - U1.CLK_P.pinout("CLK+", Role.SIGNAL))
clock_n = Chain("sample clock -", CLK_N - C1 - U1.CLK_N.pinout("CLK-", Role.SIGNAL))
clock_term = Chain("LVDS clock termination", CLK_P - R38 - CLK_N)
bias_current_1_percent = Chain(
    "bias current, 1 percent", U1.RBIAS.pinout("RBIAS", Role.SIGNAL) - R1 - global_.GND
)
vref_decoupling = Chain("vref decoupling", vref - C2 - global_.GND)
vref_decoupling_2 = Chain("vref decoupling", vref - C3 - global_.GND)
vcm_decoupling = Chain("vcm decoupling", vcm - C4 - global_.GND)
input_bias = Chain("input bias", vcm - R2 - IN1_P)
input_bias_2 = Chain("input bias", vcm - R3 - IN1_N)
input_bias_3 = Chain("input bias", vcm - R4 - IN2_P)
input_bias_4 = Chain("input bias", vcm - R5 - IN2_N)
v3v3_fb1_100r_drvdd = Chain("V3V3 - FB1 100R - drvdd", global_.V3V3 - FB1 - drvdd)
drvdd_decoupling = Chain("drvdd decoupling", drvdd - C5 - global_.GND)
drvdd_decoupling_2 = Chain("drvdd decoupling", drvdd - C6 - global_.GND)
drvdd_decoupling_3 = Chain("drvdd decoupling", drvdd - C7 - global_.GND)
drvdd_decoupling_4 = Chain("drvdd decoupling", drvdd - C8 - global_.GND)
drvdd_decoupling_5 = Chain("drvdd decoupling", drvdd - C9 - global_.GND)
v1v8a_decoupling = Chain("V1V8A decoupling", global_.V1V8A - C10 - global_.GND)
v1v8a_decoupling_2 = Chain("V1V8A decoupling", global_.V1V8A - C11 - global_.GND)
v1v8a_decoupling_3 = Chain("V1V8A decoupling", global_.V1V8A - C12 - global_.GND)
v1v8a_decoupling_4 = Chain("V1V8A decoupling", global_.V1V8A - C13 - global_.GND)
v1v8a_decoupling_5 = Chain("V1V8A decoupling", global_.V1V8A - C14 - global_.GND)
v1v8a_decoupling_6 = Chain("V1V8A decoupling", global_.V1V8A - C15 - global_.GND)
v1v8a_decoupling_7 = Chain("V1V8A decoupling", global_.V1V8A - C16 - global_.GND)
u1_d0b_r6_33r_d2_0 = Chain(
    "U1.D0B - R6 33R - D2_0", U1.D0B.pinout("D0B", Role.SIGNAL) - R6 - D2_0
)
u1_d1b_r7_33r_d2_1 = Chain(
    "U1.D1B - R7 33R - D2_1", U1.D1B.pinout("D1B", Role.SIGNAL) - R7 - D2_1
)
u1_d2b_r8_33r_d2_2 = Chain(
    "U1.D2B - R8 33R - D2_2", U1.D2B.pinout("D2B", Role.SIGNAL) - R8 - D2_2
)
u1_d3b_r9_33r_d2_3 = Chain(
    "U1.D3B - R9 33R - D2_3", U1.D3B.pinout("D3B", Role.SIGNAL) - R9 - D2_3
)
u1_d4b_r10_33r_d2_4 = Chain(
    "U1.D4B - R10 33R - D2_4", U1.D4B.pinout("D4B", Role.SIGNAL) - R10 - D2_4
)
u1_d5b_r11_33r_d2_5 = Chain(
    "U1.D5B - R11 33R - D2_5", U1.D5B.pinout("D5B", Role.SIGNAL) - R11 - D2_5
)
u1_d6b_r12_33r_d2_6 = Chain(
    "U1.D6B - R12 33R - D2_6", U1.D6B.pinout("D6B", Role.SIGNAL) - R12 - D2_6
)
u1_d7b_r13_33r_d2_7 = Chain(
    "U1.D7B - R13 33R - D2_7", U1.D7B.pinout("D7B", Role.SIGNAL) - R13 - D2_7
)
u1_d8b_r14_33r_d2_8 = Chain(
    "U1.D8B - R14 33R - D2_8", U1.D8B.pinout("D8B", Role.SIGNAL) - R14 - D2_8
)
u1_d9b_r15_33r_d2_9 = Chain(
    "U1.D9B - R15 33R - D2_9", U1.D9B.pinout("D9B", Role.SIGNAL) - R15 - D2_9
)
u1_d10b_r16_33r_d2_10 = Chain(
    "U1.D10B - R16 33R - D2_10", U1.D10B.pinout("D10B", Role.SIGNAL) - R16 - D2_10
)
u1_d11b_r17_33r_d2_11 = Chain(
    "U1.D11B - R17 33R - D2_11", U1.D11B.pinout("D11B", Role.SIGNAL) - R17 - D2_11
)
u1_d12b_r18_33r_d2_12 = Chain(
    "U1.D12B - R18 33R - D2_12", U1.D12B.pinout("D12B", Role.SIGNAL) - R18 - D2_12
)
u1_d13b_r19_33r_d2_13 = Chain(
    "U1.D13B - R19 33R - D2_13", U1.D13B.pinout("D13B", Role.SIGNAL) - R19 - D2_13
)
u1_orb_r20_33r_or2 = Chain(
    "U1.ORB - R20 33R - OR2", U1.ORB.pinout("ORB", Role.SIGNAL) - R20 - OR2
)
u1_dcob_r21_33r_dco2 = Chain(
    "U1.DCOB - R21 33R - DCO2", U1.DCOB.pinout("DCOB", Role.SIGNAL) - R21 - DCO2
)
u1_dcoa_r22_33r_dco1 = Chain(
    "U1.DCOA - R22 33R - DCO1", U1.DCOA.pinout("DCOA", Role.SIGNAL) - R22 - DCO1
)
u1_d0a_r23_33r_d1_0 = Chain(
    "U1.D0A - R23 33R - D1_0", U1.D0A.pinout("D0A", Role.SIGNAL) - R23 - D1_0
)
u1_d1a_r24_33r_d1_1 = Chain(
    "U1.D1A - R24 33R - D1_1", U1.D1A.pinout("D1A", Role.SIGNAL) - R24 - D1_1
)
u1_d2a_r25_33r_d1_2 = Chain(
    "U1.D2A - R25 33R - D1_2", U1.D2A.pinout("D2A", Role.SIGNAL) - R25 - D1_2
)
u1_d3a_r26_33r_d1_3 = Chain(
    "U1.D3A - R26 33R - D1_3", U1.D3A.pinout("D3A", Role.SIGNAL) - R26 - D1_3
)
u1_d4a_r27_33r_d1_4 = Chain(
    "U1.D4A - R27 33R - D1_4", U1.D4A.pinout("D4A", Role.SIGNAL) - R27 - D1_4
)
u1_d5a_r28_33r_d1_5 = Chain(
    "U1.D5A - R28 33R - D1_5", U1.D5A.pinout("D5A", Role.SIGNAL) - R28 - D1_5
)
u1_d6a_r29_33r_d1_6 = Chain(
    "U1.D6A - R29 33R - D1_6", U1.D6A.pinout("D6A", Role.SIGNAL) - R29 - D1_6
)
u1_d7a_r30_33r_d1_7 = Chain(
    "U1.D7A - R30 33R - D1_7", U1.D7A.pinout("D7A", Role.SIGNAL) - R30 - D1_7
)
u1_d8a_r31_33r_d1_8 = Chain(
    "U1.D8A - R31 33R - D1_8", U1.D8A.pinout("D8A", Role.SIGNAL) - R31 - D1_8
)
u1_d9a_r32_33r_d1_9 = Chain(
    "U1.D9A - R32 33R - D1_9", U1.D9A.pinout("D9A", Role.SIGNAL) - R32 - D1_9
)
u1_d10a_r33_33r_d1_10 = Chain(
    "U1.D10A - R33 33R - D1_10", U1.D10A.pinout("D10A", Role.SIGNAL) - R33 - D1_10
)
u1_d11a_r34_33r_d1_11 = Chain(
    "U1.D11A - R34 33R - D1_11", U1.D11A.pinout("D11A", Role.SIGNAL) - R34 - D1_11
)
u1_d12a_r35_33r_d1_12 = Chain(
    "U1.D12A - R35 33R - D1_12", U1.D12A.pinout("D12A", Role.SIGNAL) - R35 - D1_12
)
u1_d13a_r36_33r_d1_13 = Chain(
    "U1.D13A - R36 33R - D1_13", U1.D13A.pinout("D13A", Role.SIGNAL) - R36 - D1_13
)
u1_ora_r37_33r_or1 = Chain(
    "U1.ORA - R37 33R - OR1", U1.ORA.pinout("ORA", Role.SIGNAL) - R37 - OR1
)
adc1_grp = Macro(
    C1,
    C2,
    C3,
    C4,
    C5,
    C6,
    C7,
    C8,
    C9,
    C10,
    C11,
    C12,
    C13,
    C14,
    C15,
    C16,
    C17,
    R1,
    R2,
    R3,
    R4,
    R5,
    R6,
    R7,
    R8,
    R9,
    R10,
    R11,
    R12,
    R13,
    R14,
    R15,
    R16,
    R17,
    R18,
    R19,
    R20,
    R21,
    R22,
    R23,
    R24,
    R25,
    R26,
    R27,
    R28,
    R29,
    R30,
    R31,
    R32,
    R33,
    R34,
    R35,
    R36,
    R37,
    R38,
    FB1,
    U1,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.UHF),
    cluster="Converter",
)
place_adc1 = Rule(applies_to=(adc1_grp,), side="bottom", attracted_to="CENTER")
