from netlist_lang import Part, Pin, Underside, annotate, description, passive, power_out


@description("USB 3.0 micro-B, bench recorder")
@annotate("Not fitted. Only for boards that record on the bench")
class CONN_USB3_MICRO_B(
    Part,
    value="USB 3.0 micro-B",
    footprint="Connector_USB:USB3_Micro-B_Connfly_DS1104-01",
    dnp=True,
    underside=Underside.CLOSED,
):
    VBUS = Pin(1, power_out)
    DN = Pin(2, passive, "D-")
    DP = Pin(3, passive, "D+")
    ID = Pin(4, passive)
    GND = Pin(5, passive)
    SSTX_N = Pin(6, passive, "SSTX-")
    SSTX_P = Pin(7, passive, "SSTX+")
    GND_DRAIN = Pin(8, passive)
    SSRX_N = Pin(9, passive, "SSRX-")
    SSRX_P = Pin(10, passive, "SSRX+")
    SHIELD = Pin("SH", passive)
