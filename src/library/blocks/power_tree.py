from netlist_lang import SubBlock, description

from blocks.buck_1v0 import buck_1v0
from blocks.buck_1v8 import buck_1v8
from blocks.buck_3v3 import buck_3v3
from blocks.buck_3v6 import buck_3v6
from blocks.ldo_1v8a import ldo_1v8a
from blocks.ldo_3v3a import ldo_3v3a
from blocks.ldo_3v3l import ldo_3v3l

__doc__ = "All supplies from 5 V: four bucks and three LDOs. More LDOs sit next to their loads: one per receiver channel, one per synthesizer, one for the reference clock."


@description("3.6 V for the LDOs")
class b3v6(SubBlock, block=buck_3v6):
    pass


@description("3.3 V digital")
class b3v3(SubBlock, block=buck_3v3):
    pass


@description("1.8 V")
class b1v8(SubBlock, block=buck_1v8):
    pass


@description("1.0 V")
class b1v0(SubBlock, block=buck_1v0):
    pass


@description("attenuators, switches, latches")
class l3v3a(SubBlock, block=ldo_3v3a):
    pass


@description("first amplifiers")
class l3v3l(SubBlock, block=ldo_3v3l):
    pass


@description("ADC")
class l1v8a(SubBlock, block=ldo_1v8a):
    pass
