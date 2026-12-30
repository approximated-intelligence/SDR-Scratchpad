from netlist_lang import KicadPart, Underside, description


@description("green LED 0603")
class LED_GREEN_0603(
    KicadPart,
    value="green",
    footprint="LED_SMD:LED_0603_1608Metric",
    lcsc="C72043",
    underside=Underside.CLOSED,
    kicad_lib="Device",
    kicad_symbol="LED",
):
    pass
