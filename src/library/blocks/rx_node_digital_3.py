from blocks import adc_3
from blocks.rx_node import clock, lo, soc
from blocks.rx_node_digital import ch3
from netlist_lang import Chain, SubBlock, description
from parts.supplies import global_

__doc__ = "Receiver node for one wideband channel: three phase-coherent antennas with digital beamforming."


@description("converter 2, half used")
class adc2(SubBlock, block=adc_3):
    CLK_P = clock.ADC2_CLK_P
    CLK_N = clock.ADC2_CLK_M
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


read_back = Chain("control data read-back", ch3.SDO - soc.RF_SDO)
nc_soc_d4_0 = Chain("no fourth channel", soc.D4_0 - global_.NC)
nc_soc_d4_1 = Chain("no fourth channel", soc.D4_1 - global_.NC)
nc_soc_d4_2 = Chain("no fourth channel", soc.D4_2 - global_.NC)
nc_soc_d4_3 = Chain("no fourth channel", soc.D4_3 - global_.NC)
nc_soc_d4_4 = Chain("no fourth channel", soc.D4_4 - global_.NC)
nc_soc_d4_5 = Chain("no fourth channel", soc.D4_5 - global_.NC)
nc_soc_d4_6 = Chain("no fourth channel", soc.D4_6 - global_.NC)
nc_soc_d4_7 = Chain("no fourth channel", soc.D4_7 - global_.NC)
nc_soc_d4_8 = Chain("no fourth channel", soc.D4_8 - global_.NC)
nc_soc_d4_9 = Chain("no fourth channel", soc.D4_9 - global_.NC)
nc_soc_d4_10 = Chain("no fourth channel", soc.D4_10 - global_.NC)
nc_soc_d4_11 = Chain("no fourth channel", soc.D4_11 - global_.NC)
nc_soc_d4_12 = Chain("no fourth channel", soc.D4_12 - global_.NC)
nc_soc_d4_13 = Chain("no fourth channel", soc.D4_13 - global_.NC)
nc_soc_dco4 = Chain("no fourth channel", soc.DCO4 - global_.NC)
nc_soc_or4 = Chain("no fourth channel", soc.OR4 - global_.NC)
nc_lo_star1 = Chain("no fourth channel", lo.star1 - global_.NC)
nc_lo_star2 = Chain("no fourth channel", lo.star2 - global_.NC)
