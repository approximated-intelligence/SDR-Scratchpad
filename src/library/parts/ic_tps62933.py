from netlist_lang import (
    Part,
    Pin,
    Underside,
    description,
    input,
    output,
    passive,
    power_in,
)


@description("TPS62933 3 A buck, 3.8-30 V input, 0.8 V reference")
class IC_TPS62933(
    Part,
    value="TPS62933DRLR",
    footprint="Package_TO_SOT_SMD:SOT-583-8",
    lcsc="C3200405",
    underside=Underside.CLOSED,
):
    RT = Pin(1, passive)
    EN = Pin(2, passive)
    VIN = Pin(3, power_in)
    GND = Pin(4, power_in)
    SW = Pin(5, output)
    BST = Pin(6, passive)
    SS = Pin(7, passive)
    FB = Pin(8, input)
