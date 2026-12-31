from netlist_lang import (
    Mechanical,
    Part,
    Pin,
    Probe,
    TwoPin,
    Underside,
    annotate,
    description,
    passive,
)


@description("100nF")
class CAP_100N_0402(
    TwoPin, value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C113780"
):
    pass


@description("100uF")
class CAP_100U_1206(
    TwoPin, value="100uF", footprint="Capacitor_SMD:C_1206_3216Metric", lcsc="C15008"
):
    pass


@description("10nF")
class CAP_10N_0402(
    TwoPin, value="10nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C3834692"
):
    pass


@description("10nF C0G")
class CAP_10N_1206_C0G(
    TwoPin, value="10nF C0G", footprint="Capacitor_SMD:C_1206_3216Metric", lcsc="C97928"
):
    pass


@description("10uF")
class CAP_10U_0603(
    TwoPin, value="10uF", footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C77040"
):
    pass


@description("10uF")
class CAP_10U_0805(
    TwoPin, value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C281751"
):
    pass


@description("180pF C0G 1%")
class CAP_180P_0402_C0G(
    TwoPin,
    value="180pF C0G 1%",
    footprint="Capacitor_SMD:C_0402_1005Metric",
    lcsc="C106999",
):
    pass


@description("1nF C0G 5%")
class CAP_1N_0402_C0G(
    TwoPin,
    value="1nF C0G 5%",
    footprint="Capacitor_SMD:C_0402_1005Metric",
    lcsc="C71629",
):
    pass


@description("1.5nF C0G ±1%")
class CAP_1N5_0805_C0G(
    TwoPin,
    value="1.5nF C0G ±1%",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C541572",
):
    pass


@description("1.8nF C0G 2%")
class CAP_1N8_0402_C0G(
    TwoPin,
    value="1.8nF C0G 2%",
    footprint="Capacitor_SMD:C_0402_1005Metric",
    lcsc="C385028",
):
    pass


@description("1uF")
class CAP_1U_0402(
    TwoPin, value="1uF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C152819"
):
    pass


@description("1uF")
class CAP_1U_0603(
    TwoPin, value="1uF", footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C92753"
):
    pass


@description("240pF C0G")
class CAP_240P_0805_C0G(
    TwoPin,
    value="240pF C0G",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C520005",
):
    pass


@description("27pF C0G ±1%")
class CAP_27P_0603_C0G(
    TwoPin,
    value="27pF C0G ±1%",
    footprint="Capacitor_SMD:C_0603_1608Metric",
    lcsc="C519484",
):
    pass


@description("2.2nF C0G")
class CAP_2N2_0402_C0G(
    TwoPin,
    value="2.2nF C0G",
    footprint="Capacitor_SMD:C_0402_1005Metric",
    lcsc="C2167434",
):
    pass


@description("2.2nF C0G ±1%")
class CAP_2N2_0805_C0G(
    TwoPin,
    value="2.2nF C0G ±1%",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C2169606",
):
    pass


@description("360pF C0G")
class CAP_360P_0805_C0G(
    TwoPin,
    value="360pF C0G",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C77014",
):
    pass


@description("430pF C0G")
class CAP_430P_0805_C0G(
    TwoPin,
    value="430pF C0G",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C3899545",
):
    pass


@description("47pF C0G ±1%")
class CAP_47P_0603_C0G(
    TwoPin,
    value="47pF C0G ±1%",
    footprint="Capacitor_SMD:C_0603_1608Metric",
    lcsc="C519486",
):
    pass


@description("4.7uF 10V X5R 20% 0402, Samsung CL05A475MP5NRNC (STM32 VCAP)")
class CAP_4U7_0402(
    TwoPin, value="4.7uF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C93920"
):
    pass


@description("560pF C0G ±1%")
class CAP_560P_0805_C0G(
    TwoPin,
    value="560pF C0G ±1%",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C527188",
):
    pass


@description("680pF C0G 1%")
class CAP_680P_0402_C0G(
    TwoPin,
    value="680pF C0G 1%",
    footprint="Capacitor_SMD:C_0402_1005Metric",
    lcsc="C307451",
):
    pass


