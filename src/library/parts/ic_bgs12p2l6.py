from netlist_lang import (
    Part,
    Pin,
    Underside,
    annotate,
    description,
    input,
    passive,
    power_in,
)


@description("BGS12P2L6 SPDT RF switch")
@annotate(
    "CTRL low: RFIN-RF1, high: RFIN-RF2. No DC allowed on the RF pins. Package TSLP-6-4 on the TSNP-6-10 land pattern, same pads: compare the drawings"
)
class IC_BGS12P2L6(
    Part,
    value="BGS12P2L6E6327",
    footprint="Package_LGA:Infineon_PG-TSNP-6-10_0.7x1.1mm_0.7x1.1mm_P0.4mm",
    lcsc="C3312945",
    underside=Underside.CLOSED,
):
    RF2 = Pin(1, passive)
    GND = Pin(2, power_in)
    RF1 = Pin(3, passive)
    VDD = Pin(4, power_in)
    RFIN = Pin(5, passive)
    CTRL = Pin(6, input)
