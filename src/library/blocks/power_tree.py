from blocks import buck_1v0, buck_1v8, buck_3v3, buck_3v6, ldo_1v8a, ldo_3v3a, ldo_3v3l
from netlist_lang import SubBlock, description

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
