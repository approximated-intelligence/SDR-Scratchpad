from netlist_lang import Chain, Junction, Port, description
from parts.passives import CAP_1N_0402_C0G, RES_4K7_0402, RES_10K_0402, RES_47K_0402
from parts.q_irlml6344 import Q_IRLML6344
from parts.q_mmbt3906 import Q_MMBT3906
from parts.supplies import global_

__doc__ = "MOSFET pair, gate floating with the RF. On: PNP pulls it to RAIL. Off: R3 ties it to the source."
A = Port("one side of the bidirectional switch")
B = Port("other side of the bidirectional switch")
DRIVE_N = Port("switch control, active low: low = switch on")
gates = Junction("common gate of the back-to-back FETs, follows the RF")
drv = Junction("PNP collector, kept free of RF by C1: RAIL when on, floating when off")
base = Junction("PNP base")
R1 = RES_10K_0402("DRIVE_N - R1 10k - base")
R2 = RES_4K7_0402("drv - R2 4.7k - gates - R3 47k - Q1.S")
R3 = RES_47K_0402("drv - R2 4.7k - gates - R3 47k - Q1.S")
C1 = CAP_1N_0402_C0G("drv - C1 1nF C0G - GND")


@description("IRLML6344")
class Q1(Q_IRLML6344):
    G = gates
    D = A


@description("IRLML6344")
class Q2(Q_IRLML6344):
    G = gates
    S = Q1.S
    D = B


@description("MMBT3906 PNP")
class Q3(Q_MMBT3906):
    B = base
    E = global_.RAIL
    C = drv


drive_to_base = Chain("DRIVE_N - R1 10k - base", DRIVE_N - R1 - base)
drv_to_source = Chain(
    "drv - R2 4.7k - gates - R3 47k - Q1.S", drv - R2 - gates - R3 - Q1.S
)
drv_to_gnd = Chain("drv - C1 1nF C0G - GND", drv - C1 - global_.GND)
