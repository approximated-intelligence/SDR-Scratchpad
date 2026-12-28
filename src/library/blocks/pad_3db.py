from netlist_lang import Chain, Port
from parts.passives import RES_18R_0402, RES_301R_0402
from parts.supplies import global_

__doc__ = "3 dB pi attenuator, 50 Ohm."
IN = Port("input")
OUT = Port("output")
R1 = RES_18R_0402("IN - R1 18R - OUT")
R2 = RES_301R_0402("IN - R2 301R - GND")
R3 = RES_301R_0402("OUT - R3 301R - GND")
in_r1_18r_out = Chain("IN - R1 18R - OUT", IN - R1 - OUT)
in_r2_301r_gnd = Chain("IN - R2 301R - GND", IN - R2 - global_.GND)
out_r3_301r_gnd = Chain("OUT - R3 301R - GND", OUT - R3 - global_.GND)