@description("910pF C0G")
class CAP_910P_0603_C0G(
    TwoPin,
    value="910pF C0G",
    footprint="Capacitor_SMD:C_0603_1608Metric",
    lcsc="C3037659",
):
    pass


@description("5-30pF trimmer")
class CAP_TRIM_5_30P_TZC3(
    TwoPin,
    value="5-30pF trimmer",
    footprint="Capacitor_SMD:C_Trimmer_Murata_TZC3",
    lcsc="C2988749",
    spice_value="18p",
):
    pass


@description("50-100R @100MHz")
class FB_100R_100M_0603(
    TwoPin,
    value="50-100R @100MHz",
    footprint="Inductor_SMD:L_0603_1608Metric",
    lcsc="C107332",
    pass_power=True,
):
    pass


@description("10uH")
class IND_10U_0603(
    TwoPin,
    value="10uH",
    footprint="Inductor_SMD:L_0603_1608Metric",
    pass_power=True,
    lcsc="C1035",
):
    pass


@description("10uH RF choke")
class IND_10U_1812(
    TwoPin,
    value="10uH RF choke",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C2928632",
    pass_power=True,
):
    pass


@description("10uH Isat>=2A DCR<=70mR")
class IND_10U_6x6(
    TwoPin,
    value="10uH Isat>=2A DCR<=70mR",
    footprint="Inductor_SMD:L_6.3x6.3_H3",
    pass_power=True,
):
    pass


@description("150nH")
class IND_150N_1812(
    TwoPin,
    value="150nH",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C49241325",
    pass_power=True,
):
    pass


@description("220nH")
class IND_220N_1812(
    TwoPin,
    value="220nH",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C52259870",
    pass_power=True,
):
    pass


@description("270nH")
class IND_270N_1812(
    TwoPin,
    value="270nH",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C52259871",
    pass_power=True,
):
    pass


@description("2.2uH >=1A <=50mR")
class IND_2U2_0603(
    TwoPin,
    value="2.2uH >=1A <=50mR",
    footprint="Inductor_SMD:L_0603_1608Metric",
    lcsc="C394950",
    pass_power=True,
):
    pass


@description("68nH")
class IND_68N_1812(
    TwoPin,
    value="68nH",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C22416540",
    pass_power=True,
):
    pass


@description("82nH")
class IND_82N_1812(
    TwoPin,
    value="82nH",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C19191668",
    pass_power=True,
):
    pass


@description("M3")
class MH_M3(
    Mechanical, value="M3", footprint="MountingHole:MountingHole_3.2mm_M3", dnp=True
):
    pass


@description("M3 GND")
class MH_M3_GND(
    Probe,
    value="M3 GND",
    footprint="MountingHole:MountingHole_3.2mm_M3_ISO14580_Pad",
    dnp=True,
):
    pass


@description("TOUCH")
class PAD_CAPTOUCH_11X9_5(
    Probe, value="TOUCH", footprint="Custom:CapTouch_Pad_11x9.5mm", probe=True, dnp=True
):
    pass


@description("0R")
class RES_0R_0402(
    TwoPin,
    value="0R",
    footprint="Resistor_SMD:R_0402_1005Metric",
    lcsc="C17168",
    pass_power=True,
):
    pass


@description("50mΩ 1%")
class RES_0R05_2512(
    TwoPin, value="50mΩ 1%", footprint="Resistor_SMD:R_2512_6332Metric", lcsc="C174175"
):
    pass


@description("100k")
class RES_100K_0402(
    TwoPin, value="100k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C191123"
):
    pass


@description("100R 1%")
class RES_100R_0402(
    TwoPin,
    value="100R 1%",
    footprint="Resistor_SMD:R_0402_1005Metric",
    lcsc="C144807",
    pass_power=True,
):
    pass


@description("10k")
class RES_10K_0402(
    TwoPin, value="10k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C172046"
):
    pass


@description("10R")
class RES_10R_0402(
    TwoPin, value="10R", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25077"
):
    pass


@description("11.3k 1%")
class RES_11K3_0402(
    TwoPin,
    value="11.3k 1%",
    footprint="Resistor_SMD:R_0402_1005Metric",
    lcsc="C2693081",
):
    pass


