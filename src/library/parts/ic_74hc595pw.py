from netlist_lang import KicadPart, Underside, description


@description("74HC595 shift register with output latch")
class IC_74HC595PW(
    KicadPart,
    value="74HC595PW",
    footprint="Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
    lcsc="C5948",
    underside=Underside.CLOSED,
    kicad_lib="74xx",
    kicad_symbol="74HC595",
):
    pass
