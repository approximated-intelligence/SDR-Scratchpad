from netlist_lang import KicadPart, Underside, description


@description("Red 0805")
class LED_RED_0805(
    KicadPart,
    value="Red 0805",
    footprint="LED_SMD:LED_0805_2012Metric",
    lcsc="C84256",
    spice_model="D_LED",
    underside=Underside.CLOSED,
    kicad_lib="Device",
    kicad_symbol="LED",
):
    pass
