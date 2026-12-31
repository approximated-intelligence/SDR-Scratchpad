from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    description,
    input,
    no_connect,
    output,
    passive,
    power_in,
)


@description("14-bit 125 MSPS single-channel DDR LVDS ADC, 1.8V")
@annotate("pinout from the TI ADS414x datasheet, LVDS mode")
class IC_ADS4145(
    Part,
    value="ADS4145IRGZR",
    footprint="Package_DFN_QFN:Texas_RGZ0048A_VQFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm",
    lcsc="C2654663",
    underside=Underside.CLOSED,
):
    AVDD = Pin((8, 18, 20, 22, 24, 26), power_in)
    DRVDD = Pin((2, 35), power_in)
    AGND = Pin((9, 12, 14, 17, 19, 25), power_in)
    DRGND = Pin((1, 36, 49), power_in)
    INP = Pin(15, passive)
    INM = Pin(16, passive)
    VCM = Pin(13, passive)
    CLKP = Pin(10, input)
    CLKM = Pin(11, input)
    RESET = Pin(30, input)
    SCLK = Pin(29, input)
    SDATA = Pin(28, input)
    SEN = Pin(27, input)
    DFS = Pin(6, input)
    OE = Pin(7, input)
    RESERVED = Pin(23, input)
    CLKOUTM = Pin(4, output)
    CLKOUTP = Pin(5, output)
    OVR_SDOUT = Pin(3, output)
    D0_1_M = Pin(33, output)
    D0_1_P = Pin(34, output)
    D2_3_M = Pin(37, output)
    D2_3_P = Pin(38, output)
    D4_5_M = Pin(39, output)
    D4_5_P = Pin(40, output)
    D6_7_M = Pin(41, output)
    D6_7_P = Pin(42, output)
    D8_9_M = Pin(43, output)
    D8_9_P = Pin(44, output)
    D10_11_M = Pin(45, output)
    D10_11_P = Pin(46, output)
    D12_13_M = Pin(47, output)
    D12_13_P = Pin(48, output)
    NC = Pin((21, 31, 32), no_connect)
