from blocks import if_fdm_channel
from blocks.rx_node_if_fdm import ch3, clock, ctl, lo, soc
from netlist_lang import Chain, Domain, Macro, Rule, SubBlock, description
from parts.passives import RES_33R_0402

__doc__ = "4-antenna coherent 4-band IF-FDM (DAB+ / DVB-T2 / LTE) receiver with 4x 125 MSPS LVDS ADCs."
R1 = RES_33R_0402("LO1 to channel 4")
R2 = RES_33R_0402("LO2 to channel 4")
R3 = RES_33R_0402("LO3 to channel 4")
R4 = RES_33R_0402("LO4 to channel 4")


@description("Antenna 4 4-band IF-FDM + 125 MSPS LVDS ADC")
class ch4(SubBlock, block=if_fdm_channel):
    SDI = ch3.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    CLK_P = clock.ADC4_CLK_P
    CLK_M = clock.ADC4_CLK_M
    D0_1_P = soc.ADC4_D0_1_P
    D0_1_M = soc.ADC4_D0_1_M
    D2_3_P = soc.ADC4_D2_3_P
    D2_3_M = soc.ADC4_D2_3_M
    D4_5_P = soc.ADC4_D4_5_P
    D4_5_M = soc.ADC4_D4_5_M
    D6_7_P = soc.ADC4_D6_7_P
    D6_7_M = soc.ADC4_D6_7_M
    D8_9_P = soc.ADC4_D8_9_P
    D8_9_M = soc.ADC4_D8_9_M
    D10_11_P = soc.ADC4_D10_11_P
    D10_11_M = soc.ADC4_D10_11_M
    D12_13_P = soc.ADC4_D12_13_P
    D12_13_M = soc.ADC4_D12_13_M
    DCO_P = soc.ADC4_DCO_P
    DCO_M = soc.ADC4_DCO_M


read_back = Chain("control data read-back", ch4.SDO - soc.RF_SDO)
lo1_to_channel_4 = Chain("LO1 to channel 4", lo.s1 - R1 - ch4.LO1)
lo2_to_channel_4 = Chain("LO2 to channel 4", lo.s2 - R2 - ch4.LO2)
lo3_to_channel_4 = Chain("LO3 to channel 4", lo.s3 - R3 - ch4.LO3)
lo4_to_channel_4 = Chain("LO4 to channel 4", lo.s4 - R4 - ch4.LO4)
lo_tap_grp = Macro(
    R1, R2, R3, R4, domain=Domain.UHF, emit=(Domain.UHF,), cluster="Clocks"
)
place_lvds_term_4 = Rule(applies_to=(ch4.adc.lvds_term,), max_mm={soc.U1: 20.0})
