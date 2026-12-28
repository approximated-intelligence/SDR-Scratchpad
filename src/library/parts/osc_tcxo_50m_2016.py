from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    description,
    input,
    output,
    power_in,
)


@description("50 MHz TCXO, CMOS, 3.3 V, 2.5 ppm")
@annotate(
    "The datasheet gives phase noise for 26 MHz only; compare the land pattern with its drawing"
)
class OSC_TCXO_50M_2016(
    Part,
    value="8121H-50.000NK33DRL",
    footprint="Oscillator:Oscillator_SMD_SiT_PQFN-4Pin_2.0x1.6mm",
    lcsc="C46598423",
    underside=Underside.CLOSED,
):
    EN = Pin(1, input, "E/D")
    GND = Pin(2, power_in)
    OUT = Pin(3, output)
    VDD = Pin(4, power_in)
