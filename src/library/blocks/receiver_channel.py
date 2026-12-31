from blocks import (
    gain_stage,
    if1_balun,
    if2_driver,
    image_filter,
    latch_6,
    ldo_3v3,
    mixer,
    pad_3db,
    step_attenuator,
)
from netlist_lang import Junction, Port, Rule, SubBlock, description
from parts.fl_ta0289a import FL_TA0289A
from parts.supplies import global_

__doc__ = "Receiver channel: image filter, mixer to 159.0 MHz, SAW filter, step attenuator, amplifier, second SAW filter, mixer to 12.5 MHz, filter, converter driver. The only amplifier sits behind the first SAW filter."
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
vcc = Junction("3.3 V of this channel")
rf_f = Junction("after the image filter")
m1_p = Junction("first mixer output +")
m1_n = Junction("first mixer output -")
if_a = Junction("159 MHz at the first SAW filter")
if_b = Junction("after the first SAW filter")
if_c = Junction("after the attenuator")
if_d = Junction("after the amplifier")
if_e = Junction("after the pad")
if_f = Junction("after the second SAW filter")
m2_p = Junction("second mixer output +")
m2_n = Junction("second mixer output -")


@description("attenuator bits")
class ctl(SubBlock, block=latch_6):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO


@description("supply of this channel")
class ldo(SubBlock, block=ldo_3v3):
    OUT = vcc


@description("image filter")
class image(SubBlock, block=image_filter):
    IN = RF
    OUT = rf_f


@description("first mixer")
class mx1(SubBlock, block=mixer):
    IN = rf_f
    LO = LO1
    OUT_P = m1_p
    OUT_N = m1_n
    VDD = vcc


@description("balun at 159 MHz")
class bal(SubBlock, block=if1_balun):
    IN_P = m1_p
    IN_N = m1_n
    OUT = if_a
    VDD = vcc


@description("step attenuator")
class dsa(SubBlock, block=step_attenuator):
    IN = if_b
    OUT = if_c
    D0_5 = ctl.Q0
    D1 = ctl.Q1
    D2 = ctl.Q2
    D4 = ctl.Q3
    D8 = ctl.Q4
    D16 = ctl.Q5


@description("IF amplifier")
class amp(SubBlock, block=gain_stage):
    IN = if_c
    OUT = if_d
    VDD = vcc


@description("keeps the amplifier stable at the filter")
class pad(SubBlock, block=pad_3db):
    IN = if_d
    OUT = if_e


@description("second mixer")
class mx2(SubBlock, block=mixer):
    IN = if_f
    LO = LO2
    OUT_P = m2_p
    OUT_N = m2_n
    VDD = vcc


@description("filter and converter driver")
class drv(SubBlock, block=if2_driver):
    IN_P = m2_p
    IN_N = m2_n
    OUT_P = OUT_P
    OUT_N = OUT_N
    VDD = vcc


@description("first SAW filter")
class FL1(FL_TA0289A):
    OUT = if_b
    IN = if_a
    GND = global_.GND


@description("second SAW filter")
class FL2(FL_TA0289A):
    OUT = if_f
    IN = if_e
    GND = global_.GND


place_if1_match = Rule(
    applies_to=(bal.L1, bal.C1, bal.L2, bal.C2), max_mm={mx1.U1: 7.5}
)
place_if2_match = Rule(applies_to=(drv.L1, drv.L2, drv.C1), max_mm={mx2.U1: 8.5})
