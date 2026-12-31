from blocks.zynq_core import (
    CC_LEVEL,
    EXT10M,
    LE1,
    LE2,
    LE3,
    LE4,
    LE5,
    LED,
    LED1,
    LED2,
    LOCK1,
    LOCK2,
    LOCK3,
    LOCK4,
    LOCK5,
    PPS,
    PS_CLK,
    R2,
    R3,
    R4,
    R5,
    R6,
    R7,
    R8,
    R13,
    R14,
    RF_LATCH,
    RF_OE_N,
    RF_SCK,
    RF_SDI,
    RF_SDO,
    TCK,
    TDI,
    TDO,
    TMS,
    URX,
    USB3_CLK,
    USB3_D0,
    USB3_D1,
    USB3_D2,
    USB3_D3,
    USB3_D4,
    USB3_D5,
    USB3_D6,
    USB3_D7,
    USB3_D8,
    USB3_D9,
    USB3_D10,
    USB3_D11,
    USB3_D12,
    USB3_D13,
    USB3_D14,
    USB3_D15,
    USB3_D16,
    USB3_D17,
    USB3_D18,
    USB3_D19,
    USB3_D20,
    USB3_D21,
    USB3_D22,
    USB3_D23,
    USB3_D24,
    USB3_D25,
    USB3_D26,
    USB3_D27,
    USB3_D28,
    USB3_D29,
    USB3_D30,
    USB3_D31,
    USB3_TXE_N,
    USB3_WR_N,
    USB_CS_N,
    USB_MISO,
    USB_MOSI,
    USB_RX,
    USB_SCK,
    USB_TX,
    UTX,
    por_n,
    q0,
    q1,
    q2,
    q3,
    q_clk,
    q_cs,
    support_grp,
    vccadc,
    vccpll,
)
from netlist_lang import Chain, Domain, Macro, Port, Role, Rule, description
from parts.ic_xc7z020_clg400 import IC_XC7Z020_CLG400
from parts.supplies import global_

__doc__ = "Zynq 7020 without external RAM: signal processing in the logic, coefficients and control on the processor. Boots from flash. Software runs from the 256 KB on-chip memory."
ADC4_D0_1_P = Port("ADC4 D0/1 +")
ADC4_D0_1_M = Port("ADC4 D0/1 -")
ADC4_D2_3_P = Port("ADC4 D2/3 +")
ADC4_D2_3_M = Port("ADC4 D2/3 -")
ADC4_D4_5_P = Port("ADC4 D4/5 +")
ADC4_D4_5_M = Port("ADC4 D4/5 -")
ADC4_D6_7_P = Port("ADC4 D6/7 +")
ADC4_D6_7_M = Port("ADC4 D6/7 -")
ADC4_D8_9_P = Port("ADC4 D8/9 +")
ADC4_D8_9_M = Port("ADC4 D8/9 -")
ADC4_D10_11_P = Port("ADC4 D10/11 +")
ADC4_D10_11_M = Port("ADC4 D10/11 -")
ADC4_D12_13_P = Port("ADC4 D12/13 +")
ADC4_D12_13_M = Port("ADC4 D12/13 -")
ADC4_DCO_P = Port("ADC4 DCO +")
ADC4_DCO_M = Port("ADC4 DCO -")
ADC1_D0_1_P = Port("ADC1 D0/1 +")
ADC1_D0_1_M = Port("ADC1 D0/1 -")
ADC1_D2_3_P = Port("ADC1 D2/3 +")
ADC1_D2_3_M = Port("ADC1 D2/3 -")
ADC1_D4_5_P = Port("ADC1 D4/5 +")
ADC1_D4_5_M = Port("ADC1 D4/5 -")
ADC1_D6_7_P = Port("ADC1 D6/7 +")
ADC1_D6_7_M = Port("ADC1 D6/7 -")
ADC1_D8_9_P = Port("ADC1 D8/9 +")
ADC1_D8_9_M = Port("ADC1 D8/9 -")
ADC1_D10_11_P = Port("ADC1 D10/11 +")
ADC1_D10_11_M = Port("ADC1 D10/11 -")
ADC1_D12_13_P = Port("ADC1 D12/13 +")
ADC1_D12_13_M = Port("ADC1 D12/13 -")
ADC1_DCO_P = Port("ADC1 DCO +")
ADC1_DCO_M = Port("ADC1 DCO -")
ADC2_D0_1_P = Port("ADC2 D0/1 +")
ADC2_D0_1_M = Port("ADC2 D0/1 -")
ADC2_D2_3_P = Port("ADC2 D2/3 +")
ADC2_D2_3_M = Port("ADC2 D2/3 -")
ADC2_D4_5_P = Port("ADC2 D4/5 +")
ADC2_D4_5_M = Port("ADC2 D4/5 -")
ADC2_D6_7_P = Port("ADC2 D6/7 +")
ADC2_D6_7_M = Port("ADC2 D6/7 -")
ADC2_D8_9_P = Port("ADC2 D8/9 +")
ADC2_D8_9_M = Port("ADC2 D8/9 -")
ADC2_D10_11_P = Port("ADC2 D10/11 +")
ADC2_D10_11_M = Port("ADC2 D10/11 -")
ADC2_D12_13_P = Port("ADC2 D12/13 +")
ADC2_D12_13_M = Port("ADC2 D12/13 -")
ADC2_DCO_P = Port("ADC2 DCO +")
ADC2_DCO_M = Port("ADC2 DCO -")
ADC3_D0_1_P = Port("ADC3 D0/1 +")
ADC3_D0_1_M = Port("ADC3 D0/1 -")
ADC3_D2_3_P = Port("ADC3 D2/3 +")
ADC3_D2_3_M = Port("ADC3 D2/3 -")
ADC3_D4_5_P = Port("ADC3 D4/5 +")
ADC3_D4_5_M = Port("ADC3 D4/5 -")
ADC3_D6_7_P = Port("ADC3 D6/7 +")
ADC3_D6_7_M = Port("ADC3 D6/7 -")
ADC3_D8_9_P = Port("ADC3 D8/9 +")
ADC3_D8_9_M = Port("ADC3 D8/9 -")
ADC3_D10_11_P = Port("ADC3 D10/11 +")
ADC3_D10_11_M = Port("ADC3 D10/11 -")
ADC3_D12_13_P = Port("ADC3 D12/13 +")
ADC3_D12_13_M = Port("ADC3 D12/13 -")
ADC3_DCO_P = Port("ADC3 DCO +")
ADC3_DCO_M = Port("ADC3 DCO -")


