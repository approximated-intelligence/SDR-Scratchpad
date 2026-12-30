from netlist_lang import Domain, Macro, Port, Rule, description
from parts.conn_hdr_1x06_2_54 import CONN_HDR_1X06_2_54
from parts.supplies import global_

__doc__ = "JTAG header for an external programmer. The USB bridge drives the same lines through 1 kOhm, so a programmer here wins."
TMS = Port("JTAG")
TCK = Port("JTAG")
TDI = Port("JTAG")
TDO = Port("JTAG")


@description("1x6 2.54 mm header")
class J1(CONN_HDR_1X06_2_54):
    Pin_1 = global_.V3V3
    Pin_2 = TMS
    Pin_3 = TCK
    Pin_4 = TDI
    Pin_5 = TDO
    Pin_6 = global_.GND


jtag_grp = Macro(J1, domain=Domain.DIGITAL, cluster="Digital")
place_top = Rule(applies_to=(J1,), side="top")
