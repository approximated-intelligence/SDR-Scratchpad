from netlist_lang import Part, Pin, Underside, annotate, description, passive, power_in


@description("SPF5043Z low-noise amplifier")
@annotate(
    "Lead 2 is wider than the others. Footprint: SOT-343_SC-70-4 with a wider pad 2"
)
class IC_SPF5043Z(
    Part,
    value="SPF5043Z",
    footprint="Custom:SOT-343_Wide_Lead_2",
    lcsc="C470902",
    underside=Underside.CLOSED,
):
    RF_OUT = Pin(1, passive, "RF Out")
    GND = Pin((2, 4), power_in)
    RF_IN = Pin(3, passive, "RF In")
