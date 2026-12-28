from netlist_lang import (
    Part,
    Pin,
    Underside,
    description,
    input,
    output,
    passive,
    power_in,
)


@description("THS4541 fully differential amplifier")
class IC_THS4541RGT(
    Part,
    value="THS4541IRGTT",
    footprint="Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm",
    lcsc="C2058382",
    underside=Underside.CLOSED,
):
    FB_N = Pin(1, passive, "FB-")
    IN_P = Pin(2, passive, "IN+")
    IN_N = Pin(3, passive, "IN-")
    FB_P = Pin(4, passive, "FB+")
    VS_P = Pin((5, 6, 7, 8), power_in, "Vs+")
    VOCM = Pin(9, passive, "Vocm")
    OUT_P = Pin(10, output, "OUT+")
    OUT_N = Pin(11, output, "OUT-")
    PD_N = Pin(12, input, "PD")
    VS_N = Pin((13, 14, 15, 16), power_in, "Vs-")
    EP = Pin(17, power_in)
