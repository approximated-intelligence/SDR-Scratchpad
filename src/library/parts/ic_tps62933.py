from netlist_lang import KicadPart, Underside, description


@description("TPS62933 3 A buck, 3.8-30 V input, 0.8 V reference")
class IC_TPS62933(
    KicadPart,
    value="TPS62933DRLR",
    footprint="Package_TO_SOT_SMD:SOT-583-8",
    lcsc="C3200405",
    underside=Underside.CLOSED,
    kicad_lib="Regulator_Switching",
    kicad_symbol="TPS62933",
):
    pass
