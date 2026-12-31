from blocks import path_digital
from netlist_lang import Chain, Domain, Macro, Port, SubBlock, description
from parts.passives import RES_0R_0402_DNP

__doc__ = "3 antennas, each with filter, attenuator, amplifier and its own receiver channel for digital beamforming."
SDI = Port("control data in")
SCK = Port("control clock")
LATCH = Port("control latch")
OE_N = Port("control output enable")
SDO = Port("control data to the next block")
CH1 = Port("to receiver channel 1")
CH2 = Port("to receiver channel 2")
CH3 = Port("to receiver channel 3")
R1 = RES_0R_0402_DNP("fit when path2 is left out")
R2 = RES_0R_0402_DNP("fit when path3 is left out")


@description("antenna 1")
class path1(SubBlock, block=path_digital):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    OUT = CH1


@description("antenna 2")
class path2(SubBlock, block=path_digital):
    SDI = path1.SDO
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    OUT = CH2


@description("antenna 3")
class path3(SubBlock, block=path_digital):
    SDI = path2.SDO
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO
    OUT = CH3


fit_when_path2_is_left_out = Chain(
    "fit when path2 is left out", path1.SDO - R1 - path2.SDO
)
fit_when_path3_is_left_out = Chain("fit when path3 is left out", path2.SDO - R2 - SDO)
links_grp = Macro(R1, R2, domain=Domain.DIGITAL, cluster="RF_Front")
