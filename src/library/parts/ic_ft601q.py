from netlist_lang import KicadPart, Pin, Underside, annotate, description, passive


@description("FT601Q USB 3.0 FIFO, bench recorder")
@annotate(
    "Not fitted. Only for boards that record on the bench. Compare the size of the ground pad with the FTDI drawing"
)
class IC_FT601Q(
    KicadPart,
    value="FT601Q-B-T",
    footprint="Package_DFN_QFN:QFN-76-1EP_9x9mm_P0.4mm_EP3.8x3.8mm",
    dnp=True,
    underside=Underside.CLOSED,
    lcsc="C1550513",
    kicad_lib="Interface_USB",
    kicad_symbol="FT601Q",
):
    VBUS = Pin(37, passive, "VBUS")
