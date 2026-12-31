from netlist_lang import Chain, Junction, Port, Role, Rule, description
from parts.ic_bgs12p2l6 import IC_BGS12P2L6
from parts.passives import (
    CAP_0P5_0402_C0G,
    CAP_1P2_0402_C0G,
    CAP_2P2_0402_C0G,
    CAP_5P6_0402_C0G,
    CAP_8P2_0402_C0G,
    CAP_15P_0402_C0G,
    CAP_100N_0402,
    IND_2N7_0402,
    IND_5N1_0402,
    IND_10N_0402,
    IND_13N_0402,
    IND_33N_0402,
    IND_68N_0402,
    RES_10K_0402,
)
from parts.supplies import global_

__doc__ = "Six-bit switched phase shifter, 5.6 degree steps, designed for 570 MHz. Each bit switches between two networks. The output switches have RF1 and RF2 exchanged, so that the two paths do not cross and all parts stay on the top side: each _N input needs the opposite level of its bit. Phase per bit is not exact across the band: calibrate per channel."
IN = Port("input, no DC allowed")
OUT = Port("output, no DC allowed")
P5 = Port("5.6 degrees, input switch")
P11 = Port("11.25 degrees, input switch")
P22 = Port("22.5 degrees, input switch")
P45 = Port("45 degrees, input switch")
P90 = Port("90 degrees, input switch")
P180 = Port("180 degrees, input switch")
P5_N = Port("5.6 degrees, output switch, opposite level")
P11_N = Port("11.25 degrees, output switch, opposite level")
P22_N = Port("22.5 degrees, output switch, opposite level")
P45_N = Port("45 degrees, output switch, opposite level")
P90_N = Port("90 degrees, output switch, opposite level")
P180_N = Port("180 degrees, output switch, opposite level")
n1 = Junction("between bit 180 and bit 90")
a180_in = Junction("bit 180, path A input")
a180_out = Junction("bit 180, path A output")
b180_in = Junction("bit 180, path B input")
b180_out = Junction("bit 180, path B output")
n2 = Junction("between bit 90 and bit 45")
a90_in = Junction("bit 90, path A input")
a90_out = Junction("bit 90, path A output")
b90_in = Junction("bit 90, path B input")
b90_out = Junction("bit 90, path B output")
n3 = Junction("between bit 45 and bit 22")
a45_in = Junction("bit 45, path A input")
a45_out = Junction("bit 45, path A output")
b45_in = Junction("bit 45, path B input")
b45_out = Junction("bit 45, path B output")
n4 = Junction("between bit 22 and bit 11")
a22_in = Junction("bit 22, reference path")
b22_in = Junction("bit 22, delay path input")
b22_out = Junction("bit 22, delay path output")
n5 = Junction("between bit 11 and bit 5")
a11_in = Junction("bit 11, reference path")
b11_in = Junction("bit 11, delay path input")
b11_out = Junction("bit 11, delay path output")
a5_in = Junction("bit 5, reference path")
b5_in = Junction("bit 5, delay path input")
b5_out = Junction("bit 5, delay path output")
C1 = CAP_5P6_0402_C0G("bit 180 high-pass, series")
L1 = IND_13N_0402("bit 180 high-pass, shunt")
L2 = IND_13N_0402("bit 180 high-pass, shunt")
L3 = IND_13N_0402("bit 180 low-pass, series")
C2 = CAP_5P6_0402_C0G("bit 180 low-pass, shunt")
C3 = CAP_5P6_0402_C0G("bit 180 low-pass, shunt")
C4 = CAP_100N_0402("bit 180 switch supply")
R1 = RES_10K_0402("defined while the latch is off")
R2 = RES_10K_0402("defined while the latch is off")
C5 = CAP_8P2_0402_C0G("bit 90 high-pass, series")
L4 = IND_33N_0402("bit 90 high-pass, shunt")
L5 = IND_33N_0402("bit 90 high-pass, shunt")
L6 = IND_10N_0402("bit 90 low-pass, series")
C6 = CAP_2P2_0402_C0G("bit 90 low-pass, shunt")
C7 = CAP_2P2_0402_C0G("bit 90 low-pass, shunt")
C8 = CAP_100N_0402("bit 90 switch supply")
R3 = RES_10K_0402("defined while the latch is off")
R4 = RES_10K_0402("defined while the latch is off")
C9 = CAP_15P_0402_C0G("bit 45 high-pass, series")
L7 = IND_68N_0402("bit 45 high-pass, shunt")
L8 = IND_68N_0402("bit 45 high-pass, shunt")
L9 = IND_5N1_0402("bit 45 low-pass, series")
C10 = CAP_1P2_0402_C0G("bit 45 low-pass, shunt")
C11 = CAP_1P2_0402_C0G("bit 45 low-pass, shunt")
C12 = CAP_100N_0402("bit 45 switch supply")
R5 = RES_10K_0402("defined while the latch is off")
R6 = RES_10K_0402("defined while the latch is off")
L10 = IND_5N1_0402("bit 22 low-pass, series")
C13 = CAP_1P2_0402_C0G("bit 22 low-pass, shunt")
C14 = CAP_1P2_0402_C0G("bit 22 low-pass, shunt")
C15 = CAP_100N_0402("bit 22 switch supply")
R7 = RES_10K_0402("defined while the latch is off")
R8 = RES_10K_0402("defined while the latch is off")
L11 = IND_2N7_0402("bit 11 low-pass, series")
C16 = CAP_0P5_0402_C0G("bit 11 low-pass, shunt")
C17 = CAP_0P5_0402_C0G("bit 11 low-pass, shunt")
C18 = CAP_100N_0402("bit 11 switch supply")
R9 = RES_10K_0402("defined while the latch is off")
R10 = RES_10K_0402("defined while the latch is off")
L12 = IND_2N7_0402("bit 5 low-pass, series")
C19 = CAP_100N_0402("bit 5 switch supply")
R11 = RES_10K_0402("defined while the latch is off")
R12 = RES_10K_0402("defined while the latch is off")


