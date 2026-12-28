from netlist_lang import (
    Part,
    Pin,
    Underside,
    description,
    input,
    no_connect,
    output,
    power_in,
)


@description("74LVC1G17 Schmitt-trigger buffer")
class IC_74LVC1G17(
    Part,
    value="SN74LVC1G17DBVR",
    footprint="Package_TO_SOT_SMD:SOT-23-5",
    lcsc="C7836",
    underside=Underside.CLOSED,
):
    NC = Pin(1, no_connect)
    A = Pin(2, input)
    GND = Pin(3, power_in)
    Y = Pin(4, output)
    VCC = Pin(5, power_in)
