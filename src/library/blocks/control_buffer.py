from netlist_lang import Chain, Domain, Macro, Port, Role, description
from parts.ic_74lvc244apw import IC_74LVC244APW
from parts.passives import CAP_100N_0402, RES_33R_0402
from parts.supplies import global_

__doc__ = "74LVC244: separate, series-terminated control lines for the antenna latches, the channel latches and the synthesizers. The lines rest while the receiver runs."
SCK = Port("clock from the logic")
SDI = Port("data from the logic")
LATCH = Port("latch from the logic")
ANT_SCK = Port("clock, antenna latches")
ANT_SDI = Port("data, first latch")
ANT_LATCH = Port("latch, antennas")
CH_SCK = Port("clock, channel latches")
CH_LATCH = Port("latch, channels")
PLL_SCK = Port("clock, synthesizers")
PLL_SDI = Port("data, synthesizers")
R1 = RES_33R_0402("series termination")
R2 = RES_33R_0402("series termination")
R3 = RES_33R_0402("series termination")
R4 = RES_33R_0402("series termination")
R5 = RES_33R_0402("series termination")
R6 = RES_33R_0402("series termination")
R7 = RES_33R_0402("series termination")
C1 = CAP_100N_0402("V3V3 decoupling")


@description("74LVC244A 8-bit buffer")
class U1(IC_74LVC244APW):
    OE1_N = global_.GND.pinout("1OE", Role.GND)
    OE2_N = global_.GND.pinout("2OE", Role.GND)
    GND = global_.GND.pinout("GND", Role.GND)
    VCC = global_.V3V3.pinout("VCC", Role.PWR)
    A2_0 = global_.GND.pinout("2A0", Role.GND)
    Y2_0 = global_.NC
    A1_0 = SCK.pinout("1A0", Role.SIGNAL)
    A1_1 = SCK.pinout("1A1", Role.SIGNAL)
    A1_2 = SCK.pinout("1A2", Role.SIGNAL)
    A1_3 = LATCH.pinout("1A3", Role.SIGNAL)
    A2_3 = LATCH.pinout("2A3", Role.SIGNAL)
    A2_2 = SDI.pinout("2A2", Role.SIGNAL)
    A2_1 = SDI.pinout("2A1", Role.SIGNAL)


series_termination = Chain(
    "series termination", U1.Y1_0.pinout("1Y0", Role.SIGNAL) - R1 - ANT_SCK
)
series_termination_2 = Chain(
    "series termination", U1.Y1_1.pinout("1Y1", Role.SIGNAL) - R2 - CH_SCK
)
series_termination_3 = Chain(
    "series termination", U1.Y1_2.pinout("1Y2", Role.SIGNAL) - R3 - PLL_SCK
)
series_termination_4 = Chain(
    "series termination", U1.Y1_3.pinout("1Y3", Role.SIGNAL) - R4 - ANT_LATCH
)
series_termination_5 = Chain(
    "series termination", U1.Y2_3.pinout("2Y3", Role.SIGNAL) - R5 - CH_LATCH
)
series_termination_6 = Chain(
    "series termination", U1.Y2_2.pinout("2Y2", Role.SIGNAL) - R6 - ANT_SDI
)
series_termination_7 = Chain(
    "series termination", U1.Y2_1.pinout("2Y1", Role.SIGNAL) - R7 - PLL_SDI
)
v3v3_decoupling = Chain("V3V3 decoupling", global_.V3V3 - C1 - global_.GND)
control_buffer_grp = Macro(
    R1,
    R2,
    R3,
    R4,
    R5,
    R6,
    R7,
    C1,
    U1,
    domain=Domain.DIGITAL,
    emit=(Domain.DIGITAL,),
    cluster="Digital",
)