@description("18.2k 1%")
class RES_18K2_0402(
    TwoPin,
    value="18.2k 1%",
    footprint="Resistor_SMD:R_0402_1005Metric",
    lcsc="C2998079",
):
    pass


@description("1k")
class RES_1K_0402(
    TwoPin, value="1k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C11702"
):
    pass


@description("1M")
class RES_1M_0402(
    TwoPin, value="1M", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25725"
):
    pass


@description("24k")
class RES_24K_0603(
    TwoPin, value="24k", footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23352"
):
    pass


@description("23.2k 1%")
class RES_23K2_0402(
    TwoPin,
    value="23.2k 1%",
    footprint="Resistor_SMD:R_0402_1005Metric",
    lcsc="C416499",
):
    pass


@description("2.2k")
class RES_2K2_0402(
    TwoPin, value="2.2k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25879"
):
    pass


@description("301R 1%")
class RES_301R_0402(
    TwoPin, value="301R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C477711"
):
    pass


@description("383k 1%")
class RES_383K_0402(
    TwoPin, value="383k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C45993"
):
    pass


@description("4.7k")
class RES_4K7_0402(
    TwoPin, value="4.7k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25900"
):
    pass


@description("4.7R")
class RES_4R7_0603(
    TwoPin,
    value="4.7R",
    footprint="Resistor_SMD:R_0603_1608Metric",
    lcsc="C23164",
    pass_power=True,
):
    pass


@description("50k 1%")
class RES_50K_0402(
    TwoPin, value="50k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C166559"
):
    pass


@description("510R")
class RES_510R_0402(
    TwoPin, value="510R", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25123"
):
    pass


@description("5.1k")
class RES_5K1_0402(
    TwoPin, value="5.1k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25905"
):
    pass


@description("64.9k 1%")
class RES_64K9_0402(
    TwoPin, value="64.9k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C416566"
):
    pass


@description("680R")
class RES_680R_0603(
    TwoPin, value="680R", footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23228"
):
    pass


@description("9.53k 1%")
class RES_9K53_0402(
    TwoPin, value="9.53k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C966714"
):
    pass


@description("Speaker 32Ω")
class SPK_32R_15X6(
    TwoPin,
    value="Speaker 32Ω",
    footprint="Custom:Speaker_SMD_15x6mm_HDR-150632RA-13P",
    lcsc="C22375255",
):
    pass


@description("TP")
class TP_INLINE_0_9X1_1(
    Probe, value="TP", footprint="Custom:TestPoint_Inline_0.9x1.1mm", probe=True
):
    pass


@description("TP")
class TP_PAD_D1_5(
    Probe, value="TP", footprint="TestPoint:TestPoint_Pad_D1.5mm", probe=True
):
    pass


@description("0R jumper across a cell element of the unified LPF")
class JUMPER_0R_1812(
    TwoPin,
    value="0R jumper",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C2907555",
):
    pass


@description("34.8k 0.5%")
class RES_34K8_0402(
    TwoPin,
    value="34.8k 0.5%",
    footprint="Resistor_SMD:R_0402_1005Metric",
    lcsc="C187967",
):
    pass


@description("28.7k 0.5%")
class RES_28K7_0402(
    TwoPin,
    value="28.7k 0.5%",
    footprint="Resistor_SMD:R_0402_1005Metric",
    lcsc="C407736",
):
    pass


@description("1.2R 1%")
class RES_1R2_0603(
    TwoPin, value="1.2R 1%", footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C170507"
):
    pass


@description("100R 1W")
class RES_100R_2512(
    TwoPin, value="100R 1W", footprint="Resistor_SMD:R_2512_6332Metric", lcsc="C35218"
):
    pass


@description("47uF 25V X5R")
class CAP_47U_1206(
    TwoPin,
    value="47uF 25V X5R",
    footprint="Capacitor_SMD:C_1206_3216Metric",
    lcsc="C76659",
):
    pass


