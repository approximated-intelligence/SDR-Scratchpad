from netlist_lang import KicadPart, Underside, description


@description("SWD 2x5 1.27mm Cortex-M")
class CONN_HDR_2X05_1_27_SMD(
    KicadPart,
    value="SWD 2x5 1.27mm Cortex-M",
    footprint="Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
    lcsc="C2935458",
    category="HEADER",
    underside=Underside.CLOSED,
    kicad_lib="Connector",
    kicad_symbol="Conn_ARM_JTAG_SWD_10",
):
    pass
