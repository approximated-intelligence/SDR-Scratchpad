from netlist_lang import KicadPart, Underside, description


@description("2N7002")
class Q_2N7002(
    KicadPart,
    value="2N7002",
    footprint="Package_TO_SOT_SMD:SOT-23",
    lcsc="C8545",
    underside=Underside.CLOSED,
    kicad_lib="Transistor_FET",
    kicad_symbol="2N7002",
):
    pass
