from netlist_lang import KicadPart, Underside, description


@description("TPS7A2018 low-noise LDO 1.8 V, 300 mA")
class IC_TPS7A2018(
    KicadPart,
    value="TPS7A2018PDBVR",
    footprint="Package_TO_SOT_SMD:SOT-23-5",
    lcsc="C963430",
    underside=Underside.CLOSED,
    kicad_lib="Regulator_Linear",
    kicad_symbol="TPS7A20xxxDBV",
):
    pass
