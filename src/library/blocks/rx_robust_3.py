from blocks import adc_12, channel_2, front_dual_null_3, lo_synth
from blocks.rx_node import ch1, ch2, clock, ctl, lo, soc
from netlist_lang import Chain, Domain, Junction, Macro, SubBlock, description
from parts.passives import RES_33R_0402
from parts.supplies import global_

__doc__ = "General receiver for 474-690 MHz with three antennas and two outputs that are steered on their own, each on its own frequency. Channels 1 and 2 are output a and its reference, channels 3 and 4 output b and its reference."
lo1_b = Junction("LO1 for output b")
R1 = RES_33R_0402("LO1 of output b to channel 3")
R2 = RES_33R_0402("LO1 of output b to channel 4")
R3 = RES_33R_0402("LO2 to channel 4")


@description("antennas up to the first amplifiers")
class front(SubBlock, block=front_dual_null_3):
    SDI = ctl.ANT_SDI
    SCK = ctl.ANT_SCK
    LATCH = ctl.ANT_LATCH
    OE_N = soc.RF_OE_N


@description("LO1 for output b")
class lo3(SubBlock, block=lo_synth):
    REF = clock.LO3_REF
    SCK = ctl.PLL_SCK
    SDI = ctl.PLL_SDI
    LE = soc.LE3
    LOCK = soc.LOCK3
    OUT = lo1_b


@description("receiver channel 3")
class ch3(SubBlock, block=channel_2):
    SDI = ch2.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    RF = front.SUM_B
    LO2 = lo.LO2_3


@description("receiver channel 4")
class ch4(SubBlock, block=channel_2):
    SDI = ch3.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    RF = front.TAP_B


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


control_data_to_channel_1 = Chain("control data to channel 1", front.SDO - ch1.SDI)
read_back = Chain("control data read-back", ch4.SDO - soc.RF_SDO)
output_a = Chain("output a to channel 1", front.SUM_A - ch1.RF)
reference_a = Chain("reference of output a to channel 2", front.TAP_A - ch2.RF)
lo1_b_to_channel_3 = Chain("LO1 of output b to channel 3", lo1_b - R1 - ch3.LO1)
lo1_b_to_channel_4 = Chain("LO1 of output b to channel 4", lo1_b - R2 - ch4.LO1)
lo2_to_channel_4 = Chain("LO2 to channel 4", lo.star2 - R3 - ch4.LO2)
nc_lo1_3 = Chain("channel 3 has its own LO1", lo.LO1_3 - global_.NC)
nc_star1 = Chain("channel 4 has its own LO1", lo.star1 - global_.NC)
lo3_grp = Macro(
    lo3, R1, R2, R3, domain=Domain.UHF, emit=(Domain.UHF,), cluster="Clocks"
)
