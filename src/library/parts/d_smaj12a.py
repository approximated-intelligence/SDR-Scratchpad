from netlist_lang import Part, Pin, Polarity, Underside, description, passive


@description("SMAJ12A")
class D_SMAJ12A(
    Part,
    value="SMAJ12A",
    footprint="Diode_SMD:D_SMA",
    lcsc="C28613",
    spice_model="D_SMAJ12A",
    underside=Underside.CLOSED,
):
    K = Pin(1, passive, polarity=Polarity.CATHODE)
    A = Pin(2, passive, polarity=Polarity.ANODE)
