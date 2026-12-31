from netlist_lang import Chain, Domain, Junction, Macro, Port, description
from parts.ic_pcm1808pwr import IC_PCM1808PWR
from parts.passives import CAP_10U_0603, CAP_100N_0402, RES_33R_0402
from parts.supplies import global_

__doc__ = (
    "PCM1808PWR 24-bit stereo I2S ADC slice on AUX5 (5V VCC) and ANALOG (3.0V VDD)."
)
VINL = Port("left / I analog input (from rx.OUT_I)")
VINR = Port("right / Q analog input (from rx.OUT_Q)")
SCKI = Port("system clock from FPGA")
BCK = Port("bit clock from FPGA")
LRCK = Port("word clock from FPGA")
DOUT = Port("I2S serial data to FPGA")
vinl_ac = Junction("AC-coupled VINL at PCM1808 2.5V bias")
vinr_ac = Junction("AC-coupled VINR at PCM1808 2.5V bias")
adc_vref = Junction("VREF decoupling")
scki_d = Junction("damped SCKI")
bck_d = Junction("damped BCK")
lrck_d = Junction("damped LRCK")
C_AC_L = CAP_10U_0603("VINL DC block")
C_AC_R = CAP_10U_0603("VINR DC block")
C_AV1 = CAP_10U_0603("AUX5 VCC bulk")
C_AV2 = CAP_100N_0402("AUX5 VCC decoupling")
C_DV = CAP_100N_0402("ANALOG VDD decoupling")
C_VR1 = CAP_10U_0603("VREF bulk")
C_VR2 = CAP_100N_0402("VREF decoupling")
R_SCKI = RES_33R_0402("SCKI damping")
R_BCK = RES_33R_0402("BCK damping")
R_LRCK = RES_33R_0402("LRCK damping")


@description("PCM1808PWR stereo 24-bit I2S ADC")
class U1(IC_PCM1808PWR):
    VREF = adc_vref
    AGND = global_.GND
    VCC = global_.AUX5
    VDD = global_.ANALOG
    DGND = global_.GND
    SCKI = scki_d
    LRCK = lrck_d
    BCK = bck_d
    DOUT = DOUT
    MD0 = global_.GND
    MD1 = global_.GND
    FMT = global_.GND
    VINL = vinl_ac
    VINR = vinr_ac


c_acl = Chain("VINL AC coupling", VINL - C_AC_L - vinl_ac)
c_acr = Chain("VINR AC coupling", VINR - C_AC_R - vinr_ac)
c_av1 = Chain("AUX5 VCC bulk", global_.AUX5 - C_AV1 - global_.GND)
c_av2 = Chain("AUX5 VCC decoupling", global_.AUX5 - C_AV2 - global_.GND)
c_dv = Chain("ANALOG VDD decoupling", global_.ANALOG - C_DV - global_.GND)
c_vr1 = Chain("VREF bulk", adc_vref - C_VR1 - global_.GND)
c_vr2 = Chain("VREF decoupling", adc_vref - C_VR2 - global_.GND)
c_scki = Chain("SCKI damping", SCKI - R_SCKI - scki_d)
c_bck = Chain("BCK damping", BCK - R_BCK - bck_d)
c_lrck = Chain("LRCK damping", LRCK - R_LRCK - lrck_d)
adc_grp = Macro(
    U1,
    C_AC_L,
    C_AC_R,
    C_AV1,
    C_AV2,
    C_DV,
    C_VR1,
    C_VR2,
    R_SCKI,
    R_BCK,
    R_LRCK,
    domain=Domain.AUDIO,
    emit=(Domain.DIGITAL,),
    susceptible=(Domain.SWITCHING, Domain.HF),
    cluster="RX_ANA",
)
