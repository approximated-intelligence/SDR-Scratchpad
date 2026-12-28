from netlist_lang import (
    Part,
    Pin,
    Underside,
    description,
    input,
    no_connect,
    power_in,
    power_out,
)


@description("TPS7A2018 low-noise LDO 1.8 V, 300 mA")
class IC_TPS7A2018(
    Part,
    value="TPS7A2018PDBVR",
    footprint="Package_TO_SOT_SMD:SOT-23-5",
    lcsc="C963430",
    underside=Underside.CLOSED,
):
    IN = Pin(1, power_in)
    GND = Pin(2, power_in)
    EN = Pin(3, input)
    NC = Pin(4, no_connect, "N/C")
    OUT = Pin(5, power_out)
