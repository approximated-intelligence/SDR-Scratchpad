from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, Rule, description
from parts.conn_usb3_micro_b import CONN_USB3_MICRO_B
from parts.ic_ft601q import IC_FT601Q
from parts.passives import (
    CAP_1U_0402,
    CAP_10U_0603,
    CAP_27P_0402_C0G,
    CAP_100N_0402,
    RES_1K5_0402,
    RES_10K_0402,
    RES_22K_0402,
    RES_100R_0402,
)
from parts.supplies import global_
from parts.y_30m_3225 import Y_30M_3225

__doc__ = "FT601 for bench recordings of the raw samples of two channels, 200 MB/s over USB 3.0. Chip, crystal and connector are not fitted, only for boards that record on the bench. FIFO mode 245 with one channel."
USB3_CLK = Port("USB 3.0 stream clock")
USB3_WR_N = Port("USB 3.0 stream write")
USB3_TXE_N = Port("USB 3.0 stream has room")
USB3_D0 = Port("USB 3.0 stream data 0")
USB3_D1 = Port("USB 3.0 stream data 1")
USB3_D2 = Port("USB 3.0 stream data 2")
USB3_D3 = Port("USB 3.0 stream data 3")
USB3_D4 = Port("USB 3.0 stream data 4")
USB3_D5 = Port("USB 3.0 stream data 5")
USB3_D6 = Port("USB 3.0 stream data 6")
USB3_D7 = Port("USB 3.0 stream data 7")
USB3_D8 = Port("USB 3.0 stream data 8")
USB3_D9 = Port("USB 3.0 stream data 9")
USB3_D10 = Port("USB 3.0 stream data 10")
USB3_D11 = Port("USB 3.0 stream data 11")
USB3_D12 = Port("USB 3.0 stream data 12")
USB3_D13 = Port("USB 3.0 stream data 13")
USB3_D14 = Port("USB 3.0 stream data 14")
USB3_D15 = Port("USB 3.0 stream data 15")
USB3_D16 = Port("USB 3.0 stream data 16")
USB3_D17 = Port("USB 3.0 stream data 17")
USB3_D18 = Port("USB 3.0 stream data 18")
USB3_D19 = Port("USB 3.0 stream data 19")
USB3_D20 = Port("USB 3.0 stream data 20")
USB3_D21 = Port("USB 3.0 stream data 21")
USB3_D22 = Port("USB 3.0 stream data 22")
USB3_D23 = Port("USB 3.0 stream data 23")
USB3_D24 = Port("USB 3.0 stream data 24")
USB3_D25 = Port("USB 3.0 stream data 25")
USB3_D26 = Port("USB 3.0 stream data 26")
USB3_D27 = Port("USB 3.0 stream data 27")
USB3_D28 = Port("USB 3.0 stream data 28")
USB3_D29 = Port("USB 3.0 stream data 29")
USB3_D30 = Port("USB 3.0 stream data 30")
USB3_D31 = Port("USB 3.0 stream data 31")
vd10 = Junction("1.0 V from the chip")
vbus = Junction("VBUS at the recorder connector")
x1 = Junction("crystal")
x2 = Junction("crystal")
dp = Junction("USB 2.0 data +")
dn = Junction("USB 2.0 data -")
tx_p = Junction("transmit + at the connector")
tx_n = Junction("transmit - at the connector")
rx_p = Junction("receive +")
rx_n = Junction("receive -")
rref_m = Junction("between the two reference resistors")
vb = Junction("VBUS sense")
rst = Junction("chip reset, low active")
txc_p = Junction("transmit + at the chip")
txc_n = Junction("transmit - at the chip")
C1 = CAP_27P_0402_C0G("x1 - C1 27pF - GND")
C2 = CAP_27P_0402_C0G("x2 - C2 27pF - GND")
C3 = CAP_100N_0402("txc_p - C3 100nF - tx_p")
C4 = CAP_100N_0402("txc_n - C4 100nF - tx_n")
R1 = RES_1K5_0402("1.6 kOhm reference")
R2 = RES_100R_0402("1.6 kOhm reference")
R3 = RES_10K_0402("vbus - R3 10k - vb")
R4 = RES_22K_0402("VBUS sense, 3.4 V")
R5 = RES_10K_0402("pull-up")
R6 = RES_10K_0402("pull-up")
R7 = RES_10K_0402("pull-up")
R8 = RES_10K_0402("pull-up")
R9 = RES_10K_0402("pull-up")
R10 = RES_10K_0402("pull-up")
R11 = RES_10K_0402("pull-up")
R12 = RES_10K_0402("pull-up")
R13 = RES_10K_0402("reset at power-up")
C5 = CAP_1U_0402("reset at power-up")
C6 = CAP_10U_0603("vd10 decoupling")
C7 = CAP_100N_0402("vd10 decoupling")
C8 = CAP_100N_0402("vd10 decoupling")
C9 = CAP_100N_0402("vd10 decoupling")
C10 = CAP_100N_0402("vd10 decoupling")
C11 = CAP_100N_0402("vd10 decoupling")
C12 = CAP_10U_0603("V3V3 decoupling")
C13 = CAP_100N_0402("V3V3 decoupling")
C14 = CAP_100N_0402("V3V3 decoupling")
C15 = CAP_100N_0402("V3V3 decoupling")
C16 = CAP_100N_0402("V3V3 decoupling")
C17 = CAP_100N_0402("V3V3 decoupling")
C18 = CAP_100N_0402("V3V3 decoupling")
C19 = CAP_100N_0402("V3V3 decoupling")
C20 = CAP_100N_0402("V3V3 decoupling")


