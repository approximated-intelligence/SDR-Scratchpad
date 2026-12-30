from netlist_lang import KicadPart, Underside, description


@description("Encoder 6-pin 2.54mm header")
class CONN_HDR_1X06_2_54(
    KicadPart,
    value="Encoder 6-pin 2.54mm header",
    footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
    lcsc="C37208",
    category="HEADER",
    underside=Underside.CLOSED,
    kicad_lib="Connector_Generic",
    kicad_symbol="Conn_01x06",
):
    pass
