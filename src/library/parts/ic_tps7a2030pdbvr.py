# TPS7A2030 low-noise 3.0 V LDO, 1.6-6.0 V in, same DBV pinout as the TPS7A2033: 1 IN, 2 GND, 3 EN, 4 NC, 5 OUT.

from netlist_lang import KicadPart, Underside, description


@description("TPS7A2030PDBVR")
class IC_TPS7A2030PDBVR(
    KicadPart,
    value="TPS7A2030PDBVR",
    footprint="Package_TO_SOT_SMD:SOT-23-5",
    lcsc="C963429",
    underside=Underside.CLOSED,
    kicad_lib="Regulator_Linear",
    kicad_symbol="TPS7A20xxxDBV",
):
    pass
