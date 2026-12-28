from netlist_lang import Chain, Domain, Macro, Port, Rule, SubBlock, description
from parts.passives import RES_0R_0402_DNP

from blocks.path_digital import path_digital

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
ant_path1 = Macro(
    path1.ctl.C1,
    path1.ctl.U1,
    path1.input.D1,
    path1.input.R1,
    path1.input.J1,
    path1.input.D2,
    path1.input.D3,
    path1.band.C1,
    path1.band.L1,
    path1.band.C2,
    path1.band.C3,
    path1.band.L2,
    path1.band.C4,
    path1.band.C5,
    path1.band.C6,
    path1.band.L3,
    path1.band.C7,
    path1.band.L4,
    path1.band.C8,
    path1.dsa.C1,
    path1.dsa.C2,
    path1.dsa.R1,
    path1.dsa.R2,
    path1.dsa.R3,
    path1.dsa.R4,
    path1.dsa.R5,
    path1.dsa.R6,
    path1.dsa.U1,
    path1.lna.C1,
    path1.lna.C2,
    path1.lna.FB1,
    path1.lna.L1,
    path1.lna.C3,
    path1.lna.C4,
    path1.lna.C5,
    path1.lna.U1,
    domain=Domain.UHF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Front",
)
ant_path2 = Macro(
    path2.ctl.C1,
    path2.ctl.U1,
    path2.input.D1,
    path2.input.R1,
    path2.input.J1,
    path2.input.D2,
    path2.input.D3,
    path2.band.C1,
    path2.band.L1,
    path2.band.C2,
    path2.band.C3,
    path2.band.L2,
    path2.band.C4,
    path2.band.C5,
    path2.band.C6,
    path2.band.L3,
    path2.band.C7,
    path2.band.L4,
    path2.band.C8,
    path2.dsa.C1,
    path2.dsa.C2,
    path2.dsa.R1,
    path2.dsa.R2,
    path2.dsa.R3,
    path2.dsa.R4,
    path2.dsa.R5,
    path2.dsa.R6,
    path2.dsa.U1,
    path2.lna.C1,
    path2.lna.C2,
    path2.lna.FB1,
    path2.lna.L1,
    path2.lna.C3,
    path2.lna.C4,
    path2.lna.C5,
    path2.lna.U1,
    R1,
    domain=Domain.UHF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Front",
)
ant_path3 = Macro(
    path3.ctl.C1,
    path3.ctl.U1,
    path3.input.D1,
    path3.input.R1,
    path3.input.J1,
    path3.input.D2,
    path3.input.D3,
    path3.band.C1,
    path3.band.L1,
    path3.band.C2,
    path3.band.C3,
    path3.band.L2,
    path3.band.C4,
    path3.band.C5,
    path3.band.C6,
    path3.band.L3,
    path3.band.C7,
    path3.band.L4,
    path3.band.C8,
    path3.dsa.C1,
    path3.dsa.C2,
    path3.dsa.R1,
    path3.dsa.R2,
    path3.dsa.R3,
    path3.dsa.R4,
    path3.dsa.R5,
    path3.dsa.R6,
    path3.dsa.U1,
    path3.lna.C1,
    path3.lna.C2,
    path3.lna.FB1,
    path3.lna.L1,
    path3.lna.C3,
    path3.lna.C4,
    path3.lna.C5,
    path3.lna.U1,
    R2,
    domain=Domain.UHF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Front",
)
place_paths = Rule(applies_to=(ant_path1, ant_path2, ant_path3), attracted_to="W")
