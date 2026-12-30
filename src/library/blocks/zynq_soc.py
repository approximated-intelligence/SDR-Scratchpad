from netlist_lang import Chain, Domain, Junction, Macro, Port, Role, Rule, description
from parts.conn_hdr_1x03_2_54 import CONN_HDR_1X03_2_54
from parts.ic_tlv803ea29 import IC_TLV803EA29
from parts.ic_w25q128jvs import IC_W25Q128JVS
from parts.ic_xc7z020_clg400 import IC_XC7Z020_CLG400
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

__doc__ = "Zynq 7020 without external RAM: signal processing in the logic, coefficients and control on the processor. Boots from flash. Software runs from the 256 KB on-chip memory."
D1_0 = Port("channel 1, bit 0")
D1_1 = Port("channel 1, bit 1")
D1_2 = Port("channel 1, bit 2")
D1_3 = Port("channel 1, bit 3")
D1_4 = Port("channel 1, bit 4")
D1_5 = Port("channel 1, bit 5")
D1_6 = Port("channel 1, bit 6")
D1_7 = Port("channel 1, bit 7")
D1_8 = Port("channel 1, bit 8")
D1_9 = Port("channel 1, bit 9")
D1_10 = Port("channel 1, bit 10")
D1_11 = Port("channel 1, bit 11")
D1_12 = Port("channel 1, bit 12")
D1_13 = Port("channel 1, bit 13")
D2_0 = Port("channel 2, bit 0")
D2_1 = Port("channel 2, bit 1")
D2_2 = Port("channel 2, bit 2")
D2_3 = Port("channel 2, bit 3")
D2_4 = Port("channel 2, bit 4")
D2_5 = Port("channel 2, bit 5")
D2_6 = Port("channel 2, bit 6")
D2_7 = Port("channel 2, bit 7")
D2_8 = Port("channel 2, bit 8")
D2_9 = Port("channel 2, bit 9")
D2_10 = Port("channel 2, bit 10")
D2_11 = Port("channel 2, bit 11")
D2_12 = Port("channel 2, bit 12")
D2_13 = Port("channel 2, bit 13")
DCO1 = Port("data clock, channel 1")
DCO2 = Port("data clock, channel 2")
OR1 = Port("overrange, channel 1")
OR2 = Port("overrange, channel 2")
D3_0 = Port("channel 3, bit 0")
D3_1 = Port("channel 3, bit 1")
D3_2 = Port("channel 3, bit 2")
D3_3 = Port("channel 3, bit 3")
D3_4 = Port("channel 3, bit 4")
D3_5 = Port("channel 3, bit 5")
D3_6 = Port("channel 3, bit 6")
D3_7 = Port("channel 3, bit 7")
D3_8 = Port("channel 3, bit 8")
D3_9 = Port("channel 3, bit 9")
D3_10 = Port("channel 3, bit 10")
D3_11 = Port("channel 3, bit 11")
D3_12 = Port("channel 3, bit 12")
D3_13 = Port("channel 3, bit 13")
DCO3 = Port("data clock, channel 3")
OR3 = Port("overrange, channel 3")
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
LE3 = Port("synthesizer 3")
LE4 = Port("synthesizer 4")
LE5 = Port("125 MHz clock PLL LE")
LOCK3 = Port("lock 3")
LOCK4 = Port("lock 4")
LOCK5 = Port("125 MHz clock PLL LOCK")


