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

__doc__ = "AD9251 at 50 MS/s, strapped for operation without SPI: two's complement, duty cycle stabilizer on. Only channel A is used, for receiver channel 3."
IN3_P = Port("receiver channel 3, +")
IN3_N = Port("receiver channel 3, -")
CLK_P = Port("sample clock +, LVDS")
CLK_N = Port("sample clock -, LVDS")
D3_0 = Port("channel 3, bit 0")
D3_1 = Port("channel 3, bit 1")
D3_2 = Port("channel 3, bit 2")
D3_3 = Port("channel 3, bit 3")
D3_4 = Port("channel 3, bit 4")
D3_5 = Port("channel 3, bit 5")
D3_6 = Port("channel 3, bit 6")
D3_7 = Port("channel 3, bit 7")
D3_8 = Port("channel 3, bit 8")
D3_9 = Port("channel 3, bit 9")
D3_10 = Port("channel 3, bit 10")
D3_11 = Port("channel 3, bit 11")
D3_12 = Port("channel 3, bit 12")
D3_13 = Port("channel 3, bit 13")
DCO3 = Port("data clock, channel 3")
OR3 = Port("overrange, channel 3")
drvdd = Junction("filtered 3.3 V for the output drivers")
vcm = Junction("0.9 V common mode")
vref = Junction("1.0 V reference")
idle = Junction("input of the unused half")
C1 = CAP_100N_0402("CLK- coupling")
R1 = RES_10K_0402("bias current, 1 percent")
C2 = CAP_1U_0402("vref decoupling")
C3 = CAP_100N_0402("vref decoupling")
C4 = CAP_100N_0402("vcm decoupling")
R2 = RES_511R_0402("input bias")
R3 = RES_511R_0402("input bias")
R4 = RES_511R_0402("input bias")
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
R5 = RES_33R_0402("U1.DCOA - R5 33R - DCO3")
R6 = RES_33R_0402("U1.D0A - R6 33R - D3_0")
R7 = RES_33R_0402("U1.D1A - R7 33R - D3_1")
R8 = RES_33R_0402("U1.D2A - R8 33R - D3_2")
R9 = RES_33R_0402("U1.D3A - R9 33R - D3_3")
R10 = RES_33R_0402("U1.D4A - R10 33R - D3_4")
R11 = RES_33R_0402("U1.D5A - R11 33R - D3_5")
R12 = RES_33R_0402("U1.D6A - R12 33R - D3_6")
R13 = RES_33R_0402("U1.D7A - R13 33R - D3_7")
R14 = RES_33R_0402("U1.D8A - R14 33R - D3_8")
R15 = RES_33R_0402("U1.D9A - R15 33R - D3_9")
R16 = RES_33R_0402("U1.D10A - R16 33R - D3_10")
R17 = RES_33R_0402("U1.D11A - R17 33R - D3_11")
R18 = RES_33R_0402("U1.D12A - R18 33R - D3_12")
R19 = RES_33R_0402("U1.D13A - R19 33R - D3_13")
R20 = RES_33R_0402("U1.ORA - R20 33R - OR3")
R21 = RES_100R_0402("LVDS clock termination")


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
    VINA_P = IN3_P.pinout("VIN+A", Role.SIGNAL)
    VINA_N = IN3_N.pinout("VIN-A", Role.SIGNAL)
    VREF = vref.pinout("VREF", Role.SIGNAL)
    SENSE = global_.GND.pinout("SENSE", Role.GND)
    VCM = vcm.pinout("VCM", Role.SIGNAL)
    VINB_N = idle.pinout("VIN-B", Role.SIGNAL)
    VINB_P = idle.pinout("VIN+B", Role.SIGNAL)
    EP = global_.GND.pinout("EP", Role.GND)
    D0B = global_.NC
    D1B = global_.NC
    D2B = global_.NC
    D3B = global_.NC
    D4B = global_.NC
    D5B = global_.NC
    D6B = global_.NC
    D7B = global_.NC
    D8B = global_.NC
    D9B = global_.NC
    D10B = global_.NC
    D11B = global_.NC
    D12B = global_.NC
    D13B = global_.NC
    ORB = global_.NC
    DCOB = global_.NC
    NC = global_.NC


