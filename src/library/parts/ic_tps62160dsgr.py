# TPS62160 3-17 V step-down, adjustable 0.9-6 V, VFB 0.8 V. Checked against SLVSAM2E: DSG 1 PGND, 2 VIN, 3 EN, 4 AGND,
# 5 FB, 6 VOS, 7 SW, 8 PG (open drain), exposed pad 0.9 x 1.6 mm to AGND (package DSG0008A).

from netlist_lang import KicadPart, Underside, description


@description("TPS62160DSGR")
class IC_TPS62160DSGR(
    KicadPart,
    value="TPS62160DSGR",
    footprint="Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_ThermalVias",
    lcsc="C324077",
    underside=Underside.CLOSED,
    kicad_lib="Regulator_Switching",
    kicad_symbol="TPS62160DSG",
):
    pass
