# LP2985-50 5 V 150 mA LDO, 2.2-16 V in. Checked against SLVS522O: DBV 1 VIN, 2 GND, 3 ON/OFF (active-low shutdown,
# tie to VIN), 4 BYPASS (10 nF), 5 VOUT.

from netlist_lang import KicadPart, Underside, description


@description("LP2985-50DBVR")
class IC_LP2985_50DBVR(
    KicadPart,
    value="LP2985-50DBVR",
    footprint="Package_TO_SOT_SMD:SOT-23-5",
    lcsc="C74511",
    underside=Underside.CLOSED,
    kicad_lib="Regulator_Linear",
    kicad_symbol="LP2985-5.0",
):
    pass
