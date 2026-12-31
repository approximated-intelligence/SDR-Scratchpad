from blocks import class_e_pa, lpf_ja2gqp, tr_switch
from netlist_lang import Bench, Domain, Macro, Port, SubBlock, description

__doc__ = "Transmitter: Class-E PA -> T/R switch -> LPF -> antenna; RX tap from the T/R switch."
CLK = Port("RF drive clock from the PLL")
DRAIN_DET = Port("divided VPA for the MCU ADC")
TR_CTRL = Port("TX/RX select from the MCU")
RX_OUT = Port("RX tap, to the receiver")


@description("class-E PA")
class pa(SubBlock, block=class_e_pa):
    CLK = CLK
    DRAIN_DET = DRAIN_DET


@description("T/R switch")
class trsw(SubBlock, block=tr_switch):
    PA = pa.RF_OUT
    CTRL = TR_CTRL
    RX = RX_OUT


@description("low-pass filter")
class lpf(SubBlock, block=lpf_ja2gqp):
    IN = trsw.ANT


tx_path = Macro(trsw.tr_switch, lpf.lpf, lpf.TP3, domain=Domain.HF, cluster="RF_Analog")
tran_pa = Bench(
    bench="tran",
    sources=(
        "Vvpa VPA 0 DC 4.85",
        "Vdrv pa/sw/drv 0 PULSE(0 5 0 2n 2n 33n 70.55n)",
        "Cstr pa/match/DRAIN 0 2.5e-12",
        "Coss pa/match/DRAIN pa/ocp/SENSE 12e-12",
        "Ciss pa/ocp/GATE pa/ocp/SENSE 14e-12",
        "Crss pa/match/DRAIN pa/ocp/GATE 0.1e-12",
        "Lg pa/ocp/GATE _nga_i 3.5e-9",
        "Spa pa/match/DRAIN pa/ocp/SENSE _nga_i pa/ocp/SENSE SW_G",
        "Rtx pa/RF_OUT lpf/IN 0.1",
        "Rant lpf/antenna 0 50",
        ".model SW_G SW(Vt=2.2 Vh=0.1 Ron=0.52 Roff=1Meg)",
    ),
    checks={
        "PA peak drain": {
            "metric": "tran_max",
            "expr": "v(pa/match/DRAIN)",
            "max": 85.0,
        },
        "PA gate VHF ringing": {
            "metric": "tran_diff_max",
            "pos": "v(_nga_i)",
            "neg": "v(pa/ocp/SENSE)",
            "max": 5.75,
        },
    },
)
