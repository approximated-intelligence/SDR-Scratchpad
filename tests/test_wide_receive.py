"""The receive path for a view of +-40 kHz: the filter as the boards wire it, the converter pins, the sample buffer of the FPGA."""

import re
from pathlib import Path

import numpy as np
import pytest
from rtl_bench import run_text
from ssot import load_design

SRC = Path(__file__).resolve().parent.parent / "src"
BOARDS = ("trx_v4_usb5v", "trx_v4_fpga")
SI = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "": 1.0, "R": 1.0, "k": 1e3, "M": 1e6}
OPAMP = "OPA2320"


def wiring(board: str) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """Value of every part, and its pins as {name or pad: net}."""
    data = load_design(SRC / board / "board.py")
    pins: dict[str, dict[str, str]] = {}
    for net, tokens in data["nets"].items():
        for ref, pad, name in re.findall(
            r"(\w+)\.(\w+)(?:\(([^)]+)\))?", " ".join(tokens)
        ):
            pins.setdefault(ref, {})[name or pad] = net
    return {ref: str(p["value"]) for ref, p in data["parts"].items()}, pins


def processor(board: str) -> dict[str, str]:
    values, pins = wiring(board)
    return next(pins[r] for r, v in values.items() if v.startswith("STM32U375"))


def output_net(*, pins: dict[str, dict[str, str]], channel: str) -> str:
    """The net at the converter: /mcu/ADC_I, or /fpga/AIN_I on the board with the FPGA."""
    ends = [set(p.values()) for r, p in pins.items() if r[0] == "R"]
    return next(
        n
        for nets in ends
        if any(m.startswith("/rx/mixer/") for m in nets)
        for n in nets
        if n.endswith(f"_{channel.upper()}") and not n.startswith("/rx/")
    )


def response(*, board: str, channel: str, freqs: list[float]) -> np.ndarray:
    """Gain from the sampling capacitors to the converter pin, nodal analysis of the mixer with ideal op-amps."""
    values, pins = wiring(board)
    passive, amps = [], []
    ends = {output_net(pins=pins, channel=c) for c in "iq"}
    for ref, nets in pins.items():
        if not any(n.startswith("/rx/mixer/") or n in ends for n in nets.values()):
            continue
        found = re.match(r"([\d.]+) ?([pnukMR]?)", values[ref])
        if ref[0] in "RC" and found:
            a, b = nets.values()
            passive.append((ref[0], a, b, float(found[1]) * SI[found[2]]))
        elif values[ref].startswith(OPAMP):
            amps += [(nets[f"+IN{x}"], nets[f"-IN{x}"], nets[f"OUT{x}"]) for x in "AB"]
    fixed = {"GND": 0.0, "ANALOG": 0.0}
    fixed |= {f"/rx/mixer/{c}_{s}": 0.0 for c in "iq" for s in "pn"}
    fixed[f"/rx/mixer/{channel}_p"] = 0.5
    fixed[f"/rx/mixer/{channel}_n"] = -0.5
    nodes = sorted(
        ({n for _, a, b, _ in passive for n in (a, b)} | {n for t in amps for n in t})
        - set(fixed)
    )
    at = {n: i for i, n in enumerate(nodes)}
    size = len(nodes) + len(amps)
    pin = at[output_net(pins=pins, channel=channel)]
    out = []
    for f in freqs:
        m, rhs = np.zeros((size, size), complex), np.zeros(size, complex)
        for kind, a, b, value in passive:
            y = 1 / value if kind == "R" else 2j * np.pi * f * value
            for one, other in ((a, b), (b, a)):
                if one in at:
                    m[at[one], at[one]] += y
                    if other in at:
                        m[at[one], at[other]] -= y
                    else:
                        rhs[at[one]] += y * fixed[other]
        for k, (plus, minus, output) in enumerate(amps, len(nodes)):
            m[at[output], k] = 1
            m[k, at[plus]] += 1
            m[k, at[minus]] -= 1
        out.append(np.linalg.solve(m, rhs)[pin])
    return np.array(out)


@pytest.mark.parametrize("board", BOARDS)
@pytest.mark.parametrize("channel", ["i", "q"])
def test_filter_is_steep_enough_for_192_khz(board: str, channel: str) -> None:
    db = 20 * np.log10(
        abs(response(board=board, channel=channel, freqs=[1e3, 2.7e3, 40e3, 188e3]))
    )
    # full sampling caps drive 301 ohm: 50k / 301
    assert abs(db[0] - 44.4) < 0.5
    assert db[1] - db[0] > -0.5
    # the waterfall corrects this loss by calculation
    assert db[2] - db[0] > -29
    # 192 kHz samples: what lies 4 kHz below folds onto the audio
    assert db[3] - db[0] < -66.5


def test_every_board_has_the_same_receive_path() -> None:
    def tail(net: str) -> str:  # the converter is another part on the FPGA board
        return net if net.startswith("/rx/") else net.split("_")[-1]

    def mixer(board: str) -> list[tuple[str, list[tuple[str, str]]]]:
        values, pins = wiring(board)
        return sorted(
            (values[r], sorted((pad, tail(net)) for pad, net in p.items()))
            for r, p in pins.items()
            if any(n.startswith("/rx/mixer/") for n in p.values())
        )

    boards = [p.parent.name for p in sorted(SRC.glob("trx_v4_*/board.py"))]
    assert len(boards) == 5
    first = mixer(boards[0])
    assert sum(v.startswith(OPAMP) for v, _ in first) == 2
    assert all(mixer(b) == first for b in boards)


def test_i_and_q_have_a_converter_each() -> None:
    values, pins = wiring("trx_v4_usb5v")
    mcu = processor("trx_v4_usb5v")
    for pad in ("PA0", "PA4"):  # ADC1_IN3 and ADC2_IN3
        loads = [r for r, p in pins.items() if mcu[pad] in p.values()]
        assert any(r.startswith("C") and values[r].startswith("1nF") for r in loads)
    assert mcu["PA0"] != mcu["PA4"]


BENCH = """module tb;
    reg clk = 0, rst = 1, start = 0, valid = 0; reg [31:0] x = 0; reg [3:0] at = 0; wire [4:0] n; wire [31:0] q; integer i;
    always #5 clk = ~clk;
    iq_snapshot #(.AW(4)) dut (.clk(clk), .rst(rst), .start(start), .in_valid(valid), .in_data(x), .count(n), .raddr(at), .rdata(q));
    task feed(input integer k); for (i = 0; i < k; i = i + 1) begin
        @(negedge clk) valid = 1; x = x + 1; @(negedge clk) valid = 0; @(negedge clk);
    end endtask
    task show; begin
        $display("%0d", n);
        for (i = 0; i < 16; i = i + 1) begin at = i; @(negedge clk); @(negedge clk) $display("%0d", q); end
    end endtask
    initial begin
        repeat (3) @(negedge clk); rst = 0;
        feed(5); $display("%0d", n); feed(30); show;
        @(negedge clk) start = 1; @(negedge clk) start = 0; $display("%0d", n); feed(20); show;
        $finish;
    end
endmodule
"""


def test_snapshot_holds_successive_samples(tmp_path: Path) -> None:
    got = [int(w) for w in run_text(tmp=tmp_path, bench=BENCH).split() if w.isdecimal()]
    first, second = list(range(1, 17)), list(range(36, 52))
    assert got[:36] == [5, 16, *first, 0, 16, *second]
