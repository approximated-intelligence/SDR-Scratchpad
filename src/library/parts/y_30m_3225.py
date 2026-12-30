from netlist_lang import KicadPart, Underside, description


@description("30 MHz crystal, 20 pF")
class Y_30M_3225(
    KicadPart,
    value="30MHz",
    footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    lcsc="C29538",
    underside=Underside.CLOSED,
    kicad_lib="Device",
    kicad_symbol="Crystal_GND24",
):
    pass
