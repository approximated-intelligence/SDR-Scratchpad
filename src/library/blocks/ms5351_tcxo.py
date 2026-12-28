from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, Rule, description
from parts.ic_ms5351m import IC_MS5351M
from parts.osc_tcxo_27m_3225 import OSC_TCXO_27M_3225
from parts.passives import (
    CAP_1U_0603,
    CAP_10N_0402,
    CAP_10U_0603,
    CAP_10U_0805,
    CAP_100N_0402,
    FB_600R_100M_0603,
    IND_10U_0603,
    RES_22R_0402,
    TP_INLINE_0_9X1_1,
)
from parts.supplies import global_

__doc__ = "MS5351M clock generator + 27 MHz TCXO (+-0.5 ppm); the PLL supply is filtered by L1, the TCXO runs from QUIET."
CLK0 = Port("LO 0 degrees, to the mixer S0")
CLK1 = Port("LO 90 degrees, to the mixer S1")
CLK2 = Port("TX clock, to the PA driver")
SCL = Port("I2C clock from the MCU")
SDA = Port("I2C data from the MCU")
pll_vdd = Junction("PLL supply after the L1 filter")
tcxo_out = Junction("TCXO output, before the coupling cap C1")
xa = Junction("PLL reference input after the coupling cap C1")
L1 = IND_10U_0603("QUIET - L1 10uH - pll_vdd - C3 100nF - GND")
C1 = CAP_100N_0402("X1.OUT - tcxo_out - C1 100nF - xa - U1.XA")
C2 = CAP_100N_0402("100nF decoupling at X1 VDD")
C3 = CAP_100N_0402("QUIET - L1 10uH - pll_vdd - C3 100nF - GND")
C4 = CAP_10U_0603("pll_vdd - C4 10uF - GND")
C5 = CAP_100N_0402("100nF decoupling at X1 VDD")
C6 = CAP_10U_0805("10uF bulk at X1 VDD")
TP1 = TP_INLINE_0_9X1_1("test point on CLK2").silkscreen("CLK2 HI-Z")
TP2 = TP_INLINE_0_9X1_1("test point on CLK0").silkscreen("LO_I HI-Z")
TP3 = TP_INLINE_0_9X1_1("test point on CLK1").silkscreen("LO_Q HI-Z")
vddo = Junction("MS5351M output-driver supply after the FB1 bead")
tcxo_vdd = Junction("TCXO supply after the R5 22R")
clk0_pin = Junction("MS5351M CLK0 pin, before the R2 damping resistor")
clk1_pin = Junction("MS5351M CLK1 pin, before the R3 damping resistor")
clk2_pin = Junction("MS5351M CLK2 pin, before the R4 damping resistor")
R2 = RES_22R_0402("clk0_pin - R2 22R - CLK0")
R3 = RES_22R_0402("clk1_pin - R3 22R - CLK1")
R4 = RES_22R_0402("clk2_pin - R4 22R - CLK2")
R5 = RES_22R_0402("QUIET - R5 22R - tcxo_vdd")
FB1 = FB_600R_100M_0603("QUIET - FB1 600R - vddo")
C7 = CAP_1U_0603("1uF at U1 VDDO")
C8 = CAP_10N_0402("10nF at U1 VDDO")


@description("MS5351M")
class U1(IC_MS5351M):
    VDD = pll_vdd.pinout("VDD", Role.PWR)
    VDDO = vddo.pinout("VDDO", Role.PWR)
    SCL = SCL.pinout("SCL", Role.SIGNAL)
    SDA = SDA.pinout("SDA", Role.SIGNAL)
    CLK2 = clk2_pin.pinout("CLK2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    CLK1 = clk1_pin.pinout("CLK1", Role.SIGNAL)
    CLK0 = clk0_pin.pinout("CLK0", Role.SIGNAL)
    XB = global_.NC


@description("27MHz TCXO +-0.5ppm 1.68-3.63V")
class X1(OSC_TCXO_27M_3225):
    GND = global_.GND
    VDD = tcxo_vdd


rail_to_gnd = Chain(
    "QUIET - L1 10uH - pll_vdd - C3 100nF - GND",
    global_.QUIET - L1 - pll_vdd - C3 - global_.GND,
)
x1_out_to_u1_xa = Chain(
    "X1.OUT - tcxo_out - C1 100nF - xa - U1.XA",
    X1.OUT - tcxo_out - C1 - xa - U1.XA.pinout("XA", Role.SIGNAL, tcxo_out),
)
x1_vdd_decoupling = Chain("100nF decoupling at X1 VDD", X1.VDD - C2 - X1.GND)
pll_vdd_to_gnd = Chain("pll_vdd - C4 10uF - GND", pll_vdd - C4 - global_.GND)
x1_vdd_decoupling_2 = Chain("100nF decoupling at X1 VDD", X1.VDD - C5 - X1.GND)
x1_vdd_bulk = Chain("10uF bulk at X1 VDD", X1.VDD - C6 - X1.GND)
clk2_probe = Chain("test point on CLK2", CLK2 - TP1.P1)
clk0_probe = Chain("test point on CLK0", CLK0 - TP2.P1)
clk1_probe = Chain("test point on CLK1", CLK1 - TP3.P1)
pll_clock = Macro(
    U1,
    X1,
    L1,
    C1,
    C2,
    C3,
    C4,
    C5,
    C6,
    TP1,
    TP2,
    TP3,
    R2,
    R3,
    R4,
    R5,
    FB1,
    C7,
    C8,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL, Domain.UHF),
    cluster="RF_Analog",
)
place_pll_clock = Rule(
    applies_to=(pll_clock,), attracted_to="N", weight=18.0, priority=3
)
pll_vdd_filter = Rule(
    type="supply_filter",
    pin=U1.VDD,
    from_rail="QUIET",
    series_prefix="L",
    decaps=(C3, C4),
    l_h=1e-05,
    c_f=1.01e-05,
    min_atten_db=35.0,
    at_hz=1500000.0,
)
clk0_damping = Chain("clk0_pin - R2 22R - CLK0", clk0_pin - R2 - CLK0)
clk1_damping = Chain("clk1_pin - R3 22R - CLK1", clk1_pin - R3 - CLK1)
clk2_damping = Chain("clk2_pin - R4 22R - CLK2", clk2_pin - R4 - CLK2)
tcxo_supply = Chain("QUIET - R5 22R - tcxo_vdd", global_.QUIET - R5 - tcxo_vdd)
vddo_supply = Chain("QUIET - FB1 600R - vddo", global_.QUIET - FB1 - vddo)
vddo_bulk = Chain("1uF at U1 VDDO", vddo - C7 - global_.GND)
vddo_decoupling = Chain("10nF at U1 VDDO", vddo - C8 - global_.GND)
place_clk_damping = Rule(applies_to=(R2, R3, R4), max_mm={U1: 3.0})