@description("1uH Isat 3.2A DCR 65mR")
class IND_1U_4012(
    TwoPin,
    value="1uH Isat 3.2A DCR 65mR",
    footprint="Inductor_SMD:L_Changjiang_FNR4012S",
    lcsc="C167773",
):
    pass


@description("2.2uH Isat 2.3A DCR 104mR")
class IND_2U2_4012(
    TwoPin,
    value="2.2uH Isat 2.3A DCR 104mR",
    footprint="Inductor_SMD:L_Changjiang_FNR4012S",
    lcsc="C167776",
):
    pass


@description("4.7pF C0G ±0.1pF")
class CAP_4P7_0805_C0G(
    TwoPin,
    value="4.7pF C0G ±0.1pF",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C519993",
):
    pass


@description("36pF C0G ±1%")
class CAP_36P_0603_C0G(
    TwoPin,
    value="36pF C0G ±1%",
    footprint="Capacitor_SMD:C_0603_1608Metric",
    lcsc="C519492",
):
    pass


@description("47pF C0G 100V ±2%")
class CAP_47P_0805_C0G(
    TwoPin,
    value="47pF C0G 100V ±2%",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C126532",
):
    pass


@description("180pF C0G 100V")
class CAP_180P_0805_C0G(
    TwoPin,
    value="180pF C0G 100V",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C696847",
):
    pass


@description("220pF C0G ±1%")
class CAP_220P_0805_C0G(
    TwoPin,
    value="220pF C0G ±1%",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C541563",
):
    pass


@description("300pF C0G ±1%")
class CAP_300P_0805_C0G(
    TwoPin,
    value="300pF C0G ±1%",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C541567",
):
    pass


@description("510pF C0G")
class CAP_510P_0805_C0G(
    TwoPin,
    value="510pF C0G",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C60133",
):
    pass


@description("820pF C0G ±2%")
class CAP_820P_0805_C0G(
    TwoPin,
    value="820pF C0G ±2%",
    footprint="Capacitor_SMD:C_0805_2012Metric",
    lcsc="C309484",
):
    pass


@description("100nH")
class IND_100N_1812(
    TwoPin,
    value="100nH",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C52259866",
    pass_power=True,
):
    pass


@description("120nH ±2%")
class IND_120N_1812(
    TwoPin,
    value="120nH ±2%",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C20417022",
    pass_power=True,
):
    pass


@description("330nH")
class IND_330N_1812(
    TwoPin,
    value="330nH",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C52259872",
    pass_power=True,
):
    pass


@description("390nH")
class IND_390N_1812(
    TwoPin,
    value="390nH",
    footprint="Inductor_SMD:L_1812_4532Metric",
    lcsc="C52259873",
    pass_power=True,
):
    pass


@description("2k 1%")
class RES_2K_0402(
    TwoPin, value="2k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C4109"
):
    pass


@description("2.7k 1%")
class RES_2K7_0402(
    TwoPin, value="2.7k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C2936656"
):
    pass


@description("47k")
class RES_47K_0402(
    TwoPin, value="47k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25792"
):
    pass


@description("5.5-30pF trimmer")
class CAP_TRIM_5_30P_JZ300(
    TwoPin,
    value="5.5-30pF trimmer",
    footprint="Capacitor_SMD:C_Trimmer_Voltronics_JZ",
    lcsc="C14442",
    spice_value="18p",
):
    pass


class RES_22R_0402(
    TwoPin,
    value="22R 1%",
    footprint="Resistor_SMD:R_0402_1005Metric",
    lcsc="C25092",
    pass_power=True,
):
    pass


@description("600R @100MHz 1.3A")
class FB_600R_100M_0603(
    TwoPin,
    value="600R @100MHz",
    footprint="Inductor_SMD:L_0603_1608Metric",
    lcsc="C85833",
    pass_power=True,
):
    pass


@description("100uF")
class CAP_100U_0805(
    TwoPin, value="100uF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C141660"
):
    pass


@description("0.5pF")
class CAP_0P5_0402_C0G(
    TwoPin, value="0.5pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1544"
):
    pass


@description("100pF")
class CAP_100P_0402_C0G(
    TwoPin, value="100pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C7393839"
):
    pass


