from netlist_lang import Part, Pin, Underside, description, passive


@description("2x3 2.54mm header")
class CONN_HDR_2X03_2_54(
    Part,
    value="2x3 2.54mm header",
    footprint="Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical",
    lcsc="C65114",
    category="HEADER",
    underside=Underside.CLOSED,
):
    P1 = Pin(1, passive, "1")
    P2 = Pin(2, passive, "2")
    P3 = Pin(3, passive, "3")
    P4 = Pin(4, passive, "4")
    P5 = Pin(5, passive, "5")
    P6 = Pin(6, passive, "6")
