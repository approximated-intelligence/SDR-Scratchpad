"""Signal blocks against their definition, with the cases that once were wrong."""

from pathlib import Path

import numpy as np
import pytest
from rtl_bench import ROM, drive, run_text


def test_division_by_zero_is_the_limit(tmp_path: Path) -> None:
    cases = [
        (5, 0, 131071),
        (-5, 0, -131071),
        (0, 0, 0),
        (1, 2, 65536),
        (-3, 4, -98304),
    ]
    rows = [c for c in cases for _ in range(40)]
    start = [i % 40 == 0 for i in range(len(rows))]
    out = drive(
        tmp=tmp_path,
        module="div_q_shift",
        params={"NUM_W": 16, "DEN_W": 16},
        inputs={
            "start": (1, start),
            "num": (16, [r[0] for r in rows]),
            "den": (16, [r[1] for r in rows]),
        },
        outputs={"done": 1, "quo": -18},
        idle=40,
    )
    assert list(out["quo"][out["done"] == 1]) == [c[2] for c in cases]


def test_conjugate_of_the_most_negative_value(tmp_path: Path) -> None:
    out = run_text(
        tmp=tmp_path,
        bench="""module tb; reg signed [7:0] b = -128; wire signed [15:0] re, im;
        cmul_shift #(.A_W(8), .B_W(8), .OUT_W(16), .SH(0), .CONJ_B(1)) dut (.a_re(8'sd1), .a_im(8'sd0), .b_re(8'sd0), .b_im(b),
            .y_re(re), .y_im(im));
        initial begin #1 $display("%0d", im); b = 127; #1 $display("%0d", im); $finish; end endmodule""",
    )
    assert out.split()[:2] == ["128", "-127"]


def test_chirp_receiver_finds_every_bin(tmp_path: Path) -> None:
    n = 64
    rng = np.random.default_rng(4)
    bins = [*range(n), *rng.integers(0, n, 16)]
    k = np.arange(n)
    # one turn = 2**32; the up-chirp starts at -1/2 and gains 1/n per sample
    f0, mu = -(1 << 31), (1 << 32) // n
    # phase the reference has at sample k
    ref = np.cumsum(np.r_[0, (f0 + mu * k[:-1])]) / 2**32
    spacing = 60
    data = []
    for b in bins:
        x = 9000 * np.exp(2j * np.pi * (ref + b * k / n))
        data.append(x + 3000 * (rng.standard_normal(n) + 1j * rng.standard_normal(n)))
    x = np.rint(np.concatenate(data))
    q = n // 4
    turn = 2 * np.pi * np.arange(q) / n
    rows = len(x) * spacing + q
    valid = np.zeros(rows, dtype=int)
    valid[q::spacing] = 1
    re, im = np.zeros((2, rows), dtype=int)
    re[q::spacing], im[q::spacing] = x.real, x.imag
    cos, sin = np.zeros((2, rows), dtype=int)
    cos[:q], sin[:q] = np.rint(131071 * np.cos(turn)), np.rint(131071 * np.sin(turn))
    out = drive(
        tmp=tmp_path,
        module="dechirp_fft",
        inputs={
            "tw_we": (1, np.arange(rows) < q),
            "tw_addr": (16, np.minimum(np.arange(rows), q)),
            "tw_cos": (18, cos),
            "tw_sin": (18, sin),
            "sym_start": (1, np.arange(rows) == q - 1),
            "chirp_f0": (32, f0),
            "chirp_mu": (32, mu),
            "in_valid": (1, valid),
            "in_re": (16, re),
            "in_im": (16, im),
        },
        outputs={"sym_valid": 1, "peak_bin": 6, "lost": 1, "ovf": 1},
        idle=2000,
    )
    assert not out["lost"].astype(int).any()
    assert list(out["peak_bin"][out["sym_valid"] == 1]) == bins