@description("USB 3.0 micro-B, USB 3.0 FIFO stream")
class J1(CONN_USB3_MICRO_B):
    VBUS = vbus
    D_N = dn
    D_P = dp
    ID = global_.NC
    GND = global_.GND
    SSTX_N = tx_n
    SSTX_P = tx_p
    DRAIN = global_.GND
    SSRX_N = rx_n
    SSRX_P = rx_p
    SHIELD = global_.GND


@description("30 MHz crystal, 20 pF")
class Y1(Y_30M_3225):
    P_1 = x1
    P_3 = x2
    G = global_.GND


@description("FT601Q USB 3.0 FIFO, USB 3.0 FIFO stream")
class U1(IC_FT601Q):
    DATA_0 = USB3_D0.pinout("DATA_0", Role.SIGNAL)
    DATA_1 = USB3_D1.pinout("DATA_1", Role.SIGNAL)
    DATA_2 = USB3_D2.pinout("DATA_2", Role.SIGNAL)
    DATA_3 = USB3_D3.pinout("DATA_3", Role.SIGNAL)
    DATA_4 = USB3_D4.pinout("DATA_4", Role.SIGNAL)
    DATA_5 = USB3_D5.pinout("DATA_5", Role.SIGNAL)
    DATA_6 = USB3_D6.pinout("DATA_6", Role.SIGNAL)
    DATA_7 = USB3_D7.pinout("DATA_7", Role.SIGNAL)
    DATA_8 = USB3_D8.pinout("DATA_8", Role.SIGNAL)
    DATA_9 = USB3_D9.pinout("DATA_9", Role.SIGNAL)
    DATA_10 = USB3_D10.pinout("DATA_10", Role.SIGNAL)
    DATA_11 = USB3_D11.pinout("DATA_11", Role.SIGNAL)
    DATA_12 = USB3_D12.pinout("DATA_12", Role.SIGNAL)
    DATA_13 = USB3_D13.pinout("DATA_13", Role.SIGNAL)
    DATA_14 = USB3_D14.pinout("DATA_14", Role.SIGNAL)
    DATA_15 = USB3_D15.pinout("DATA_15", Role.SIGNAL)
    DATA_16 = USB3_D16.pinout("DATA_16", Role.SIGNAL)
    DATA_17 = USB3_D17.pinout("DATA_17", Role.SIGNAL)
    DATA_18 = USB3_D18.pinout("DATA_18", Role.SIGNAL)
    DATA_19 = USB3_D19.pinout("DATA_19", Role.SIGNAL)
    DATA_20 = USB3_D20.pinout("DATA_20", Role.SIGNAL)
    DATA_21 = USB3_D21.pinout("DATA_21", Role.SIGNAL)
    DATA_22 = USB3_D22.pinout("DATA_22", Role.SIGNAL)
    DATA_23 = USB3_D23.pinout("DATA_23", Role.SIGNAL)
    DATA_24 = USB3_D24.pinout("DATA_24", Role.SIGNAL)
    DATA_25 = USB3_D25.pinout("DATA_25", Role.SIGNAL)
    DATA_26 = USB3_D26.pinout("DATA_26", Role.SIGNAL)
    DATA_27 = USB3_D27.pinout("DATA_27", Role.SIGNAL)
    DATA_28 = USB3_D28.pinout("DATA_28", Role.SIGNAL)
    DATA_29 = USB3_D29.pinout("DATA_29", Role.SIGNAL)
    DATA_30 = USB3_D30.pinout("DATA_30", Role.SIGNAL)
    DATA_31 = USB3_D31.pinout("DATA_31", Role.SIGNAL)
    CLK = USB3_CLK.pinout("CLK", Role.SIGNAL)
    TXE = USB3_TXE_N.pinout("TXE_N", Role.SIGNAL)
    WR = USB3_WR_N.pinout("WR_N", Role.SIGNAL)
    RXF = global_.NC
    GPIO0 = global_.GND.pinout("GPIO0", Role.GND)
    GPIO1 = global_.GND.pinout("GPIO1", Role.GND)
    XI = x1.pinout("XI", Role.SIGNAL)
    XO = x2.pinout("XO", Role.SIGNAL)
    DP = dp.pinout("DP", Role.SIGNAL)
    DM = dn.pinout("DM", Role.SIGNAL)
    TODN = txc_n.pinout("TODN", Role.SIGNAL)
    TODP = txc_p.pinout("TODP", Role.SIGNAL)
    RIDN = rx_n.pinout("RIDN", Role.SIGNAL)
    RIDP = rx_p.pinout("RIDP", Role.SIGNAL)
    VBUS = vb.pinout("VBUS", Role.SIGNAL)
    RESET = rst.pinout("RESET_N", Role.SIGNAL)
    VCC33 = global_.V3V3.pinout("VCC33", Role.PWR)
    DV10 = vd10.pinout("DV10", Role.PWR)
    VD10 = vd10.pinout("VD10", Role.PWR)
    AVDD = vd10.pinout("AVDD", Role.PWR)
    VCCIO = global_.V3V3.pinout("VCCIO", Role.PWR)
    VDDA = global_.V3V3.pinout("VDDA", Role.PWR)
    GND = global_.GND.pinout("GND", Role.GND)
    Reserved = global_.NC


