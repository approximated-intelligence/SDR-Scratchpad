from blocks import combiner_3, gain_stage, weight_level, weight_phase
from netlist_lang import (
    Chain,
    Domain,
    Junction,
    Macro,
    Port,
    SubBlock,
    description,
)
from parts.passives import RES_0R_0402_DNP, RES_220R_0402
from parts.supplies import global_

__doc__ = "One steered output of three antennas. The weights either add up a wanted signal or cancel unwanted ones in the combiner, in front of the only amplifier. The attenuators also lower a strong wanted signal in front of the amplifier. TAP is antenna 3 in front of the weights, about 15 dB weaker, as the reference for setting the weights and for removing the rest in the logic."
SDI = Port("control data in")
SCK = Port("control clock")
LATCH = Port("control latch")
OE_N = Port("control output enable")
SDO = Port("control data to the next block")
IN1 = Port("antenna 1")
IN2 = Port("antenna 2")
IN3 = Port("antenna 3")
OUT = Port("combined signal")
TAP = Port("antenna 3 alone")
sum = Junction("combined signal in front of the amplifier")
R1 = RES_0R_0402_DNP("fit when path2 is left out")
R2 = RES_220R_0402("tap at antenna 3, 0.8 dB loss in its path")


@description("combiner, unwanted signals cancel here")
class comb(SubBlock, block=combiner_3):
    OUT = sum


@description("amplifier behind the combiner")
class lna(SubBlock, block=gain_stage):
    IN = sum
    OUT = OUT
    VDD = global_.V3V3L


@description("antenna 1, fixed phase")
class path1(SubBlock, block=weight_level):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    IN = IN1
    OUT = comb.IN_A


@description("antenna 2")
class path2(SubBlock, block=weight_phase):
    SDI = path1.SDO
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    IN = IN2
    OUT = comb.IN_B


@description("antenna 3")
class path3(SubBlock, block=weight_phase):
    SDI = path2.SDO
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO
    IN = IN3
    OUT = comb.IN_C


fit_when_path2_is_left_out = Chain(
    "fit when path2 is left out", path1.SDO - R1 - path2.SDO
)
tap_at_antenna_3 = Chain("tap at antenna 3, 0.8 dB loss in its path", IN3 - R2 - TAP)
weights = Macro(
    path1,
    path2,
    path3,
    R1,
    domain=Domain.UHF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Front",
)
null_grp = Macro(
    comb,
    lna,
    R2,
    domain=Domain.UHF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Front",
)