@description("10pF")
class CAP_10P_0402_C0G(
    TwoPin, value="10pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1545"
):
    pass


@description("12pF")
class CAP_12P_0402_C0G(
    TwoPin, value="12pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1547"
):
    pass


@description("15pF")
class CAP_15P_0402_C0G(
    TwoPin, value="15pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1548"
):
    pass


@description("18pF")
class CAP_18P_0402_C0G(
    TwoPin, value="18pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C575438"
):
    pass


@description("1nF")
class CAP_1N_0402(
    TwoPin, value="1nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C7472961"
):
    pass


@description("1.2pF")
class CAP_1P2_0402_C0G(
    TwoPin, value="1.2pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1551"
):
    pass


@description("22nF")
class CAP_22N_0402(
    TwoPin, value="22nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1532"
):
    pass


@description("22pF")
class CAP_22P_0402_C0G(
    TwoPin, value="22pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1555"
):
    pass


@description("22uF")
class CAP_22U_0805(
    TwoPin, value="22uF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C45783"
):
    pass


@description("27pF")
class CAP_27P_0402_C0G(
    TwoPin, value="27pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1557"
):
    pass


@description("2.2pF")
class CAP_2P2_0402_C0G(
    TwoPin, value="2.2pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1559"
):
    pass


@description("2.2uF")
class CAP_2U2_0402(
    TwoPin, value="2.2uF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C141382"
):
    pass


@description("33pF")
class CAP_33P_0402_C0G(
    TwoPin, value="33pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1562"
):
    pass


@description("39pF")
class CAP_39P_0402_C0G(
    TwoPin, value="39pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1563"
):
    pass


@description("3.3pF")
class CAP_3P3_0402_C0G(
    TwoPin, value="3.3pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1565"
):
    pass


@description("3.9pF")
class CAP_3P9_0402_C0G(
    TwoPin, value="3.9pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1566"
):
    pass


@description("470pF C0G")
class CAP_470P_0402_C0G(
    TwoPin,
    value="470pF C0G",
    footprint="Capacitor_SMD:C_0402_1005Metric",
    lcsc="C513551",
):
    pass


@description("390pF 1% C0G")
class CAP_390P_0402_C0G(
    TwoPin,
    value="390pF 1% C0G",
    footprint="Capacitor_SMD:C_0402_1005Metric",
    lcsc="C541474",
):
    pass


@description("4.7nF")
class CAP_4N7_0402(
    TwoPin, value="4.7nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1538"
):
    pass


@description("4.7pF")
class CAP_4P7_0402_C0G(
    TwoPin, value="4.7pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C281750"
):
    pass


@description("51pF")
class CAP_51P_0402_C0G(
    TwoPin, value="51pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C126538"
):
    pass


@description("5.6pF")
class CAP_5P6_0402_C0G(
    TwoPin, value="5.6pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1574"
):
    pass


@description("5pF")
class CAP_5P_0402_C0G(
    TwoPin, value="5pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1573"
):
    pass


@description("6.8pF")
class CAP_6P8_0402_C0G(
    TwoPin, value="6.8pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1576"
):
    pass


@description("8.2pF")
class CAP_8P2_0402_C0G(
    TwoPin, value="8.2pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1579"
):
    pass


@description("8pF")
class CAP_8P_0402_C0G(
    TwoPin, value="8pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1578"
):
    pass


@description("9pF")
class CAP_9P_0402_C0G(
    TwoPin, value="9pF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1580"
):
    pass


@description("5V 0.05pF bidirectional")
@annotate("BPESD0402-05ST")
class D_ESD_0402(
    TwoPin,
    value="5V 0.05pF bidirectional",
    footprint="Diode_SMD:D_0402_1005Metric",
    lcsc="C316059",
):
    pass


@description("10nH")
@annotate("LQW15AN10NG00D")
class IND_10N_0402(
    TwoPin,
    value="10nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C90642",
    pass_power=True,
):
    pass


@description("13nH")
@annotate("LQW15AN13NG00D")
class IND_13N_0402(
    TwoPin,
    value="13nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C341684",
    pass_power=True,
):
    pass


