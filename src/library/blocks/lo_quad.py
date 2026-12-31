from blocks import lo_synth
from netlist_lang import (
    Chain,
    Domain,
    Macro,
    Port,
    Rule,
    SubBlock,
    description,
)
from parts.passives import RES_33R_0402

__doc__ = "Four shared LMX2571 synthesizers (LO1..LO4) feeding 3 coherent antenna slices via 33R star splitters."
SCK = Port("synthesizer clock")
SDI = Port("synthesizer data")
LE1 = Port("LE1")
LE2 = Port("LE2")
LE3 = Port("LE3")
LE4 = Port("LE4")
LOCK1 = Port("LOCK1")
LOCK2 = Port("LOCK2")
LOCK3 = Port("LOCK3")
LOCK4 = Port("LOCK4")
REF1 = Port("REF1")
REF2 = Port("REF2")
REF3 = Port("REF3")
REF4 = Port("REF4")
LO1_1 = Port("LO1 ch1")
LO1_2 = Port("LO1 ch2")
LO1_3 = Port("LO1 ch3")
LO2_1 = Port("LO2 ch1")
LO2_2 = Port("LO2 ch2")
LO2_3 = Port("LO2 ch3")
LO3_1 = Port("LO3 ch1")
LO3_2 = Port("LO3 ch2")
LO3_3 = Port("LO3 ch3")
LO4_1 = Port("LO4 ch1")
LO4_2 = Port("LO4 ch2")
LO4_3 = Port("LO4 ch3")
s1 = Port("LO1 star, for a fourth channel")
s2 = Port("LO2 star, for a fourth channel")
s3 = Port("LO3 star, for a fourth channel")
s4 = Port("LO4 star, for a fourth channel")


@description("LO1 DAB+")
class lo1(SubBlock, block=lo_synth):
    REF = REF1
    SCK = SCK
    SDI = SDI
    LE = LE1
    LOCK = LOCK1
    OUT = s1


@description("LO2 DVB-T2 #1")
class lo2(SubBlock, block=lo_synth):
    REF = REF2
    SCK = SCK
    SDI = SDI
    LE = LE2
    LOCK = LOCK2
    OUT = s2


@description("LO3 DVB-T2 #2")
class lo3(SubBlock, block=lo_synth):
    REF = REF3
    SCK = SCK
    SDI = SDI
    LE = LE3
    LOCK = LOCK3
    OUT = s3


@description("LO4 DVB-T2 #3 / LTE")
class lo4(SubBlock, block=lo_synth):
    REF = REF4
    SCK = SCK
    SDI = SDI
    LE = LE4
    LOCK = LOCK4
    OUT = s4


R1 = RES_33R_0402("LO1->1")
R2 = RES_33R_0402("LO1->2")
R3 = RES_33R_0402("LO1->3")
R4 = RES_33R_0402("LO2->1")
R5 = RES_33R_0402("LO2->2")
R6 = RES_33R_0402("LO2->3")
R7 = RES_33R_0402("LO3->1")
R8 = RES_33R_0402("LO3->2")
R9 = RES_33R_0402("LO3->3")
R10 = RES_33R_0402("LO4->1")
R11 = RES_33R_0402("LO4->2")
R12 = RES_33R_0402("LO4->3")
c11 = Chain("LO1->1", s1 - R1 - LO1_1)
c12 = Chain("LO1->2", s1 - R2 - LO1_2)
c13 = Chain("LO1->3", s1 - R3 - LO1_3)
c21 = Chain("LO2->1", s2 - R4 - LO2_1)
c22 = Chain("LO2->2", s2 - R5 - LO2_2)
c23 = Chain("LO2->3", s2 - R6 - LO2_3)
c31 = Chain("LO3->1", s3 - R7 - LO3_1)
c32 = Chain("LO3->2", s3 - R8 - LO3_2)
c33 = Chain("LO3->3", s3 - R9 - LO3_3)
c41 = Chain("LO4->1", s4 - R10 - LO4_1)
c42 = Chain("LO4->2", s4 - R11 - LO4_2)
c43 = Chain("LO4->3", s4 - R12 - LO4_3)
lo_quad_grp = Macro(
    lo1,
    lo2,
    lo3,
    lo4,
    R1,
    R2,
    R3,
    R4,
    R5,
    R6,
    R7,
    R8,
    R9,
    R10,
    R11,
    R12,
    domain=Domain.UHF,
    emit=(Domain.UHF,),
    cluster="Clocks",
)
place_lo = Rule(applies_to=(lo_quad_grp,), attracted_to="N")
