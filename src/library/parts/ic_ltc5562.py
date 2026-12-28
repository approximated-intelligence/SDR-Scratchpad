from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    description,
    input,
    passive,
    power_in,
)


@description("LTC5562 active mixer, DC to 7 GHz, 3.3 V")
@annotate("About 100 pieces in stock. Compare the land pattern with the UC10 drawing")
class IC_LTC5562(
    Part,
    value="LTC5562IUC#TRMPBF",
    footprint="Package_DFN_QFN:LQFN-10-1EP_2x2mm_P0.5mm_EP0.7x0.7mm",
    lcsc="C688676",
    underside=Underside.CLOSED,
):
    LO_P = Pin(1, passive, "LO+")
    LO_N = Pin(2, passive, "LO-")
    EN = Pin(3, input)
    OUT_P = Pin(4, passive, "OUT+")
    OUT_N = Pin(5, passive, "OUT-")
    VCC = Pin(6, power_in)
    GND = Pin(7, power_in)
    IN_N = Pin(8, passive, "IN-")
    IN_P = Pin(9, passive, "IN+")
    LGND = Pin(10, passive)
    EP = Pin(11, power_in)
