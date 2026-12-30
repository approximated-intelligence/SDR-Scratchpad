from netlist_lang import KicadPart, Underside, description


@description("IRLML6344")
class Q_IRLML6344(
    KicadPart,
    value="IRLML6344",
    footprint="Package_TO_SOT_SMD:SOT-23",
    lcsc="C53550",
    underside=Underside.CLOSED,
    kicad_lib="Transistor_FET",
    kicad_symbol="Q_NMOS_GSD",
):
    pass
