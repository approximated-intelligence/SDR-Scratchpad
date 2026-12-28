from netlist_lang import (
    Part,
    Pin,
    Underside,
    bidirectional,
    description,
    input,
    output,
    passive,
    power_in,
)


@description("Zynq-7000 XC7Z020, two Cortex-A9 and 220 multipliers")
class IC_XC7Z020_CLG400(
    Part,
    value="XC7Z020-1CLG400C",
    footprint="Package_BGA:Xilinx_CLG400",
    lcsc="C2988113",
    underside=Underside.CLOSED,
):
    DDR_A1 = Pin("A1", passive, "PS_DDR_DM0_502")
    DDR_A2 = Pin("A2", passive, "PS_DDR_DQ2_502")
    DDR_A4 = Pin("A4", passive, "PS_DDR_DQ3_502")
    MIO6 = Pin("A5", bidirectional, "PS_MIO6_500")
    MIO5 = Pin("A6", bidirectional, "PS_MIO5_500")
    MIO1 = Pin("A7", bidirectional, "PS_MIO1_500")
    MIO43 = Pin("A9", bidirectional, "PS_MIO43_501")
    MIO37 = Pin("A10", bidirectional, "PS_MIO37_501")
    MIO36 = Pin("A11", bidirectional, "PS_MIO36_501")
    MIO34 = Pin("A12", bidirectional, "PS_MIO34_501")
    MIO32 = Pin("A14", bidirectional, "PS_MIO32_501")
    MIO26 = Pin("A15", bidirectional, "PS_MIO26_501")
    MIO24 = Pin("A16", bidirectional, "PS_MIO24_501")
    MIO20 = Pin("A17", bidirectional, "PS_MIO20_501")
    MIO16 = Pin("A19", bidirectional, "PS_MIO16_501")
    B35_A20 = Pin("A20", bidirectional, "IO_L2N_T0_AD8N_35")
    DDR_B2 = Pin("B2", passive, "PS_DDR_DQS_N0_502")
    DDR_B3 = Pin("B3", passive, "PS_DDR_DQ1_502")
    DDR_B4 = Pin("B4", passive, "PS_DDR_DRST_B_502")
    MIO9 = Pin("B5", bidirectional, "PS_MIO9_500")
    MIO4 = Pin("B7", bidirectional, "PS_MIO4_500")
    MIO2 = Pin("B8", bidirectional, "PS_MIO2_500")
    MIO51 = Pin("B9", bidirectional, "PS_MIO51_501")
    MIO48 = Pin("B12", bidirectional, "PS_MIO48_501")
    MIO50 = Pin("B13", bidirectional, "PS_MIO50_501")
    MIO47 = Pin("B14", bidirectional, "PS_MIO47_501")
    MIO45 = Pin("B15", bidirectional, "PS_MIO45_501")
    MIO22 = Pin("B17", bidirectional, "PS_MIO22_501")
    MIO18 = Pin("B18", bidirectional, "PS_MIO18_501")
    B35_B19 = Pin("B19", bidirectional, "IO_L2P_T0_AD8P_35")
    B35_B20 = Pin("B20", bidirectional, "IO_L1N_T0_AD0N_35")
    DDR_C1 = Pin("C1", passive, "PS_DDR_DQ6_502")
    DDR_C2 = Pin("C2", passive, "PS_DDR_DQS_P0_502")
    DDR_C3 = Pin("C3", passive, "PS_DDR_DQ0_502")
    MIO14 = Pin("C5", bidirectional, "PS_MIO14_500")
    MIO11 = Pin("C6", bidirectional, "PS_MIO11_500")
    MIO15 = Pin("C8", bidirectional, "PS_MIO15_500")
    MIO52 = Pin("C10", bidirectional, "PS_MIO52_501")
    MIO53 = Pin("C11", bidirectional, "PS_MIO53_501")
    MIO49 = Pin("C12", bidirectional, "PS_MIO49_501")
    MIO29 = Pin("C13", bidirectional, "PS_MIO29_501")
    MIO30 = Pin("C15", bidirectional, "PS_MIO30_501")
    MIO28 = Pin("C16", bidirectional, "PS_MIO28_501")
    MIO41 = Pin("C17", bidirectional, "PS_MIO41_501")
    MIO39 = Pin("C18", bidirectional, "PS_MIO39_501")
    B35_C20 = Pin("C20", bidirectional, "IO_L1P_T0_AD0P_35")
    DDR_D1 = Pin("D1", passive, "PS_DDR_DQ5_502")
    DDR_D3 = Pin("D3", passive, "PS_DDR_DQ4_502")
    DDR_D4 = Pin("D4", passive, "PS_DDR_A13_502")
    MIO8 = Pin("D5", bidirectional, "PS_MIO8_500")
    MIO3 = Pin("D6", bidirectional, "PS_MIO3_500")
    MIO7 = Pin("D8", bidirectional, "PS_MIO7_500")
    MIO12 = Pin("D9", bidirectional, "PS_MIO12_500")
    MIO19 = Pin("D10", bidirectional, "PS_MIO19_501")
    MIO23 = Pin("D11", bidirectional, "PS_MIO23_501")
    MIO27 = Pin("D13", bidirectional, "PS_MIO27_501")
    MIO40 = Pin("D14", bidirectional, "PS_MIO40_501")
    MIO33 = Pin("D15", bidirectional, "PS_MIO33_501")
    MIO46 = Pin("D16", bidirectional, "PS_MIO46_501")
    B35_D18 = Pin("D18", bidirectional, "IO_L3N_T0_DQS_AD1N_35")
    B35_D19 = Pin("D19", bidirectional, "IO_L4P_T0_35")
    B35_D20 = Pin("D20", bidirectional, "IO_L4N_T0_35")
    DDR_E1 = Pin("E1", passive, "PS_DDR_DQ7_502")
    DDR_E2 = Pin("E2", passive, "PS_DDR_DQ8_502")
    DDR_E3 = Pin("E3", passive, "PS_DDR_DQ9_502")
    DDR_E4 = Pin("E4", passive, "PS_DDR_A12_502")
    MIO0 = Pin("E6", bidirectional, "PS_MIO0_500")
    MIO13 = Pin("E8", bidirectional, "PS_MIO13_500")
    MIO10 = Pin("E9", bidirectional, "PS_MIO10_500")
    MIO42 = Pin("E12", bidirectional, "PS_MIO42_501")
    MIO38 = Pin("E13", bidirectional, "PS_MIO38_501")
    MIO17 = Pin("E14", bidirectional, "PS_MIO17_501")
    MIO31 = Pin("E16", bidirectional, "PS_MIO31_501")
    B35_E17 = Pin("E17", bidirectional, "IO_L3P_T0_DQS_AD1P_35")
    B35_E18 = Pin("E18", bidirectional, "IO_L5P_T0_AD9P_35")
    B35_E19 = Pin("E19", bidirectional, "IO_L5N_T0_AD9N_35")
    DDR_F1 = Pin("F1", passive, "PS_DDR_DM1_502")
    DDR_F2 = Pin("F2", passive, "PS_DDR_DQS_N1_502")
    DDR_F4 = Pin("F4", passive, "PS_DDR_A14_502")
    DDR_F5 = Pin("F5", passive, "PS_DDR_A10_502")
    MIO35 = Pin("F12", bidirectional, "PS_MIO35_501")
    MIO44 = Pin("F13", bidirectional, "PS_MIO44_501")
    MIO21 = Pin("F14", bidirectional, "PS_MIO21_501")
    MIO25 = Pin("F15", bidirectional, "PS_MIO25_501")
    B35_F16 = Pin("F16", bidirectional, "IO_L6P_T0_35")
    B35_F17 = Pin("F17", bidirectional, "IO_L6N_T0_VREF_35")
    B35_F19 = Pin("F19", bidirectional, "IO_L15P_T2_DQS_AD12P_35")
    B35_F20 = Pin("F20", bidirectional, "IO_L15N_T2_DQS_AD12N_35")
    DDR_G2 = Pin("G2", passive, "PS_DDR_DQS_P1_502")
    DDR_G3 = Pin("G3", passive, "PS_DDR_DQ10_502")
    DDR_G4 = Pin("G4", passive, "PS_DDR_A11_502")
    B35_G14 = Pin("G14", bidirectional, "IO_0_35")
    B35_G15 = Pin("G15", bidirectional, "IO_L19N_T3_VREF_35")
    B35_G17 = Pin("G17", bidirectional, "IO_L16P_T2_35")
    B35_G18 = Pin("G18", bidirectional, "IO_L16N_T2_35")
    B35_G19 = Pin("G19", bidirectional, "IO_L18P_T2_AD13P_35")
    B35_G20 = Pin("G20", bidirectional, "IO_L18N_T2_AD13N_35")
    DDR_H1 = Pin("H1", passive, "PS_DDR_DQ14_502")
    DDR_H2 = Pin("H2", passive, "PS_DDR_DQ13_502")
    DDR_H3 = Pin("H3", passive, "PS_DDR_DQ11_502")
    B35_H15 = Pin("H15", bidirectional, "IO_L19P_T3_35")
    B35_H16 = Pin("H16", bidirectional, "IO_L13P_T2_MRCC_35")
    B35_H17 = Pin("H17", bidirectional, "IO_L13N_T2_MRCC_35")
    B35_H18 = Pin("H18", bidirectional, "IO_L14N_T2_AD4N_SRCC_35")
    B35_H20 = Pin("H20", bidirectional, "IO_L17N_T2_AD5N_35")
    DDR_J1 = Pin("J1", passive, "PS_DDR_DQ15_502")
    DDR_J3 = Pin("J3", passive, "PS_DDR_DQ12_502")
    DDR_J4 = Pin("J4", passive, "PS_DDR_A9_502")
    DDR_J5 = Pin("J5", passive, "PS_DDR_BA2_502")
    B35_J14 = Pin("J14", bidirectional, "IO_L20N_T3_AD6N_35")
    B35_J15 = Pin("J15", bidirectional, "IO_25_35")
    B35_J16 = Pin("J16", bidirectional, "IO_L24N_T3_AD15N_35")
    B35_J18 = Pin("J18", bidirectional, "IO_L14P_T2_AD4P_SRCC_35")
    B35_J19 = Pin("J19", bidirectional, "IO_L10N_T1_AD11N_35")
    B35_J20 = Pin("J20", bidirectional, "IO_L17P_T2_AD5P_35")
    DDR_K1 = Pin("K1", passive, "PS_DDR_A8_502")
    DDR_K2 = Pin("K2", passive, "PS_DDR_A1_502")
    DDR_K3 = Pin("K3", passive, "PS_DDR_A3_502")
    DDR_K4 = Pin("K4", passive, "PS_DDR_A7_502")
    B35_K14 = Pin("K14", bidirectional, "IO_L20P_T3_AD6P_35")
    B35_K16 = Pin("K16", bidirectional, "IO_L24P_T3_AD15P_35")
    B35_K17 = Pin("K17", bidirectional, "IO_L12P_T1_MRCC_35")
    B35_K18 = Pin("K18", bidirectional, "IO_L12N_T1_MRCC_35")
    B35_K19 = Pin("K19", bidirectional, "IO_L10P_T1_AD11P_35")
    DDR_L1 = Pin("L1", passive, "PS_DDR_A5_502")
    DDR_L2 = Pin("L2", passive, "PS_DDR_CKP_502")
    DDR_L4 = Pin("L4", passive, "PS_DDR_A6_502")
    DDR_L5 = Pin("L5", passive, "PS_DDR_BA0_502")
    B35_L14 = Pin("L14", bidirectional, "IO_L22P_T3_AD7P_35")
    B35_L15 = Pin("L15", bidirectional, "IO_L22N_T3_AD7N_35")
    B35_L16 = Pin("L16", bidirectional, "IO_L11P_T1_SRCC_35")
    B35_L17 = Pin("L17", bidirectional, "IO_L11N_T1_SRCC_35")
    B35_L19 = Pin("L19", bidirectional, "IO_L9P_T1_DQS_AD3P_35")
    B35_L20 = Pin("L20", bidirectional, "IO_L9N_T1_DQS_AD3N_35")
    DDR_M2 = Pin("M2", passive, "PS_DDR_CKN_502")
    DDR_M3 = Pin("M3", passive, "PS_DDR_A2_502")
    DDR_M4 = Pin("M4", passive, "PS_DDR_A4_502")
    DDR_M5 = Pin("M5", passive, "PS_DDR_WE_B_502")
    B35_M14 = Pin("M14", bidirectional, "IO_L23P_T3_35")
    B35_M15 = Pin("M15", bidirectional, "IO_L23N_T3_35")
    B35_M17 = Pin("M17", bidirectional, "IO_L8P_T1_AD10P_35")
    B35_M18 = Pin("M18", bidirectional, "IO_L8N_T1_AD10N_35")
    B35_M19 = Pin("M19", bidirectional, "IO_L7P_T1_AD2P_35")
    B35_M20 = Pin("M20", bidirectional, "IO_L7N_T1_AD2N_35")
    DDR_N1 = Pin("N1", passive, "PS_DDR_CS_B_502")
    DDR_N2 = Pin("N2", passive, "PS_DDR_A0_502")
    DDR_N3 = Pin("N3", passive, "PS_DDR_CKE_502")
    DDR_N5 = Pin("N5", passive, "PS_DDR_ODT_502")
    B35_N15 = Pin("N15", bidirectional, "IO_L21P_T3_DQS_AD14P_35")
    B35_N16 = Pin("N16", bidirectional, "IO_L21N_T3_DQS_AD14N_35")
    B34_N17 = Pin("N17", bidirectional, "IO_L23P_T3_34")
    B34_N18 = Pin("N18", bidirectional, "IO_L13P_T2_MRCC_34")
    B34_N20 = Pin("N20", bidirectional, "IO_L14P_T2_SRCC_34")
    DDR_P1 = Pin("P1", passive, "PS_DDR_DQ16_502")
    DDR_P3 = Pin("P3", passive, "PS_DDR_DQ17_502")
    DDR_P4 = Pin("P4", passive, "PS_DDR_RAS_B_502")
    DDR_P5 = Pin("P5", passive, "PS_DDR_CAS_B_502")
    B34_P14 = Pin("P14", bidirectional, "IO_L6P_T0_34")
    B34_P15 = Pin("P15", bidirectional, "IO_L24P_T3_34")
    B34_P16 = Pin("P16", bidirectional, "IO_L24N_T3_34")
    B34_P18 = Pin("P18", bidirectional, "IO_L23N_T3_34")
    B34_P19 = Pin("P19", bidirectional, "IO_L13N_T2_MRCC_34")
    B34_P20 = Pin("P20", bidirectional, "IO_L14N_T2_SRCC_34")
    DDR_R1 = Pin("R1", passive, "PS_DDR_DQ19_502")
    DDR_R2 = Pin("R2", passive, "PS_DDR_DQS_P2_502")
    DDR_R3 = Pin("R3", passive, "PS_DDR_DQ18_502")
    DDR_R4 = Pin("R4", passive, "PS_DDR_BA1_502")
    B34_R14 = Pin("R14", bidirectional, "IO_L6N_T0_VREF_34")
    B34_R16 = Pin("R16", bidirectional, "IO_L19P_T3_34")
    B34_R17 = Pin("R17", bidirectional, "IO_L19N_T3_VREF_34")
    B34_R18 = Pin("R18", bidirectional, "IO_L20N_T3_34")
    B34_R19 = Pin("R19", bidirectional, "IO_0_34")
    DDR_T1 = Pin("T1", passive, "PS_DDR_DM2_502")
    DDR_T2 = Pin("T2", passive, "PS_DDR_DQS_N2_502")
    DDR_T4 = Pin("T4", passive, "PS_DDR_DQ20_502")
    B13_T5 = Pin("T5", bidirectional, "IO_L19P_T3_13")
    B13_T9 = Pin("T9", bidirectional, "IO_L12P_T1_MRCC_13")
    B34_T10 = Pin("T10", bidirectional, "IO_L1N_T0_34")
    B34_T11 = Pin("T11", bidirectional, "IO_L1P_T0_34")
    B34_T12 = Pin("T12", bidirectional, "IO_L2P_T0_34")
    B34_T14 = Pin("T14", bidirectional, "IO_L5P_T0_34")
    B34_T15 = Pin("T15", bidirectional, "IO_L5N_T0_34")
    B34_T16 = Pin("T16", bidirectional, "IO_L9P_T1_DQS_34")
    B34_T17 = Pin("T17", bidirectional, "IO_L20P_T3_34")
    B34_T19 = Pin("T19", bidirectional, "IO_25_34")
    B34_T20 = Pin("T20", bidirectional, "IO_L15P_T2_DQS_34")
    DDR_U2 = Pin("U2", passive, "PS_DDR_DQ22_502")
    DDR_U3 = Pin("U3", passive, "PS_DDR_DQ23_502")
    DDR_U4 = Pin("U4", passive, "PS_DDR_DQ21_502")
    B13_U5 = Pin("U5", bidirectional, "IO_L19N_T3_VREF_13")
    B13_U7 = Pin("U7", bidirectional, "IO_L11P_T1_SRCC_13")
    B13_U8 = Pin("U8", bidirectional, "IO_L17N_T2_13")
    B13_U9 = Pin("U9", bidirectional, "IO_L17P_T2_13")
    B13_U10 = Pin("U10", bidirectional, "IO_L12N_T1_MRCC_13")
    B34_U12 = Pin("U12", bidirectional, "IO_L2N_T0_34")
    B34_U13 = Pin("U13", bidirectional, "IO_L3P_T0_DQS_PUDC_B_34")
    B34_U14 = Pin("U14", bidirectional, "IO_L11P_T1_SRCC_34")
    B34_U15 = Pin("U15", bidirectional, "IO_L11N_T1_SRCC_34")
    B34_U17 = Pin("U17", bidirectional, "IO_L9N_T1_DQS_34")
    B34_U18 = Pin("U18", bidirectional, "IO_L12P_T1_MRCC_34")
    B34_U19 = Pin("U19", bidirectional, "IO_L12N_T1_MRCC_34")
    B34_U20 = Pin("U20", bidirectional, "IO_L15N_T2_DQS_34")
    DDR_V1 = Pin("V1", passive, "PS_DDR_DQ24_502")
    DDR_V2 = Pin("V2", passive, "PS_DDR_DQ30_502")
    DDR_V3 = Pin("V3", passive, "PS_DDR_DQ31_502")
    B13_V5 = Pin("V5", bidirectional, "IO_L6N_T0_VREF_13")
    B13_V6 = Pin("V6", bidirectional, "IO_L22P_T3_13")
    B13_V7 = Pin("V7", bidirectional, "IO_L11N_T1_SRCC_13")
    B13_V8 = Pin("V8", bidirectional, "IO_L15P_T2_DQS_13")
    B13_V10 = Pin("V10", bidirectional, "IO_L21N_T3_DQS_13")
    B13_V11 = Pin("V11", bidirectional, "IO_L21P_T3_DQS_13")
    B34_V12 = Pin("V12", bidirectional, "IO_L4P_T0_34")
    B34_V13 = Pin("V13", bidirectional, "IO_L3N_T0_DQS_34")
    B34_V15 = Pin("V15", bidirectional, "IO_L10P_T1_34")
    B34_V16 = Pin("V16", bidirectional, "IO_L18P_T2_34")
    B34_V17 = Pin("V17", bidirectional, "IO_L21P_T3_DQS_34")
    B34_V18 = Pin("V18", bidirectional, "IO_L21N_T3_DQS_34")
    B34_V20 = Pin("V20", bidirectional, "IO_L16P_T2_34")
    DDR_W1 = Pin("W1", passive, "PS_DDR_DQ26_502")
    DDR_W3 = Pin("W3", passive, "PS_DDR_DQ29_502")
    DDR_W4 = Pin("W4", passive, "PS_DDR_DQS_N3_502")
    DDR_W5 = Pin("W5", passive, "PS_DDR_DQS_P3_502")
    B13_W6 = Pin("W6", bidirectional, "IO_L22N_T3_13")
    B13_W8 = Pin("W8", bidirectional, "IO_L15N_T2_DQS_13")
    B13_W9 = Pin("W9", bidirectional, "IO_L16N_T2_13")
    B13_W10 = Pin("W10", bidirectional, "IO_L16P_T2_13")
    B13_W11 = Pin("W11", bidirectional, "IO_L18P_T2_13")
    B34_W13 = Pin("W13", bidirectional, "IO_L4N_T0_34")
    B34_W14 = Pin("W14", bidirectional, "IO_L8P_T1_34")
    B34_W15 = Pin("W15", bidirectional, "IO_L10N_T1_34")
    B34_W16 = Pin("W16", bidirectional, "IO_L18N_T2_34")
    B34_W18 = Pin("W18", bidirectional, "IO_L22P_T3_34")
    B34_W19 = Pin("W19", bidirectional, "IO_L22N_T3_34")
    B34_W20 = Pin("W20", bidirectional, "IO_L16N_T2_34")
    DDR_Y1 = Pin("Y1", passive, "PS_DDR_DM3_502")
    DDR_Y2 = Pin("Y2", passive, "PS_DDR_DQ28_502")
    DDR_Y3 = Pin("Y3", passive, "PS_DDR_DQ25_502")
    DDR_Y4 = Pin("Y4", passive, "PS_DDR_DQ27_502")
    B13_Y6 = Pin("Y6", bidirectional, "IO_L13N_T2_MRCC_13")
    B13_Y7 = Pin("Y7", bidirectional, "IO_L13P_T2_MRCC_13")
    B13_Y8 = Pin("Y8", bidirectional, "IO_L14N_T2_SRCC_13")
    B13_Y9 = Pin("Y9", bidirectional, "IO_L14P_T2_SRCC_13")
    B13_Y11 = Pin("Y11", bidirectional, "IO_L18N_T2_13")
    B13_Y12 = Pin("Y12", bidirectional, "IO_L20P_T3_13")
    B13_Y13 = Pin("Y13", bidirectional, "IO_L20N_T3_13")
    B34_Y14 = Pin("Y14", bidirectional, "IO_L8N_T1_34")
    B34_Y16 = Pin("Y16", bidirectional, "IO_L7P_T1_34")
    B34_Y17 = Pin("Y17", bidirectional, "IO_L7N_T1_34")
    B34_Y18 = Pin("Y18", bidirectional, "IO_L17P_T2_34")
    B34_Y19 = Pin("Y19", bidirectional, "IO_L17N_T2_34")
    VCCO_DDR = Pin(
        ("A3", "D2", "E5", "G1", "H4", "L3", "P2", "R5", "U1", "V4"),
        power_in,
        "VCCO_DDR_502",
    )
    GND = Pin(
        (
            "A8",
            "A18",
            "B1",
            "B11",
            "C4",
            "C9",
            "C14",
            "D17",
            "E10",
            "E20",
            "F3",
            "F7",
            "G10",
            "G12",
            "G16",
            "H7",
            "H9",
            "H11",
            "H13",
            "H19",
            "J2",
            "J8",
            "J12",
            "K5",
            "K7",
            "K11",
            "K13",
            "K15",
            "L8",
            "L12",
            "L18",
            "M1",
            "M7",
            "M11",
            "M13",
            "N4",
            "N8",
            "N10",
            "N12",
            "N14",
            "P7",
            "P9",
            "P11",
            "P13",
            "P17",
            "R8",
            "R12",
            "R20",
            "T3",
            "T7",
            "T13",
            "U6",
            "U16",
            "V9",
            "V19",
            "W2",
            "W12",
            "Y5",
            "Y15",
        ),
        power_in,
        "GND",
    )
    VCCO_MIO1 = Pin(("A13", "B16", "D12", "E15"), power_in, "VCCO_MIO1_501")
    VCCO_MIO0 = Pin(("B6", "D7"), power_in, "VCCO_MIO0_500")
    PS_SRST_B = Pin("B10", input, "PS_SRST_B_501")
    PS_POR_B = Pin("C7", input, "PS_POR_B_500")
    VCCO_35 = Pin(("C19", "F18", "H14", "J17", "K20", "M16"), power_in, "VCCO_35")
    PS_CLK = Pin("E7", input, "PS_CLK_500")
    PS_MIO_VREF = Pin("E11", passive, "PS_MIO_VREF_501")
    TDO = Pin("F6", output, "TDO_0")
    VCCPAUX = Pin(("F8", "G9", "H8", "K8", "M8"), power_in, "VCCPAUX")
    TCK = Pin("F9", input, "TCK_0")
    RSVDGND = Pin("F10", power_in, "RSVDGND")
    VCCBATT = Pin("F11", power_in, "VCCBATT_0")
    PS_DDR_VRN = Pin("G5", passive, "PS_DDR_VRN_502")
    TDI = Pin("G6", input, "TDI_0")
    VCCPINT = Pin(("G7", "J7", "L7", "N7", "P8", "R7"), power_in, "VCCPINT")
    VCCPLL = Pin("G8", power_in, "VCCPLL")
    VCCBRAM = Pin(("G11", "H10"), power_in, "VCCBRAM")
    VCCINT = Pin(
        ("G13", "H12", "J13", "K12", "L13", "M12", "N13", "P12", "R13"),
        power_in,
        "VCCINT",
    )
    PS_DDR_VRP = Pin("H5", passive, "PS_DDR_VRP_502")
    PS_DDR_VREF0 = Pin("H6", passive, "PS_DDR_VREF0_502")
    TMS = Pin("J6", input, "TMS_0")
    VCCADC = Pin("J9", power_in, "VCCADC_0")
    GNDADC = Pin("J10", power_in, "GNDADC_0")
    VCCAUX = Pin(("J11", "L11", "N9", "N11", "P10", "R9"), power_in, "VCCAUX")
    VCCO_0 = Pin("K6", power_in, "VCCO_0")
    VP = Pin("K9", passive, "VP_0")
    VREFN = Pin("K10", passive, "VREFN_0")
    PROGRAM_B = Pin("L6", input, "PROGRAM_B_0")
    VREFP = Pin("L9", passive, "VREFP_0")
    VN = Pin("L10", passive, "VN_0")
    CFGBVS = Pin("M6", input, "CFGBVS_0")
    DXP = Pin("M9", passive, "DXP_0")
    DXN = Pin("M10", passive, "DXN_0")
    RSVDVCC3 = Pin("N6", power_in, "RSVDVCC3")
    VCCO_34 = Pin(("N19", "R15", "T18", "V14", "W17", "Y20"), power_in, "VCCO_34")
    PS_DDR_VREF1 = Pin("P6", passive, "PS_DDR_VREF1_502")
    RSVDVCC2 = Pin("R6", power_in, "RSVDVCC2")
    INIT_B = Pin("R10", passive, "INIT_B_0")
    DONE = Pin("R11", passive, "DONE_0")
    RSVDVCC1 = Pin("T6", power_in, "RSVDVCC1")
    VCCO_13 = Pin(("T8", "U11", "W7", "Y10"), power_in, "VCCO_13")
