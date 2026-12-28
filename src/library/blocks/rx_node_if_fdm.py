from netlist_lang import SubBlock, description
from parts.supplies import global_

from blocks.control_buffer import control_buffer
from blocks.gpsdo_input import gpsdo_input
from blocks.if_fdm_channel import if_fdm_channel
from blocks.jtag_header import jtag_header
from blocks.lo_quad import lo_quad
from blocks.power_tree import power_tree
from blocks.ref_clock import ref_clock
from blocks.rx_mounting import rx_mounting
from blocks.status_leds import status_leds
from blocks.usb3_stream import usb3_stream
from blocks.usb_bridge import usb_bridge
from blocks.usb_input import usb_input
from blocks.zynq_soc_if_fdm import zynq_soc_if_fdm

__doc__ = "3-Antenna Coherent 4-Band IF-FDM (DAB+ / DVB-T2 / LTE) Receiver with 3x 125 MSPS LVDS ADCs."


@description("USB-C, CMC, eFuse and data")
class usb(SubBlock, block=usb_input):
    pass


@description("2.2 MHz power tree and low-noise LDOs")
class power(SubBlock, block=power_tree):
    pass


@description("external GPSDO")
class gpsdo(SubBlock, block=gpsdo_input):
    pass


@description("50 MHz TCXO + 125 MHz clock PLL + 1:4 <100 fs LVDS ADC clock buffer")
class clock(SubBlock, block=ref_clock):
    pass


@description("Zynq 7020 signal processing and control")
class soc(SubBlock, block=zynq_soc_if_fdm):
    PS_CLK = clock.PS_CLK
    EXT10M = gpsdo.EXT10M
    PPS = gpsdo.PPS
    LOCK5 = clock.CLK_PLL_LOCK
    LE5 = clock.CLK_PLL_LE


@description("control line buffer")
class ctl(SubBlock, block=control_buffer):
    SCK = soc.RF_SCK
    SDI = soc.RF_SDI
    LATCH = soc.RF_LATCH
    PLL_SCK = clock.CLK_PLL_SCK
    PLL_SDI = clock.CLK_PLL_SDI
    ANT_LATCH = global_.NC
    ANT_SCK = global_.NC


@description("4 shared coherent synthesizers (LO1..LO4)")
class lo(SubBlock, block=lo_quad):
    SCK = ctl.PLL_SCK
    SDI = ctl.PLL_SDI
    LE1 = soc.LE1
    LE2 = soc.LE2
    LE3 = soc.LE3
    LE4 = soc.LE4
    LOCK1 = soc.LOCK1
    LOCK2 = soc.LOCK2
    LOCK3 = soc.LOCK3
    LOCK4 = soc.LOCK4
    REF1 = clock.LO1_REF
    REF2 = clock.LO2_REF
    REF3 = clock.LO3_REF
    REF4 = clock.LO4_REF


@description("Antenna 1 4-band IF-FDM + 125 MSPS LVDS ADC")
class ch1(SubBlock, block=if_fdm_channel):
    SDI = ctl.ANT_SDI
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    LO1 = lo.LO1_1
    LO2 = lo.LO2_1
    LO3 = lo.LO3_1
    LO4 = lo.LO4_1
    CLK_P = clock.ADC1_CLK_P
    CLK_M = clock.ADC1_CLK_M
    D0_1_P = soc.ADC1_D0_1_P
    D0_1_M = soc.ADC1_D0_1_M
    D2_3_P = soc.ADC1_D2_3_P
    D2_3_M = soc.ADC1_D2_3_M
    D4_5_P = soc.ADC1_D4_5_P
    D4_5_M = soc.ADC1_D4_5_M
    D6_7_P = soc.ADC1_D6_7_P
    D6_7_M = soc.ADC1_D6_7_M
    D8_9_P = soc.ADC1_D8_9_P
    D8_9_M = soc.ADC1_D8_9_M
    D10_11_P = soc.ADC1_D10_11_P
    D10_11_M = soc.ADC1_D10_11_M
    D12_13_P = soc.ADC1_D12_13_P
    D12_13_M = soc.ADC1_D12_13_M
    DCO_P = soc.ADC1_DCO_P
    DCO_M = soc.ADC1_DCO_M


