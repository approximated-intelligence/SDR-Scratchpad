from netlist_lang import KicadPart, Underside, description


@description("PESD24VF1BL bidirectional ESD diode, 24V 0.3pF")
class D_PESD24VF1BL(
    KicadPart,
    value="PESD24VF1BL",
    footprint="Diode_SMD:D_SOD-882",
    lcsc="C2443373",
    underside=Underside.CLOSED,
    kicad_lib="Device",
    kicad_symbol="D_TVS",
):
    pass
