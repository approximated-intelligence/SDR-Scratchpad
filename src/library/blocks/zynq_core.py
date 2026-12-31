from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, Rule, description
from parts.conn_hdr_1x03_2_54 import CONN_HDR_1X03_2_54
from parts.ic_tlv803ea29 import IC_TLV803EA29
from parts.ic_w25q128jvs import IC_W25Q128JVS
from parts.passives import (
    CAP_1U_0402,
    CAP_2U2_0402,
    CAP_10U_0603,
    CAP_22U_0805,
    CAP_100N_0402,
    FB_100R_100M_0603,
    RES_1K_0402,
    RES_4K7_0402,
    RES_10K_0402,
    RES_22K_0402,
    RES_75R_0402,
    RES_100K_0402,
)
from parts.supplies import global_

__doc__ = "Zynq 7020 without its signal pins: boot flash, reset, straps, decoupling and the ports every receiver has. The blocks that extend it add the chip."
CC_LEVEL = Port("offer of the USB source, to the converter in the Zynq")
RF_SCK = Port("control chain and synthesizer clock")
RF_SDI = Port("control chain and synthesizer data")
RF_SDO = Port("control chain read-back")
RF_LATCH = Port("control chain latch")
RF_OE_N = Port("control chain output enable")
LE1 = Port("synthesizer 1")
LE2 = Port("synthesizer 2")
LOCK1 = Port("lock 1")
LOCK2 = Port("lock 2")
USB_SCK = Port("SPI clock from the USB bridge")
USB_CS_N = Port("SPI select from the USB bridge")
USB_MOSI = Port("SPI data from the USB bridge")
USB_MISO = Port("SPI data to the USB bridge")
USB_TX = Port("fast serial data to the USB bridge")
USB_RX = Port("fast serial data from the USB bridge")
EXT10M = Port("10 MHz from the external GPSDO")
PPS = Port("pulse per second from the external GPSDO")
LED1 = Port("status LED")
LED2 = Port("status LED")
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
UTX = Port("processor serial data out")
URX = Port("processor serial data in")
LED = Port("status LED, processor")
PS_CLK = Port("50 MHz processor clock")
TMS = Port("JTAG")
TCK = Port("JTAG")
TDI = Port("JTAG")
TDO = Port("JTAG")
vccpll = Junction("filtered 1.8 V for the processor PLLs")
vccadc = Junction("filtered 1.8 V for the internal ADC")
por_n = Junction("power-on reset, low until all supplies are up")
q_clk = Junction("flash clock")
q_cs = Junction("flash select")
q0 = Junction("flash data 0, boot strap")
q1 = Junction("flash data 1, boot strap")
q2 = Junction("flash data 2, boot strap")
q3 = Junction("flash data 3, boot strap")
boot = Junction("boot source: high = flash, low = JTAG")
C1 = CAP_100N_0402("supervisor supply")
R1 = RES_10K_0402("V3V3 - R1 10k - por_n")
R2 = RES_4K7_0402("V3V3 - R2 4.7k - U1.PROGRAM_B")
R3 = RES_4K7_0402("V3V3 - R3 4.7k - U1.INIT_B")
R4 = RES_4K7_0402("V3V3 - R4 4.7k - U1.DONE")
R5 = RES_10K_0402("V3V3 - R5 10k - U1.PS_SRST_B")
R6 = RES_1K_0402("PUDC_B low: pull-ups on the logic pins until configured")
R7 = RES_75R_0402("DDR driver reference")
R8 = RES_75R_0402("DDR driver reference")
R9 = RES_22K_0402("boot strap: flash, PLL on")
R10 = RES_22K_0402("boot strap: flash, PLL on")
R11 = RES_22K_0402("boot strap: flash, PLL on")
R12 = RES_22K_0402("boot strap: flash, PLL on")
R13 = RES_22K_0402("strap: 3.3 V I/O")
R14 = RES_22K_0402("strap: 3.3 V I/O")
R15 = RES_22K_0402("boot strap: flash or JTAG")
R16 = RES_100K_0402("boots from flash without a jumper")
R17 = RES_10K_0402("V3V3 - R17 10k - q_cs")
R18 = RES_10K_0402("control outputs off during reset")
FB1 = FB_100R_100M_0603("V1V8 - FB1 100R - vccpll")
C2 = CAP_10U_0603("vccpll decoupling")
C3 = CAP_1U_0402("vccpll decoupling")
FB2 = FB_100R_100M_0603("V1V8 - FB2 100R - vccadc")
C4 = CAP_1U_0402("vccadc decoupling")
C5 = CAP_100N_0402("vccadc decoupling")
C6 = CAP_22U_0805("V1V0 decoupling")
C7 = CAP_22U_0805("V1V0 decoupling")
C8 = CAP_22U_0805("V1V0 decoupling")
C9 = CAP_22U_0805("V1V0 decoupling")
C10 = CAP_22U_0805("V1V0 decoupling")
C11 = CAP_22U_0805("V1V0 decoupling")
C12 = CAP_22U_0805("V1V0 decoupling")
C13 = CAP_22U_0805("V1V0 decoupling")
C14 = CAP_2U2_0402("V1V0 decoupling")
C15 = CAP_2U2_0402("V1V0 decoupling")
C16 = CAP_2U2_0402("V1V0 decoupling")
C17 = CAP_2U2_0402("V1V0 decoupling")
C18 = CAP_2U2_0402("V1V0 decoupling")
C19 = CAP_2U2_0402("V1V0 decoupling")
C20 = CAP_2U2_0402("V1V0 decoupling")
C21 = CAP_2U2_0402("V1V0 decoupling")
C22 = CAP_1U_0402("V1V0 decoupling")
C23 = CAP_1U_0402("V1V0 decoupling")
C24 = CAP_1U_0402("V1V0 decoupling")
C25 = CAP_1U_0402("V1V0 decoupling")
C26 = CAP_1U_0402("V1V0 decoupling")
C27 = CAP_1U_0402("V1V0 decoupling")
C28 = CAP_1U_0402("V1V0 decoupling")
C29 = CAP_1U_0402("V1V0 decoupling")
C30 = CAP_22U_0805("V1V8 decoupling")
C31 = CAP_22U_0805("V1V8 decoupling")
C32 = CAP_22U_0805("V1V8 decoupling")
C33 = CAP_2U2_0402("V1V8 decoupling")
C34 = CAP_2U2_0402("V1V8 decoupling")
C35 = CAP_2U2_0402("V1V8 decoupling")
C36 = CAP_2U2_0402("V1V8 decoupling")
C37 = CAP_2U2_0402("V1V8 decoupling")
C38 = CAP_2U2_0402("V1V8 decoupling")
C39 = CAP_1U_0402("V1V8 decoupling")
C40 = CAP_1U_0402("V1V8 decoupling")
C41 = CAP_1U_0402("V1V8 decoupling")
C42 = CAP_1U_0402("V1V8 decoupling")
C43 = CAP_1U_0402("V1V8 decoupling")
C44 = CAP_1U_0402("V1V8 decoupling")
C45 = CAP_22U_0805("V3V3 decoupling")
C46 = CAP_22U_0805("V3V3 decoupling")
C47 = CAP_22U_0805("V3V3 decoupling")
C48 = CAP_2U2_0402("V3V3 decoupling")
C49 = CAP_2U2_0402("V3V3 decoupling")
C50 = CAP_2U2_0402("V3V3 decoupling")
C51 = CAP_2U2_0402("V3V3 decoupling")
C52 = CAP_2U2_0402("V3V3 decoupling")
C53 = CAP_2U2_0402("V3V3 decoupling")
C54 = CAP_2U2_0402("V3V3 decoupling")
C55 = CAP_2U2_0402("V3V3 decoupling")
C56 = CAP_1U_0402("V3V3 decoupling")
C57 = CAP_1U_0402("V3V3 decoupling")
C58 = CAP_1U_0402("V3V3 decoupling")
C59 = CAP_1U_0402("V3V3 decoupling")
C60 = CAP_1U_0402("V3V3 decoupling")
C61 = CAP_1U_0402("V3V3 decoupling")
C62 = CAP_1U_0402("V3V3 decoupling")
C63 = CAP_1U_0402("V3V3 decoupling")
C64 = CAP_1U_0402("V3V3 decoupling")
C65 = CAP_1U_0402("V3V3 decoupling")
C66 = CAP_1U_0402("V3V3 decoupling")
C67 = CAP_1U_0402("V3V3 decoupling")
C68 = CAP_1U_0402("V3V3 decoupling")
C69 = CAP_1U_0402("V3V3 decoupling")
C70 = CAP_100N_0402("CC_LEVEL filter")
LE3 = Port("synthesizer 3")
LE4 = Port("synthesizer 4")
LE5 = Port("125 MHz clock PLL LE")
LOCK3 = Port("lock 3")
LOCK4 = Port("lock 4")
LOCK5 = Port("125 MHz clock PLL LOCK")