@description("Antenna 2 4-band IF-FDM + 125 MSPS LVDS ADC")
class ch2(SubBlock, block=if_fdm_channel):
    SDI = ch1.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    LO1 = lo.LO1_2
    LO2 = lo.LO2_2
    LO3 = lo.LO3_2
    LO4 = lo.LO4_2
    CLK_P = clock.ADC2_CLK_P
    CLK_M = clock.ADC2_CLK_M
    D0_1_P = soc.ADC2_D0_1_P
    D0_1_M = soc.ADC2_D0_1_M
    D2_3_P = soc.ADC2_D2_3_P
    D2_3_M = soc.ADC2_D2_3_M
    D4_5_P = soc.ADC2_D4_5_P
    D4_5_M = soc.ADC2_D4_5_M
    D6_7_P = soc.ADC2_D6_7_P
    D6_7_M = soc.ADC2_D6_7_M
    D8_9_P = soc.ADC2_D8_9_P
    D8_9_M = soc.ADC2_D8_9_M
    D10_11_P = soc.ADC2_D10_11_P
    D10_11_M = soc.ADC2_D10_11_M
    D12_13_P = soc.ADC2_D12_13_P
    D12_13_M = soc.ADC2_D12_13_M
    DCO_P = soc.ADC2_DCO_P
    DCO_M = soc.ADC2_DCO_M


@description("Antenna 3 4-band IF-FDM + 125 MSPS LVDS ADC")
class ch3(SubBlock, block=if_fdm_channel):
    SDI = ch2.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    SDO = soc.RF_SDO
    LO1 = lo.LO1_3
    LO2 = lo.LO2_3
    LO3 = lo.LO3_3
    LO4 = lo.LO4_3
    CLK_P = clock.ADC3_CLK_P
    CLK_M = clock.ADC3_CLK_M
    D0_1_P = soc.ADC3_D0_1_P
    D0_1_M = soc.ADC3_D0_1_M
    D2_3_P = soc.ADC3_D2_3_P
    D2_3_M = soc.ADC3_D2_3_M
    D4_5_P = soc.ADC3_D4_5_P
    D4_5_M = soc.ADC3_D4_5_M
    D6_7_P = soc.ADC3_D6_7_P
    D6_7_M = soc.ADC3_D6_7_M
    D8_9_P = soc.ADC3_D8_9_P
    D8_9_M = soc.ADC3_D8_9_M
    D10_11_P = soc.ADC3_D10_11_P
    D10_11_M = soc.ADC3_D10_11_M
    D12_13_P = soc.ADC3_D12_13_P
    D12_13_M = soc.ADC3_D12_13_M
    DCO_P = soc.ADC3_DCO_P
    DCO_M = soc.ADC3_DCO_M


@description("USB bridge")
class bridge(SubBlock, block=usb_bridge):
    DP = usb.DP
    DN = usb.DN
    UTX = soc.UTX
    URX = soc.URX
    TX = soc.USB_TX
    RX = soc.USB_RX
    SCK = soc.USB_SCK
    CS_N = soc.USB_CS_N
    MOSI = soc.USB_MOSI
    MISO = soc.USB_MISO
    TMS = soc.TMS
    TCK = soc.TCK
    TDI = soc.TDI
    TDO = soc.TDO


@description("debug header")
class jtag(SubBlock, block=jtag_header):
    TMS = soc.TMS
    TCK = soc.TCK
    TDI = soc.TDI
    TDO = soc.TDO


@description("status LEDs")
class leds(SubBlock, block=status_leds):
    HOST = soc.LED
    FPGA1 = soc.LED1
    FPGA2 = soc.LED2


@description("mounting holes")
class mounting(SubBlock, block=rx_mounting):
    pass


@description("USB 3.0 FIFO stream for post-DDC beamformed I/Q feed")
class usb3_stream(SubBlock, block=usb3_stream):
    USB3_CLK = soc.USB3_CLK
    USB3_WR_N = soc.USB3_WR_N
    USB3_TXE_N = soc.USB3_TXE_N
    USB3_D0 = soc.USB3_D0
    USB3_D1 = soc.USB3_D1
    USB3_D2 = soc.USB3_D2
    USB3_D3 = soc.USB3_D3
    USB3_D4 = soc.USB3_D4
    USB3_D5 = soc.USB3_D5
    USB3_D6 = soc.USB3_D6
    USB3_D7 = soc.USB3_D7
    USB3_D8 = soc.USB3_D8
    USB3_D9 = soc.USB3_D9
    USB3_D10 = soc.USB3_D10
    USB3_D11 = soc.USB3_D11
    USB3_D12 = soc.USB3_D12
    USB3_D13 = soc.USB3_D13
    USB3_D14 = soc.USB3_D14
    USB3_D15 = soc.USB3_D15
    USB3_D16 = soc.USB3_D16
    USB3_D17 = soc.USB3_D17
    USB3_D18 = soc.USB3_D18
    USB3_D19 = soc.USB3_D19
    USB3_D20 = soc.USB3_D20
    USB3_D21 = soc.USB3_D21
    USB3_D22 = soc.USB3_D22
    USB3_D23 = soc.USB3_D23
    USB3_D24 = soc.USB3_D24
    USB3_D25 = soc.USB3_D25
    USB3_D26 = soc.USB3_D26
    USB3_D27 = soc.USB3_D27
    USB3_D28 = soc.USB3_D28
    USB3_D29 = soc.USB3_D29
    USB3_D30 = soc.USB3_D30
    USB3_D31 = soc.USB3_D31
