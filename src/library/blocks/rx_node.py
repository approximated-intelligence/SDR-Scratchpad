from netlist_lang import SubBlock, description
from parts.supplies import global_

from blocks.adc_3 import adc_3
from blocks.adc_12 import adc_12
from blocks.channel_1 import channel_1
from blocks.channel_2 import channel_2
from blocks.channel_3 import channel_3
from blocks.control_buffer import control_buffer
from blocks.front_digital_3 import front_digital_3
from blocks.gpsdo_input import gpsdo_input
from blocks.jtag_header import jtag_header
from blocks.lo_pair import lo_pair
from blocks.power_tree import power_tree
from blocks.ref_clock import ref_clock
from blocks.rx_mounting import rx_mounting
from blocks.status_leds import status_leds
from blocks.usb3_stream import usb3_stream
from blocks.usb_bridge import usb_bridge
from blocks.usb_input import usb_input
from blocks.zynq_soc import zynq_soc

__doc__ = "Receiver node for one wideband channel. Three phase-coherent antennas with digital beamforming; variants adjust the front end."


@description("USB-C, supply and data")
class usb(SubBlock, block=usb_input):
    pass


@description("supplies")
class power(SubBlock, block=power_tree):
    pass


@description("reference clock")
class clock(SubBlock, block=ref_clock):
    ADC1_CLK_M = global_.NC
    ADC2_CLK_M = global_.NC
    ADC3_CLK_P = global_.NC
    ADC3_CLK_M = global_.NC
    LO3_REF = global_.NC
    LO4_REF = global_.NC


@description("external GPSDO")
class gpsdo(SubBlock, block=gpsdo_input):
    pass


@description("signal processing and control")
class soc(SubBlock, block=zynq_soc):
    PS_CLK = clock.PS_CLK
    EXT10M = gpsdo.EXT10M
    PPS = gpsdo.PPS
    LOCK5 = clock.CLK_PLL_LOCK
    LE5 = clock.CLK_PLL_LE
    LE3 = global_.NC
    LE4 = global_.NC
    LOCK3 = global_.NC
    LOCK4 = global_.NC


@description("control line buffer")
class ctl(SubBlock, block=control_buffer):
    SCK = soc.RF_SCK
    SDI = soc.RF_SDI
    LATCH = soc.RF_LATCH
    PLL_SCK = clock.CLK_PLL_SCK
    PLL_SDI = clock.CLK_PLL_SDI


@description("local oscillators")
class lo(SubBlock, block=lo_pair):
    SCK = ctl.PLL_SCK
    SDI = ctl.PLL_SDI
    LE1 = soc.LE1
    LE2 = soc.LE2
    LOCK1 = soc.LOCK1
    LOCK2 = soc.LOCK2
    REF1 = clock.LO1_REF
    REF2 = clock.LO2_REF


@description("antennas up to the first amplifier")
class front(SubBlock, block=front_digital_3):
    SDI = ctl.ANT_SDI
    SCK = ctl.ANT_SCK
    LATCH = ctl.ANT_LATCH
    OE_N = soc.RF_OE_N


@description("receiver channel 1")
class ch1(SubBlock, block=channel_1):
    SDI = front.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    RF = front.CH1
    LO1 = lo.LO1_1
    LO2 = lo.LO2_1


@description("receiver channel 2")
class ch2(SubBlock, block=channel_2):
    SDI = ch1.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    RF = front.CH2
    LO1 = lo.LO1_2
    LO2 = lo.LO2_2


@description("receiver channel 3")
class ch3(SubBlock, block=channel_3):
    SDI = ch2.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    RF = front.CH3
    LO1 = lo.LO1_3
    LO2 = lo.LO2_3
    SDO = soc.RF_SDO


@description("converter 1")
class adc1(SubBlock, block=adc_12):
    CLK = clock.ADC1_CLK_P
    IN1_P = ch1.OUT_P
    IN1_N = ch1.OUT_N
    IN2_P = ch2.OUT_P
    IN2_N = ch2.OUT_N
    D1_0 = soc.D1_0
    D1_1 = soc.D1_1
    D1_2 = soc.D1_2
    D1_3 = soc.D1_3
    D1_4 = soc.D1_4
    D1_5 = soc.D1_5
    D1_6 = soc.D1_6
    D1_7 = soc.D1_7
    D1_8 = soc.D1_8
    D1_9 = soc.D1_9
    D1_10 = soc.D1_10
    D1_11 = soc.D1_11
    D1_12 = soc.D1_12
    D1_13 = soc.D1_13
    D2_0 = soc.D2_0
    D2_1 = soc.D2_1
    D2_2 = soc.D2_2
    D2_3 = soc.D2_3
    D2_4 = soc.D2_4
    D2_5 = soc.D2_5
    D2_6 = soc.D2_6
    D2_7 = soc.D2_7
    D2_8 = soc.D2_8
    D2_9 = soc.D2_9
    D2_10 = soc.D2_10
    D2_11 = soc.D2_11
    D2_12 = soc.D2_12
    D2_13 = soc.D2_13
    DCO1 = soc.DCO1
    DCO2 = soc.DCO2
    OR1 = soc.OR1
    OR2 = soc.OR2


@description("converter 2")
class adc2(SubBlock, block=adc_3):
    CLK = clock.ADC2_CLK_P
    IN3_P = ch3.OUT_P
    IN3_N = ch3.OUT_N
    D3_0 = soc.D3_0
    D3_1 = soc.D3_1
    D3_2 = soc.D3_2
    D3_3 = soc.D3_3
    D3_4 = soc.D3_4
    D3_5 = soc.D3_5
    D3_6 = soc.D3_6
    D3_7 = soc.D3_7
    D3_8 = soc.D3_8
    D3_9 = soc.D3_9
    D3_10 = soc.D3_10
    D3_11 = soc.D3_11
    D3_12 = soc.D3_12
    D3_13 = soc.D3_13
    DCO3 = soc.DCO3
    OR3 = soc.OR3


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


@description("USB 3.0 FIFO stream, not fitted")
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
