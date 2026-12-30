from netlist_lang import KicadPart, Underside, description


@description("MMBT3906 PNP")
class Q_MMBT3906(
    KicadPart,
    value="MMBT3906",
    footprint="Package_TO_SOT_SMD:SOT-23",
    lcsc="C2143",
    underside=Underside.CLOSED,
    kicad_lib="Transistor_BJT",
    kicad_symbol="MMBT3906",
):
    pass
