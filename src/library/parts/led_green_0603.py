from netlist_lang import Part, Pin, Underside, description, passive


@description("green LED 0603")
class LED_GREEN_0603(
    Part,
    value="green",
    footprint="LED_SMD:LED_0603_1608Metric",
    lcsc="C72043",
    underside=Underside.CLOSED,
):
    K = Pin(1, passive)
    A = Pin(2, passive)
