"""SPICE bench parts declared in the blocks, next to the circuits they check."""

from pathlib import Path

import pytest
from spice_benches import collect_benches
from ssot import load_design

SRC = Path(__file__).resolve().parent.parent / "src"
POINTS = {"/tx/lpf/IN": "/tx/pa/RF_OUT", "/tx/lpf/ant": "/tx/lpf/ant"}
KEEP = {"0", "VPA"}


def test_block_nodes_become_board_nets() -> None:
    bench = {
        "bench": "ac",
        "sources": ("Vtx _tx 0 AC 2", "Rtx _tx IN 7.83", "Rpa VPA 0 20", ".model X D"),
        "checks": {"loss": {"node": "ant"}, "peak": {"expr": "v(ant)-v(_tx)"}},
    }
    out = collect_benches(
        benches=[("tx/lpf", "ac_lpf", bench)], points=POINTS, keep=KEEP
    )
    assert out["ac"]["sources"] == [
        "Vtx tx_lpf_tx 0 AC 2",
        "Rtx tx_lpf_tx /tx/pa/RF_OUT 7.83",
        "Rpa VPA 0 20",
        ".model X D",
    ]
    assert out["ac"]["checks"]["loss"]["node"] == "/tx/lpf/ant"
    assert out["ac"]["checks"]["peak"]["expr"] == "v(/tx/lpf/ant)-v(tx_lpf_tx)"


def test_unknown_node_fails() -> None:
    bench = {"bench": "ac", "sources": ("Rx nowhere 0 1",), "checks": {}}
    with pytest.raises(ValueError, match="names no port"):
        collect_benches(benches=[("tx/lpf", "b", bench)], points=POINTS, keep=KEEP)


def test_element_declared_twice_fails() -> None:
    bench = {"bench": "ac", "sources": ("Rant ant 0 50",), "checks": {}}
    twice = [("tx/lpf", "a", bench), ("tx/lpf", "b", bench)]
    with pytest.raises(ValueError, match="declared twice"):
        collect_benches(benches=twice, points=POINTS, keep=KEEP)


@pytest.mark.parametrize("name", ["usb5v", "pd9v", "fpga", "unified_cell"])
def test_every_board_gets_the_checks_of_its_blocks(name: str) -> None:
    board = load_design(SRC / f"trx_v4_{name}" / "board.py")
    checks = {b: set(v["checks"]) for b, v in board["spice"]["benches"].items()}
    assert {
        "TX LPF 20m loss",
        "TX LPF 3f0 rejection",
        "USB/Buck PSRR on PLL_VDD",
        "PWM audio 62.5kHz rejection",
    } < checks["ac"]
    assert {
        "TX LED current",
        "Drain detector at 12V",
        "eFuse UVLO at 4.35V",
        "3.1V buck FB",
        "Schottky clamp on 5mA fault",
    } < checks["dc"]
    assert checks["env"] and checks["tran"]
