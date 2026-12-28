from netlist_lang import (
    Part,
    Pin,
    Underside,
    bidirectional,
    description,
    input,
    power_in,
)


@description("W25Q128JV 16 MB serial flash")
class IC_W25Q128JVS(
    Part,
    value="W25Q128JVSIQ",
    footprint="Package_SO:SOIC-8_5.3x5.3mm_P1.27mm",
    lcsc="C97521",
    underside=Underside.CLOSED,
):
    CS_N = Pin(1, input, "/CS")
    DO = Pin(2, bidirectional, "DO/IO1")
    IO2 = Pin(3, bidirectional, "/WP/IO2")
    GND = Pin(4, power_in)
    DI = Pin(5, bidirectional, "DI/IO0")
    CLK = Pin(6, input)
    IO3 = Pin(7, bidirectional, "/HOLD/IO3")
    VCC = Pin(8, power_in)
