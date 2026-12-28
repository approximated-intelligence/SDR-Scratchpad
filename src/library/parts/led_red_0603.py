from netlist_lang import Part, Pin, Underside, description, passive


@description("red LED 0603")
class LED_RED_0603(
    Part,
    value="red",
    footprint="LED_SMD:LED_0603_1608Metric",
    lcsc="C2286",
    underside=Underside.CLOSED,
):
    K = Pin(1, passive)
    A = Pin(2, passive)