clock_p = Chain("sample clock +", CLK_P - C17 - U1.CLK_P.pinout("CLK+", Role.SIGNAL))
clock_n = Chain("sample clock -", CLK_N - C1 - U1.CLK_N.pinout("CLK-", Role.SIGNAL))
clock_term = Chain("LVDS clock termination", CLK_P - R21 - CLK_N)
bias_current_1_percent = Chain(
    "bias current, 1 percent", U1.RBIAS.pinout("RBIAS", Role.SIGNAL) - R1 - global_.GND
)
vref_decoupling = Chain("vref decoupling", vref - C2 - global_.GND)
vref_decoupling_2 = Chain("vref decoupling", vref - C3 - global_.GND)
vcm_decoupling = Chain("vcm decoupling", vcm - C4 - global_.GND)
input_bias = Chain("input bias", vcm - R2 - IN3_P)
input_bias_2 = Chain("input bias", vcm - R3 - IN3_N)
input_bias_3 = Chain("input bias", vcm - R4 - idle)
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
u1_dcoa_r5_33r_dco3 = Chain(
    "U1.DCOA - R5 33R - DCO3", U1.DCOA.pinout("DCOA", Role.SIGNAL) - R5 - DCO3
)
u1_d0a_r6_33r_d3_0 = Chain(
    "U1.D0A - R6 33R - D3_0", U1.D0A.pinout("D0A", Role.SIGNAL) - R6 - D3_0
)
u1_d1a_r7_33r_d3_1 = Chain(
    "U1.D1A - R7 33R - D3_1", U1.D1A.pinout("D1A", Role.SIGNAL) - R7 - D3_1
)
u1_d2a_r8_33r_d3_2 = Chain(
    "U1.D2A - R8 33R - D3_2", U1.D2A.pinout("D2A", Role.SIGNAL) - R8 - D3_2
)
u1_d3a_r9_33r_d3_3 = Chain(
    "U1.D3A - R9 33R - D3_3", U1.D3A.pinout("D3A", Role.SIGNAL) - R9 - D3_3
)
u1_d4a_r10_33r_d3_4 = Chain(
    "U1.D4A - R10 33R - D3_4", U1.D4A.pinout("D4A", Role.SIGNAL) - R10 - D3_4
)
u1_d5a_r11_33r_d3_5 = Chain(
    "U1.D5A - R11 33R - D3_5", U1.D5A.pinout("D5A", Role.SIGNAL) - R11 - D3_5
)
u1_d6a_r12_33r_d3_6 = Chain(
    "U1.D6A - R12 33R - D3_6", U1.D6A.pinout("D6A", Role.SIGNAL) - R12 - D3_6
)
u1_d7a_r13_33r_d3_7 = Chain(
    "U1.D7A - R13 33R - D3_7", U1.D7A.pinout("D7A", Role.SIGNAL) - R13 - D3_7
)
u1_d8a_r14_33r_d3_8 = Chain(
    "U1.D8A - R14 33R - D3_8", U1.D8A.pinout("D8A", Role.SIGNAL) - R14 - D3_8
)
u1_d9a_r15_33r_d3_9 = Chain(
    "U1.D9A - R15 33R - D3_9", U1.D9A.pinout("D9A", Role.SIGNAL) - R15 - D3_9
)
u1_d10a_r16_33r_d3_10 = Chain(
    "U1.D10A - R16 33R - D3_10", U1.D10A.pinout("D10A", Role.SIGNAL) - R16 - D3_10
)
u1_d11a_r17_33r_d3_11 = Chain(
    "U1.D11A - R17 33R - D3_11", U1.D11A.pinout("D11A", Role.SIGNAL) - R17 - D3_11
)
u1_d12a_r18_33r_d3_12 = Chain(
    "U1.D12A - R18 33R - D3_12", U1.D12A.pinout("D12A", Role.SIGNAL) - R18 - D3_12
)
u1_d13a_r19_33r_d3_13 = Chain(
    "U1.D13A - R19 33R - D3_13", U1.D13A.pinout("D13A", Role.SIGNAL) - R19 - D3_13
)
u1_ora_r20_33r_or3 = Chain(
    "U1.ORA - R20 33R - OR3", U1.ORA.pinout("ORA", Role.SIGNAL) - R20 - OR3
)
adc2_grp = Macro(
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
    FB1,
    U1,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.UHF),
    cluster="Converter",
)
place_adc2 = Rule(applies_to=(adc2_grp,), side="bottom", attracted_to="CENTER")
