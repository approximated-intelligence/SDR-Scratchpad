from netlist_lang import Chain, Domain, Macro, Port, Rule, description
from parts.led_green_0603 import LED_GREEN_0603
from parts.led_red_0603 import LED_RED_0603
from parts.passives import RES_1K_0402
from parts.supplies import global_

__doc__ = "Power, processor and logic status LEDs."
HOST = Port("processor LED, high = on")
FPGA1 = Port("logic LED, high = on")
FPGA2 = Port("logic LED, high = on")
R1 = RES_1K_0402("V3V3 - R1 1k - D1.A")
R2 = RES_1K_0402("HOST - R2 1k - D2.A")
R3 = RES_1K_0402("FPGA1 - R3 1k - D3.A")
R4 = RES_1K_0402("FPGA2 - R4 1k - D4.A")


@description("green LED 0603")
class D1(LED_GREEN_0603):
    K = global_.GND


@description("green LED 0603")
class D2(LED_GREEN_0603):
    K = global_.GND


@description("red LED 0603")
class D3(LED_RED_0603):
    K = global_.GND


@description("green LED 0603")
class D4(LED_GREEN_0603):
    K = global_.GND


v3v3_r1_1k_d1_a = Chain("V3V3 - R1 1k - D1.A", global_.V3V3 - R1 - D1.A)
host_r2_1k_d2_a = Chain("HOST - R2 1k - D2.A", HOST - R2 - D2.A)
fpga1_r3_1k_d3_a = Chain("FPGA1 - R3 1k - D3.A", FPGA1 - R3 - D3.A)
fpga2_r4_1k_d4_a = Chain("FPGA2 - R4 1k - D4.A", FPGA2 - R4 - D4.A)
led_grp = Macro(
    R1, R2, R3, R4, D1, D2, D3, D4, domain=Domain.DIGITAL, cluster="Digital"
)
place_top = Rule(applies_to=(R1, R2, R3, R4, D1, D2, D3, D4), side="top")
