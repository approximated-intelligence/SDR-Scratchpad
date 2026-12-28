from netlist_lang import Part, Pin, Underside, description, passive


@description("30 MHz crystal, 20 pF")
class Y_30M_3225(
    Part,
    value="30MHz",
    footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    lcsc="C29538",
    underside=Underside.CLOSED,
):
    X1 = Pin(1, passive)
    GND = Pin((2, 4), passive)
    X2 = Pin(3, passive)
