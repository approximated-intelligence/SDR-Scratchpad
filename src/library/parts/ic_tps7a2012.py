from netlist_lang import KicadPart, Underside, description


@description("TPS7A2012 low-noise 1.2 V, 300 mA LDO")
class IC_TPS7A2012(
    KicadPart,
    value="TPS7A2012PDBVR",
    lcsc="C5148736",
    underside=Underside.CLOSED,
    kicad_lib="Regulator_Linear",
    kicad_symbol="TPS7A20xxxDBV",
):
    pass
