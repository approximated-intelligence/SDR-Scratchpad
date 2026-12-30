from netlist_lang import KicadPart, Pin, Underside, description, power_in


@description("Lattice iCE40UP5K-SG48ITR ultra-low-power FPGA")
class IC_ICE40UP5K_SG48(
    KicadPart,
    lcsc="C2678152",
    underside=Underside.CLOSED,
    kicad_lib="FPGA_Lattice",
    kicad_symbol="ICE40UP5K-SG48ITR",
):
    VCCPLL = Pin(29, power_in, "VCCPLL")
