from netlist_lang import Part, Pin, Underside, description, passive


@description("ETC1-1-13 1:1 balun 4.5-3000 MHz")
class T_ETC1_1_13(
    Part,
    value="ETC1-1-13TR",
    footprint="Custom:MACOM_ETC1_5P",
    lcsc="C2834808",
    underside=Underside.CLOSED,
):
    PRI_DOT = Pin(1, passive, "1")
    PRI = Pin(2, passive, "2")
    SEC = Pin(3, passive, "3")
    NC4 = Pin(4, passive, "4")
    SEC_DOT = Pin(5, passive, "5")
