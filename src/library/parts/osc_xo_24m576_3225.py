from netlist_lang import Part, Pin, Underside, description, input, output, power_in


@description("24.576 MHz crystal oscillator, CMOS output, +-20 ppm, 1.8 to 3.3 V")
class OSC_XO_24M576_3225(
    Part,
    value="OT322524.576MJBA4SL",
    footprint="Oscillator:Oscillator_SMD_SeikoEpson_SG8002CE-4Pin_3.2x2.5mm",
    lcsc="C2831388",
    underside=Underside.CLOSED,
):
    EN = Pin(1, input, "Tri-state")
    GND = Pin(2, power_in)
    OUT = Pin(3, output)
    VDD = Pin(4, power_in)