@pytest.mark.parametrize("offset", [0.0, 0.1, -0.1])
def test_phase_steps_in_quarters(tmp_path: Path, offset: float) -> None:
    rng = np.random.default_rng(6)
    steps = rng.integers(0, 4, 200)
    phase = np.cumsum(steps) / 4 + offset * rng.uniform(-1, 1, 200)
    x = np.rint(15000 * np.exp(2j * np.pi * phase))
    out = drive(
        tmp=tmp_path,
        module="fsk_psk_demod",
        inputs={
            "in_valid": (1, [1] * 200),
            "in_re": (16, x.real),
            "in_im": (16, x.imag),
        },
        outputs={"out_valid": 1, "quarter_turns": 2, "inst_freq": -24, "inst_mag": 16},
        idle=30,
    )
    v = out["out_valid"] == 1
    limit = 0 if abs(offset) < 0.0625 else 200
    assert len(out["quarter_turns"][v]) == 200
    wrong = np.count_nonzero(out["quarter_turns"][v][1:] != steps[1:])
    assert wrong <= limit // 8
    want = np.angle(x[1:] / x[:-1]) / 2 / np.pi
    got = out["inst_freq"][v][1:].astype(float) / 2**24
    assert np.abs((got - want + 0.5) % 1 - 0.5).max() < 1e-3
    assert np.abs(out["inst_mag"][v].astype(float) - 15000).max() < 4


def test_polar_output_has_the_phase_of_the_iq_output(tmp_path: Path) -> None:
    n = 100
    x = np.rint(12000 * np.exp(2j * np.pi * 0.01 * np.arange(n) ** 1.5))
    out = drive(
        tmp=tmp_path,
        module="tx_mod",
        inputs={
            "tx_en": (1, 1),
            "freq_word": (32, int(0.17 * 2**32)),
            "in_valid": (1, [1] * n),
            "bb_re": (16, x.real),
            "bb_im": (16, x.imag),
        },
        outputs={
            "out_valid": 1,
            "rf_re": -16,
            "rf_im": -16,
            "polar_env": 16,
            "polar_phase": 24,
        },
        idle=30,
    )
    v = out["out_valid"] == 1
    iq = out["rf_re"][v].astype(float) + 1j * out["rf_im"][v].astype(float)
    polar = out["polar_env"][v].astype(float) * np.exp(
        2j * np.pi * out["polar_phase"][v].astype(float) / 2**24
    )
    want = x * np.exp(2j * np.pi * 0.17 * np.arange(n))
    assert np.abs(iq - want).max() < 8
    assert np.abs(polar - want).max() < 8


def test_frame_search_keeps_its_result_and_takes_other_tables(tmp_path: Path) -> None:
    rng = np.random.default_rng(7)
    ft4_pos = [int(v, 16) for v in (ROM / "ft4_sync_pos.hex").read_text().split()]
    ft4_tone = [int(v, 16) for v in (ROM / "ft4_sync_tone.hex").read_text().split()]
    rows: list[
        tuple[int, ...]
    ] = []  # tab_we, tab_sel, tab_addr, tab_data, valid, tone, power, last
    for i, (p, t) in enumerate(zip(ft4_pos, ft4_tone, strict=True)):
        rows += [(1, 0, i, p, 0, 0, 0, 0), (1, 1, i, t, 0, 0, 0, 0)]
    offsets = [0, 17, 102]
    for off in offsets:
        tones = rng.integers(0, 4, 103)
        for p, t in zip(ft4_pos, ft4_tone, strict=True):
            tones[(p + off) % 103] = t
        for t in tones:
            rows.append((0, 0, 0, 0, 1, int(t), 1000, 0))
            rows += [(0,) * 8] * 20
    cols = list(zip(*rows, strict=True))
    names = (
        "tab_we",
        "tab_sel",
        "tab_addr",
        "tab_data",
        "sym_valid",
        "tone_idx",
        "tone_pwr",
        "sym_last",
    )
    widths = (1, 1, 16, 16, 1, 3, 24, 1)
    out = drive(
        tmp=tmp_path,
        module="sync_correlator",
        params={"FRAME_LEN": 160, "N_SYNC": 40},
        inputs={
            **{k: (w, c) for k, w, c in zip(names, widths, cols, strict=True)},
            "frame_len": (8, 103),
            "n_sync": (6, 16),
        },
        outputs={
            "frame_valid": 1,
            "best_offset": 8,
            "best_score": 30,
            "lost": 1,
            "tab_err": 1,
        },
        idle=30,
    )
    at = np.flatnonzero(out["frame_valid"] == 1)
    assert list(out["best_offset"][at]) == offsets
    assert list(out["best_score"][at]) == [16000] * 3
    # the result stands until the next frame is complete
    assert set(out["best_offset"][at[0] : at[1]]) == {0}
    assert not out["lost"].astype(int).any()


