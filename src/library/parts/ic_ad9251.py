from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    bidirectional,
    description,
    input,
    no_connect,
    output,
    passive,
    power_in,
)


@description("AD9251 dual 14-bit ADC, parallel CMOS")
@annotate("Exposed pad is the only ground pin; check its size against the ADI drawing")
class IC_AD9251(
    Part,
    value="AD9251BCPZ-80",
    footprint="Package_CSP:LFCSP-64-1EP_9x9mm_P0.5mm_EP5.21x5.21mm",
    lcsc="C653380",
    underside=Underside.CLOSED,
):
    CLK_P = Pin(1, passive, "CLK+")
    CLK_N = Pin(2, passive, "CLK-")
    SYNC = Pin(3, input)
    NC = Pin((4, 5, 25, 26), no_connect)
    D0B = Pin(6, output)
    D1B = Pin(7, output)
    D2B = Pin(8, output)
    D3B = Pin(9, output)
    D4B = Pin(11, output)
    D5B = Pin(12, output)
    D6B = Pin(13, output)
    D7B = Pin(14, output)
    D8B = Pin(15, output)
    D9B = Pin(16, output)
    D10B = Pin(17, output)
    D11B = Pin(18, output)
    D12B = Pin(20, output)
    D13B = Pin(21, output)
    DRVDD = Pin((10, 19, 28, 37), power_in)
    ORB = Pin(22, output)
    DCOB = Pin(23, output)
    DCOA = Pin(24, output)
    D0A = Pin(27, output)
    D1A = Pin(29, output)
    D2A = Pin(30, output)
    D3A = Pin(31, output)
    D4A = Pin(32, output)
    D5A = Pin(33, output)
    D6A = Pin(34, output)
    D7A = Pin(35, output)
    D8A = Pin(36, output)
    D9A = Pin(38, output)
    D10A = Pin(39, output)
    D11A = Pin(40, output)
    D12A = Pin(41, output)
    D13A = Pin(42, output)
    ORA = Pin(43, output)
    SDIO_DCS = Pin(44, bidirectional, "SDIO/DCS")
    SCLK_DFS = Pin(45, input, "SCLK/DFS")
    CSB = Pin(46, input)
    OEB = Pin(47, input)
    PDWN = Pin(48, input)
    AVDD = Pin((49, 50, 53, 54, 59, 60, 63, 64), power_in)
    VINA_P = Pin(51, passive, "VIN+A")
    VINA_N = Pin(52, passive, "VIN-A")
    VREF = Pin(55, passive)
    SENSE = Pin(56, passive)
    VCM = Pin(57, passive)
    RBIAS = Pin(58, passive)
    VINB_N = Pin(61, passive, "VIN-B")
    VINB_P = Pin(62, passive, "VIN+B")
    EP = Pin(65, power_in)
