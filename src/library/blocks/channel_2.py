from netlist_lang import Chain, Domain, Macro, Port, SubBlock, description
from parts.passives import RES_0R_0402_DNP

from blocks.receiver_channel import receiver_channel

__doc__ = "Receiver channel 2."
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
    rx.FL1,
    rx.FL2,
    rx.ctl.C1,
    rx.ctl.U1,
    rx.ldo.C1,
    rx.ldo.C2,
    rx.ldo.C3,
    rx.ldo.U1,
    rx.image.C1,
    rx.image.L1,
    rx.image.C2,
    rx.image.C3,
    rx.image.L2,
    rx.image.C4,
    rx.image.C5,
    rx.mx1.C1,
    rx.mx1.C2,
    rx.mx1.C3,
    rx.mx1.C4,
    rx.mx1.R1,
    rx.mx1.C5,
    rx.mx1.C6,
    rx.mx1.T1,
    rx.mx1.U1,
    rx.bal.L1,
    rx.bal.C1,
    rx.bal.L2,
    rx.bal.C2,
    rx.bal.L3,
    rx.bal.C3,
    rx.bal.C4,
    rx.bal.C5,
    rx.dsa.C1,
    rx.dsa.C2,
    rx.dsa.R1,
    rx.dsa.R2,
    rx.dsa.R3,
    rx.dsa.R4,
    rx.dsa.R5,
    rx.dsa.R6,
    rx.dsa.U1,
    rx.amp.C1,
    rx.amp.C2,
    rx.amp.FB1,
    rx.amp.L1,
    rx.amp.C3,
    rx.amp.C4,
    rx.amp.C5,
    rx.amp.U1,
    rx.pad.R1,
    rx.pad.R2,
    rx.pad.R3,
    rx.mx2.C1,
    rx.mx2.C2,
    rx.mx2.C3,
    rx.mx2.C4,
    rx.mx2.R1,
    rx.mx2.C5,
    rx.mx2.C6,
    rx.mx2.T1,
    rx.mx2.U1,
    rx.drv.L1,
    rx.drv.L2,
    rx.drv.C1,
    rx.drv.C2,
    rx.drv.L3,
    rx.drv.L4,
    rx.drv.C3,
    rx.drv.R1,
    rx.drv.L5,
    rx.drv.L6,
    rx.drv.C4,
    rx.drv.R2,
    rx.drv.FB1,
    rx.drv.C5,
    rx.drv.C6,
    rx.drv.C7,
    rx.drv.C8,
    rx.drv.R3,
    rx.drv.R4,
    rx.drv.C9,
    rx.drv.R5,
    rx.drv.C10,
    rx.drv.R6,
    rx.drv.C11,
    rx.drv.C12,
    rx.drv.U1,
    R1,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Channels",
)