@description("Zynq-7000 XC7Z020, two Cortex-A9 and 220 multipliers")
class U1(IC_XC7Z020_CLG400):
    B35_A20 = D1_0.pinout("IO_L2N_T0_AD8N_35", Role.SIGNAL)
    B35_B19 = D1_1.pinout("IO_L2P_T0_AD8P_35", Role.SIGNAL)
    B35_B20 = D1_2.pinout("IO_L1N_T0_AD0N_35", Role.SIGNAL)
    B35_C20 = D1_3.pinout("IO_L1P_T0_AD0P_35", Role.SIGNAL)
    B35_D19 = D1_4.pinout("IO_L4P_T0_35", Role.SIGNAL)
    B35_D20 = D1_5.pinout("IO_L4N_T0_35", Role.SIGNAL)
    B35_E18 = D1_6.pinout("IO_L5P_T0_AD9P_35", Role.SIGNAL)
    B35_E19 = D1_7.pinout("IO_L5N_T0_AD9N_35", Role.SIGNAL)
    B35_F19 = D1_8.pinout("IO_L15P_T2_DQS_AD12P_35", Role.SIGNAL)
    B35_F20 = D1_9.pinout("IO_L15N_T2_DQS_AD12N_35", Role.SIGNAL)
    B35_G19 = D1_10.pinout("IO_L18P_T2_AD13P_35", Role.SIGNAL)
    B35_G20 = D1_11.pinout("IO_L18N_T2_AD13N_35", Role.SIGNAL)
    B35_H20 = D1_12.pinout("IO_L17N_T2_AD5N_35", Role.SIGNAL)
    B35_J20 = D1_13.pinout("IO_L17P_T2_AD5P_35", Role.SIGNAL)
    B35_J19 = OR2.pinout("IO_L10N_T1_AD11N_35", Role.SIGNAL)
    B35_J18 = DCO1.pinout("IO_L14P_T2_AD4P_SRCC_35", Role.SIGNAL)
    B34_N20 = D1_0.pinout("IO_L14P_T2_SRCC_34", Role.SIGNAL)
    B34_P20 = D1_1.pinout("IO_L14N_T2_SRCC_34", Role.SIGNAL)
    B34_P19 = D1_3.pinout("IO_L13N_T2_MRCC_34", Role.SIGNAL)
    B34_R18 = D1_2.pinout("IO_L20N_T3_34", Role.SIGNAL)
    B34_T20 = D1_5.pinout("IO_L15P_T2_DQS_34", Role.SIGNAL)
    B34_T19 = D1_4.pinout("IO_25_34", Role.SIGNAL)
    B34_U20 = D1_6.pinout("IO_L15N_T2_DQS_34", Role.SIGNAL)
    B34_U19 = D1_7.pinout("IO_L12N_T1_MRCC_34", Role.SIGNAL)
    B34_V20 = D1_9.pinout("IO_L16P_T2_34", Role.SIGNAL)
    B34_V18 = D1_8.pinout("IO_L21N_T3_DQS_34", Role.SIGNAL)
    B34_W20 = D1_10.pinout("IO_L16N_T2_34", Role.SIGNAL)
    B34_W19 = D1_11.pinout("IO_L22N_T3_34", Role.SIGNAL)
    B34_W18 = D1_12.pinout("IO_L22P_T3_34", Role.SIGNAL)
    B34_Y19 = D1_13.pinout("IO_L17N_T2_34", Role.SIGNAL)
    B34_Y18 = DCO1.pinout("IO_L17P_T2_34", Role.SIGNAL)
    B34_Y17 = OR1.pinout("IO_L7N_T1_34", Role.SIGNAL)
    B35_D18 = D2_0.pinout("IO_L3N_T0_DQS_AD1N_35", Role.SIGNAL)
    B35_E17 = D2_1.pinout("IO_L3P_T0_DQS_AD1P_35", Role.SIGNAL)
    B35_F16 = D2_2.pinout("IO_L6P_T0_35", Role.SIGNAL)
    B35_F17 = D2_3.pinout("IO_L6N_T0_VREF_35", Role.SIGNAL)
    B35_G17 = D2_4.pinout("IO_L16P_T2_35", Role.SIGNAL)
    B35_G18 = D2_5.pinout("IO_L16N_T2_35", Role.SIGNAL)
    B35_G15 = D2_6.pinout("IO_L19N_T3_VREF_35", Role.SIGNAL)
    B35_H15 = D2_7.pinout("IO_L19P_T3_35", Role.SIGNAL)
    B35_H17 = D2_8.pinout("IO_L13N_T2_MRCC_35", Role.SIGNAL)
    B35_H18 = D2_9.pinout("IO_L14N_T2_AD4N_SRCC_35", Role.SIGNAL)
    B35_J14 = D2_10.pinout("IO_L20N_T3_AD6N_35", Role.SIGNAL)
    B35_J16 = D2_11.pinout("IO_L24N_T3_AD15N_35", Role.SIGNAL)
    B35_K14 = D2_12.pinout("IO_L20P_T3_AD6P_35", Role.SIGNAL)
    B35_K16 = D2_13.pinout("IO_L24P_T3_AD15P_35", Role.SIGNAL)
    B35_K18 = DCO2.pinout("IO_L12N_T1_MRCC_35", Role.SIGNAL)
    B35_K17 = OR1.pinout("IO_L12P_T1_MRCC_35", Role.SIGNAL)
    B13_T5 = RF_SCK.pinout("IO_L19P_T3_13", Role.SIGNAL)
    B13_U5 = RF_SDI.pinout("IO_L19N_T3_VREF_13", Role.SIGNAL)
    B13_V5 = RF_SDO.pinout("IO_L6N_T0_VREF_13", Role.SIGNAL)
    B13_V6 = RF_LATCH.pinout("IO_L22P_T3_13", Role.SIGNAL)
    B13_W6 = RF_OE_N.pinout("IO_L22N_T3_13", Role.SIGNAL)
    B13_Y6 = LE1.pinout("IO_L13N_T2_MRCC_13", Role.SIGNAL)
    B13_V7 = LE2.pinout("IO_L11N_T1_SRCC_13", Role.SIGNAL)
    B13_V8 = LOCK1.pinout("IO_L15P_T2_DQS_13", Role.SIGNAL)
    B13_U8 = LOCK2.pinout("IO_L17N_T2_13", Role.SIGNAL)
    B13_U7 = USB_SCK.pinout("IO_L11P_T1_SRCC_13", Role.SIGNAL)
    B13_Y8 = USB_CS_N.pinout("IO_L14N_T2_SRCC_13", Role.SIGNAL)
    B13_Y9 = USB_MOSI.pinout("IO_L14P_T2_SRCC_13", Role.SIGNAL)
    B13_W8 = USB_MISO.pinout("IO_L15N_T2_DQS_13", Role.SIGNAL)
    B13_W9 = USB_TX.pinout("IO_L16N_T2_13", Role.SIGNAL)
    B13_W10 = USB_RX.pinout("IO_L16P_T2_13", Role.SIGNAL)
    B13_T9 = EXT10M.pinout("IO_L12P_T1_MRCC_13", Role.SIGNAL)
    B13_Y11 = PPS.pinout("IO_L18N_T2_13", Role.SIGNAL)
    B13_V10 = LED1.pinout("IO_L21N_T3_DQS_13", Role.SIGNAL)
    B13_V11 = LED2.pinout("IO_L21P_T3_DQS_13", Role.SIGNAL)
    B34_U18 = D3_0.pinout("IO_L12P_T1_MRCC_34", Role.SIGNAL)
    B34_U17 = USB3_WR_N.pinout("IO_L9N_T1_DQS_34", Role.SIGNAL)
    B34_U15 = USB3_TXE_N.pinout("IO_L11N_T1_SRCC_34", Role.SIGNAL)
    B34_T10 = USB3_D0.pinout("IO_L1N_T0_34", Role.SIGNAL)
    B34_T11 = USB3_D1.pinout("IO_L1P_T0_34", Role.SIGNAL)
    B34_T12 = USB3_D2.pinout("IO_L2P_T0_34", Role.SIGNAL)
    B34_U12 = USB3_D3.pinout("IO_L2N_T0_34", Role.SIGNAL)
    B34_V12 = USB3_D4.pinout("IO_L4P_T0_34", Role.SIGNAL)
    B34_V13 = USB3_D5.pinout("IO_L3N_T0_DQS_34", Role.SIGNAL)
    B34_W13 = USB3_D6.pinout("IO_L4N_T0_34", Role.SIGNAL)
    B34_T14 = USB3_D7.pinout("IO_L5P_T0_34", Role.SIGNAL)
    B34_U14 = USB3_D8.pinout("IO_L11P_T1_SRCC_34", Role.SIGNAL)
    B34_W14 = USB3_D9.pinout("IO_L8P_T1_34", Role.SIGNAL)
    B34_Y14 = USB3_D10.pinout("IO_L8N_T1_34", Role.SIGNAL)
    B34_T15 = USB3_D11.pinout("IO_L5N_T0_34", Role.SIGNAL)
    B34_V15 = USB3_D12.pinout("IO_L10P_T1_34", Role.SIGNAL)
    B34_W15 = USB3_D13.pinout("IO_L10N_T1_34", Role.SIGNAL)
    B34_T16 = USB3_D14.pinout("IO_L9P_T1_DQS_34", Role.SIGNAL)
    B34_V16 = USB3_D15.pinout("IO_L18P_T2_34", Role.SIGNAL)
    B34_W16 = USB3_D16.pinout("IO_L18N_T2_34", Role.SIGNAL)
    B34_Y16 = D3_1.pinout("IO_L7P_T1_34", Role.SIGNAL)
    B34_T17 = USB3_D18.pinout("IO_L20P_T3_34", Role.SIGNAL)
    B34_V17 = USB3_D19.pinout("IO_L21P_T3_DQS_34", Role.SIGNAL)
    B34_R16 = USB3_D20.pinout("IO_L19P_T3_34", Role.SIGNAL)
    B34_R17 = USB3_D21.pinout("IO_L19N_T3_VREF_34", Role.SIGNAL)
    B34_R14 = USB3_D22.pinout("IO_L6N_T0_VREF_34", Role.SIGNAL)
    B34_P14 = USB3_D23.pinout("IO_L6P_T0_34", Role.SIGNAL)
    B34_P15 = USB3_D24.pinout("IO_L24P_T3_34", Role.SIGNAL)
    B34_P16 = USB3_D25.pinout("IO_L24N_T3_34", Role.SIGNAL)
    B34_P18 = USB3_D26.pinout("IO_L23N_T3_34", Role.SIGNAL)
    B34_N17 = USB3_D27.pinout("IO_L23P_T3_34", Role.SIGNAL)
    B34_N18 = D3_2.pinout("IO_L13P_T2_MRCC_34", Role.SIGNAL)
    B35_N15 = USB3_D29.pinout("IO_L21P_T3_DQS_AD14P_35", Role.SIGNAL)
    B35_N16 = USB3_D30.pinout("IO_L21N_T3_DQS_AD14N_35", Role.SIGNAL)
    B35_M17 = USB3_D31.pinout("IO_L8P_T1_AD10P_35", Role.SIGNAL)
    MIO1 = q_cs.pinout("PS_MIO1_500", Role.SIGNAL)
    MIO2 = q0.pinout("PS_MIO2_500", Role.SIGNAL)
    MIO3 = q1.pinout("PS_MIO3_500", Role.SIGNAL)
    MIO4 = q2.pinout("PS_MIO4_500", Role.SIGNAL)
    MIO5 = q3.pinout("PS_MIO5_500", Role.SIGNAL)
    MIO6 = q_clk.pinout("PS_MIO6_500", Role.SIGNAL)
    MIO9 = LED.pinout("PS_MIO9_500", Role.SIGNAL)
    MIO48 = UTX.pinout("PS_MIO48_501", Role.SIGNAL)
    MIO49 = URX.pinout("PS_MIO49_501", Role.SIGNAL)
    PS_CLK = PS_CLK.pinout("PS_CLK_500", Role.SIGNAL)
    PS_POR_B = por_n.pinout("PS_POR_B_500", Role.SIGNAL)
    TMS = TMS.pinout("TMS_0", Role.SIGNAL)
    TCK = TCK.pinout("TCK_0", Role.SIGNAL)
    TDI = TDI.pinout("TDI_0", Role.SIGNAL)
    TDO = TDO.pinout("TDO_0", Role.SIGNAL)
    VCCINT = global_.V1V0.pinout("VCCINT", Role.PWR)
    VCCBRAM = global_.V1V0.pinout("VCCBRAM", Role.PWR)
    VCCPINT = global_.V1V0.pinout("VCCPINT", Role.PWR)
    VCCAUX = global_.V1V8.pinout("VCCAUX", Role.PWR)
    VCCPAUX = global_.V1V8.pinout("VCCPAUX", Role.PWR)
    VCCPLL = vccpll.pinout("VCCPLL", Role.PWR)
    VCCADC = vccadc.pinout("VCCADC_0", Role.PWR)
    VCCO_DDR = global_.V1V8.pinout("VCCO_DDR_502", Role.PWR)
    VCCO_0 = global_.V3V3.pinout("VCCO_0", Role.PWR)
    VCCO_13 = global_.V3V3.pinout("VCCO_13", Role.PWR)
    VCCO_34 = global_.V3V3.pinout("VCCO_34", Role.PWR)
    VCCO_35 = global_.V3V3.pinout("VCCO_35", Role.PWR)
    VCCO_MIO0 = global_.V3V3.pinout("VCCO_MIO0_500", Role.PWR)
    VCCO_MIO1 = global_.V3V3.pinout("VCCO_MIO1_501", Role.PWR)
    CFGBVS = global_.V3V3.pinout("CFGBVS_0", Role.PWR)
    RSVDVCC1 = global_.V3V3.pinout("RSVDVCC1", Role.PWR)
    RSVDVCC2 = global_.V3V3.pinout("RSVDVCC2", Role.PWR)
    RSVDVCC3 = global_.V3V3.pinout("RSVDVCC3", Role.PWR)
    VCCBATT = global_.GND.pinout("VCCBATT_0", Role.GND)
    RSVDGND = global_.GND.pinout("RSVDGND", Role.GND)
    GND = global_.GND.pinout("GND", Role.GND)
    GNDADC = global_.GND.pinout("GNDADC_0", Role.GND)
    VREFP = global_.GND.pinout("VREFP_0", Role.GND)
    VREFN = global_.GND.pinout("VREFN_0", Role.GND)
    VP = global_.GND.pinout("VP_0", Role.GND)
    VN = global_.GND.pinout("VN_0", Role.GND)
    DXP = global_.GND.pinout("DXP_0", Role.GND)
    DXN = global_.GND.pinout("DXN_0", Role.GND)
    DDR_A1 = global_.NC
    DDR_A2 = global_.NC
    DDR_A4 = global_.NC
    MIO43 = global_.NC
    MIO37 = global_.NC
    MIO36 = global_.NC
    MIO34 = global_.NC
    MIO32 = global_.NC
    MIO26 = global_.NC
    MIO24 = global_.NC
    MIO20 = global_.NC
    MIO16 = global_.NC
    DDR_B2 = global_.NC
    DDR_B3 = global_.NC
    DDR_B4 = global_.NC
    MIO51 = global_.NC
    MIO50 = global_.NC
    MIO47 = global_.NC
    MIO45 = global_.NC
    MIO22 = global_.NC
    MIO18 = global_.NC
    DDR_C1 = global_.NC
    DDR_C2 = global_.NC
    DDR_C3 = global_.NC
    MIO14 = global_.NC
    MIO11 = global_.NC
    MIO15 = global_.NC
    MIO52 = global_.NC
    MIO53 = global_.NC
    MIO29 = global_.NC
    MIO30 = global_.NC
    MIO28 = global_.NC
    MIO41 = global_.NC
    MIO39 = global_.NC
    DDR_D1 = global_.NC
    DDR_D3 = global_.NC
    DDR_D4 = global_.NC
    MIO12 = global_.NC
    MIO19 = global_.NC
    MIO23 = global_.NC
    MIO27 = global_.NC
    MIO40 = global_.NC
    MIO33 = global_.NC
    MIO46 = global_.NC
    DDR_E1 = global_.NC
    DDR_E2 = global_.NC
    DDR_E3 = global_.NC
    DDR_E4 = global_.NC
    MIO0 = global_.NC
    MIO13 = global_.NC
    MIO10 = global_.NC
    MIO42 = global_.NC
    MIO38 = global_.NC
    MIO17 = global_.NC
    MIO31 = global_.NC
    DDR_F1 = global_.NC
    DDR_F2 = global_.NC
    DDR_F4 = global_.NC
    DDR_F5 = global_.NC
    MIO35 = global_.NC
    MIO44 = global_.NC
    MIO21 = global_.NC
    MIO25 = global_.NC
    DDR_G2 = global_.NC
    DDR_G3 = global_.NC
    DDR_G4 = global_.NC
    B35_G14 = D3_4.pinout("IO_0_35", Role.SIGNAL)
    DDR_H1 = global_.NC
    DDR_H2 = global_.NC
    DDR_H3 = global_.NC
    B35_H16 = D3_3.pinout("IO_L13P_T2_MRCC_35", Role.SIGNAL)
    DDR_J1 = global_.NC
    DDR_J3 = global_.NC
    DDR_J4 = global_.NC
    DDR_J5 = global_.NC
    B35_J15 = D3_5.pinout("IO_25_35", Role.SIGNAL)
    DDR_K1 = global_.NC
    DDR_K2 = global_.NC
    DDR_K3 = global_.NC
    DDR_K4 = global_.NC
    B35_K19 = D3_6.pinout("IO_L10P_T1_AD11P_35", Role.SIGNAL)
    DDR_L1 = global_.NC
    DDR_L2 = global_.NC
    DDR_L4 = global_.NC
    DDR_L5 = global_.NC
    B35_L14 = USB3_D17.pinout("IO_L22P_T3_AD7P_35", Role.SIGNAL)
    B35_L15 = USB3_D28.pinout("IO_L22N_T3_AD7N_35", Role.SIGNAL)
    B35_L16 = USB3_CLK.pinout("IO_L11P_T1_SRCC_35", Role.SIGNAL)
    B35_L17 = D3_7.pinout("IO_L11N_T1_SRCC_35", Role.SIGNAL)
    B35_L19 = D3_8.pinout("IO_L9P_T1_DQS_AD3P_35", Role.SIGNAL)
    B35_L20 = D3_9.pinout("IO_L9N_T1_DQS_AD3N_35", Role.SIGNAL)
    DDR_M2 = global_.NC
    DDR_M3 = global_.NC
    DDR_M4 = global_.NC
    DDR_M5 = global_.NC
    B35_M14 = D3_10.pinout("IO_L23P_T3_35", Role.SIGNAL)
    B35_M15 = D3_11.pinout("IO_L23N_T3_35", Role.SIGNAL)
    B35_M18 = D3_12.pinout("IO_L8N_T1_AD10N_35", Role.SIGNAL)
    B35_M19 = D3_13.pinout("IO_L7P_T1_AD2P_35", Role.SIGNAL)
    B35_M20 = DCO3.pinout("IO_L7N_T1_AD2N_35", Role.SIGNAL)
    DDR_N1 = global_.NC
    DDR_N2 = global_.NC
    DDR_N3 = global_.NC
    DDR_N5 = global_.NC
    DDR_P1 = global_.NC
    DDR_P3 = global_.NC
    DDR_P4 = global_.NC
    DDR_P5 = global_.NC
    DDR_R1 = global_.NC
    DDR_R2 = global_.NC
    DDR_R3 = global_.NC
    DDR_R4 = global_.NC
    B34_R19 = OR3.pinout("IO_0_34", Role.SIGNAL)
    DDR_T1 = global_.NC
    DDR_T2 = global_.NC
    DDR_T4 = global_.NC
    DDR_U2 = global_.NC
    DDR_U3 = global_.NC
    DDR_U4 = global_.NC
    B13_U9 = LE4.pinout("IO_L17P_T2_13", Role.SIGNAL)
    B13_U10 = LE5.pinout("IO_L12N_T1_MRCC_13", Role.SIGNAL)
    DDR_V1 = global_.NC
    DDR_V2 = global_.NC
    DDR_V3 = global_.NC
    DDR_W1 = global_.NC
    DDR_W3 = global_.NC
    DDR_W4 = global_.NC
    DDR_W5 = global_.NC
    B13_W11 = LOCK3.pinout("IO_L18P_T2_13", Role.SIGNAL)
    DDR_Y1 = global_.NC
    DDR_Y2 = global_.NC
    DDR_Y3 = global_.NC
    DDR_Y4 = global_.NC
    B13_Y7 = LE3.pinout("IO_L13P_T2_MRCC_13", Role.SIGNAL)
    B13_Y12 = LOCK4.pinout("IO_L20P_T3_13", Role.SIGNAL)
    B13_Y13 = LOCK5.pinout("IO_L20N_T3_13", Role.SIGNAL)
    PS_MIO_VREF = global_.NC
    PS_DDR_VREF0 = global_.NC
    PS_DDR_VREF1 = global_.NC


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
v3v3_r2_4_7k_u1_program_b = Chain(
    "V3V3 - R2 4.7k - U1.PROGRAM_B",
    global_.V3V3 - R2 - U1.PROGRAM_B.pinout("PROGRAM_B_0", Role.SIGNAL),
)
v3v3_r3_4_7k_u1_init_b = Chain(
    "V3V3 - R3 4.7k - U1.INIT_B",
    global_.V3V3 - R3 - U1.INIT_B.pinout("INIT_B_0", Role.SIGNAL),
)
v3v3_r4_4_7k_u1_done = Chain(
    "V3V3 - R4 4.7k - U1.DONE",
    global_.V3V3 - R4 - U1.DONE.pinout("DONE_0", Role.SIGNAL),
)
v3v3_r5_10k_u1_ps_srst_b = Chain(
    "V3V3 - R5 10k - U1.PS_SRST_B",
    global_.V3V3 - R5 - U1.PS_SRST_B.pinout("PS_SRST_B_501", Role.SIGNAL),
)
pudc_b_low_pull_ups_on_the_logic_pins_until = Chain(
    "PUDC_B low: pull-ups on the logic pins until configured",
    U1.B34_U13.pinout("IO_L3P_T0_DQS_PUDC_B_34", Role.SIGNAL) - R6 - global_.GND,
)
ddr_driver_reference = Chain(
    "DDR driver reference",
    global_.V1V8 - R7 - U1.PS_DDR_VRN.pinout("PS_DDR_VRN_502", Role.SIGNAL),
)
ddr_driver_reference_2 = Chain(
    "DDR driver reference",
    U1.PS_DDR_VRP.pinout("PS_DDR_VRP_502", Role.SIGNAL) - R8 - global_.GND,
)
boot_strap_flash_pll_on = Chain("boot strap: flash, PLL on", q0 - R9 - global_.GND)
boot_strap_flash_pll_on_2 = Chain("boot strap: flash, PLL on", q1 - R10 - global_.GND)
boot_strap_flash_pll_on_3 = Chain("boot strap: flash, PLL on", q2 - R11 - global_.GND)
boot_strap_flash_pll_on_4 = Chain(
    "boot strap: flash, PLL on", q_clk - R12 - global_.GND
)
strap_3_3_v_i_o = Chain(
    "strap: 3.3 V I/O", U1.MIO7.pinout("PS_MIO7_500", Role.SIGNAL) - R13 - global_.GND
)
strap_3_3_v_i_o_2 = Chain(
    "strap: 3.3 V I/O", U1.MIO8.pinout("PS_MIO8_500", Role.SIGNAL) - R14 - global_.GND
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
soc_grp = Macro(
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
    U1,
    U2,
    U3,
    J1,
    domain=Domain.DIGITAL,
    emit=(Domain.DIGITAL,),
    cluster="Digital",
)
place_soc = Rule(applies_to=(soc_grp,), attracted_to="E")
place_top = Rule(applies_to=(J1,), side="top")
