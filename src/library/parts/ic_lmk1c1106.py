from netlist_lang import Part, Pin, Underside, description, input, output, power_in


@description("LMK1C1106 1:6 LVCMOS clock buffer")
class IC_LMK1C1106(
    Part,
    value="LMK1C1106PWR",
    footprint="Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
    lcsc="C2868240",
    underside=Underside.CLOSED,
):
    CLKIN = Pin(1, input)
    OE = Pin(2, input, "1G")
    Y0 = Pin(3, output)
    GND = Pin((4, 7, 10), power_in)
    VDD = Pin((5, 8, 12), power_in)
    Y4 = Pin(6, output)
    Y5 = Pin(9, output)
    Y2 = Pin(11, output)
    Y3 = Pin(13, output)
    Y1 = Pin(14, output)
