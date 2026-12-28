from netlist_lang import (
    Part,
    Pin,
    Underside,
    description,
    input,
    output,
    power_in,
    tri_state,
)


@description("74HC595 shift register with output latch")
class IC_74HC595PW(
    Part,
    value="74HC595PW",
    footprint="Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
    lcsc="C5948",
    underside=Underside.CLOSED,
):
    Q1 = Pin(1, tri_state)
    Q2 = Pin(2, tri_state)
    Q3 = Pin(3, tri_state)
    Q4 = Pin(4, tri_state)
    Q5 = Pin(5, tri_state)
    Q6 = Pin(6, tri_state)
    Q7 = Pin(7, tri_state)
    GND = Pin(8, power_in)
    Q7S = Pin(9, output)
    MR_N = Pin(10, input, "MR")
    SHCP = Pin(11, input)
    STCP = Pin(12, input)
    OE_N = Pin(13, input, "OE")
    DS = Pin(14, input)
    Q0 = Pin(15, tri_state)
    VCC = Pin(16, power_in)
