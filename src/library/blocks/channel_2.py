from blocks import receiver_channel
from netlist_lang import Chain, Domain, Macro, Port, SubBlock, description
from parts.passives import RES_0R_0402_DNP

__doc__ = "Receiver channel after the first; the 0R link passes the control data on when the channel is not fitted."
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
R1 = RES_0R_0402_DNP("fit when this channel is left out")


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


fit_when_this_channel_is_left_out = Chain(
    "fit when this channel is left out", SDI - R1 - SDO
)
channel_2_grp = Macro(
    rx,
    R1,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Channels",
)