@description("bit 180, input switch")
class U1(IC_BGS12P2L6):
    RF2 = b180_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = a180_in.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = IN.pinout("RFIN", Role.SIGNAL)
    CTRL = P180.pinout("CTRL", Role.SIGNAL)


@description("bit 180, output switch")
class U2(IC_BGS12P2L6):
    RF2 = a180_out.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = b180_out.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n1.pinout("RFIN", Role.SIGNAL)
    CTRL = P180_N.pinout("CTRL", Role.SIGNAL)


@description("bit 90, input switch")
class U3(IC_BGS12P2L6):
    RF2 = b90_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = a90_in.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n1.pinout("RFIN", Role.SIGNAL)
    CTRL = P90.pinout("CTRL", Role.SIGNAL)


@description("bit 90, output switch")
class U4(IC_BGS12P2L6):
    RF2 = a90_out.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = b90_out.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n2.pinout("RFIN", Role.SIGNAL)
    CTRL = P90_N.pinout("CTRL", Role.SIGNAL)


@description("bit 45, input switch")
class U5(IC_BGS12P2L6):
    RF2 = b45_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = a45_in.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n2.pinout("RFIN", Role.SIGNAL)
    CTRL = P45.pinout("CTRL", Role.SIGNAL)


@description("bit 45, output switch")
class U6(IC_BGS12P2L6):
    RF2 = a45_out.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = b45_out.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n3.pinout("RFIN", Role.SIGNAL)
    CTRL = P45_N.pinout("CTRL", Role.SIGNAL)


@description("bit 22, input switch")
class U7(IC_BGS12P2L6):
    RF2 = b22_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = a22_in.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n3.pinout("RFIN", Role.SIGNAL)
    CTRL = P22.pinout("CTRL", Role.SIGNAL)


