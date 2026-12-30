from netlist_lang import KicadPart, Underside, description


@description("2x3 2.54mm header")
class CONN_HDR_2X03_2_54(
    KicadPart,
    value="2x3 2.54mm header",
    footprint="Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical",
    lcsc="C65114",
    category="HEADER",
    underside=Underside.CLOSED,
    kicad_lib="Connector_Generic",
    kicad_symbol="Conn_02x03_Odd_Even",
):
    pass