@description("W25Q128JV 16 MB serial flash")
class U2(IC_W25Q128JVS):
    CS = q_cs.pinout("/CS", Role.SIGNAL)
    DO_IO_1 = q1.pinout("DO/IO1", Role.SIGNAL)
    WP_IO_2 = q2.pinout("/WP/IO2", Role.SIGNAL)
    GND = global_.GND.pinout("GND", Role.GND)
    DI_IO_0 = q0.pinout("DI/IO0", Role.SIGNAL)
    CLK = q_clk.pinout("CLK", Role.SIGNAL)
    HOLD_RESET_IO_3 = q3.pinout("/HOLD/IO3", Role.SIGNAL)
    VCC = global_.V3V3.pinout("VCC", Role.PWR)


@description("watches the 3.3 V rail, holds the processor in reset below 2.93 V")
class U3(IC_TLV803EA29):
    GND = global_.GND.pinout("GND", Role.GND)
    RESET_N = por_n.pinout("RESET", Role.SIGNAL)
    VDD = global_.V3V3.pinout("VDD", Role.PWR)


@description("boot source: open or 1-2 = flash, 2-3 = JTAG")
class J1(CONN_HDR_1X03_2_54):
    Pin_1 = global_.V3V3
    Pin_2 = boot
    Pin_3 = global_.GND