@description("Zynq-7000 XC7Z020, two Cortex-A9 and 220 multipliers")
class U1(IC_XC7Z020_CLG400):
    B35_A20 = ADC1_D0_1_M.pinout("IO_L2N_T0_AD8N_35", Role.SIGNAL)
    B35_B19 = ADC1_D0_1_P.pinout("IO_L2P_T0_AD8P_35", Role.SIGNAL)
    B35_B20 = ADC1_D2_3_M.pinout("IO_L1N_T0_AD0N_35", Role.SIGNAL)
    B35_C20 = ADC1_D2_3_P.pinout("IO_L1P_T0_AD0P_35", Role.SIGNAL)
    B35_D19 = ADC1_D4_5_P.pinout("IO_L4P_T0_35", Role.SIGNAL)
    B35_D20 = ADC1_D4_5_M.pinout("IO_L4N_T0_35", Role.SIGNAL)
    B35_E18 = ADC1_D6_7_P.pinout("IO_L5P_T0_AD9P_35", Role.SIGNAL)
    B35_E19 = ADC1_D6_7_M.pinout("IO_L5N_T0_AD9N_35", Role.SIGNAL)
    B35_F19 = ADC1_D8_9_P.pinout("IO_L15P_T2_DQS_AD12P_35", Role.SIGNAL)
    B35_F20 = ADC1_D8_9_M.pinout("IO_L15N_T2_DQS_AD12N_35", Role.SIGNAL)
    B35_G19 = ADC1_D10_11_P.pinout("IO_L18P_T2_AD13P_35", Role.SIGNAL)
    B35_G20 = ADC1_D10_11_M.pinout("IO_L18N_T2_AD13N_35", Role.SIGNAL)
    B35_H20 = ADC1_D12_13_M.pinout("IO_L17N_T2_AD5N_35", Role.SIGNAL)
    B35_J20 = ADC1_D12_13_P.pinout("IO_L17P_T2_AD5P_35", Role.SIGNAL)
    B35_J18 = ADC1_DCO_P.pinout("IO_L14P_T2_AD4P_SRCC_35", Role.SIGNAL)
    B34_N20 = ADC3_DCO_P.pinout("IO_L14P_T2_SRCC_34", Role.SIGNAL)
    B34_P20 = ADC3_DCO_M.pinout("IO_L14N_T2_SRCC_34", Role.SIGNAL)
    B34_P19 = ADC3_D2_3_M.pinout("IO_L13N_T2_MRCC_34", Role.SIGNAL)
    B34_T20 = ADC3_D4_5_P.pinout("IO_L15P_T2_DQS_34", Role.SIGNAL)
    B34_U20 = ADC3_D4_5_M.pinout("IO_L15N_T2_DQS_34", Role.SIGNAL)
    B34_U19 = ADC3_D6_7_M.pinout("IO_L12N_T1_MRCC_34", Role.SIGNAL)
    B34_V20 = ADC3_D8_9_P.pinout("IO_L16P_T2_34", Role.SIGNAL)
    B34_W20 = ADC3_D8_9_M.pinout("IO_L16N_T2_34", Role.SIGNAL)
    B34_W19 = ADC3_D10_11_M.pinout("IO_L22N_T3_34", Role.SIGNAL)
    B34_W18 = ADC3_D10_11_P.pinout("IO_L22P_T3_34", Role.SIGNAL)
    B34_Y19 = ADC3_D12_13_M.pinout("IO_L17N_T2_34", Role.SIGNAL)
    B34_Y18 = ADC3_D12_13_P.pinout("IO_L17P_T2_34", Role.SIGNAL)
    B34_Y17 = ADC3_D0_1_M.pinout("IO_L7N_T1_34", Role.SIGNAL)
    B35_D18 = ADC2_D0_1_M.pinout("IO_L3N_T0_DQS_AD1N_35", Role.SIGNAL)
    B35_E17 = ADC2_D0_1_P.pinout("IO_L3P_T0_DQS_AD1P_35", Role.SIGNAL)
    B35_F16 = ADC2_D2_3_P.pinout("IO_L6P_T0_35", Role.SIGNAL)
    B35_F17 = ADC2_D2_3_M.pinout("IO_L6N_T0_VREF_35", Role.SIGNAL)
    B35_G17 = ADC2_D4_5_P.pinout("IO_L16P_T2_35", Role.SIGNAL)
    B35_G18 = ADC2_D4_5_M.pinout("IO_L16N_T2_35", Role.SIGNAL)
    B35_G15 = ADC2_D6_7_M.pinout("IO_L19N_T3_VREF_35", Role.SIGNAL)
    B35_H15 = ADC2_D6_7_P.pinout("IO_L19P_T3_35", Role.SIGNAL)
    B35_H17 = ADC2_D8_9_M.pinout("IO_L13N_T2_MRCC_35", Role.SIGNAL)
    B35_H18 = ADC1_DCO_M.pinout("IO_L14N_T2_AD4N_SRCC_35", Role.SIGNAL)
    B35_J14 = ADC2_D10_11_M.pinout("IO_L20N_T3_AD6N_35", Role.SIGNAL)
    B35_J16 = ADC2_D12_13_M.pinout("IO_L24N_T3_AD15N_35", Role.SIGNAL)
    B35_K14 = ADC2_D10_11_P.pinout("IO_L20P_T3_AD6P_35", Role.SIGNAL)
    B35_K16 = ADC2_D12_13_P.pinout("IO_L24P_T3_AD15P_35", Role.SIGNAL)
    B35_K18 = ADC2_DCO_M.pinout("IO_L12N_T1_MRCC_35", Role.SIGNAL)
    B35_K17 = ADC2_DCO_P.pinout("IO_L12P_T1_MRCC_35", Role.SIGNAL)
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
    B34_U18 = ADC3_D6_7_P.pinout("IO_L12P_T1_MRCC_34", Role.SIGNAL)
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
    B34_U14 = USB3_CLK.pinout("IO_L11P_T1_SRCC_34", Role.SIGNAL)
    B34_W14 = USB3_D9.pinout("IO_L8P_T1_34", Role.SIGNAL)
    B34_Y14 = USB3_D10.pinout("IO_L8N_T1_34", Role.SIGNAL)
    B34_T15 = USB3_D11.pinout("IO_L5N_T0_34", Role.SIGNAL)
    B34_V15 = USB3_D12.pinout("IO_L10P_T1_34", Role.SIGNAL)
    B34_W15 = USB3_D13.pinout("IO_L10N_T1_34", Role.SIGNAL)
    B34_T16 = USB3_D14.pinout("IO_L9P_T1_DQS_34", Role.SIGNAL)
    B34_V16 = USB3_D15.pinout("IO_L18P_T2_34", Role.SIGNAL)
    B34_W16 = USB3_D16.pinout("IO_L18N_T2_34", Role.SIGNAL)
    B34_Y16 = ADC3_D0_1_P.pinout("IO_L7P_T1_34", Role.SIGNAL)
    B34_T17 = ADC4_D10_11_P.pinout("IO_L20P_T3_34", Role.SIGNAL)
    B34_V17 = ADC4_D12_13_P.pinout("IO_L21P_T3_DQS_34", Role.SIGNAL)
    B34_R16 = USB3_D20.pinout("IO_L19P_T3_34", Role.SIGNAL)
    B34_R17 = USB3_D21.pinout("IO_L19N_T3_VREF_34", Role.SIGNAL)
    B34_R14 = USB3_D22.pinout("IO_L6N_T0_VREF_34", Role.SIGNAL)
    B34_P14 = USB3_D23.pinout("IO_L6P_T0_34", Role.SIGNAL)
    B34_P15 = USB3_D24.pinout("IO_L24P_T3_34", Role.SIGNAL)
    B34_P16 = USB3_D25.pinout("IO_L24N_T3_34", Role.SIGNAL)
    B34_P18 = USB3_D26.pinout("IO_L23N_T3_34", Role.SIGNAL)
    B34_N17 = USB3_D27.pinout("IO_L23P_T3_34", Role.SIGNAL)
    B34_N18 = ADC3_D2_3_P.pinout("IO_L13P_T2_MRCC_34", Role.SIGNAL)
    B35_N15 = USB3_D29.pinout("IO_L21P_T3_DQS_AD14P_35", Role.SIGNAL)
    B35_N16 = USB3_D30.pinout("IO_L21N_T3_DQS_AD14N_35", Role.SIGNAL)
    B35_M17 = ADC4_D8_9_P.pinout("IO_L8P_T1_AD10P_35", Role.SIGNAL)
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
    VP = CC_LEVEL.pinout("VP_0", Role.SIGNAL)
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
    B35_G14 = USB3_D31.pinout("IO_0_35", Role.SIGNAL)
    DDR_H1 = global_.NC
    DDR_H2 = global_.NC
    DDR_H3 = global_.NC
    B35_H16 = ADC2_D8_9_P.pinout("IO_L13P_T2_MRCC_35", Role.SIGNAL)
    DDR_J1 = global_.NC
    DDR_J3 = global_.NC
    DDR_J4 = global_.NC
    DDR_J5 = global_.NC
    B35_J15 = USB3_D8.pinout("IO_25_35", Role.SIGNAL)
    DDR_K1 = global_.NC
    DDR_K2 = global_.NC
    DDR_K3 = global_.NC
    DDR_K4 = global_.NC
    B35_K19 = ADC4_D4_5_P.pinout("IO_L10P_T1_AD11P_35", Role.SIGNAL)
    DDR_L1 = global_.NC
    DDR_L2 = global_.NC
    DDR_L4 = global_.NC
    DDR_L5 = global_.NC
    B35_L14 = USB3_D17.pinout("IO_L22P_T3_AD7P_35", Role.SIGNAL)
    B35_L15 = USB3_D28.pinout("IO_L22N_T3_AD7N_35", Role.SIGNAL)
    B35_L16 = ADC4_DCO_P.pinout("IO_L11P_T1_SRCC_35", Role.SIGNAL)
    B35_L17 = ADC4_DCO_M.pinout("IO_L11N_T1_SRCC_35", Role.SIGNAL)
    B35_L19 = ADC4_D2_3_P.pinout("IO_L9P_T1_DQS_AD3P_35", Role.SIGNAL)
    B35_L20 = ADC4_D2_3_M.pinout("IO_L9N_T1_DQS_AD3N_35", Role.SIGNAL)
    DDR_M2 = global_.NC
    DDR_M3 = global_.NC
    DDR_M4 = global_.NC
    DDR_M5 = global_.NC
    B35_M14 = ADC4_D6_7_P.pinout("IO_L23P_T3_35", Role.SIGNAL)
    B35_M15 = ADC4_D6_7_M.pinout("IO_L23N_T3_35", Role.SIGNAL)
    B35_M18 = ADC4_D8_9_M.pinout("IO_L8N_T1_AD10N_35", Role.SIGNAL)
    B35_M19 = ADC4_D0_1_P.pinout("IO_L7P_T1_AD2P_35", Role.SIGNAL)
    B35_M20 = ADC4_D0_1_M.pinout("IO_L7N_T1_AD2N_35", Role.SIGNAL)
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
    B34_R19 = USB3_D18.pinout("IO_0_34", Role.SIGNAL)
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
    B35_J19 = ADC4_D4_5_M.pinout("IO_L10N_T1_AD11N_35", Role.SIGNAL)
    B34_R18 = ADC4_D10_11_M.pinout("IO_L20N_T3_34", Role.SIGNAL)
    B34_T19 = USB3_D19.pinout("IO_25_34", Role.SIGNAL)
    B34_V18 = ADC4_D12_13_M.pinout("IO_L21N_T3_DQS_34", Role.SIGNAL)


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
strap_3_3_v_i_o = Chain(
    "strap: 3.3 V I/O", U1.MIO7.pinout("PS_MIO7_500", Role.SIGNAL) - R13 - global_.GND
)
strap_3_3_v_i_o_2 = Chain(
    "strap: 3.3 V I/O", U1.MIO8.pinout("PS_MIO8_500", Role.SIGNAL) - R14 - global_.GND
)
soc_grp = Macro(
    support_grp, U1, domain=Domain.DIGITAL, emit=(Domain.DIGITAL,), cluster="Digital"
)
place_soc = Rule(applies_to=(soc_grp,), attracted_to="E")
