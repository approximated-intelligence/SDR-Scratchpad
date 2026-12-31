from blocks import anti_alias
from netlist_lang import (
    Bench,
    Chain,
    Domain,
    Junction,
    Macro,
    Port,
    Role,
    Rule,
    SubBlock,
    description,
    silkscreen,
)
from parts.ic_74cbtlv3253pgg import IC_74CBTLV3253PGG
from parts.ic_74lvc2g66dp import IC_74LVC2G66DP
from parts.ic_opa2320aidr import IC_OPA2320AIDR
from parts.passives import (
    CAP_1U_0402,
    CAP_1U_0603,
    CAP_2N2_0805_C0G,
    CAP_10U_0603,
    CAP_10U_0805,
    CAP_100N_0402,
    CAP_100P_0402_C0G,
    CAP_180P_0402_C0G,
    CAP_390P_0402_C0G,
    RES_10K_0402,
    RES_23K2_0402,
    RES_50K_0402,
    RES_100K_0402,
    RES_100R_0402,
    RES_301R_0402,
    TP_PAD_D1_5,
)
from parts.supplies import global_

__doc__ = "Tayloe I/Q mixer: commutating switch, sampling caps, I and Q difference amps, anti-alias filters to the ADC"
RF = Port("RF input after the impedance transformation")
LO0 = Port("LO 0 degrees, select bit S0 from the PLL")
LO90 = Port("LO 90 degrees, select bit S1 from the PLL")
OUT_I = Port("filtered I baseband, to the ADC")
OUT_Q = Port("filtered Q baseband, to the ADC")
RX_GAIN = Port("receive gain: high takes 10 dB away, low or open is full gain")
i_p = Junction("I sampling node, phase 0 degrees")
i_n = Junction("I sampling node, phase 180 degrees")
q_p = Junction("Q sampling node, phase 0 degrees of section 2")
q_n = Junction("Q sampling node, phase 180 degrees of section 2")
i_opa_p = Junction("I difference amp + input")
i_opa_n = Junction("I difference amp - input")
q_opa_p = Junction("Q difference amp + input")
q_opa_n = Junction("Q difference amp - input")
vref = Junction("I mid-rail reference, from the R1/R2 divider")
vref_q = Junction("Q mid-rail reference, from the R11/R12 divider")
sw_vcc = Junction("switch supply after R13")
C1 = CAP_100N_0402("switch decoupling")
C2 = CAP_1U_0603("switch bulk decoupling")
C3 = CAP_2N2_0805_C0G("I+ sampling cap").silkscreen("2.2n")
C4 = CAP_2N2_0805_C0G("I- sampling cap").silkscreen("2.2n")
C5 = CAP_2N2_0805_C0G("Q+ sampling cap").silkscreen("2.2n")
C6 = CAP_2N2_0805_C0G("Q- sampling cap").silkscreen("2.2n")
C7 = CAP_100N_0402("op-amp decoupling")
C8 = CAP_1U_0603("op-amp bulk decoupling")
C9 = CAP_10U_0603("VREF filter cap")
C10 = CAP_10U_0805("I+ DC block")
C11 = CAP_10U_0805("I- DC block")
C12 = CAP_10U_0805("Q+ DC block")
C13 = CAP_10U_0805("Q- DC block")
C14 = CAP_180P_0402_C0G("I difference amp feedback cap")
C15 = CAP_180P_0402_C0G("Q difference amp feedback cap")
C16 = CAP_100N_0402("U3 decoupling")
sk_i = Junction("I Sallen-Key node, to the buffer")
sk_q = Junction("Q Sallen-Key node, to the buffer")
sko_i = Junction("I Sallen-Key buffer output")
sko_q = Junction("Q Sallen-Key buffer output")