@description("150nH")
@annotate("LQW18ANR15G00D")
class IND_150N_0603(
    TwoPin,
    value="150nH",
    footprint="Inductor_SMD:L_0603_1608Metric",
    lcsc="C113131",
    pass_power=True,
):
    pass


@description("1.2uH")
@annotate("FHW0805UF1R2JST")
class IND_1U2_0805(
    TwoPin,
    value="1.2uH",
    footprint="Inductor_SMD:L_0805_2012Metric",
    lcsc="C304276",
    pass_power=True,
):
    pass


@description("20nH")
@annotate("LQW15AN20NG00D")
class IND_20N_0402(
    TwoPin,
    value="20nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C167469",
    pass_power=True,
):
    pass


@description("220nH")
@annotate("LQW18ANR22G00D")
class IND_220N_0603(
    TwoPin,
    value="220nH",
    footprint="Inductor_SMD:L_0603_1608Metric",
    lcsc="C86139",
    pass_power=True,
):
    pass


@description("24nH")
@annotate("LQW15AN24NG00D")
class IND_24N_0402(
    TwoPin,
    value="24nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C167472",
    pass_power=True,
):
    pass


@description("27nH")
@annotate("LQW15AN27NG00D")
class IND_27N_0402(
    TwoPin,
    value="27nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C98057",
    pass_power=True,
):
    pass


@description("2.7nH")
@annotate("LQW15AN2N7B00D")
class IND_2N7_0402(
    TwoPin,
    value="2.7nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C91239",
    pass_power=True,
):
    pass


@description("2.2uH")
@annotate("FXL0420-2R2-M")
class IND_2U2_4X4(
    TwoPin,
    value="2.2uH",
    footprint="Inductor_SMD:L_Changjiang_FXL0420",
    lcsc="C167206",
    pass_power=True,
):
    pass


@description("2.7uH")
@annotate("FHW0805UF2R7JST")
class IND_2U7_0805(
    TwoPin,
    value="2.7uH",
    footprint="Inductor_SMD:L_0805_2012Metric",
    lcsc="C304277",
    pass_power=True,
):
    pass


@description("33nH")
@annotate("LQW15AN33NG00D")
class IND_33N_0402(
    TwoPin,
    value="33nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C113114",
    pass_power=True,
):
    pass


@description("560nH")
@annotate("FHW0805UFR56JST")
class IND_560N_0805(
    TwoPin,
    value="560nH",
    footprint="Inductor_SMD:L_0805_2012Metric",
    lcsc="C304279",
    pass_power=True,
):
    pass


@description("5.1nH")
@annotate("LQW15AN5N1C00D")
class IND_5N1_0402(
    TwoPin,
    value="5.1nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C113117",
    pass_power=True,
):
    pass


@description("68nH")
@annotate("LQW15AN68NG00D")
class IND_68N_0402(
    TwoPin,
    value="68nH",
    footprint="Inductor_SMD:L_0402_1005Metric",
    lcsc="C108965",
    pass_power=True,
):
    pass


@description("6.8uH")
@annotate("FHW0805UF6R8JST")
class IND_6U8_0805(
    TwoPin,
    value="6.8uH",
    footprint="Inductor_SMD:L_0805_2012Metric",
    lcsc="C393993",
    pass_power=True,
):
    pass


@description("6.8uH")
@annotate("FXL0420-6R8-M")
class IND_6U8_4X4(
    TwoPin,
    value="6.8uH",
    footprint="Inductor_SMD:L_Changjiang_FXL0420",
    lcsc="C177241",
    pass_power=True,
):
    pass


@description("0R, fit when the block is left out")
class RES_0R_0402_DNP(
    TwoPin,
    value="0R, fit when the block is left out",
    footprint="Resistor_SMD:R_0402_1005Metric",
    dnp=True,
):
    pass


@description("120R 1%")
class RES_120R_0402(
    TwoPin, value="120R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25079"
):
    pass


@description("12k 1%")
class RES_12K_0402(
    TwoPin, value="12k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25752"
):
    pass


@description("18R 1%")
class RES_18R_0402(
    TwoPin, value="18R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C453634"
):
    pass


