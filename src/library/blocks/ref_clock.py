from blocks import ldo_3v3, lo_synth
from netlist_lang import (
    Chain,
    Domain,
    Junction,
    Macro,
    Port,
    Role,
    Rule,
    SubBlock,
    description,
)
from parts.ic_lmk1c1106 import IC_LMK1C1106
from parts.ic_lmk1d1204 import IC_LMK1D1204
from parts.osc_tcxo_50m_2016 import OSC_TCXO_50M_2016
from parts.passives import (
    CAP_10N_0402,
    CAP_100N_0402,
    RES_0R_0402_DNP,
    RES_33R_0402,
    RES_49R9_0402,
)
from parts.supplies import global_

__doc__ = "50 MHz TCXO + 1:6 LVCMOS reference buffer + sample-clock PLL, 125 MHz for the ADS4145, at most 80 MHz for the AD9251-80, + 1:4 (<100 fs) LVDS ADC clock buffer."
LO1_REF = Port("50 MHz reference to synthesizer 1")
LO2_REF = Port("50 MHz reference to synthesizer 2")
LO3_REF = Port("50 MHz reference to synthesizer 3")
LO4_REF = Port("50 MHz reference to synthesizer 4")
PS_CLK = Port("50 MHz for the processor")
ADC1_CLK_P = Port("LVDS sample clock ADC1 +")
ADC1_CLK_M = Port("LVDS sample clock ADC1 -")
ADC2_CLK_P = Port("LVDS sample clock ADC2 +")
ADC2_CLK_M = Port("LVDS sample clock ADC2 -")
ADC3_CLK_P = Port("LVDS sample clock ADC3 +")
ADC3_CLK_M = Port("LVDS sample clock ADC3 -")
ADC4_CLK_P = Port("LVDS sample clock ADC4 +")
ADC4_CLK_M = Port("LVDS sample clock ADC4 -")
R8 = RES_49R9_0402("IN0_P bias and termination")
R9 = RES_49R9_0402("IN0_N bias")
R10 = RES_0R_0402_DNP("converter 1 straight from the buffer, 100R instead")
R11 = RES_0R_0402_DNP("converter 2 straight from the buffer, 100R instead")
R12 = RES_0R_0402_DNP("converter 1 clocked single-ended")
R13 = RES_0R_0402_DNP("converter 2 clocked single-ended")
CLK_PLL_SCK = Port("CLK PLL SCK")
CLK_PLL_SDI = Port("CLK PLL SDI")
CLK_PLL_LE = Port("CLK PLL LE")
CLK_PLL_LOCK = Port("CLK PLL LOCK")
vdd_clk = Junction("3.3 V from the local LDO")
tcxo_out = Junction("TCXO output")
buf_in = Junction("buffer input")
pll_ref = Junction("50 MHz to the sample clock PLL")
clk_125m_se = Junction("single-ended PLL output")
clk_125m_n = Junction("AC-grounded complementary LVDS buffer input")
vac_ref = Junction("LMK1D1204 bias reference")
C1 = CAP_100N_0402("vdd_clk decoupling")
C2 = CAP_100N_0402("vdd_clk decoupling")
C3 = CAP_100N_0402("vdd_clk decoupling")
C4 = CAP_10N_0402("LMK1D1204 VAC_REF bypass")
C5 = CAP_100N_0402("LMK1D1204 IN0_N AC ground")
R1 = RES_33R_0402("tcxo_out - R1 33R - buf_in")
R2 = RES_33R_0402("U1.Y0 - R2 33R - LO1_REF")
R3 = RES_33R_0402("U1.Y1 - R3 33R - LO2_REF")
R4 = RES_33R_0402("U1.Y2 - R4 33R - pll_ref")
R5 = RES_33R_0402("U1.Y3 - R5 33R - LO3_REF")
R6 = RES_33R_0402("U1.Y4 - R6 33R - PS_CLK")
R7 = RES_33R_0402("U1.Y5 - R7 33R - LO4_REF")


@description("clock supply")
class ldo(SubBlock, block=ldo_3v3):
    OUT = vdd_clk


@description("50 MHz TCXO, CMOS, 3.3 V, 2.5 ppm")
class X1(OSC_TCXO_50M_2016):
    EN = vdd_clk
    GND = global_.GND
    OUT = tcxo_out
    VDD = vdd_clk