@description("dual op-amp: unity-gain Sallen-Key buffers, A for I, B for Q")
class U3(IC_OPA2320AIDR):
    V_N = global_.GND.pinout("V-", Role.GND)
    V_P = global_.ANALOG.pinout("VDD", Role.PWR)
    INA_P = sk_i.pinout("IN+_A", Role.SIGNAL)
    INA_N = sko_i.pinout("IN-_A", Role.SIGNAL)
    OUTA = sko_i.pinout("OUT_A", Role.SIGNAL)
    INB_P = sk_q.pinout("IN+_B", Role.SIGNAL)
    INB_N = sko_q.pinout("IN-_B", Role.SIGNAL)
    OUTB = sko_q.pinout("OUT_B", Role.SIGNAL)


R1 = RES_10K_0402("I VREF divider, upper")
R2 = RES_10K_0402("I VREF divider, lower")
R11 = RES_10K_0402("Q VREF divider, upper")
R12 = RES_10K_0402("Q VREF divider, lower")
R13 = RES_100R_0402("switch supply filter")
C17 = CAP_10U_0603("Q VREF filter cap")
C18 = CAP_100N_0402("I VREF HF cap")
C19 = CAP_100N_0402("Q VREF HF cap")
C20 = CAP_1U_0402("switch supply filter cap")
C21 = CAP_100P_0402_C0G("switch supply HF cap")
R3 = RES_301R_0402("I+ input resistor")
R4 = RES_301R_0402("I- input resistor")
R5 = RES_50K_0402("I difference amp feedback resistor")
R6 = RES_50K_0402("I+ bias to VREF")
R7 = RES_301R_0402("Q+ input resistor")
R8 = RES_301R_0402("Q- input resistor")
R9 = RES_50K_0402("Q difference amp feedback resistor")
R10 = RES_50K_0402("Q+ bias to VREF")
R14 = RES_23K2_0402("I feedback at 10 dB less")
R15 = RES_23K2_0402("I+ bias at 10 dB less")
C22 = CAP_390P_0402_C0G("I feedback cap at 10 dB less, keeps the corner")
C24 = CAP_100N_0402("U4 decoupling")
i_low_fb = Junction("I feedback at 10 dB less, to the switch")
i_low_bias = Junction("I+ bias at 10 dB less, to the switch")
R16 = RES_23K2_0402("Q feedback at 10 dB less")
R17 = RES_23K2_0402("Q+ bias at 10 dB less")
C23 = CAP_390P_0402_C0G("Q feedback cap at 10 dB less, keeps the corner")
C25 = CAP_100N_0402("U5 decoupling")
q_low_fb = Junction("Q feedback at 10 dB less, to the switch")
q_low_bias = Junction("Q+ bias at 10 dB less, to the switch")
R18 = RES_100K_0402("RX_GAIN pull-down, full gain while the MCU starts")
TP1 = TP_PAD_D1_5("VREF probe").silkscreen("VREF HI-Z")


@description("quadrature commutating switch: section 1 samples I, section 2 samples Q")
class U1(IC_74CBTLV3253PGG):
    P1OE = global_.GND.pinout("1OE", Role.GND)
    P2OE = global_.GND.pinout("2OE", Role.GND)
    GND = global_.GND.pinout("GND", Role.GND)
    VCC = sw_vcc.pinout("VCC", Role.PWR)
    S0 = LO0.pinout("S0", Role.SIGNAL)
    S1 = LO90.pinout("S1", Role.SIGNAL)
    P1A = RF.pinout("1A_RF", Role.SIGNAL)
    P2A = RF.pinout("2A_RF", Role.SIGNAL)
    P1B1 = i_p.pinout("1B1_IP", Role.SIGNAL, i_opa_p)
    P1B2 = q_p.pinout("1B2_QP", Role.SIGNAL, q_opa_p)
    P1B3 = q_n.pinout("1B3_QN", Role.SIGNAL, q_opa_n)
    P1B4 = i_n.pinout("1B4_IN", Role.SIGNAL, i_opa_n)
    P2B1 = i_p.pinout("2B1_IP", Role.SIGNAL, i_opa_p)
    P2B2 = q_p.pinout("2B2_QP", Role.SIGNAL, q_opa_p)
    P2B3 = q_n.pinout("2B3_QN", Role.SIGNAL, q_opa_n)
    P2B4 = i_n.pinout("2B4_IN", Role.SIGNAL, i_opa_n)


