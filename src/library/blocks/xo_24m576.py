from netlist_lang import Chain, Domain, Junction, Macro, Port, Rule, description
from parts.osc_xo_24m576_3225 import OSC_XO_24M576_3225
from parts.passives import CAP_100N_0402, RES_33R_0402
from parts.supplies import global_

__doc__ = "24.576 MHz oscillator for the FPGA: 512 times 48 kHz, CMOS output, no buffer needed."
CLK = Port("24.576 MHz, 3.1 V logic")
xo_out = Junction("oscillator output")
C1 = CAP_100N_0402("X1 decoupling")
R1 = RES_33R_0402("xo_out - R1 33R - CLK")


@description("24.576 MHz oscillator")
class X1(OSC_XO_24M576_3225):
    EN = global_.RAIL
    GND = global_.GND
    OUT = xo_out
    VDD = global_.RAIL


xo_decoupling = Chain("X1 decoupling", X1.VDD - C1 - X1.GND)
xo_damping = Chain("xo_out - R1 33R - CLK", xo_out - R1 - CLK)
xo_grp = Macro(
    X1, C1, R1, domain=Domain.DIGITAL, emit=(Domain.DIGITAL,), cluster="MCU_BLE"
)
place_xo_parts = Rule(applies_to=(C1, R1), max_mm={X1: 4.0})