@description("1.5k 1%")
class RES_1K5_0402(
    TwoPin, value="1.5k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25867"
):
    pass


@description("200R 1%")
class RES_200R_0402(
    TwoPin, value="200R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25087"
):
    pass


@description("220R 1%")
class RES_220R_0402(
    TwoPin, value="220R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25091"
):
    pass


@description("22k 1%")
class RES_22K_0402(
    TwoPin, value="22k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25768"
):
    pass


@description("33R 1%")
class RES_33R_0402(
    TwoPin, value="33R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25105"
):
    pass


@description("49.9R 1%")
class RES_49R9_0402(
    TwoPin, value="49.9R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25120"
):
    pass


@description("511R 1%")
class RES_511R_0402(
    TwoPin, value="511R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25124"
):
    pass


@description("680R 1%")
class RES_680R_0402(
    TwoPin, value="680R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C137948"
):
    pass


@description("6.8k 1%")
class RES_6K8_0402(
    TwoPin, value="6.8k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25917"
):
    pass


@description("75R 1%")
class RES_75R_0402(
    TwoPin, value="75R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25133"
):
    pass


@description("Common-mode choke 90R @100MHz, 3A")
@annotate("ACM7060-701-2PL-TL01")
class CMC_90R_3A(
    Part,
    value="ACM7060-701-2PL-TL01",
    footprint="Inductor_SMD:L_CommonModeChoke_TDK_ACM7060",
    lcsc="C78246",
    pass_power=True,
    underside=Underside.OPEN,
):
    P1 = Pin(1, passive)
    P2 = Pin(2, passive)
    P3 = Pin(3, passive)
    P4 = Pin(4, passive)


@description("Common-mode choke 700R @100MHz, 4A, for VBUS and GND")
class CMC_700R_4A(
    Part,
    value="SRF7035A-701Y",
    footprint="Custom:CMC_Bourns_SRF7035A",
    pass_power=True,
    underside=Underside.OPEN,
):
    P1 = Pin(1, passive)
    P2 = Pin(2, passive)
    P3 = Pin(3, passive)
    P4 = Pin(4, passive)


@description("13.3k 1%")
class RES_13K3_0402(
    TwoPin, value="13.3k 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25754"
):
    pass


@description("33.2R 1% 50-Ohm 4-way star combiner resistor")
class RES_33R2_0402(
    TwoPin, value="33.2R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C226999"
):
    pass


@description("24.9R 1%")
class RES_24R9_0402(
    TwoPin, value="24.9R 1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C138025"
):
    pass


@description("55nH LQW18CN55N")
class IND_55N_0603_CN(TwoPin, value="55nH", footprint="Inductor_SMD:L_0603_1608Metric"):
    pass


@description("120nH LQW18CNR12")
class IND_120N_0603_CN(
    TwoPin, value="120nH", footprint="Inductor_SMD:L_0603_1608Metric", lcsc="C1858007"
):
    pass


@description("160nH LQW18CNR16")
class IND_160N_0603_CN(
    TwoPin, value="160nH", footprint="Inductor_SMD:L_0603_1608Metric", lcsc="C1857968"
):
    pass


@description("270nH LQW18CNR27")
class IND_270N_0603_CN(
    TwoPin, value="270nH", footprint="Inductor_SMD:L_0603_1608Metric", lcsc="C883487"
):
    pass


@description("390nH LQW18CNR39")
class IND_390N_0603_CN(
    TwoPin, value="390nH", footprint="Inductor_SMD:L_0603_1608Metric", lcsc="C603115"
):
    pass


@description("650nH LQW18CNR65")
class IND_650N_0603_CN(
    TwoPin, value="650nH", footprint="Inductor_SMD:L_0603_1608Metric"
):
    pass


@description("1.0uH LQW21HN1R0J00")
class IND_1U0_0805_HN(
    TwoPin, value="1.0uH", footprint="Inductor_SMD:L_0805_2012Metric"
):
    pass


@description("220pF C0G")
class CAP_220P_0402_C0G(
    TwoPin,
    value="220pF C0G 5%",
    footprint="Capacitor_SMD:C_0402_1005Metric",
    lcsc="C71693",
):
    pass
