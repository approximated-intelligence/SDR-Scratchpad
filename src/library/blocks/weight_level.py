from blocks import latch_6, step_attenuator
from netlist_lang import Port, SubBlock, description

__doc__ = "One antenna of one output with fixed phase: only a step attenuator."
SDI = Port("control data in")
SCK = Port("control clock")
LATCH = Port("control latch")
OE_N = Port("control output enable")
SDO = Port("control data to the next block")
IN = Port("from the antenna")
OUT = Port("to the combiner")


@description("attenuator bits")
class ctl(SubBlock, block=latch_6):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO


@description("step attenuator")
class dsa(SubBlock, block=step_attenuator):
    IN = IN
    OUT = OUT
    D0_5 = ctl.Q0
    D1 = ctl.Q1
    D2 = ctl.Q2
    D4 = ctl.Q3
    D8 = ctl.Q4
    D16 = ctl.Q5
