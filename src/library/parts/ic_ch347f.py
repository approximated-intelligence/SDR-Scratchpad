from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    bidirectional,
    description,
    input,
    output,
    passive,
    power_in,
)


@description("CH347F USB 2.0 to serial, SPI and JTAG")
@annotate("Compare the size of the ground pad with the WCH drawing")
class IC_CH347F(
    Part,
    value="CH347F",
    footprint="Package_DFN_QFN:QFN-28-1EP_4x4mm_P0.4mm_EP2.3x2.3mm",
    lcsc="C18221627",
    underside=Underside.CLOSED,
):
    XI = Pin(1, passive)
    XO = Pin(2, passive)
    RST_N = Pin(3, passive, "RST#")
    TXD1 = Pin(4, output)
    RXD1 = Pin(5, input)
    VIO = Pin(6, power_in)
    SCS1 = Pin(7, output)
    SRST = Pin(8, output)
    TRST = Pin(9, output)
    DTR0 = Pin(10, bidirectional)
    CTS1 = Pin(11, bidirectional)
    RTS1 = Pin(12, bidirectional)
    SCS0 = Pin(13, output)
    SCK = Pin(14, output)
    MISO = Pin(15, input)
    MOSI = Pin(16, output)
    CTS0 = Pin(17, bidirectional)
    RTS0 = Pin(18, bidirectional)
    TXD0 = Pin(19, output)
    GND = Pin(20, power_in)
    VCC = Pin(21, power_in)
    RXD0 = Pin(22, input)
    TCK = Pin(23, output)
    TDO = Pin(24, input)
    TDI = Pin(25, output)
    TMS = Pin(26, output)
    UD_N = Pin(27, passive, "UD-")
    UD_P = Pin(28, passive, "UD+")
    EP = Pin(29, power_in, "GND")
