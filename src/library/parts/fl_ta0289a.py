from netlist_lang import Part, Pin, Underside, description, passive, power_in


@description("TA0289A SAW filter 159.0 MHz, 8.2 MHz wide")
class FL_TA0289A(
    Part,
    value="TA0289A",
    footprint="Custom:SAW_TA0289A_7050_10P",
    lcsc="C6714934",
    underside=Underside.CLOSED,
):
    OUT = Pin(2, passive, "Output")
    IN = Pin(7, passive, "Input")
    GND = Pin((1, 3, 4, 5, 6, 8, 9, 10), power_in)
