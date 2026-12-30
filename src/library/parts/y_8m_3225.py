from netlist_lang import KicadPart, Underside, description


@description("8 MHz crystal, 12 pF")
class Y_8M_3225(
    KicadPart,
    value="8MHz",
    footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    lcsc="C57131",
    underside=Underside.CLOSED,
    kicad_lib="Device",
    kicad_symbol="Crystal_GND24",
):
    pass
