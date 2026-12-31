from blocks import (
    adc_125m_1ch,
    antenna_input,
    band_filter_dab,
    band_filter_lte,
    band_filter_uhf,
    gain_stage,
    if_combiner,
    if_lpf_52m,
    if_slot_7,
    if_slot_16,
    if_slot_32,
    if_slot_48,
    latch_6,
    latch_24,
    ldo_3v3,
    mixer,
    pad_3db,
    step_attenuator,
)
from netlist_lang import Chain, Domain, Junction, Macro, Port, Rule, SubBlock
from parts.passives import CAP_1N_0402, IND_560N_0805

__doc__ = "4-Band IF-FDM (7/16/32/48 MHz) coherent antenna slice with dedicated 125 MSPS LVDS ADC."
SDI = Port("control data in")
SCK = Port("control clock")
LATCH = Port("control latch")
OE_N = Port("control output enable")
SDO = Port("control data to next slice")
LO1 = Port("Shared LO1 (DAB+ -> 7 MHz IF)")
LO2 = Port("Shared LO2 (DVB-T2 #1 -> 16 MHz IF)")
LO3 = Port("Shared LO3 (DVB-T2 #2 -> 32 MHz IF)")
LO4 = Port("Shared LO4 (DVB-T2 #3 / LTE -> 48 MHz IF)")
CLK_P = Port("125 MHz LVDS sample clock +")
CLK_M = Port("125 MHz LVDS sample clock -")
D0_1_P = Port("D0/D1 LVDS +")
D0_1_M = Port("D0/D1 LVDS -")
D2_3_P = Port("D2/D3 LVDS +")
D2_3_M = Port("D2/D3 LVDS -")
D4_5_P = Port("D4/D5 LVDS +")
D4_5_M = Port("D4/D5 LVDS -")
D6_7_P = Port("D6/D7 LVDS +")
D6_7_M = Port("D6/D7 LVDS -")
D8_9_P = Port("D8/D9 LVDS +")
D8_9_M = Port("D8/D9 LVDS -")
D10_11_P = Port("D10/D11 LVDS +")
D10_11_M = Port("D10/D11 LVDS -")
D12_13_P = Port("D12/D13 LVDS +")
D12_13_M = Port("D12/D13 LVDS -")
DCO_P = Port("DDR bit clock +")
DCO_M = Port("DDR bit clock -")
vcc = Junction("isolated 3.3V for this antenna slice")
ant = Junction("antenna input")
ant_att = Junction("antenna signal after the attenuator")
ctl_link = Junction("control data from the band latch to the antenna latch")
rf_lna = Junction("post-LNA wideband RF")
rf_dab = Junction("DAB RF")
rf_uhf = Junction("DVB-T2 RF")
rf_lte = Junction("LTE RF")
rf1_pad = Junction("rf1 pad")
rf2_pad = Junction("rf2 pad")
rf3_pad = Junction("rf3 pad")
rf4_pad = Junction("rf4 pad")
m1_p = Junction("m1+")
m1_n = Junction("m1-")
m2_p = Junction("m2+")
m2_n = Junction("m2-")
m3_p = Junction("m3+")
m3_n = Junction("m3-")
m4_p = Junction("m4+")
m4_n = Junction("m4-")
if1_se = Junction("if1 se")
if2_se = Junction("if2 se")
if3_se = Junction("if3 se")
if4_se = Junction("if4 se")
if1_f = Junction("if1 f")
if2_f = Junction("if2 f")
if3_f = Junction("if3 f")
if4_f = Junction("if4 f")
if1_g = Junction("if1 g")
if2_g = Junction("if2 g")
if3_g = Junction("if3 g")
if4_g = Junction("if4 g")
if_sum = Junction("combined IF")
if_aa = Junction("anti-aliased IF")


class ldo(SubBlock, block=ldo_3v3):
    OUT = vcc


class ctl(SubBlock, block=latch_24):
    SDI = SDI
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = ctl_link


class ctl0(SubBlock, block=latch_6):
    SDI = ctl_link
    SCK = SCK
    LATCH = LATCH
    OE_N = OE_N
    SDO = SDO


class inp(SubBlock, block=antenna_input):
    OUT = ant


class agc0(SubBlock, block=step_attenuator):
    IN = ant
    OUT = ant_att
    D0_5 = ctl0.Q0
    D1 = ctl0.Q1
    D2 = ctl0.Q2
    D4 = ctl0.Q3
    D8 = ctl0.Q4
    D16 = ctl0.Q5


class lna(SubBlock, block=gain_stage):
    IN = ant_att
    OUT = rf_lna
    VDD = vcc


class flt_dab(SubBlock, block=band_filter_dab):
    IN = rf_lna
    OUT = rf_dab


class flt_uhf(SubBlock, block=band_filter_uhf):
    IN = rf_lna
    OUT = rf_uhf


class flt_lte(SubBlock, block=band_filter_lte):
    IN = rf_lna
    OUT = rf_lte


class pad1(SubBlock, block=pad_3db):
    IN = rf_dab
    OUT = rf1_pad


class pad2(SubBlock, block=pad_3db):
    IN = rf_uhf
    OUT = rf2_pad


class pad3(SubBlock, block=pad_3db):
    IN = rf_uhf
    OUT = rf3_pad


class pad4(SubBlock, block=pad_3db):
    IN = rf_lte
    OUT = rf4_pad


class mx1(SubBlock, block=mixer):
    IN = rf1_pad
    LO = LO1
    OUT_P = m1_p
    OUT_N = m1_n
    VDD = vcc


