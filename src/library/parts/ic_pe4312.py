from netlist_lang import Part, Pin, Underside, description, input, passive, power_in


@description("PE4312 6-bit step attenuator, 0.5 dB, 31.5 dB")
class IC_PE4312(
    Part,
    value="PE4312C-Z",
    footprint="Package_DFN_QFN:TQFN-20-1EP_4x4mm_P0.5mm_EP2.1x2.1mm",
    lcsc="C500480",
    underside=Underside.CLOSED,
):
    C16 = Pin(1, input)
    RF1 = Pin(2, passive)
    DATA = Pin(3, input, "Data")
    CLOCK = Pin(4, input, "Clock")
    LE = Pin(5, input)
    VDD = Pin((6, 9), power_in)
    PUP1 = Pin(7, input)
    PUP2 = Pin(8, input)
    GND = Pin((10, 11, 18), power_in)
    VSS_EXT = Pin(12, passive, "VSS_EXT/GND")
    P_S = Pin(13, input, "P/S")
    RF2 = Pin(14, passive)
    C8 = Pin(15, input)
    C4 = Pin(16, input)
    C2 = Pin(17, input)
    C1 = Pin(19, input)
    C0_5 = Pin(20, input, "C0.5")
    EP = Pin(21, power_in)