@description("LMK1C1106 1:6 LVCMOS clock buffer")
class U1(IC_LMK1C1106):
    CLKIN = buf_in.pinout("CLKIN", Role.SIGNAL)
    OE = vdd_clk.pinout("1G", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    VDD = vdd_clk.pinout("VDD", Role.PWR)


@description("ADC sample clock synthesizer")
class clk_pll(SubBlock, block=lo_synth):
    REF = pll_ref
    SCK = CLK_PLL_SCK
    SDI = CLK_PLL_SDI
    LE = CLK_PLL_LE
    LOCK = CLK_PLL_LOCK
    OUT = clk_125m_se


@description("LMK1D1204 1:4 <100 fs LVDS ADC clock buffer")
class U2(IC_LMK1D1204):
    VDD = vdd_clk.pinout("VDD", Role.PWR)
    IN_SEL = global_.GND.pinout("IN_SEL", Role.GND)
    VAC_REF = vac_ref.pinout("VAC_REF0", Role.SIGNAL)
    IN0_P = clk_125m_se.pinout("IN0_P", Role.SIGNAL)
    IN0_N = clk_125m_n.pinout("IN0_N", Role.SIGNAL)
    IN1_P = global_.NC
    IN1_N = global_.NC
    OUT0_P = ADC1_CLK_P.pinout("OUT0_P", Role.SIGNAL)
    OUT0_N = ADC1_CLK_M.pinout("OUT0_N", Role.SIGNAL)
    OUT1_P = ADC2_CLK_P.pinout("OUT1_P", Role.SIGNAL)
    OUT1_N = ADC2_CLK_M.pinout("OUT1_N", Role.SIGNAL)
    OUT2_P = ADC3_CLK_P.pinout("OUT2_P", Role.SIGNAL)
    OUT2_N = ADC3_CLK_M.pinout("OUT2_N", Role.SIGNAL)
    OUT3_P = ADC4_CLK_P.pinout("OUT3_P", Role.SIGNAL)
    OUT3_N = ADC4_CLK_M.pinout("OUT3_N", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)


bias_p = Chain("IN0_P bias and termination", vac_ref - R8 - clk_125m_se)
bias_n = Chain("IN0_N bias", vac_ref - R9 - clk_125m_n)
direct_1 = Chain("50 MHz without PLL and LVDS buffer", pll_ref - R10 - ADC1_CLK_P)
direct_2 = Chain("50 MHz without PLL and LVDS buffer", pll_ref - R11 - ADC2_CLK_P)
direct_1_m = Chain("50 MHz without PLL and LVDS buffer", ADC1_CLK_M - R12 - global_.GND)
direct_2_m = Chain("50 MHz without PLL and LVDS buffer", ADC2_CLK_M - R13 - global_.GND)
c_dec1 = Chain("vdd_clk decoupling", vdd_clk - C1 - global_.GND)
c_dec2 = Chain("vdd_clk decoupling", vdd_clk - C2 - global_.GND)
c_dec3 = Chain("vdd_clk decoupling", vdd_clk - C3 - global_.GND)
c_vref = Chain("VAC_REF bypass", vac_ref - C4 - global_.GND)
c_in0n = Chain("IN0_N AC ground", clk_125m_n - C5 - global_.GND)
ch_tcxo = Chain("tcxo_out - R1 33R - buf_in", tcxo_out - R1 - buf_in)
ch_y0 = Chain(
    "U1.Y0 - R2 33R - LO1_REF", U1.Y0.pinout("Y0", Role.SIGNAL) - R2 - LO1_REF
)
ch_y1 = Chain(
    "U1.Y1 - R3 33R - LO2_REF", U1.Y1.pinout("Y1", Role.SIGNAL) - R3 - LO2_REF
)
ch_y2 = Chain(
    "U1.Y2 - R4 33R - pll_ref", U1.Y2.pinout("Y2", Role.SIGNAL) - R4 - pll_ref
)
ch_y3 = Chain(
    "U1.Y3 - R5 33R - LO3_REF", U1.Y3.pinout("Y3", Role.SIGNAL) - R5 - LO3_REF
)
ch_y4 = Chain("U1.Y4 - R6 33R - PS_CLK", U1.Y4.pinout("Y4", Role.SIGNAL) - R6 - PS_CLK)
ch_y5 = Chain(
    "U1.Y5 - R7 33R - LO4_REF", U1.Y5.pinout("Y5", Role.SIGNAL) - R7 - LO4_REF
)
ref_clock_grp = Macro(
    C1,
    C2,
    C3,
    C4,
    C5,
    R1,
    R2,
    R3,
    R4,
    R5,
    R6,
    R7,
    R8,
    R9,
    X1,
    U1,
    U2,
    ldo,
    clk_pll,
    R10,
    R11,
    R12,
    R13,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="Clocks",
)
place_clock = Rule(applies_to=(ref_clock_grp,), attracted_to="CENTER")
