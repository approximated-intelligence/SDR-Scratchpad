from netlist_lang import KicadPart, Underside, description


@description("W25Q128JV 16 MB serial flash")
class IC_W25Q128JVS(
    KicadPart,
    value="W25Q128JVSIQ",
    footprint="Package_SO:SOIC-8_5.3x5.3mm_P1.27mm",
    lcsc="C97521",
    underside=Underside.CLOSED,
    kicad_lib="Memory_Flash",
    kicad_symbol="W25Q128JVS",
):
    pass
