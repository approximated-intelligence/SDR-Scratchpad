from netlist_lang import KicadPart, Underside, description


@description("OLED I2C 1x4 2.54mm header")
class CONN_HDR_1X04_2_54(
    KicadPart,
    value="OLED I2C 1x4 2.54mm header",
    footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    lcsc="C2691448",
    category="HEADER",
    underside=Underside.CLOSED,
    kicad_lib="Connector_Generic",
    kicad_symbol="Conn_01x04",
):
    pass
