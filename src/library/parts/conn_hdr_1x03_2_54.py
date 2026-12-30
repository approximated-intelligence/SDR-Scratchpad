from netlist_lang import KicadPart, Underside, description


@description("Debug UART 1x3 2.54mm header")
class CONN_HDR_1X03_2_54(
    KicadPart,
    value="Debug UART 1x3 2.54mm header",
    footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
    lcsc="C49257",
    category="HEADER",
    underside=Underside.CLOSED,
    kicad_lib="Connector_Generic",
    kicad_symbol="Conn_01x03",
):
    pass
