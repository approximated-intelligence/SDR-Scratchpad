from blocks import ldo_3v3
from netlist_lang import Chain, Junction, Port, Role, Rule, SubBlock, description
from parts.ic_lmx2571 import IC_LMX2571
from parts.passives import (
    CAP_1N_0402,
    CAP_1U_0402,
    CAP_2U2_0402,
    CAP_4N7_0402,
    CAP_22P_0402_C0G,
    CAP_100N_0402,
    CAP_100P_0402_C0G,
    CAP_470P_0402_C0G,
    RES_1K_0402,
    RES_680R_0402,
)
from parts.supplies import global_

__doc__ = "LMX2571 synthesizer with its own LDO, 39 mA. Loop filter from the TI example with 104 MHz comparison frequency; at 50 MHz the charge pump gain has to be set to 2x to keep the same bandwidth."
REF = Port("50 MHz reference, LVCMOS")
SCK = Port("serial clock")
SDI = Port("serial data")
LE = Port("load enable")
LOCK = Port("lock detect, high when locked")
OUT = Port("LO, about 0 dBm, AC-coupled")
vcc = Junction("3.3 V from the local LDO")
ref_ac = Junction("reference after the coupling capacitor")
cp = Junction("charge pump output and VCO tuning")
lf_z = Junction("loop filter zero")
R1 = RES_1K_0402("keeps digital edges away from the synthesizer")
R2 = RES_1K_0402("keeps digital edges away from the synthesizer")
R3 = RES_1K_0402("keeps digital edges away from the synthesizer")
R4 = RES_1K_0402("keeps digital edges away from the synthesizer")
C1 = CAP_100N_0402("REF - C1 100nF - ref_ac")
C2 = CAP_100N_0402("U1.OSCIN_N - C2 100nF - GND")
C3 = CAP_1N_0402("U1.RFOUT_TX - C3 1nF - OUT")
C4 = CAP_470P_0402_C0G("loop filter C1")
R5 = RES_680R_0402("loop filter R2 and C2")
C5 = CAP_4N7_0402("loop filter R2 and C2")
C6 = CAP_100N_0402("U1.BYPASS1 - C6 100nF - GND")
C7 = CAP_100N_0402("U1.BYPASS2 - C7 100nF - GND")
C8 = CAP_100N_0402("U1.VREF_VCO - C8 100nF - GND")
C9 = CAP_2U2_0402("U1.VREG_VCO - C9 2.2uF - GND")
C10 = CAP_1U_0402("vcc decoupling")
C11 = CAP_100N_0402("vcc decoupling")
C12 = CAP_100N_0402("vcc decoupling")
C13 = CAP_100N_0402("vcc decoupling")
C14 = CAP_100N_0402("vcc decoupling")
C15 = CAP_100N_0402("vcc decoupling")
C16 = CAP_100N_0402("vcc decoupling")


@description("synthesizer supply")
class ldo(SubBlock, block=ldo_3v3):
    OUT = vcc


