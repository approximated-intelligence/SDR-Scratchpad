from blocks import adc_12, channel_2, path_digital
from blocks.rx_node import clock, ctl, lo, soc
from blocks.rx_node_digital import ch3
from netlist_lang import Chain, Domain, Macro, SubBlock, description
from parts.passives import RES_33R_0402

__doc__ = "Receiver node for one wideband channel: four phase-coherent antennas with digital beamforming."
R1 = RES_33R_0402("LO1 to channel 4")
R2 = RES_33R_0402("LO2 to channel 4")


@description("antenna 4")
class path4(SubBlock, block=path_digital):
    SDI = ch3.SDO
    SCK = ctl.ANT_SCK
    LATCH = ctl.ANT_LATCH
    OE_N = soc.RF_OE_N


@description("receiver channel 4")
class ch4(SubBlock, block=channel_2):
    SDI = path4.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    RF = path4.OUT


@description("converter 2")
class adc2(SubBlock, block=adc_12):
    CLK_P = clock.ADC2_CLK_P
    CLK_N = clock.ADC2_CLK_M
    IN1_P = ch3.OUT_P
    IN1_N = ch3.OUT_N
    IN2_P = ch4.OUT_P
    IN2_N = ch4.OUT_N
    D1_0 = soc.D3_0
    D1_1 = soc.D3_1
    D1_2 = soc.D3_2
    D1_3 = soc.D3_3
    D1_4 = soc.D3_4
    D1_5 = soc.D3_5
    D1_6 = soc.D3_6
    D1_7 = soc.D3_7
    D1_8 = soc.D3_8
    D1_9 = soc.D3_9
    D1_10 = soc.D3_10
    D1_11 = soc.D3_11
    D1_12 = soc.D3_12
    D1_13 = soc.D3_13
    D2_0 = soc.D4_0
    D2_1 = soc.D4_1
    D2_2 = soc.D4_2
    D2_3 = soc.D4_3
    D2_4 = soc.D4_4
    D2_5 = soc.D4_5
    D2_6 = soc.D4_6
    D2_7 = soc.D4_7
    D2_8 = soc.D4_8
    D2_9 = soc.D4_9
    D2_10 = soc.D4_10
    D2_11 = soc.D4_11
    D2_12 = soc.D4_12
    D2_13 = soc.D4_13
    DCO1 = soc.DCO3
    DCO2 = soc.DCO4
    OR1 = soc.OR3
    OR2 = soc.OR4


read_back = Chain("control data read-back", ch4.SDO - soc.RF_SDO)
lo1_to_channel_4 = Chain("LO1 to channel 4", lo.star1 - R1 - ch4.LO1)
lo2_to_channel_4 = Chain("LO2 to channel 4", lo.star2 - R2 - ch4.LO2)
lo_tap_grp = Macro(R1, R2, domain=Domain.UHF, emit=(Domain.UHF,), cluster="Clocks")