x1_c1_27pf_gnd = Chain("x1 - C1 27pF - GND", x1 - C1 - global_.GND)
x2_c2_27pf_gnd = Chain("x2 - C2 27pF - GND", x2 - C2 - global_.GND)
txc_p_c3_100nf_tx_p = Chain("txc_p - C3 100nF - tx_p", txc_p - C3 - tx_p)
txc_n_c4_100nf_tx_n = Chain("txc_n - C4 100nF - tx_n", txc_n - C4 - tx_n)
n_1_6_kohm_reference = Chain(
    "1.6 kOhm reference",
    U1.RREF.pinout("RREF", Role.SIGNAL) - R1 - rref_m - R2 - global_.GND,
)
vbus_r3_10k_vb = Chain("vbus - R3 10k - vb", vbus - R3 - vb)
vbus_sense_3_4_v = Chain("VBUS sense, 3.4 V", vb - R4 - global_.GND)
pull_up = Chain("pull-up", global_.V3V3 - R5 - U1.BE_0.pinout("BE_0", Role.SIGNAL))
pull_up_2 = Chain("pull-up", global_.V3V3 - R6 - U1.BE_1.pinout("BE_1", Role.SIGNAL))
pull_up_3 = Chain("pull-up", global_.V3V3 - R7 - U1.BE_2.pinout("BE_2", Role.SIGNAL))
pull_up_4 = Chain("pull-up", global_.V3V3 - R8 - U1.BE_3.pinout("BE_3", Role.SIGNAL))
pull_up_5 = Chain("pull-up", global_.V3V3 - R9 - U1.SIWU.pinout("SIWU_N", Role.SIGNAL))
pull_up_6 = Chain("pull-up", global_.V3V3 - R10 - U1.RD.pinout("RD_N", Role.SIGNAL))
pull_up_7 = Chain("pull-up", global_.V3V3 - R11 - U1.OE.pinout("OE_N", Role.SIGNAL))
pull_up_8 = Chain(
    "pull-up", global_.V3V3 - R12 - U1.WAKEUP.pinout("WAKEUP_N", Role.SIGNAL)
)
reset_at_power_up = Chain(
    "reset at power-up", global_.V3V3 - R13 - rst - C5 - global_.GND
)
vd10_decoupling = Chain("vd10 decoupling", vd10 - C6 - global_.GND)
vd10_decoupling_2 = Chain("vd10 decoupling", vd10 - C7 - global_.GND)
vd10_decoupling_3 = Chain("vd10 decoupling", vd10 - C8 - global_.GND)
vd10_decoupling_4 = Chain("vd10 decoupling", vd10 - C9 - global_.GND)
vd10_decoupling_5 = Chain("vd10 decoupling", vd10 - C10 - global_.GND)
vd10_decoupling_6 = Chain("vd10 decoupling", vd10 - C11 - global_.GND)
v3v3_decoupling = Chain("V3V3 decoupling", global_.V3V3 - C12 - global_.GND)
v3v3_decoupling_2 = Chain("V3V3 decoupling", global_.V3V3 - C13 - global_.GND)
v3v3_decoupling_3 = Chain("V3V3 decoupling", global_.V3V3 - C14 - global_.GND)
v3v3_decoupling_4 = Chain("V3V3 decoupling", global_.V3V3 - C15 - global_.GND)
v3v3_decoupling_5 = Chain("V3V3 decoupling", global_.V3V3 - C16 - global_.GND)
v3v3_decoupling_6 = Chain("V3V3 decoupling", global_.V3V3 - C17 - global_.GND)
v3v3_decoupling_7 = Chain("V3V3 decoupling", global_.V3V3 - C18 - global_.GND)
v3v3_decoupling_8 = Chain("V3V3 decoupling", global_.V3V3 - C19 - global_.GND)
v3v3_decoupling_9 = Chain("V3V3 decoupling", global_.V3V3 - C20 - global_.GND)
recorder_grp = Macro(
    C1,
    C2,
    C3,
    C4,
    R1,
    R2,
    R3,
    R4,
    R5,
    R6,
    R7,
    R8,
    R9,
    R10,
    R11,
    R12,
    R13,
    C5,
    C6,
    C7,
    C8,
    C9,
    C10,
    C11,
    C12,
    C13,
    C14,
    C15,
    C16,
    C17,
    C18,
    C19,
    C20,
    J1,
    Y1,
    U1,
    domain=Domain.DIGITAL,
    emit=(Domain.DIGITAL,),
    cluster="Digital",
)
place_recorder = Rule(applies_to=(recorder_grp,), attracted_to="SE")
place_rec_conn = Rule(applies_to=(J1,), edge="S")
