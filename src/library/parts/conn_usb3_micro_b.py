from netlist_lang import KicadPart, Pin, Underside, annotate, description, passive


@description("USB 3.0 micro-B, bench recorder")
@annotate("Not fitted. Only for boards that record on the bench")
class CONN_USB3_MICRO_B(
    KicadPart,
    value="USB 3.0 micro-B",
    footprint="Connector_USB:USB3_Micro-B_Connfly_DS1104-01",
    dnp=True,
    underside=Underside.CLOSED,
    kicad_lib="Connector",
    kicad_symbol="USB3_B_Micro",
):
    SSRX_N = Pin(9, passive, "SSRX-")
    SSRX_P = Pin(10, passive, "SSRX+")
