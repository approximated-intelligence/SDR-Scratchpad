from netlist_lang import (
    Chain,
    Domain,
    Junction,
    Macro,
    Port,
    Rule,
    SubBlock,
    description,
)
from parts.passives import RES_33R_0402

from blocks.lo_synth import lo_synth

__doc__ = "Both local oscillators, shared by all receiver channels, so that their phase noise is the same in every channel. LO1 = channel - 159.0 MHz, LO2 = 146.5 MHz. The mixer inputs have about 220 Ohm, so three of them with 33 Ohm each load the synthesizer with about 84 Ohm and no LO amplifier is needed."
SCK = Port("synthesizer clock")
SDI = Port("synthesizer data")
LE1 = Port("load enable 1")
LE2 = Port("load enable 2")
LOCK1 = Port("lock detect 1")
LOCK2 = Port("lock detect 2")
REF1 = Port("reference 1")
REF2 = Port("reference 2")
LO1_1 = Port("LO1 for channel 1")
LO1_2 = Port("LO1 for channel 2")
LO1_3 = Port("LO1 for channel 3")
LO2_1 = Port("LO2 for channel 1")
LO2_2 = Port("LO2 for channel 2")
LO2_3 = Port("LO2 for channel 3")
star1 = Junction("LO1 star point")
star2 = Junction("LO2 star point")
R1 = RES_33R_0402("LO1 to channel 1")
R2 = RES_33R_0402("LO1 to channel 2")
R3 = RES_33R_0402("LO1 to channel 3")
R4 = RES_33R_0402("LO2 to channel 1")
R5 = RES_33R_0402("LO2 to channel 2")
R6 = RES_33R_0402("LO2 to channel 3")


@description("synthesizer 1")
class lo1(SubBlock, block=lo_synth):
    REF = REF1
    SCK = SCK
    SDI = SDI
    LE = LE1
    LOCK = LOCK1
    OUT = star1


@description("synthesizer 2")
class lo2(SubBlock, block=lo_synth):
    REF = REF2
    SCK = SCK
    SDI = SDI
    LE = LE2
    LOCK = LOCK2
    OUT = star2


lo1_to_channel_1 = Chain("LO1 to channel 1", star1 - R1 - LO1_1)
lo1_to_channel_2 = Chain("LO1 to channel 2", star1 - R2 - LO1_2)
lo1_to_channel_3 = Chain("LO1 to channel 3", star1 - R3 - LO1_3)
lo2_to_channel_1 = Chain("LO2 to channel 1", star2 - R4 - LO2_1)
lo2_to_channel_2 = Chain("LO2 to channel 2", star2 - R5 - LO2_2)
lo2_to_channel_3 = Chain("LO2 to channel 3", star2 - R6 - LO2_3)
lo1_grp = Macro(
    lo1.R1,
    lo1.R2,
    lo1.R3,
    lo1.R4,
    lo1.C1,
    lo1.C2,
    lo1.C3,
    lo1.C4,
    lo1.R5,
    lo1.C5,
    lo1.C6,
    lo1.C7,
    lo1.C8,
    lo1.C9,
    lo1.C10,
    lo1.C11,
    lo1.C12,
    lo1.C13,
    lo1.C14,
    lo1.C15,
    lo1.C16,
    lo1.U1,
    lo1.ldo.C1,
    lo1.ldo.C2,
    lo1.ldo.C3,
    lo1.ldo.U1,
    R1,
    R2,
    R3,
    domain=Domain.UHF,
    emit=(Domain.UHF,),
    cluster="Clocks",
)
lo2_grp = Macro(
    lo2.R1,
    lo2.R2,
    lo2.R3,
    lo2.R4,
    lo2.C1,
    lo2.C2,
    lo2.C3,
    lo2.C4,
    lo2.R5,
    lo2.C5,
    lo2.C6,
    lo2.C7,
    lo2.C8,
    lo2.C9,
    lo2.C10,
    lo2.C11,
    lo2.C12,
    lo2.C13,
    lo2.C14,
    lo2.C15,
    lo2.C16,
    lo2.U1,
    lo2.ldo.C1,
    lo2.ldo.C2,
    lo2.ldo.C3,
    lo2.ldo.U1,
    R4,
    R5,
    R6,
    domain=Domain.UHF,
    emit=(Domain.UHF,),
    cluster="Clocks",
)
place_lo = Rule(applies_to=(lo1_grp, lo2_grp), attracted_to="N")
