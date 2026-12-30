from netlist_lang import KicadPart, Underside, description


@description("U.FL-R-SMT-1")
class CONN_UFL(
    KicadPart,
    value="U.FL-R-SMT-1",
    footprint="Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",
    lcsc="C88374",
    category="COAXIAL",
    underside=Underside.CLOSED,
    kicad_lib="Connector",
    kicad_symbol="Conn_Coaxial",
):
    pass