def test_oscillator_longer_than_its_table_is_refused(tmp_path: Path) -> None:
    out = drive(
        tmp=tmp_path,
        module="ddc",
        params={"LO_PERIOD": 8, "N_TAPS": 15, "PAR": 5},
        inputs={
            "lo_period": (8, [8, 0, 9, 255]),
            "in_valid": (1, 0),
            "lo_we": (1, 0),
            "coef_we": (1, 0),
            "coef2_we": (1, 0),
        },
        outputs={"table_err": 1},
    )
    assert list(out["table_err"]) == [0, 0, 1, 1]


def test_shared_memory_says_who_was_served(tmp_path: Path) -> None:
    out = drive(
        tmp=tmp_path,
        module="ext_mem_arbiter",
        params={"N_PORTS": 2, "W": 8, "AW": 4},
        inputs={
            "req_we": (2, 0),
            "req_waddr": (8, 0),
            "req_wdata": (16, 0),
            "req_re": (2, [3, 3, 3, 3, 0, 2, 0]),
            "req_raddr": (8, 0x95),
            "mem_rdata": (8, 0),
        },
        outputs={"req_gnt": 2, "req_rvalid": 2, "mem_re": 1, "mem_raddr": 4},
        idle=4,
    )
    grants = list(out["req_gnt"])
    assert grants == [1, 2, 1, 2, 0, 2, 0, 0, 0, 0, 0]
    assert list(out["req_rvalid"]) == [0, 0, *grants[:-2]]
    assert list(out["mem_raddr"][1:5]) == [5, 9, 5, 9]


