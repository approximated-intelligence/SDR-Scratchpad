from blocks.rx_node_if_fdm import ch3, clock, lo, soc
from netlist_lang import Chain
from parts.supplies import global_

__doc__ = "3-antenna coherent 4-band IF-FDM (DAB+ / DVB-T2 / LTE) receiver with 3x 125 MSPS LVDS ADCs."
read_back = Chain("control data read-back", ch3.SDO - soc.RF_SDO)
nc_soc_adc4_d0_1_p = Chain("no fourth channel", soc.ADC4_D0_1_P - global_.NC)
nc_soc_adc4_d0_1_m = Chain("no fourth channel", soc.ADC4_D0_1_M - global_.NC)
nc_soc_adc4_d2_3_p = Chain("no fourth channel", soc.ADC4_D2_3_P - global_.NC)
nc_soc_adc4_d2_3_m = Chain("no fourth channel", soc.ADC4_D2_3_M - global_.NC)
nc_soc_adc4_d4_5_p = Chain("no fourth channel", soc.ADC4_D4_5_P - global_.NC)
nc_soc_adc4_d4_5_m = Chain("no fourth channel", soc.ADC4_D4_5_M - global_.NC)
nc_soc_adc4_d6_7_p = Chain("no fourth channel", soc.ADC4_D6_7_P - global_.NC)
nc_soc_adc4_d6_7_m = Chain("no fourth channel", soc.ADC4_D6_7_M - global_.NC)
nc_soc_adc4_d8_9_p = Chain("no fourth channel", soc.ADC4_D8_9_P - global_.NC)
nc_soc_adc4_d8_9_m = Chain("no fourth channel", soc.ADC4_D8_9_M - global_.NC)
nc_soc_adc4_d10_11_p = Chain("no fourth channel", soc.ADC4_D10_11_P - global_.NC)
nc_soc_adc4_d10_11_m = Chain("no fourth channel", soc.ADC4_D10_11_M - global_.NC)
nc_soc_adc4_d12_13_p = Chain("no fourth channel", soc.ADC4_D12_13_P - global_.NC)
nc_soc_adc4_d12_13_m = Chain("no fourth channel", soc.ADC4_D12_13_M - global_.NC)
nc_soc_adc4_dco_p = Chain("no fourth channel", soc.ADC4_DCO_P - global_.NC)
nc_soc_adc4_dco_m = Chain("no fourth channel", soc.ADC4_DCO_M - global_.NC)
nc_clock_adc4_clk_p = Chain("no fourth channel", clock.ADC4_CLK_P - global_.NC)
nc_clock_adc4_clk_m = Chain("no fourth channel", clock.ADC4_CLK_M - global_.NC)
nc_lo_s1 = Chain("no fourth channel", lo.s1 - global_.NC)
nc_lo_s2 = Chain("no fourth channel", lo.s2 - global_.NC)
nc_lo_s3 = Chain("no fourth channel", lo.s3 - global_.NC)
nc_lo_s4 = Chain("no fourth channel", lo.s4 - global_.NC)
