from netlist_lang import Chain, Junction, Port, description
from parts.d_bat54 import D_BAT54
from parts.passives import (
    CAP_1N8_0402_C0G,
    CAP_1N_0402_C0G,
    CAP_680P_0402_C0G,
    RES_11K3_0402,
    RES_100R_0402,
    TP_PAD_D1_5,
)
from parts.supplies import global_

__doc__ = "Unity-gain Sallen-Key anti-alias filter (buffer in the parent) with ADC kick-back RC and clamp"
SK_OUT = Port("Sallen-Key buffer output: C1 feedback, and R3 to the ADC")
IN = Port("difference amp output")
VREF = Port("mid-rail reference")
OUT = Port("filtered baseband, to the ADC pin")
n1 = Junction("first RC node, its cap feeds back from the buffer output")
n2 = Port("second RC node, to the buffer + input; its cap goes to VREF")
R1 = RES_11K3_0402("first pole resistor")
R2 = RES_11K3_0402("second pole resistor")
R3 = RES_100R_0402("ADC kick-back resistor")
C1 = CAP_1N8_0402_C0G("Sallen-Key feedback cap, from the buffer output")
C2 = CAP_680P_0402_C0G("second pole cap to VREF")
C3 = CAP_1N_0402_C0G("ADC kick-back cap")
TP1 = TP_PAD_D1_5("baseband probe")


@description("clamps the ADC pin to ANALOG")
class D1(D_BAT54):
    A1 = OUT
    K = global_.ANALOG
    A2 = global_.NC


signal = Chain("input through both poles to the buffer", IN - R1 - n1 - R2 - n2)
buffered = Chain("buffer output through R3 to the ADC", SK_OUT - R3 - OUT)
pole1_cap = Chain("Sallen-Key feedback cap", n1 - C1 - SK_OUT)
pole2_cap = Chain("second pole cap", n2 - C2 - VREF)
adc_cap = Chain("ADC kick-back cap", OUT - C3 - global_.GND)
probe = Chain("baseband probe", OUT - TP1.P1)
