from netlist_lang import KicadPart, Underside, description


@description("Green 0805")
class LED_GREEN_0805(
    KicadPart,
    value="Green 0805",
    footprint="LED_SMD:LED_0805_2012Metric",
    lcsc="C2297",
    spice_model="D_LED",
    underside=Underside.CLOSED,
    kicad_lib="Device",
    kicad_symbol="LED",
):
    pass
