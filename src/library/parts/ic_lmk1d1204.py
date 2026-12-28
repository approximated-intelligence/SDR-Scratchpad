from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    description,
    input,
    no_connect,
    output,
    passive,
    power_in,
)


@description("1:4 ultra-low-jitter (<100 fs) LVDS clock buffer")
@annotate("LMK1D1204PWR")
class IC_LMK1D1204(
    Part,
    value="LMK1D1204PWR",
    footprint="Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
    lcsc="C5148735",
    underside=Underside.CLOSED,
):
    VDD = Pin((1, 8), power_in)
    IN0_P = Pin(2, input)
    IN0_N = Pin(3, input)
    IN_SEL = Pin(4, input)
    VAC_REF = Pin(5, passive)
    IN1_P = Pin(6, input)
    IN1_N = Pin(7, input)
    OUT3_N = Pin(9, no_connect)
    OUT3_P = Pin(10, no_connect)
    OUT2_N = Pin(11, output)
    OUT2_P = Pin(12, output)
    OUT1_N = Pin(13, output)
    OUT1_P = Pin(14, output)
    OUT0_N = Pin(15, output)
    OUT0_P = Pin(16, output)
