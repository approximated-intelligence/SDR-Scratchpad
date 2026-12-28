from netlist_lang import Junction, Port, SubBlock, description
from parts.supplies import global_

from blocks.antenna_input import antenna_input
from blocks.band_filter_uhf import band_filter_uhf
from blocks.gain_stage import gain_stage
from blocks.latch_6 import latch_6
from blocks.step_attenuator import step_attenuator

__doc__ = "One antenna with its own amplifier: band filter, step attenuator, amplifier."
SDI = Port("control data in")
SCK = Port("control clock")
LATCH = Port("control latch")
OE_N = Port("control output enable")
SDO = Port("control data to the next block")
OUT = Port("to the receiver channel")
ant = Junction("antenna signal")
filt = Junction("after the band filter")
att = Junction("after the attenuator")


@description("attenuator bits")
class ctl(SubBlock, block=latch_6):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO


@description("connector and protection")
class input(SubBlock, block=antenna_input):
    OUT = ant


@description("band filter")
class band(SubBlock, block=band_filter_uhf):
    IN = ant
    OUT = filt


@description("step attenuator")
class dsa(SubBlock, block=step_attenuator):
    IN = filt
    OUT = att
    D0_5 = ctl.Q0
    D1 = ctl.Q1
    D2 = ctl.Q2
    D4 = ctl.Q3
    D8 = ctl.Q4
    D16 = ctl.Q5


@description("amplifier")
class lna(SubBlock, block=gain_stage):
    IN = att
    OUT = OUT
    VDD = global_.V3V3L
