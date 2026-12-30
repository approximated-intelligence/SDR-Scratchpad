from netlist_lang import KicadPart, Underside, description


@description("red LED 0603")
class LED_RED_0603(
    KicadPart,
    value="red",
    footprint="LED_SMD:LED_0603_1608Metric",
    lcsc="C2286",
    underside=Underside.CLOSED,
    kicad_lib="Device",
    kicad_symbol="LED",
):
    pass