@description("bit 22, output switch")
class U8(IC_BGS12P2L6):
    RF2 = a22_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = b22_out.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n4.pinout("RFIN", Role.SIGNAL)
    CTRL = P22_N.pinout("CTRL", Role.SIGNAL)


@description("bit 11, input switch")
class U9(IC_BGS12P2L6):
    RF2 = b11_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = a11_in.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n4.pinout("RFIN", Role.SIGNAL)
    CTRL = P11.pinout("CTRL", Role.SIGNAL)


@description("bit 11, output switch")
class U10(IC_BGS12P2L6):
    RF2 = a11_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = b11_out.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n5.pinout("RFIN", Role.SIGNAL)
    CTRL = P11_N.pinout("CTRL", Role.SIGNAL)


@description("bit 5, input switch")
class U11(IC_BGS12P2L6):
    RF2 = b5_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = a5_in.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = n5.pinout("RFIN", Role.SIGNAL)
    CTRL = P5.pinout("CTRL", Role.SIGNAL)


@description("bit 5, output switch")
class U12(IC_BGS12P2L6):
    RF2 = a5_in.pinout("RF2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    RF1 = b5_out.pinout("RF1", Role.SIGNAL)
    VDD = global_.V3V3A.pinout("VDD", Role.PWR)
    RFIN = OUT.pinout("RFIN", Role.SIGNAL)
    CTRL = P5_N.pinout("CTRL", Role.SIGNAL)


bit_180_high_pass_series = Chain("bit 180 high-pass, series", a180_in - C1 - a180_out)
bit_180_high_pass_shunt = Chain("bit 180 high-pass, shunt", a180_in - L1 - global_.GND)
bit_180_high_pass_shunt_2 = Chain(
    "bit 180 high-pass, shunt", a180_out - L2 - global_.GND
)
bit_180_low_pass_series = Chain("bit 180 low-pass, series", b180_in - L3 - b180_out)
bit_180_low_pass_shunt = Chain("bit 180 low-pass, shunt", b180_in - C2 - global_.GND)
bit_180_low_pass_shunt_2 = Chain("bit 180 low-pass, shunt", b180_out - C3 - global_.GND)
bit_180_switch_supply = Chain("bit 180 switch supply", global_.V3V3A - C4 - global_.GND)
defined_while_the_latch_is_off = Chain(
    "defined while the latch is off", P180 - R1 - global_.GND
)
defined_while_the_latch_is_off_2 = Chain(
    "defined while the latch is off", global_.V3V3A - R2 - P180_N
)
bit_90_high_pass_series = Chain("bit 90 high-pass, series", a90_in - C5 - a90_out)
bit_90_high_pass_shunt = Chain("bit 90 high-pass, shunt", a90_in - L4 - global_.GND)
bit_90_high_pass_shunt_2 = Chain("bit 90 high-pass, shunt", a90_out - L5 - global_.GND)
bit_90_low_pass_series = Chain("bit 90 low-pass, series", b90_in - L6 - b90_out)
bit_90_low_pass_shunt = Chain("bit 90 low-pass, shunt", b90_in - C6 - global_.GND)
bit_90_low_pass_shunt_2 = Chain("bit 90 low-pass, shunt", b90_out - C7 - global_.GND)
bit_90_switch_supply = Chain("bit 90 switch supply", global_.V3V3A - C8 - global_.GND)
defined_while_the_latch_is_off_3 = Chain(
    "defined while the latch is off", P90 - R3 - global_.GND
)
defined_while_the_latch_is_off_4 = Chain(
    "defined while the latch is off", global_.V3V3A - R4 - P90_N
)
bit_45_high_pass_series = Chain("bit 45 high-pass, series", a45_in - C9 - a45_out)
bit_45_high_pass_shunt = Chain("bit 45 high-pass, shunt", a45_in - L7 - global_.GND)
bit_45_high_pass_shunt_2 = Chain("bit 45 high-pass, shunt", a45_out - L8 - global_.GND)
bit_45_low_pass_series = Chain("bit 45 low-pass, series", b45_in - L9 - b45_out)
bit_45_low_pass_shunt = Chain("bit 45 low-pass, shunt", b45_in - C10 - global_.GND)
bit_45_low_pass_shunt_2 = Chain("bit 45 low-pass, shunt", b45_out - C11 - global_.GND)
bit_45_switch_supply = Chain("bit 45 switch supply", global_.V3V3A - C12 - global_.GND)
defined_while_the_latch_is_off_5 = Chain(
    "defined while the latch is off", P45 - R5 - global_.GND
)
defined_while_the_latch_is_off_6 = Chain(
    "defined while the latch is off", global_.V3V3A - R6 - P45_N
)
bit_22_low_pass_series = Chain("bit 22 low-pass, series", b22_in - L10 - b22_out)
bit_22_low_pass_shunt = Chain("bit 22 low-pass, shunt", b22_in - C13 - global_.GND)
bit_22_low_pass_shunt_2 = Chain("bit 22 low-pass, shunt", b22_out - C14 - global_.GND)
bit_22_switch_supply = Chain("bit 22 switch supply", global_.V3V3A - C15 - global_.GND)
defined_while_the_latch_is_off_7 = Chain(
    "defined while the latch is off", P22 - R7 - global_.GND
)
defined_while_the_latch_is_off_8 = Chain(
    "defined while the latch is off", global_.V3V3A - R8 - P22_N
)
bit_11_low_pass_series = Chain("bit 11 low-pass, series", b11_in - L11 - b11_out)
bit_11_low_pass_shunt = Chain("bit 11 low-pass, shunt", b11_in - C16 - global_.GND)
bit_11_low_pass_shunt_2 = Chain("bit 11 low-pass, shunt", b11_out - C17 - global_.GND)
bit_11_switch_supply = Chain("bit 11 switch supply", global_.V3V3A - C18 - global_.GND)
defined_while_the_latch_is_off_9 = Chain(
    "defined while the latch is off", P11 - R9 - global_.GND
)
defined_while_the_latch_is_off_10 = Chain(
    "defined while the latch is off", global_.V3V3A - R10 - P11_N
)
bit_5_low_pass_series = Chain("bit 5 low-pass, series", b5_in - L12 - b5_out)
bit_5_switch_supply = Chain("bit 5 switch supply", global_.V3V3A - C19 - global_.GND)
defined_while_the_latch_is_off_11 = Chain(
    "defined while the latch is off", P5 - R11 - global_.GND
)
defined_while_the_latch_is_off_12 = Chain(
    "defined while the latch is off", global_.V3V3A - R12 - P5_N
)
place_bit_180 = Rule(
    applies_to=(
        U2,
        C1,
        L1,
        L2,
        L3,
        C2,
        C3,
        C4,
    ),
    max_mm={U1: 5.0},
)
place_bit_90 = Rule(
    applies_to=(
        U4,
        C5,
        L4,
        L5,
        L6,
        C6,
        C7,
        C8,
    ),
    max_mm={U3: 5.0},
)
place_bit_45 = Rule(
    applies_to=(
        U6,
        C9,
        L7,
        L8,
        L9,
        C10,
        C11,
        C12,
    ),
    max_mm={U5: 5.0},
)
place_bit_22 = Rule(
    applies_to=(
        U8,
        L10,
        C13,
        C14,
        C15,
    ),
    max_mm={U7: 5.0},
)
place_bit_11 = Rule(
    applies_to=(
        U10,
        L11,
        C16,
        C17,
        C18,
    ),
    max_mm={U9: 5.0},
)
place_bit_5 = Rule(
    applies_to=(
        U12,
        L12,
        C19,
    ),
    max_mm={U11: 5.0},
)
