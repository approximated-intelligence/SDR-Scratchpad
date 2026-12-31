from blocks import antenna_split, null_3
from netlist_lang import Domain, Macro, Port, SubBlock, description

__doc__ = "Three antennas and two outputs, a and b, each with its own level and phase for every antenna, so each is steered on its own. Everything up to the combiners is passive, so signals meet the first amplifier only after they have been weighted."
SDI = Port("control data in")
SCK = Port("control clock")
LATCH = Port("control latch")
OE_N = Port("control output enable")
SDO = Port("control data to the next block")
SUM_A = Port("output a")
TAP_A = Port("antenna 3 alone, for output a")
SUM_B = Port("output b")
TAP_B = Port("antenna 3 alone, for output b")


@description("antenna 1")
class ant1(SubBlock, block=antenna_split):
    pass


@description("antenna 2")
class ant2(SubBlock, block=antenna_split):
    pass


@description("antenna 3")
class ant3(SubBlock, block=antenna_split):
    pass


@description("output a")
class a(SubBlock, block=null_3):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    IN1 = ant1.OUT_A
    IN2 = ant2.OUT_A
    IN3 = ant3.OUT_A
    OUT = SUM_A
    TAP = TAP_A


@description("output b")
class b(SubBlock, block=null_3):
    SDI = a.SDO
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO
    IN1 = ant1.OUT_B
    IN2 = ant2.OUT_B
    IN3 = ant3.OUT_B
    OUT = SUM_B
    TAP = TAP_B


antennas = Macro(
    ant1,
    ant2,
    ant3,
    domain=Domain.UHF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Front",
)
