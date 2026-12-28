from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    description,
    open_collector,
    power_in,
)


@description("TLV803E reset supervisor 2.93 V, 200 ms, open drain")
@annotate("Not the version with R before DBZR: that one has pins 1 and 2 exchanged")
class IC_TLV803EA29(
    Part,
    value="TLV803EA29DBZR",
    footprint="Package_TO_SOT_SMD:SOT-23",
    lcsc="C1852114",
    underside=Underside.CLOSED,
):
    GND = Pin(1, power_in)
    RESET_N = Pin(2, open_collector, "RESET")
    VDD = Pin(3, power_in)
