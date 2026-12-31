from netlist_lang import Bench, Chain, Domain, Junction, Macro, Port, Rule, description
from parts.conn_ufl import CONN_UFL
from parts.d_smaj15a import D_SMAJ15A
from parts.passives import (
    CAP_10N_1206_C0G,
    CAP_27P_0603_C0G,
    CAP_47P_0603_C0G,
    CAP_360P_0805_C0G,
    CAP_430P_0805_C0G,
    CAP_910P_0603_C0G,
    CAP_TRIM_5_30P_TZC3,
    IND_68N_1812,
    IND_270N_1812,
    JUMPER_0R_1812,
    RES_1M_0402,
    TP_INLINE_0_9X1_1,
    TP_PAD_D1_5,
)
from parts.supplies import global_

__doc__ = "Unified-cell LPF: five series cells, each a part with a 0R jumper or a parallel LC, then DC block, TVS, U.FL"
IN = Port("PA output from the T/R switch")
cell1 = Junction("node after cell 1 (C1 bridged by jumper L3)")
cell2 = Junction("node after cell 2 (L1 parallel C3)")
cell3 = Junction("node after cell 3 (C4 bridged by jumper L4)")
cell4 = Junction("node after cell 4 (L2 parallel C5)")
lpf_out = Junction(
    "filter output after cell 5 (C6 bridged by jumper L5), before the DC block"
)
antenna = Junction("antenna node: DC block C7, TVS D1, U.FL J1, test point TP3")
C1 = CAP_27P_0603_C0G("cell 1 capacitor").silkscreen("27p")
C2 = CAP_TRIM_5_30P_TZC3("input trimmer to ground").silkscreen("TRIM")
L1 = IND_68N_1812("cell 2 inductor").silkscreen("68n")
C3 = CAP_430P_0805_C0G("cell 2 capacitor, parallel to L1").silkscreen("430p")
C4 = CAP_910P_0603_C0G("cell 3 capacitor").silkscreen("910p")
L2 = IND_270N_1812("cell 4 inductor").silkscreen("270n")
C5 = CAP_47P_0603_C0G("cell 4 capacitor, parallel to L2").silkscreen("47p")
C6 = CAP_360P_0805_C0G("cell 5 capacitor").silkscreen("360p")
C7 = CAP_10N_1206_C0G("antenna DC block")
L3 = JUMPER_0R_1812("cell 1 jumper across C1")
L4 = JUMPER_0R_1812("cell 3 jumper across C4")
L5 = JUMPER_0R_1812("cell 5 jumper across C6")
TP1 = TP_INLINE_0_9X1_1("test point on the PA output").silkscreen("!RF 8Ω")
TP2 = TP_PAD_D1_5("RF ground test point").silkscreen("RF GND")
TP3 = TP_INLINE_0_9X1_1("test point on the antenna node").silkscreen("!RF 50Ω")


@description("antenna TVS")
class D1(D_SMAJ15A):
    A = global_.GND
    K = antenna


@description("antenna connector")
class J1(CONN_UFL):
    Ext = global_.GND
    In = antenna


input_trimmer = Chain("input trimmer to ground", IN - C2 - global_.GND)
cell1_cap = Chain("cell 1 capacitor", IN - C1 - cell1)
cell1_jumper = Chain("cell 1 jumper", IN - L3 - cell1)
cell2_inductor = Chain("cell 2 inductor", cell1 - L1 - cell2)
cell2_cap = Chain("cell 2 capacitor", cell1 - C3 - cell2)
cell3_cap = Chain("cell 3 capacitor", cell2 - C4 - cell3)
cell3_jumper = Chain("cell 3 jumper", cell2 - L4 - cell3)
cell4_inductor = Chain("cell 4 inductor", cell3 - L2 - cell4)
cell4_cap = Chain("cell 4 capacitor", cell3 - C5 - cell4)
cell5_cap = Chain("cell 5 capacitor", cell4 - C6 - lpf_out)
cell5_jumper = Chain("cell 5 jumper", cell4 - L5 - lpf_out)
dc_block = Chain("antenna DC block", lpf_out - C7 - antenna)
pa_probe = Chain("test point on the PA output", IN - TP1.P1)
gnd_probe = Chain("RF ground test point", global_.GND - TP2.P1)
ant_probe = Chain("test point on the antenna node", antenna - TP3.P1)
R1 = RES_1M_0402("antenna static bleeder")
ant_bleeder = Chain("antenna static bleeder", antenna - R1 - global_.GND)
lpf = Macro(
    L3,
    C1,
    C2,
    L1,
    C3,
    L4,
    C4,
    L2,
    C5,
    L5,
    C6,
    C7,
    D1,
    J1,
    TP1,
    R1,
    domain=Domain.HF,
    emit=(Domain.HF,),
    susceptible=(Domain.DIGITAL,),
    cluster="RF_Analog",
)
place_j1 = Rule(applies_to=(J1,), at="E", rot=180, search_mm=0.0, edge_inset_mm=2.0)
place_tp1 = Rule(applies_to=(TP1,), west_of=TP3, max_mm={C1: 7.0})
place_tp3 = Rule(applies_to=(TP3,), west_of=J1, max_mm={J1: 7.0})
pack_tx_lpf = Rule(applies_to=(C1, C2, C3, C4, L2, C5, C6), max_mm={L1: 11.0})
ac_lpf = Bench(
    bench="ac",
    sources=("Vtx _tx 0 AC 2", "Rtx _tx IN 7.83", "Rant antenna 0 50"),
    checks={
        "TX LPF 20m loss": {
            "metric": "ac_gain_min",
            "node": "antenna",
            "f_hz": 14175000.0,
            "offset_db": -8.052,
            "min": -1.5,
        },
        "TX LPF 3f0 rejection": {
            "metric": "ac_diff_min",
            "node": "antenna",
            "f1_hz": 14175000.0,
            "f2_hz": 42525000.0,
            "min": 45.0,
        },
    },
)
