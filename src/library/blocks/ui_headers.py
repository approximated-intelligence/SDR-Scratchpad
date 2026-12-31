from netlist_lang import Chain, Junction, Port, Rule, description
from parts.conn_hdr_1x03_2_54 import CONN_HDR_1X03_2_54
from parts.conn_hdr_1x04_2_54 import CONN_HDR_1X04_2_54
from parts.conn_hdr_1x06_2_54 import CONN_HDR_1X06_2_54
from parts.passives import (
    CAP_1N_0402_C0G,
    CAP_10U_0603,
    FB_600R_100M_0603,
    RES_10K_0402,
    RES_100R_0402,
)
from parts.supplies import global_

__doc__ = "Off-board UI: debug UART, encoder/buttons, OLED."
UART_RX = Port("debug UART RX, into the MCU")
UART_TX = Port("debug UART TX, from the MCU")
ENC_A = Port("encoder A")
ENC_B = Port("encoder B")
ENC_SW = Port("encoder push switch")
PTT = Port("PTT button, to the MCU")
PTT_IN = Port("PTT contact from the off-board audio header, into R1")
OLED_SDA = Port("OLED I2C data")
OLED_SCL = Port("OLED I2C clock")


@description("Debug UART 1x3 2.54mm header")
class J1(CONN_HDR_1X03_2_54):
    Pin_1 = UART_RX.silkscreen("RX")
    Pin_2 = UART_TX.silkscreen("TX")
    Pin_3 = global_.GND.silkscreen("GND")


@description("Encoder header, KY-040 order")
class J2(CONN_HDR_1X06_2_54):
    Pin_1 = ENC_A.silkscreen("A")
    Pin_2 = ENC_B.silkscreen("B")
    Pin_3 = ENC_SW.silkscreen("SW")
    Pin_4 = global_.RAIL.silkscreen("3V1")
    Pin_5 = global_.GND.silkscreen("GND")
    Pin_6 = global_.NC


R1 = RES_100R_0402("PTT_IN - R1 100R - PTT")
R2 = RES_10K_0402("RAIL - R2 10k - PTT")
C1 = CAP_1N_0402_C0G("PTT - C1 1nF - GND")
ptt_series = Chain("PTT_IN - R1 100R - PTT", PTT_IN - R1 - PTT)
ptt_pullup = Chain("RAIL - R2 10k - PTT", global_.RAIL - R2 - PTT)
ptt_filter = Chain("PTT - C1 1nF - GND", PTT - C1 - global_.GND)


oled_rail = Junction("OLED header supply after the FB1 bead")


@description("OLED I2C 1x4 2.54mm header")
class J3(CONN_HDR_1X04_2_54):
    Pin_1 = global_.GND.silkscreen("GND")
    Pin_2 = oled_rail.silkscreen("3V1")
    Pin_3 = OLED_SCL.silkscreen("SCL")
    Pin_4 = OLED_SDA.silkscreen("SDA")


place_j1 = Rule(
    applies_to=(J1,),
    edge="N",
    west_of=J2,
    attracted_to="N",
    weight=35.0,
    rot=90,
    priority=7,
)
place_j2 = Rule(
    applies_to=(J2,),
    edge="N",
    west_of=J3,
    attracted_to="N",
    weight=35.0,
    rot=90,
    priority=8,
)
place_j3 = Rule(
    applies_to=(J3,), edge="N", attracted_to="N", weight=35.0, rot=90, priority=9
)
FB1 = FB_600R_100M_0603("RAIL - FB1 600R bead - oled_rail")
C2 = CAP_10U_0603("10uF at the OLED header")
oled_feed = Chain("RAIL - FB1 600R bead - oled_rail", global_.RAIL - FB1 - oled_rail)
oled_bulk = Chain("10uF at the OLED header", oled_rail - C2 - global_.GND)
place_oled_filter = Rule(applies_to=(FB1, C2), max_mm={J3: 4.0}, side="bottom")
