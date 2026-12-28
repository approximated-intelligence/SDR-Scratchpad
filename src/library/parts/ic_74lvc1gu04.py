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


@description("74LVC1GU04 unbuffered inverter")
class IC_74LVC1GU04(
    Part,
    value="SN74LVC1GU04DBVR",
    footprint="Package_TO_SOT_SMD:SOT-23-5",
    lcsc="C81934",
    underside=Underside.CLOSED,
):
    NC = Pin(1, no_connect)
    A = Pin(2, input)
    GND = Pin(3, power_in)
    Y = Pin(4, output)
    VCC = Pin(5, power_in)
