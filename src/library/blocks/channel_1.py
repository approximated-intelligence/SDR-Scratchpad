from blocks import receiver_channel
from netlist_lang import Domain, Macro, Port, Rule, SubBlock, description

__doc__ = "Receiver channel 1."
SDI = Port("control data in")
SCK = Port("control clock")
LATCH = Port("control latch")
OE_N = Port("control output enable")
SDO = Port("control data to the next block")
RF = Port("channel 474-690 MHz")
LO1 = Port("LO1, channel - 159.0 MHz")
LO2 = Port("LO2, 146.5 MHz")
OUT_P = Port("to the converter +")
OUT_N = Port("to the converter -")


@description("receiver channel")
class rx(SubBlock, block=receiver_channel):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO
    RF = RF
    LO1 = LO1
    LO2 = LO2
    OUT_P = OUT_P
    OUT_N = OUT_N


channel_1_grp = Macro(
    rx,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Channels",
)
place_channel_1 = Rule(applies_to=(channel_1_grp,), attracted_to="N")