supervisor_supply = Chain("supervisor supply", global_.V3V3 - C1 - global_.GND)
v3v3_r1_10k_por_n = Chain("V3V3 - R1 10k - por_n", global_.V3V3 - R1 - por_n)
boot_strap_flash_pll_on = Chain("boot strap: flash, PLL on", q0 - R9 - global_.GND)
boot_strap_flash_pll_on_2 = Chain("boot strap: flash, PLL on", q1 - R10 - global_.GND)
boot_strap_flash_pll_on_3 = Chain("boot strap: flash, PLL on", q2 - R11 - global_.GND)
boot_strap_flash_pll_on_4 = Chain(
    "boot strap: flash, PLL on", q_clk - R12 - global_.GND
)
boot_strap_flash_or_jtag = Chain("boot strap: flash or JTAG", boot - R15 - q3)
boots_from_flash_without_a_jumper = Chain(
    "boots from flash without a jumper", global_.V3V3 - R16 - boot
)
v3v3_r17_10k_q_cs = Chain("V3V3 - R17 10k - q_cs", global_.V3V3 - R17 - q_cs)
control_outputs_off_during_reset = Chain(
    "control outputs off during reset", global_.V3V3 - R18 - RF_OE_N
)
v1v8_fb1_100r_vccpll = Chain("V1V8 - FB1 100R - vccpll", global_.V1V8 - FB1 - vccpll)
vccpll_decoupling = Chain("vccpll decoupling", vccpll - C2 - global_.GND)
vccpll_decoupling_2 = Chain("vccpll decoupling", vccpll - C3 - global_.GND)
v1v8_fb2_100r_vccadc = Chain("V1V8 - FB2 100R - vccadc", global_.V1V8 - FB2 - vccadc)
vccadc_decoupling = Chain("vccadc decoupling", vccadc - C4 - global_.GND)
vccadc_decoupling_2 = Chain("vccadc decoupling", vccadc - C5 - global_.GND)
v1v0_decoupling = Chain("V1V0 decoupling", global_.V1V0 - C6 - global_.GND)
v1v0_decoupling_2 = Chain("V1V0 decoupling", global_.V1V0 - C7 - global_.GND)
v1v0_decoupling_3 = Chain("V1V0 decoupling", global_.V1V0 - C8 - global_.GND)
v1v0_decoupling_4 = Chain("V1V0 decoupling", global_.V1V0 - C9 - global_.GND)
v1v0_decoupling_5 = Chain("V1V0 decoupling", global_.V1V0 - C10 - global_.GND)
v1v0_decoupling_6 = Chain("V1V0 decoupling", global_.V1V0 - C11 - global_.GND)
v1v0_decoupling_7 = Chain("V1V0 decoupling", global_.V1V0 - C12 - global_.GND)
v1v0_decoupling_8 = Chain("V1V0 decoupling", global_.V1V0 - C13 - global_.GND)
v1v0_decoupling_9 = Chain("V1V0 decoupling", global_.V1V0 - C14 - global_.GND)
v1v0_decoupling_10 = Chain("V1V0 decoupling", global_.V1V0 - C15 - global_.GND)
v1v0_decoupling_11 = Chain("V1V0 decoupling", global_.V1V0 - C16 - global_.GND)
v1v0_decoupling_12 = Chain("V1V0 decoupling", global_.V1V0 - C17 - global_.GND)
v1v0_decoupling_13 = Chain("V1V0 decoupling", global_.V1V0 - C18 - global_.GND)
v1v0_decoupling_14 = Chain("V1V0 decoupling", global_.V1V0 - C19 - global_.GND)
v1v0_decoupling_15 = Chain("V1V0 decoupling", global_.V1V0 - C20 - global_.GND)
v1v0_decoupling_16 = Chain("V1V0 decoupling", global_.V1V0 - C21 - global_.GND)
v1v0_decoupling_17 = Chain("V1V0 decoupling", global_.V1V0 - C22 - global_.GND)
v1v0_decoupling_18 = Chain("V1V0 decoupling", global_.V1V0 - C23 - global_.GND)
v1v0_decoupling_19 = Chain("V1V0 decoupling", global_.V1V0 - C24 - global_.GND)
v1v0_decoupling_20 = Chain("V1V0 decoupling", global_.V1V0 - C25 - global_.GND)
v1v0_decoupling_21 = Chain("V1V0 decoupling", global_.V1V0 - C26 - global_.GND)
v1v0_decoupling_22 = Chain("V1V0 decoupling", global_.V1V0 - C27 - global_.GND)
v1v0_decoupling_23 = Chain("V1V0 decoupling", global_.V1V0 - C28 - global_.GND)
v1v0_decoupling_24 = Chain("V1V0 decoupling", global_.V1V0 - C29 - global_.GND)
v1v8_decoupling = Chain("V1V8 decoupling", global_.V1V8 - C30 - global_.GND)
v1v8_decoupling_2 = Chain("V1V8 decoupling", global_.V1V8 - C31 - global_.GND)
v1v8_decoupling_3 = Chain("V1V8 decoupling", global_.V1V8 - C32 - global_.GND)
v1v8_decoupling_4 = Chain("V1V8 decoupling", global_.V1V8 - C33 - global_.GND)
v1v8_decoupling_5 = Chain("V1V8 decoupling", global_.V1V8 - C34 - global_.GND)
v1v8_decoupling_6 = Chain("V1V8 decoupling", global_.V1V8 - C35 - global_.GND)
v1v8_decoupling_7 = Chain("V1V8 decoupling", global_.V1V8 - C36 - global_.GND)
v1v8_decoupling_8 = Chain("V1V8 decoupling", global_.V1V8 - C37 - global_.GND)
v1v8_decoupling_9 = Chain("V1V8 decoupling", global_.V1V8 - C38 - global_.GND)
v1v8_decoupling_10 = Chain("V1V8 decoupling", global_.V1V8 - C39 - global_.GND)
v1v8_decoupling_11 = Chain("V1V8 decoupling", global_.V1V8 - C40 - global_.GND)
v1v8_decoupling_12 = Chain("V1V8 decoupling", global_.V1V8 - C41 - global_.GND)
v1v8_decoupling_13 = Chain("V1V8 decoupling", global_.V1V8 - C42 - global_.GND)
v1v8_decoupling_14 = Chain("V1V8 decoupling", global_.V1V8 - C43 - global_.GND)
v1v8_decoupling_15 = Chain("V1V8 decoupling", global_.V1V8 - C44 - global_.GND)
v3v3_decoupling = Chain("V3V3 decoupling", global_.V3V3 - C45 - global_.GND)
v3v3_decoupling_2 = Chain("V3V3 decoupling", global_.V3V3 - C46 - global_.GND)
v3v3_decoupling_3 = Chain("V3V3 decoupling", global_.V3V3 - C47 - global_.GND)
v3v3_decoupling_4 = Chain("V3V3 decoupling", global_.V3V3 - C48 - global_.GND)
v3v3_decoupling_5 = Chain("V3V3 decoupling", global_.V3V3 - C49 - global_.GND)
v3v3_decoupling_6 = Chain("V3V3 decoupling", global_.V3V3 - C50 - global_.GND)
v3v3_decoupling_7 = Chain("V3V3 decoupling", global_.V3V3 - C51 - global_.GND)
v3v3_decoupling_8 = Chain("V3V3 decoupling", global_.V3V3 - C52 - global_.GND)
v3v3_decoupling_9 = Chain("V3V3 decoupling", global_.V3V3 - C53 - global_.GND)
v3v3_decoupling_10 = Chain("V3V3 decoupling", global_.V3V3 - C54 - global_.GND)
v3v3_decoupling_11 = Chain("V3V3 decoupling", global_.V3V3 - C55 - global_.GND)
v3v3_decoupling_12 = Chain("V3V3 decoupling", global_.V3V3 - C56 - global_.GND)
v3v3_decoupling_13 = Chain("V3V3 decoupling", global_.V3V3 - C57 - global_.GND)
v3v3_decoupling_14 = Chain("V3V3 decoupling", global_.V3V3 - C58 - global_.GND)
v3v3_decoupling_15 = Chain("V3V3 decoupling", global_.V3V3 - C59 - global_.GND)
v3v3_decoupling_16 = Chain("V3V3 decoupling", global_.V3V3 - C60 - global_.GND)
v3v3_decoupling_17 = Chain("V3V3 decoupling", global_.V3V3 - C61 - global_.GND)
v3v3_decoupling_18 = Chain("V3V3 decoupling", global_.V3V3 - C62 - global_.GND)
v3v3_decoupling_19 = Chain("V3V3 decoupling", global_.V3V3 - C63 - global_.GND)
v3v3_decoupling_20 = Chain("V3V3 decoupling", global_.V3V3 - C64 - global_.GND)
v3v3_decoupling_21 = Chain("V3V3 decoupling", global_.V3V3 - C65 - global_.GND)
v3v3_decoupling_22 = Chain("V3V3 decoupling", global_.V3V3 - C66 - global_.GND)
v3v3_decoupling_23 = Chain("V3V3 decoupling", global_.V3V3 - C67 - global_.GND)
v3v3_decoupling_24 = Chain("V3V3 decoupling", global_.V3V3 - C68 - global_.GND)
v3v3_decoupling_25 = Chain("V3V3 decoupling", global_.V3V3 - C69 - global_.GND)
cc_level_filter = Chain("CC_LEVEL filter", CC_LEVEL - C70 - global_.GND)
support_grp = Macro(
    C1,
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
    R14,
    R15,
    R16,
    R17,
    R18,
    FB1,
    C2,
    C3,
    FB2,
    C4,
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
    C21,
    C22,
    C23,
    C24,
    C25,
    C26,
    C27,
    C28,
    C29,
    C30,
    C31,
    C32,
    C33,
    C34,
    C35,
    C36,
    C37,
    C38,
    C39,
    C40,
    C41,
    C42,
    C43,
    C44,
    C45,
    C46,
    C47,
    C48,
    C49,
    C50,
    C51,
    C52,
    C53,
    C54,
    C55,
    C56,
    C57,
    C58,
    C59,
    C60,
    C61,
    C62,
    C63,
    C64,
    C65,
    C66,
    C67,
    C68,
    C69,
    U2,
    U3,
    J1,
    C70,
    domain=Domain.DIGITAL,
    emit=(Domain.DIGITAL,),
    cluster="Digital",
)
place_top = Rule(applies_to=(J1,), side="top")
