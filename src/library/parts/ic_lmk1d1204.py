from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    description,
    input,
    output,
    passive,
    power_in,
)


@description("1:4 ultra-low-jitter (<100 fs) LVDS clock buffer")
@annotate(
    "pinout from the TI LMK1D1204 datasheet, RGT package, the only one it is made in"
)
class IC_LMK1D1204(
    Part,
    value="LMK1D1204RGTT",
    footprint="Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm",
    lcsc="C3613594",
    underside=Underside.CLOSED,
):
    GND = Pin((1, 17), power_in)
    IN_SEL = Pin(2, input)
    IN1_P = Pin(3, input)
    IN1_N = Pin(4, input)
    VDD = Pin(5, power_in)
    IN0_P = Pin(6, input)
    IN0_N = Pin(7, input)
    VAC_REF = Pin(8, passive, "VAC_REF0")
    OUT0_P = Pin(9, output)
    OUT0_N = Pin(10, output)
    OUT1_P = Pin(11, output)
    OUT1_N = Pin(12, output)
    OUT2_P = Pin(13, output)
    OUT2_N = Pin(14, output)
    OUT3_P = Pin(15, output)
    OUT3_N = Pin(16, output)
