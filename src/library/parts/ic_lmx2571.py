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


@description("LMX2571 synthesizer 10 to 1344 MHz")
@annotate("Compare the size of the ground pad with the TI drawing NJK0036")
class IC_LMX2571(
    Part,
    value="LMX2571NJKR",
    footprint="Package_DFN_QFN:QFN-36-1EP_6x6mm_P0.5mm_EP4.1x4.1mm",
    lcsc="C440388",
    underside=Underside.CLOSED,
):
    VCC3P3 = Pin((1, 9, 20, 27), power_in, "Vcc3p3")
    BYPASS1 = Pin(2, passive, "Bypass1")
    BYPASS2 = Pin(3, passive, "Bypass2")
    FSK_DV = Pin(4, input)
    FSK_D2 = Pin(5, input)
    FSK_D1 = Pin(6, input)
    FSK_D0 = Pin(7, input)
    NC = Pin((8, 14, 26), no_connect)
    MUXOUT = Pin(10, output, "MUXout")
    CLK = Pin(11, input)
    DATA = Pin(12, input)
    LE = Pin(13, input)
    VCCIO = Pin((15, 33), power_in, "VccIO")
    RFOUT_RX = Pin(16, output, "RFoutRx")
    RFOUT_TX = Pin(17, output, "RFoutTx")
    TRCTL = Pin(18, input, "TrCtl")
    CE = Pin(19, input)
    VREG_VCO = Pin(21, passive, "VregVCO")
    VREF_VCO = Pin(22, passive, "VrefVCO")
    GND = Pin((23, 31, 35), power_in)
    FIN = Pin(24, passive, "Fin")
    CPOUT = Pin(25, passive, "CPout")
    FLOUT2 = Pin(28, passive, "FLout2")
    FLOUT1 = Pin(29, passive, "FLout1")
    CPOUT_EXT = Pin(30, passive, "CPoutExt")
    VCP_EXT = Pin(32, power_in, "VcpExt")
    OSCIN = Pin(34, passive, "OSCin")
    OSCIN_N = Pin(36, passive, "OSCin*")
    EP = Pin(37, power_in, "DAP")