def test_tuner_with_one_multiplier_gives_the_same_words(tmp_path: Path) -> None:
    rng = np.random.default_rng(5)
    period, taps, n = 32, 75, 400
    turn = np.exp(-2j * np.pi * 5 * np.arange(period) / period) * 32767
    window = np.sinc((np.arange(taps) - taps // 2) / 5.5) * np.hamming(taps) / 5.5
    level = np.where(np.arange(n) < 300, 9000, 32000)
    x = np.clip(
        np.round(rng.standard_normal((n, 2)) * level[:, None]), -32768, 32767
    ).astype(int)
    got = {}
    for module in ("ddc", "ddc_serial"):
        fast = module == "ddc"
        lead = period + taps
        rows = lead + n
        lo = np.zeros((rows, 2), dtype=int)
        lo[:period] = np.round(np.c_[turn.real, turn.imag])
        coef = np.r_[
            np.zeros(period, dtype=int),
            np.round(window * 131071).astype(int),
            np.zeros(n, dtype=int),
        ]
        addr = np.r_[np.arange(period), np.arange(taps), np.zeros(n, dtype=int)]
        kind = np.r_[
            np.zeros(period, dtype=int), np.ones(taps, dtype=int), np.full(n, 2)
        ]
        address = (
            {"lo_addr": (16, addr), "coef_addr": (16, addr)}
            if fast
            else {"tab_addr": (16, addr)}
        )
        rest = {
            "in_start": (1, 0),
            "in_last": (1, 0),
            "coef2_we": (1, 0),
            "gain2_mult": (18, 0),
            "gain2_sh": (5, 0),
        }
        (tmp_path / module).mkdir()
        out = drive(
            tmp=tmp_path / module,
            module=module,
            params={
                "LO_PERIOD": period,
                "DOWN": 5,
                "N_TAPS": taps,
                **({"PAR": 1} if fast else {}),
            },
            inputs={
                "lo_period": (8, period),
                "lo_we": (1, "_kind == 0 && _tick"),
                "coef_we": (1, "_kind == 1 && _tick"),
                "lo_re": (16, lo[:, 0]),
                "lo_im": (16, lo[:, 1]),
                "coef": (18, coef),
                **address,
                "gain_mult": (18, 100000),
                "gain_sh": (5, 16),
                "_kind": (2, kind),
                "_tick": (1, "`TICK(200)"),
                "in_valid": (1, "_kind == 2 && _tick"),
                "in_re": (16, np.r_[np.zeros(lead, dtype=int), x[:, 0]]),
                "in_im": (16, np.r_[np.zeros(lead, dtype=int), x[:, 1]]),
                **(rest if fast else {}),
            },
            outputs={
                "out_valid": 1,
                "out_re": -16,
                "out_im": -16,
                "overrun": 1,
                "ovf": 1,
                "table_err": 1,
            },
            hold_until="_tick",
            idle=300,
        )
        ok = out["out_valid"] == 1
        got[module] = np.c_[out["out_re"][ok], out["out_im"][ok]].astype(int)
        assert not out["overrun"].astype(int).any()
        assert not out["table_err"].astype(int).any()
        assert out["ovf"].astype(int).any()
    assert len(got["ddc"]) >= 70
    assert np.abs(got["ddc"][:50]).max() > 3000
    assert np.array_equal(got["ddc"], got["ddc_serial"][: len(got["ddc"])])


def test_symmetric_taps_need_half_the_multipliers(tmp_path: Path) -> None:
    """FOLD adds the two samples of a pair first: the same words with 3 lanes in 13 clocks as with 5 in 15."""
    rng = np.random.default_rng(12)
    taps, n = 75, 400
    window = np.sinc((np.arange(taps) - taps // 2) / 5.5) * np.hamming(taps) / 5.5
    coef = np.round(window * 131071).astype(int)
    x = np.round(rng.standard_normal((n, 2)) * 9000).astype(int)
    got = []
    for fold, lanes in ((0, 5), (1, 3)):
        room = tmp_path / str(fold)
        room.mkdir()
        rows = taps + 20 * n
        out = drive(
            tmp=room,
            module="resample_poly",
            params={"UP": 1, "DOWN": 5, "N_TAPS": taps, "PAR": lanes, "FOLD": fold},
            inputs={
                "coef_we": (1, np.arange(rows) < taps),
                "coef_addr": (16, np.minimum(np.arange(rows), taps - 1)),
                "coef": (18, np.r_[coef, np.zeros(20 * n, dtype=int)]),
                "gain_mult": (18, 100000),
                "gain_sh": (5, 16),
                "in_valid": (1, np.r_[np.zeros(taps), np.arange(20 * n) % 20 == 0]),
                "in_last": (1, 0),
                "in_re": (16, np.r_[np.zeros(taps), np.repeat(x[:, 0], 20)]),
                "in_im": (16, np.r_[np.zeros(taps), np.repeat(x[:, 1], 20)]),
            },
            outputs={"out_valid": 1, "out_re": -16, "out_im": -16},
            idle=300,
        )
        ok = out["out_valid"] == 1
        got.append(np.c_[out["out_re"][ok], out["out_im"][ok]].astype(int))
    assert len(got[0]) == (n - taps // 2 - 1) // 5 + 1 and np.abs(got[0]).max() > 3000
    assert np.array_equal(got[0], got[1])
