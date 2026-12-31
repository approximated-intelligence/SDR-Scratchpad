from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, description
from parts.ic_ads4145 import IC_ADS4145
from parts.ic_tps7a2018 import IC_TPS7A2018
from parts.passives import (
    CAP_1U_0402,
    CAP_2U2_0402,
    CAP_10N_0402,
    CAP_10U_0603,
    CAP_100N_0402,
    FB_100R_100M_0603,
    RES_24R9_0402,
    RES_100R_0402,
)
from parts.supplies import global_
from parts.t_etc1_1_13 import T_ETC1_1_13

__doc__ = "Single-channel 14-bit 125 MSPS DDR LVDS ADC (ADS4145) slice with dedicated 1.8V analog LDO."
IF_IN = Port("Composite 6-50 MHz IF input, 50 Ohm")
CLK_P = Port("125 MHz LVDS sample clock +")
CLK_M = Port("125 MHz LVDS sample clock -")
D0_1_P = Port("D0/D1 LVDS +")
D0_1_M = Port("D0/D1 LVDS -")
D2_3_P = Port("D2/D3 LVDS +")
D2_3_M = Port("D2/D3 LVDS -")
D4_5_P = Port("D4/D5 LVDS +")
D4_5_M = Port("D4/D5 LVDS -")
D6_7_P = Port("D6/D7 LVDS +")
D6_7_M = Port("D6/D7 LVDS -")
D8_9_P = Port("D8/D9 LVDS +")
D8_9_M = Port("D8/D9 LVDS -")
D10_11_P = Port("D10/D11 LVDS +")
D10_11_M = Port("D10/D11 LVDS -")
D12_13_P = Port("D12/D13 LVDS +")
D12_13_M = Port("D12/D13 LVDS -")
DCO_P = Port("DDR bit clock +")
DCO_M = Port("DDR bit clock -")
ldo_1v8 = Junction("dedicated 1.8V LDO output for this ADC")
avdd = Junction("isolated 1.8V AVDD")
drvdd = Junction("isolated 1.8V DRVDD")
inp = Junction("ADC differential INP")
inm = Junction("ADC differential INM")
vcm = Junction("ADC VCM 0.95V bias")
C_LDO_IN = CAP_2U2_0402("local 1.8V LDO input cap")
C_LDO_OUT = CAP_2U2_0402("local 1.8V LDO output cap")
FB_AV = FB_100R_100M_0603("AVDD ferrite isolation")
C_AV1 = CAP_10U_0603("AVDD bulk")
C_AV2 = CAP_1U_0402("AVDD mid")
C_AV3 = CAP_10N_0402("AVDD HF")
FB_DR = FB_100R_100M_0603("DRVDD ferrite isolation")
C_DR1 = CAP_10U_0603("DRVDD bulk")
C_DR2 = CAP_100N_0402("DRVDD HF")
R_CLK = RES_100R_0402("100R LVDS clock termination")
C_VCM = CAP_100N_0402("VCM bypass")
C_CKP = CAP_100N_0402("sample clock coupling +")
C_CKM = CAP_100N_0402("sample clock coupling -")
R_CMP = RES_24R9_0402("common mode to INP, half of the 50R termination")
R_CMM = RES_24R9_0402("common mode to INM, half of the 50R termination")
R_T0 = RES_100R_0402("100R across D0_1, at the Zynq")
R_T1 = RES_100R_0402("100R across D2_3, at the Zynq")
R_T2 = RES_100R_0402("100R across D4_5, at the Zynq")
R_T3 = RES_100R_0402("100R across D6_7, at the Zynq")
R_T4 = RES_100R_0402("100R across D8_9, at the Zynq")
R_T5 = RES_100R_0402("100R across D10_11, at the Zynq")
R_T6 = RES_100R_0402("100R across D12_13, at the Zynq")
R_T7 = RES_100R_0402("100R across DCO, at the Zynq")


