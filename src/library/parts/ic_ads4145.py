from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    description,
    input,
    output,
    passive,
    power_in,
)


@description("14-bit 125 MSPS single-channel DDR LVDS ADC, 1.8V")
@annotate("ADS4145IRGZR")
class IC_ADS4145(
    Part,
    value="ADS4145IRGZR",
    footprint="Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm",
    lcsc="C2654663",
    underside=Underside.CLOSED,
):
    AVDD = Pin((1, 11, 46), power_in)
    DRVDD = Pin((25, 37), power_in)
    INP = Pin(47, passive)
    INM = Pin(48, passive)
    VCM = Pin(45, passive)
    CLKP = Pin(9, input)
    CLKM = Pin(10, input)
    SCLK = Pin(14, input)
    SDATA = Pin(15, input)
    SEN = Pin(13, input)
    RESET = Pin(12, input)
    CTRL1 = Pin(16, input)
    CTRL2 = Pin(17, input)
    CTRL3 = Pin(18, input)
    D0_1_P = Pin(21, output)
    D0_1_M = Pin(22, output)
    D2_3_P = Pin(23, output)
    D2_3_M = Pin(24, output)
    D4_5_P = Pin(27, output)
    D4_5_M = Pin(28, output)
    D6_7_P = Pin(29, output)
    D6_7_M = Pin(30, output)
    CLKOUTP = Pin(31, output)
    CLKOUTM = Pin(32, output)
    D8_9_P = Pin(33, output)
    D8_9_M = Pin(34, output)
    D10_11_P = Pin(35, output)
    D10_11_M = Pin(36, output)
    D12_13_P = Pin(39, output)
    D12_13_M = Pin(40, output)
    OVR = Pin(41, output)
    GND = Pin((2, 3, 4, 5, 6, 7, 8, 19, 20, 26, 38, 42, 43, 44), power_in)
    EP = Pin(49, power_in)
