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


@description("PCM1808PWR 24-bit 96kHz stereo audio ADC (I2S)")
class IC_PCM1808PWR(
    Part,
    value="PCM1808PWR",
    footprint="Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
    lcsc="C55513",
    underside=Underside.CLOSED,
):
    VREF = Pin(1, passive)
    AGND = Pin(2, power_in)
    VCC = Pin(3, power_in)
    VDD = Pin(4, power_in)
    DGND = Pin(5, power_in)
    SCKI = Pin(6, input)
    LRCK = Pin(7, input)
    BCK = Pin(8, input)
    DOUT = Pin(9, output)
    MD0 = Pin(10, input)
    MD1 = Pin(11, input)
    FMT = Pin(12, input)
    VINL = Pin(13, passive)
    VINR = Pin(14, passive)
