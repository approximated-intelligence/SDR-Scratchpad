from netlist_lang import Chain, Port, Rule, description
from parts.conn_ufl import CONN_UFL
from parts.d_pin_bap51_02 import D_PIN_BAP51_02
from parts.passives import D_ESD_0402, RES_10K_0402
from parts.supplies import global_

__doc__ = "Antenna connector with ESD clamp. The limiter diodes D2 and D3 are not fitted: diodes at the antenna mix strong signals with each other, and the amplifier behind the attenuator survives +25 dBm."
OUT = Port("antenna signal")
D1 = D_ESD_0402("ESD clamp")
R1 = RES_10K_0402("static bleed")


@description("U.FL-R-SMT-1")
class J1(CONN_UFL):
    SIG = OUT
    GND = global_.GND


@description("PIN diode, limiter position")
class D2(D_PIN_BAP51_02):
    A = OUT
    K = global_.GND


@description("PIN diode, limiter position")
class D3(D_PIN_BAP51_02):
    A = global_.GND
    K = OUT


esd_clamp = Chain("ESD clamp", OUT - D1 - global_.GND)
static_bleed = Chain("static bleed", OUT - R1 - global_.GND)
place_ant = Rule(applies_to=(J1,), edge="W")