@description("Dedicated TPS7A2018 1.8V 300mA LDO for this ADC")
class U_LDO(IC_TPS7A2018):
    IN = global_.V3V3.pinout("IN", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    EN = global_.V3V3.pinout("EN", Role.PWR)
    OUT = ldo_1v8.pinout("OUT", Role.PWR)
    NC = global_.NC


@description("1:1 IF balun to differential ADC input")
class T_IN(T_ETC1_1_13):
    PRI_DOT = IF_IN
    PRI = global_.GND
    SEC_DOT = inp
    SEC = inm
    NC4 = global_.GND


@description(
    "ADS4145 14-bit 125 MSPS DDR LVDS ADC; RESET high: no serial port, the pins set it to two's complement DDR LVDS"
)
class U_ADC(IC_ADS4145):
    AVDD = avdd.pinout("AVDD", Role.PWR)
    DRVDD = drvdd.pinout("DRVDD", Role.PWR)
    INP = inp.pinout("INP", Role.SIGNAL)
    INM = inm.pinout("INM", Role.SIGNAL)
    VCM = vcm.pinout("VCM", Role.SIGNAL)
    RESET = ldo_1v8.pinout("RESET", Role.PWR)
    SEN = ldo_1v8.pinout("SEN", Role.PWR)
    OE = ldo_1v8.pinout("OE", Role.PWR)
    AGND = global_.GND.pinout("AGND", Role.GND)
    DRGND = global_.GND.pinout("DRGND", Role.GND)
    SCLK = global_.GND.pinout("SCLK", Role.GND)
    SDATA = global_.GND.pinout("SDATA", Role.GND)
    DFS = global_.GND.pinout("DFS", Role.GND)
    RESERVED = global_.GND.pinout("RESERVED", Role.GND)
    D0_1_P = D0_1_P.pinout("D0_1_P", Role.SIGNAL)
    D0_1_M = D0_1_M.pinout("D0_1_M", Role.SIGNAL)
    D2_3_P = D2_3_P.pinout("D2_3_P", Role.SIGNAL)
    D2_3_M = D2_3_M.pinout("D2_3_M", Role.SIGNAL)
    D4_5_P = D4_5_P.pinout("D4_5_P", Role.SIGNAL)
    D4_5_M = D4_5_M.pinout("D4_5_M", Role.SIGNAL)
    D6_7_P = D6_7_P.pinout("D6_7_P", Role.SIGNAL)
    D6_7_M = D6_7_M.pinout("D6_7_M", Role.SIGNAL)
    D8_9_P = D8_9_P.pinout("D8_9_P", Role.SIGNAL)
    D8_9_M = D8_9_M.pinout("D8_9_M", Role.SIGNAL)
    D10_11_P = D10_11_P.pinout("D10_11_P", Role.SIGNAL)
    D10_11_M = D10_11_M.pinout("D10_11_M", Role.SIGNAL)
    D12_13_P = D12_13_P.pinout("D12_13_P", Role.SIGNAL)
    D12_13_M = D12_13_M.pinout("D12_13_M", Role.SIGNAL)
    CLKOUTP = DCO_P.pinout("CLKOUTP", Role.SIGNAL)
    CLKOUTM = DCO_M.pinout("CLKOUTM", Role.SIGNAL)
    OVR_SDOUT = global_.NC
    NC = global_.NC


ldo_in_c = Chain("V3V3 - C - GND", global_.V3V3 - C_LDO_IN - global_.GND)
ldo_out_c = Chain("ldo_1v8 - C - GND", ldo_1v8 - C_LDO_OUT - global_.GND)
avdd_fb = Chain("ldo_1v8 - FB - avdd", ldo_1v8 - FB_AV - avdd)
avdd_c1 = Chain("avdd bulk", avdd - C_AV1 - global_.GND)
avdd_c2 = Chain("avdd mid", avdd - C_AV2 - global_.GND)
avdd_c3 = Chain("avdd HF", avdd - C_AV3 - global_.GND)
drvdd_fb = Chain("V1V8 - FB - drvdd", global_.V1V8 - FB_DR - drvdd)
drvdd_c1 = Chain("drvdd bulk", drvdd - C_DR1 - global_.GND)
drvdd_c2 = Chain("drvdd HF", drvdd - C_DR2 - global_.GND)
clk_term = Chain("CLK_P - 100R - CLK_M", CLK_P - R_CLK - CLK_M)
vcm_dec = Chain("vcm bypass", vcm - C_VCM - global_.GND)
bias_p = Chain("common mode to INP", vcm - R_CMP - inp)
bias_m = Chain("common mode to INM", vcm - R_CMM - inm)
clk_p = Chain("sample clock +", CLK_P - C_CKP - U_ADC.CLKP.pinout("CLKP", Role.SIGNAL))
clk_m = Chain("sample clock -", CLK_M - C_CKM - U_ADC.CLKM.pinout("CLKM", Role.SIGNAL))
term_0 = Chain("100R across D0_1, at the Zynq", D0_1_P - R_T0 - D0_1_M)
term_1 = Chain("100R across D2_3, at the Zynq", D2_3_P - R_T1 - D2_3_M)
term_2 = Chain("100R across D4_5, at the Zynq", D4_5_P - R_T2 - D4_5_M)
term_3 = Chain("100R across D6_7, at the Zynq", D6_7_P - R_T3 - D6_7_M)
term_4 = Chain("100R across D8_9, at the Zynq", D8_9_P - R_T4 - D8_9_M)
term_5 = Chain("100R across D10_11, at the Zynq", D10_11_P - R_T5 - D10_11_M)
term_6 = Chain("100R across D12_13, at the Zynq", D12_13_P - R_T6 - D12_13_M)
term_7 = Chain("100R across DCO, at the Zynq", DCO_P - R_T7 - DCO_M)
adc_grp = Macro(
    U_LDO,
    T_IN,
    U_ADC,
    C_LDO_IN,
    C_LDO_OUT,
    FB_AV,
    C_AV1,
    C_AV2,
    C_AV3,
    FB_DR,
    C_DR1,
    C_DR2,
    R_CLK,
    C_VCM,
    C_CKP,
    C_CKM,
    R_CMP,
    R_CMM,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.UHF),
    cluster="Converter",
)
lvds_term = Macro(
    R_T0,
    R_T1,
    R_T2,
    R_T3,
    R_T4,
    R_T5,
    R_T6,
    R_T7,
    domain=Domain.DIGITAL,
    cluster="Digital",
)
