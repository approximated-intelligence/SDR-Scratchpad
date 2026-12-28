from netlist_lang import Part, Pin, Underside, description, input, power_in, tri_state


@description("74LVC244A 8-bit buffer")
class IC_74LVC244APW(
    Part,
    value="74LVC244APW",
    footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
    lcsc="C6079",
    underside=Underside.CLOSED,
):
    OE1_N = Pin(1, input, "1OE")
    A1_0 = Pin(2, input, "1A0")
    A1_1 = Pin(4, input, "1A1")
    A1_2 = Pin(6, input, "1A2")
    A1_3 = Pin(8, input, "1A3")
    Y1_0 = Pin(18, tri_state, "1Y0")
    Y1_1 = Pin(16, tri_state, "1Y1")
    Y1_2 = Pin(14, tri_state, "1Y2")
    Y1_3 = Pin(12, tri_state, "1Y3")
    A2_0 = Pin(17, input, "2A0")
    A2_1 = Pin(15, input, "2A1")
    A2_2 = Pin(13, input, "2A2")
    A2_3 = Pin(11, input, "2A3")
    Y2_0 = Pin(3, tri_state, "2Y0")
    Y2_1 = Pin(5, tri_state, "2Y1")
    Y2_2 = Pin(7, tri_state, "2Y2")
    Y2_3 = Pin(9, tri_state, "2Y3")
    OE2_N = Pin(19, input, "2OE")
    GND = Pin(10, power_in)
    VCC = Pin(20, power_in)
