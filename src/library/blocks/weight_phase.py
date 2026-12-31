from blocks import latch_18, phase_shifter, step_attenuator
from netlist_lang import Junction, Port, SubBlock, description

__doc__ = "One antenna of one output with its own level and phase: step attenuator and 6-bit phase shifter, both passive."
SDI = Port("control data in")
SCK = Port("control clock")
LATCH = Port("control latch")
OE_N = Port("control output enable")
SDO = Port("control data to the next block")
IN = Port("from the antenna")
OUT = Port("to the combiner")
att = Junction("after the attenuator")


@description("attenuator and phase bits")
class ctl(SubBlock, block=latch_18):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO


@description("step attenuator")
class dsa(SubBlock, block=step_attenuator):
    IN = IN
    OUT = att
    D0_5 = ctl.Q0
    D1 = ctl.Q1
    D2 = ctl.Q2
    D4 = ctl.Q3
    D8 = ctl.Q4
    D16 = ctl.Q5


@description("phase shifter")
class phase(SubBlock, block=phase_shifter):
    IN = att
    OUT = OUT
    P5 = ctl.Q6
    P11 = ctl.Q7
    P22 = ctl.Q8
    P45 = ctl.Q9
    P90 = ctl.Q10
    P180 = ctl.Q11
    P5_N = ctl.Q12
    P11_N = ctl.Q13
    P22_N = ctl.Q14
    P45_N = ctl.Q15
    P90_N = ctl.Q16
    P180_N = ctl.Q17