@description("dual op-amp: A is the I difference amp, B the Q difference amp")
class U2(IC_OPA2320AIDR):
    V_N = global_.GND.pinout("V-", Role.GND)
    V_P = global_.ANALOG.pinout("VDD", Role.PWR)
    INA_P = i_opa_p.pinout("IN+_A", Role.SIGNAL, i_p)
    INA_N = i_opa_n.pinout("IN-_A", Role.SIGNAL, i_n)
    INB_P = q_opa_p.pinout("IN+_B", Role.SIGNAL, q_p)
    INB_N = q_opa_n.pinout("IN-_B", Role.SIGNAL, q_n)


@description("I anti-alias filter to the ADC")
@silkscreen(TP1="I_OUT HI-Z")
class i_filter(SubBlock, block=anti_alias):
    IN = U2.OUTA.pinout("OUT_A", Role.SIGNAL, OUT_I)
    VREF = vref
    OUT = OUT_I
    n2 = sk_i
    SK_OUT = sko_i


@description("Q anti-alias filter to the ADC")
@silkscreen(TP1="Q_OUT HI-Z")
class q_filter(SubBlock, block=anti_alias):
    IN = U2.OUTB.pinout("OUT_B", Role.SIGNAL, OUT_Q)
    VREF = vref_q
    OUT = OUT_Q
    n2 = sk_q
    SK_OUT = sko_q


u3_decoupling = Chain("100nF decoupling at U3 V+", U3.V_P - C16 - U3.V_N)
switch_decoupling = Chain("100nF decoupling at U1 VCC", U1.VCC - C1 - U1.GND)
switch_bulk = Chain("1uF bulk decoupling at U1 VCC", U1.VCC - C2 - U1.GND)


