from netlist_lang import (
    Part,
    Pin,
    Underside,
    bidirectional,
    description,
    input,
    power_in,
)


@description("74LVC2G66DP dual analog switch, on when E is high")
class IC_74LVC2G66DP(
    Part,
    value="74LVC2G66DP",
    footprint="Package_SO:SSOP-8_2.95x2.8mm_P0.65mm",
    lcsc="C282354",
    underside=Underside.OPEN,
):
    P1Y = Pin(1, bidirectional, "1Y")
    P1Z = Pin(2, bidirectional, "1Z")
    P2E = Pin(3, input, "2E")
    GND = Pin(4, power_in)
    P2Y = Pin(5, bidirectional, "2Y")
    P2Z = Pin(6, bidirectional, "2Z")
    P1E = Pin(7, input, "1E")
    VCC = Pin(8, power_in)