class mx2(SubBlock, block=mixer):
    IN = rf2_pad
    LO = LO2
    OUT_P = m2_p
    OUT_N = m2_n
    VDD = vcc


class mx3(SubBlock, block=mixer):
    IN = rf3_pad
    LO = LO3
    OUT_P = m3_p
    OUT_N = m3_n
    VDD = vcc


class mx4(SubBlock, block=mixer):
    IN = rf4_pad
    LO = LO4
    OUT_P = m4_p
    OUT_N = m4_n
    VDD = vcc


L1P = IND_560N_0805("IF1 choke +")
L1N = IND_560N_0805("IF1 choke -")
L2P = IND_560N_0805("IF2 choke +")
L2N = IND_560N_0805("IF2 choke -")
L3P = IND_560N_0805("IF3 choke +")
L3N = IND_560N_0805("IF3 choke -")
L4P = IND_560N_0805("IF4 choke +")
L4N = IND_560N_0805("IF4 choke -")
C1A = CAP_1N_0402("IF1 AC")
C2A = CAP_1N_0402("IF2 AC")
C3A = CAP_1N_0402("IF3 AC")
C4A = CAP_1N_0402("IF4 AC")
ch_m1p = Chain("m1+", vcc - L1P - m1_p)
ch_m1n = Chain("m1-", vcc - L1N - m1_n)
ch_m1c = Chain("m1 ac", m1_p - C1A - if1_se)
ch_m2p = Chain("m2+", vcc - L2P - m2_p)
ch_m2n = Chain("m2-", vcc - L2N - m2_n)
ch_m2c = Chain("m2 ac", m2_p - C2A - if2_se)
ch_m3p = Chain("m3+", vcc - L3P - m3_p)
ch_m3n = Chain("m3-", vcc - L3N - m3_n)
ch_m3c = Chain("m3 ac", m3_p - C3A - if3_se)
ch_m4p = Chain("m4+", vcc - L4P - m4_p)
ch_m4n = Chain("m4-", vcc - L4N - m4_n)
ch_m4c = Chain("m4 ac", m4_p - C4A - if4_se)


class lpf1(SubBlock, block=if_slot_7):
    IN = if1_se
    OUT = if1_f


class lpf2(SubBlock, block=if_slot_16):
    IN = if2_se
    OUT = if2_f


class lpf3(SubBlock, block=if_slot_32):
    IN = if3_se
    OUT = if3_f


class lpf4(SubBlock, block=if_slot_48):
    IN = if4_se
    OUT = if4_f


class agc1(SubBlock, block=step_attenuator):
    IN = if1_f
    OUT = if1_g
    D0_5 = ctl.Q0
    D1 = ctl.Q1
    D2 = ctl.Q2
    D4 = ctl.Q3
    D8 = ctl.Q16
    D16 = ctl.Q17


class agc2(SubBlock, block=step_attenuator):
    IN = if2_f
    OUT = if2_g
    D0_5 = ctl.Q4
    D1 = ctl.Q5
    D2 = ctl.Q6
    D4 = ctl.Q7
    D8 = ctl.Q18
    D16 = ctl.Q19


class agc3(SubBlock, block=step_attenuator):
    IN = if3_f
    OUT = if3_g
    D0_5 = ctl.Q8
    D1 = ctl.Q9
    D2 = ctl.Q10
    D4 = ctl.Q11
    D8 = ctl.Q20
    D16 = ctl.Q21


class agc4(SubBlock, block=step_attenuator):
    IN = if4_f
    OUT = if4_g
    D0_5 = ctl.Q12
    D1 = ctl.Q13
    D2 = ctl.Q14
    D4 = ctl.Q15
    D8 = ctl.Q22
    D16 = ctl.Q23


class comb(SubBlock, block=if_combiner):
    IF1 = if1_g
    IF2 = if2_g
    IF3 = if3_g
    IF4 = if4_g
    IF_OUT = if_sum


class lpf_aa(SubBlock, block=if_lpf_52m):
    IN = if_sum
    OUT = if_aa


class adc(SubBlock, block=adc_125m_1ch):
    IF_IN = if_aa
    CLK_P = CLK_P
    CLK_M = CLK_M
    D0_1_P = D0_1_P
    D0_1_M = D0_1_M
    D2_3_P = D2_3_P
    D2_3_M = D2_3_M
    D4_5_P = D4_5_P
    D4_5_M = D4_5_M
    D6_7_P = D6_7_P
    D6_7_M = D6_7_M
    D8_9_P = D8_9_P
    D8_9_M = D8_9_M
    D10_11_P = D10_11_P
    D10_11_M = D10_11_M
    D12_13_P = D12_13_P
    D12_13_M = D12_13_M
    DCO_P = DCO_P
    DCO_M = DCO_M


rf_grp = Macro(
    inp,
    lna,
    flt_dab,
    flt_uhf,
    flt_lte,
    pad1,
    pad2,
    pad3,
    pad4,
    mx1,
    mx2,
    mx3,
    mx4,
    ldo,
    ctl,
    agc0,
    ctl0,
    domain=Domain.UHF,
    emit=(Domain.UHF,),
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Front",
)
if_grp = Macro(
    L1P,
    L1N,
    L2P,
    L2N,
    L3P,
    L3N,
    L4P,
    L4N,
    C1A,
    C2A,
    C3A,
    C4A,
    lpf1,
    lpf2,
    lpf3,
    lpf4,
    agc1,
    agc2,
    agc3,
    agc4,
    comb,
    lpf_aa,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL),
    cluster="RF_Channels",
)
place_rf = Rule(applies_to=(rf_grp,), attracted_to="W")