@description("gain switch for I: 1 the feedback, 2 the + bias")
class U4(IC_74LVC2G66DP):
    P1Y = i_low_fb.pinout("1Y", Role.SIGNAL)
    P1Z = U2.OUTA
    P2Y = i_low_bias.pinout("2Y", Role.SIGNAL)
    P2Z = vref.pinout("2Z", Role.SIGNAL)
    P1E = RX_GAIN.pinout("1E", Role.SIGNAL)
    P2E = RX_GAIN.pinout("2E", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    VCC = global_.ANALOG.pinout("VCC", Role.PWR)


@description("gain switch for Q: 1 the feedback, 2 the + bias")
class U5(IC_74LVC2G66DP):
    P1Y = q_low_fb.pinout("1Y", Role.SIGNAL)
    P1Z = U2.OUTB
    P2Y = q_low_bias.pinout("2Y", Role.SIGNAL)
    P2Z = vref_q.pinout("2Z", Role.SIGNAL)
    P1E = RX_GAIN.pinout("1E", Role.SIGNAL)
    P2E = RX_GAIN.pinout("2E", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    VCC = global_.ANALOG.pinout("VCC", Role.PWR)


i_low_feedback = Chain("I feedback at 10 dB less", i_opa_n - R14 - i_low_fb)
i_low_feedback_cap = Chain("I feedback cap at 10 dB less", i_opa_n - C22 - i_low_fb)
i_low_bias_feed = Chain("I+ bias at 10 dB less", i_opa_p - R15 - i_low_bias)
u4_decoupling = Chain("100nF at U4 VCC", U4.VCC - C24 - U4.GND)
q_low_feedback = Chain("Q feedback at 10 dB less", q_opa_n - R16 - q_low_fb)
q_low_feedback_cap = Chain("Q feedback cap at 10 dB less", q_opa_n - C23 - q_low_fb)
q_low_bias_feed = Chain("Q+ bias at 10 dB less", q_opa_p - R17 - q_low_bias)
u5_decoupling = Chain("100nF at U5 VCC", U5.VCC - C25 - U5.GND)
gain_default = Chain("full gain while the MCU starts", RX_GAIN - R18 - global_.GND)
sample_i_p = Chain("I+ sampling cap to ground", i_p - C3 - global_.GND)
sample_i_n = Chain("I- sampling cap to ground", i_n - C4 - global_.GND)
sample_q_p = Chain("Q+ sampling cap to ground", q_p - C5 - global_.GND)
sample_q_n = Chain("Q- sampling cap to ground", q_n - C6 - global_.GND)
opamp_decoupling = Chain("100nF decoupling at U2 V+", U2.V_P - C7 - U2.V_N)
opamp_bulk = Chain("1uF bulk decoupling at U2 V+", U2.V_P - C8 - U2.V_N)
vref_divider = Chain(
    "VREF divider across the rail", global_.ANALOG - R1 - vref - R2 - global_.GND
)
vref_filter = Chain("VREF filter cap", vref - C9 - global_.GND)
vref_probe = Chain("VREF probe", vref - TP1.P1)
i_in_p = Chain("I+ DC block and input resistor", i_p - C10 - R3 - i_opa_p)
i_in_n = Chain("I- DC block and input resistor", i_n - C11 - R4 - i_opa_n)
i_feedback = Chain("I feedback resistor", i_opa_n - R5 - U2.OUTA)
i_feedback_cap = Chain("I feedback cap", i_opa_n - C14 - U2.OUTA)
i_bias = Chain("I+ bias to VREF", vref - R6 - i_opa_p)
q_in_p = Chain("Q+ DC block and input resistor", q_p - C12 - R7 - q_opa_p)
q_in_n = Chain("Q- DC block and input resistor", q_n - C13 - R8 - q_opa_n)
q_feedback = Chain("Q feedback resistor", q_opa_n - R9 - U2.OUTB)
q_feedback_cap = Chain("Q feedback cap", q_opa_n - C15 - U2.OUTB)
q_bias = Chain("Q+ bias to VREF", vref_q - R10 - q_opa_p)
vref_q_divider = Chain(
    "Q VREF divider across the rail", global_.ANALOG - R11 - vref_q - R12 - global_.GND
)
vref_q_filter = Chain("Q VREF filter cap", vref_q - C17 - global_.GND)
vref_hf = Chain("I VREF HF cap", vref - C18 - global_.GND)
vref_q_hf = Chain("Q VREF HF cap", vref_q - C19 - global_.GND)
switch_feed = Chain("switch supply filter resistor", global_.ANALOG - R13 - sw_vcc)
switch_filter = Chain("1uF at U1 VCC", U1.VCC - C20 - U1.GND)
switch_hf = Chain("100pF at U1 VCC", U1.VCC - C21 - U1.GND)
adc_input = Macro(
    i_filter.C3,
    q_filter.C3,
    i_filter.TP1,
    q_filter.TP1,
    domain=Domain.DIGITAL,
    emit=(Domain.DIGITAL,),
    cluster="MCU_BLE",
)
rx_tayloe = Macro(
    U1,
    R13,
    C20,
    C21,
    C1,
    C2,
    C3,
    C4,
    C5,
    C6,
    C10,
    C11,
    C12,
    C13,
    domain=Domain.HF,
    cluster="RF_Analog",
)
rx_aa = Macro(
    U2,
    U4,
    U5,
    C24,
    C25,
    R14,
    R15,
    R16,
    R17,
    R18,
    C22,
    C23,
    R11,
    R12,
    C17,
    C18,
    C19,
    U3,
    C16,
    C7,
    C8,
    R3,
    i_filter.R1,
    R4,
    R5,
    i_filter.R2,
    i_filter.R3,
    i_filter.C1,
    i_filter.C2,
    C14,
    R7,
    q_filter.R1,
    R8,
    R9,
    q_filter.R2,
    q_filter.R3,
    q_filter.C1,
    q_filter.C2,
    C15,
    TP1,
    R1,
    R2,
    C9,
    R6,
    R10,
    i_filter.D1,
    q_filter.D1,
    domain=Domain.HF,
    cluster="RF_Analog",
)
place_u1 = Rule(applies_to=(U1,), max_mm={U2: 14.0})
place_i_filter_c3 = Rule(applies_to=(i_filter.C3,), side="bottom")
place_q_filter_c3 = Rule(applies_to=(q_filter.C3,), side="bottom")
place_rx_aa = Rule(applies_to=(rx_aa,), west_of=rx_tayloe, priority=2)
place_tp_iq_out = Rule(applies_to=(i_filter.TP1, q_filter.TP1), max_mm={U2: 14.0})
place_u3 = Rule(applies_to=(U3,), max_mm={U2: 10.0})
place_u3_decoupling = Rule(applies_to=(C16,), max_mm={U3: 2.5})
place_switch_decoupling = Rule(applies_to=(C1, C20, C21), max_mm={U1: 2.5})
ac_baseband = Bench(
    bench="ac",
    sources=(
        "Vref i_filter/VREF 0 DC 1.55",
        "Vrx_bb i_p i_filter/VREF AC 1m",
        "Vrxb_bb i_n i_filter/VREF AC 0",
        "Eopa i_filter/IN i_filter/VREF i_opa_p i_opa_n 1e5",
        "Ebuf_i i_filter/SK_OUT 0 i_filter/n2 0 1",
    ),
    checks={
        "Baseband AA 48kHz roll-off": {
            "metric": "ac_diff_min",
            "node": "i_filter/OUT",
            "f1_hz": 1000.0,
            "f2_hz": 48000.0,
            "min": 20.0,
        }
    },
)
dc_adc_clamp = Bench(
    bench="dc",
    sources=("Iov i_filter/OUT 0 DC -5m",),
    checks={
        "Schottky clamp on 5mA fault": {
            "metric": "dc_node_max",
            "node": "i_filter/OUT",
            "max": 3.65,
        }
    },
)
place_gain_switches = Rule(applies_to=(U4, U5), max_mm={U2: 10.0})
place_gain_decoupling_i = Rule(applies_to=(C24,), max_mm={U4: 2.5})
place_gain_decoupling_q = Rule(applies_to=(C25,), max_mm={U5: 2.5})
ac_low_gain = Bench(
    bench="ac",
    sources=(
        "Vref_q q_filter/VREF 0 DC 1.55",
        "Vrx_q q_p q_filter/VREF AC 1m",
        "Vrxb_q q_n q_filter/VREF AC 0",
        "Eopa_q q_filter/IN q_filter/VREF q_opa_p q_opa_n 1e5",
        "Ebuf_q q_filter/SK_OUT 0 q_filter/n2 0 1",
        "Rlow_fb q_low_fb q_filter/IN 8",
        "Rlow_bias q_low_bias q_filter/VREF 8",
    ),
    checks={
        "RX 10 dB step, not more": {
            "metric": "ac_gain_min",
            "node": "q_filter/OUT",
            "f_hz": 1000.0,
            "offset_db": 25.56,
            "min": -0.5,
        },
        "RX 10 dB step, not less": {
            "metric": "ac_atten_min",
            "node": "q_filter/OUT",
            "f_hz": 1000.0,
            "min": 25.06,
        },
        "Baseband AA 48kHz roll-off, 10 dB less": {
            "metric": "ac_diff_min",
            "node": "q_filter/OUT",
            "f1_hz": 1000.0,
            "f2_hz": 48000.0,
            "min": 20.0,
        },
    },
)