@description("LMX2571 synthesizer 10 to 1344 MHz")
class U1(IC_LMX2571):
    VCC3P3 = vcc.pinout("Vcc3p3", Role.PWR)
    VCCIO = vcc.pinout("VccIO", Role.PWR)
    VCP_EXT = vcc.pinout("VcpExt", Role.PWR)
    CE = vcc.pinout("CE", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    EP = global_.GND.pinout("DAP", Role.GND)
    FSK_DV = global_.GND.pinout("FSK_DV", Role.GND)
    FSK_D2 = global_.GND.pinout("FSK_D2", Role.GND)
    FSK_D1 = global_.GND.pinout("FSK_D1", Role.GND)
    FSK_D0 = global_.GND.pinout("FSK_D0", Role.GND)
    TRCTL = global_.GND.pinout("TrCtl", Role.GND)
    RFOUT_RX = global_.NC
    FIN = global_.NC
    FLOUT1 = global_.NC
    FLOUT2 = global_.NC
    CPOUT_EXT = global_.NC
    CPOUT = cp.pinout("CPout", Role.SIGNAL)
    OSCIN = ref_ac.pinout("OSCin", Role.SIGNAL)
    NC = global_.NC


keeps_digital_edges_away_from_the_synthesize = Chain(
    "keeps digital edges away from the synthesizer",
    SCK - R1 - U1.CLK.pinout("CLK", Role.SIGNAL),
)
keeps_digital_edges_away_from_the_synthesize_2 = Chain(
    "keeps digital edges away from the synthesizer",
    SDI - R2 - U1.DATA.pinout("DATA", Role.SIGNAL),
)
keeps_digital_edges_away_from_the_synthesize_3 = Chain(
    "keeps digital edges away from the synthesizer",
    LE - R3 - U1.LE.pinout("LE", Role.SIGNAL),
)
keeps_digital_edges_away_from_the_synthesize_4 = Chain(
    "keeps digital edges away from the synthesizer",
    U1.MUXOUT.pinout("MUXout", Role.SIGNAL) - R4 - LOCK,
)
ref_c1_100nf_ref_ac = Chain("REF - C1 100nF - ref_ac", REF - C1 - ref_ac)
u1_oscin_n_c2_100nf_gnd = Chain(
    "U1.OSCIN_N - C2 100nF - GND",
    U1.OSCIN_N.pinout("OSCin*", Role.SIGNAL) - C2 - global_.GND,
)
u1_rfout_tx_c3_1nf_out = Chain(
    "U1.RFOUT_TX - C3 1nF - OUT", U1.RFOUT_TX.pinout("RFoutTx", Role.SIGNAL) - C3 - OUT
)
loop_filter_c1 = Chain("loop filter C1", cp - C4 - global_.GND)
loop_filter_r2_and_c2 = Chain(
    "loop filter R2 and C2", cp - R5 - lf_z - C5 - global_.GND
)
u1_bypass1_c6_100nf_gnd = Chain(
    "U1.BYPASS1 - C6 100nF - GND",
    U1.BYPASS1.pinout("Bypass1", Role.SIGNAL) - C6 - global_.GND,
)
u1_bypass2_c7_100nf_gnd = Chain(
    "U1.BYPASS2 - C7 100nF - GND",
    U1.BYPASS2.pinout("Bypass2", Role.SIGNAL) - C7 - global_.GND,
)
u1_vref_vco_c8_100nf_gnd = Chain(
    "U1.VREF_VCO - C8 100nF - GND",
    U1.VREF_VCO.pinout("VrefVCO", Role.SIGNAL) - C8 - global_.GND,
)
u1_vreg_vco_c9_2_2uf_gnd = Chain(
    "U1.VREG_VCO - C9 2.2uF - GND",
    U1.VREG_VCO.pinout("VregVCO", Role.SIGNAL) - C9 - global_.GND,
)
vcc_decoupling = Chain("vcc decoupling", vcc - C10 - global_.GND)
vcc_decoupling_2 = Chain("vcc decoupling", vcc - C11 - global_.GND)
vcc_decoupling_3 = Chain("vcc decoupling", vcc - C12 - global_.GND)
vcc_decoupling_4 = Chain("vcc decoupling", vcc - C13 - global_.GND)
vcc_decoupling_5 = Chain("vcc decoupling", vcc - C14 - global_.GND)
vcc_decoupling_6 = Chain("vcc decoupling", vcc - C15 - global_.GND)
vcc_decoupling_7 = Chain("vcc decoupling", vcc - C16 - global_.GND)
C17 = CAP_100P_0402_C0G("UHF LO harmonic trap")
C18 = CAP_22P_0402_C0G("UHF LO harmonic trap 2")
vcc_uhf_trap_1 = Chain("UHF LO harmonic trap", vcc - C17 - global_.GND)
vcc_uhf_trap_2 = Chain("UHF LO harmonic trap 2", vcc - C18 - global_.GND)
place_supply_trap = Rule(applies_to=(C17, C18), max_mm={U1: 5.2})
place_bypass = Rule(applies_to=(C6, C7, C8, C9), max_mm={U1: 6.0})
place_loop_filter = Rule(applies_to=(C4, R5, C5), max_mm={U1: 7.0})
