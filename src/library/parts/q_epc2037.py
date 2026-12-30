from netlist_lang import KicadPart, Underside, description


@description("EPC2037")
class Q_EPC2037(
    KicadPart,
    value="EPC2037",
    footprint="Custom:EPC2037_BGA4_0.9x0.9mm_P0.45mm",
    lcsc="C5362207",
    underside=Underside.CLOSED,
    kicad_lib="Transistor_FET",
    kicad_symbol="EPC2037",
):
    pass
