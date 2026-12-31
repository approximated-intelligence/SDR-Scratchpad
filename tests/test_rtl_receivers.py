"""Both broadcast receivers from 10 MS/s to the pair of received and clean signal, and DVB-T on to the transport stream."""

import re
from pathlib import Path

import numpy as np
import pytest
from rtl_bench import ROOT, drive
from test_rtl_dab import NULL, SYM, frames, table
from test_rtl_dvbt import inner_coder, outer_coder, symbols

GAIN = (
    2048 / 128 * 1.646760258**2 / 2
)  # size of a cell of 1 at the output of dvbt_remod


def low_pass(*, up: int, down: int, count: int) -> np.ndarray:
    n = np.arange(count) - (count - 1) / 2
    h = np.sinc(n / max(up, down)) * np.kaiser(count, 7) * up / max(up, down)
    return np.r_[
        np.rint(h * 2**17).clip(-131072, 131071), np.zeros(-count % up)
    ].astype(int)


def pilots() -> tuple[list[int], list[int]]:
    source = (ROOT / "rtl/rx/dvbt_remod.v").read_text(encoding="utf-8")
    first, second = re.findall(r"\n([^\n]*): carrier = 2'b(?:01|10);", source)

    def numbers(*, row: str) -> list[int]:
        return [int(k) for k in re.findall(r"11'd(\d+)", row)]

    return numbers(row=first), numbers(row=second)


def dvbt_signal(*, data: np.ndarray, useful: int) -> np.ndarray:
    """2K symbols with guard interval 1/8 out of data cells, with the pilots of EN 300 744; a cell of 1 has the size 1."""
    known, tps = pilots()
    k = np.arange(1705)
    reg, prbs = 0x7FF, []
    for _ in k:
        prbs.append(reg >> 10)
        reg = (reg << 1 & 0x7FF) | (reg >> 10 ^ reg >> 8) & 1
    sign = 1 - 2 * np.array(prbs)
    out = []
    for n, row in enumerate(data):
        cells = np.zeros(1705, complex)
        pilot = np.isin(k, [*known, 1704]) | (k % 12 == 3 * (n % 4))
        cells[pilot] = sign[pilot] * np.sqrt(42) * 4 / 3
        cells[tps] = sign[tps] * np.sqrt(42) * (1 - 2 * (n // 3 & 1))
        free = ~pilot & ~np.isin(k, tps)
        cells[free] = row
        bins = np.zeros(useful, complex)
        bins[k - 852] = cells
        t = np.fft.ifft(bins) * useful
        out.append(np.r_[t[-useful // 8 :], t])
    return np.concatenate(out)


def split(word: np.ndarray) -> np.ndarray:
    w = word.astype(np.int64)
    return ((w >> 16 ^ 0x8000) - 0x8000) + 1j * ((w & 0xFFFF ^ 0x8000) - 0x8000)


def tables(
    columns: dict[str, np.ndarray],
) -> tuple[dict[str, tuple[int, np.ndarray]], int]:
    """Rows that write each table through its own enable, all of them through tab_addr, tab_a and tab_b."""
    size = sum(len(c) for c in columns.values())
    out = {
        k: np.zeros(size, dtype=int) for k in (*columns, "tab_addr", "tab_a", "tab_b")
    }
    at = 0
    for name, c in columns.items():
        part = slice(at, at + len(c))
        out[name][part], out["tab_addr"][part] = 1, np.arange(len(c))
        out["tab_a"][part], out["tab_b"][part] = c.real, c.imag
        at += len(c)
    return {
        k: ({"tab_addr": 16}.get(k, 18 if k.startswith("tab") else 1), v)
        for k, v in out.items()
    }, size


@pytest.mark.slow
def test_dvbt_from_antenna_to_packets(tmp_path: Path) -> None:
    rng = np.random.default_rng(4)
    packets = rng.integers(0, 256, (38, 188))
    packets[:, 0] = 0x47
    data = symbols(
        bits=inner_coder(bits=outer_coder(packets=packets), rate="2/3"), v=6, log2_n=11
    )
    clean = GAIN * dvbt_signal(data=data, useful=2240)
    echo = 0.3 * np.exp(1j)
    air = clean + echo * np.r_[np.zeros(20), clean[:-20]]
    sigma = np.sqrt(np.mean(np.abs(clean) ** 2) / 2) * 10 ** (-24 / 20)
    x = np.rint(
        air
        + sigma * (rng.standard_normal(len(air)) + 1j * rng.standard_normal(len(air)))
    )
    x = np.r_[x, np.zeros(2 * 2520)]
    k = np.arange(-852, 853)
    flat = 2048 * 2**14 / (64 * 1.646760258**2 * GAIN)
    cos, sin = table()
    load, size = tables(
        {
            "a_we": 1j * low_pass(up=32, down=35, count=895),
            "b_we": 1j * low_pass(up=35, down=32, count=895),
            "tw_we": cos + 1j * sin,
            "eq_we": np.rint(flat / (1 + echo * np.exp(-2j * np.pi * k * 20 / 2240))),
        }
    )
    pad = np.zeros(len(x), dtype=int)
    inputs = {k: (w, np.r_[v, pad]) for k, (w, v) in load.items()}
    order = np.arange(size + len(x)) == size - 1
    out = drive(
        tmp=tmp_path,
        module="dvbt_ref",
        params={"LOG2_N": 11, "BIN": 30},
        inputs=inputs
        | {
            "run": (1, 1),
            "arm": (1, order.astype(int)),
            "start": (32, 0),
            "_go": (1, np.r_[np.zeros(size, dtype=int), pad + 1]),
            "in_valid": (1, "_go & `TICK(16)"),
            "in_re": (16, np.r_[np.zeros(size), x.real].astype(int)),
            "in_im": (16, np.r_[np.zeros(size), x.imag].astype(int)),
            "a_mult": (18, 32768), "a_sh": (5, 15), "b_mult": (18, 32768), "b_sh": (5, 15),
            "use_ref": (1, 1), "nco": (32, 0), "qam": (2, 2), "sp0": (2, 0), "dc_zero": (1, 0), "track_clock": (1, 0),
            "row_first": (4, 0), "row_auto": (1, 0), "row_done": (1, 0), "row_adr": (8, 0), "gc_go": (1, 0), "gc_adr": (7, 0),
        },
        outputs={
            "out_valid": 1, "s": 32, "r": 32, "cell_valid": 1, "cell_low": 1, "cell_re": -18, "cell_im": -18, "sym_valid": 1,
            "sym_parity": 1, "lost": 1, "ovf": 1, "mer_err_pwr": 48, "mer_ref_pwr": 48,
        },
        hold_until="!_go || `TICK(16)",
        when="out_valid | cell_valid | sym_valid | lost | ovf",
    )  # fmt: skip
    assert not out["lost"].any()
    assert not out["ovf"].any()
    pair = out["out_valid"] == 1
    s, r = split(out["s"][pair])[5040:], split(out["r"][pair])[5040:]
    assert abs(s[: len(x) - 5100] - x[: len(s)][: len(x) - 5100]).max() == 0
    part = slice(2520 * 2, 2520 * 7)
    want, back = clean[part], r[part]
    gain = np.vdot(want, back) / np.vdot(want, want)
    assert abs(gain - 1) < 0.02
    # 24 dB and an echo went in
    assert (
        10
        * np.log10(
            np.mean(abs(gain * want) ** 2) / np.mean(abs(back - gain * want) ** 2)
        )
        > 33
    )
    use = (out["cell_valid"] == 1) | (out["sym_valid"] == 1)
    use &= np.cumsum(out["sym_valid"] == 1) - (out["sym_valid"] == 1) < len(data)
    rows = {
        k: out[k][use].astype(int)
        for k in (
            "cell_valid",
            "cell_low",
            "cell_re",
            "cell_im",
            "sym_valid",
            "sym_parity",
        )
    }
    back = drive(
        tmp=tmp_path,
        module="dvbt_decoder",
        params={"LOG2_N": 11},
        inputs={
            "qam": (2, 2),
            "rate": (3, 1),
            "_end": (1, rows["sym_valid"]),
            "cell_valid": (1, rows["cell_valid"]),
            "sym_end": (1, "_end & (ticks % 38000 == 5000)"),
            "sym_odd": (1, rows["sym_parity"]),
            **{
                k: (18 if k[-1] in "em" else 1, rows[k])
                for k in ("cell_low", "cell_re", "cell_im")
            },
        },
        outputs={"ts_first": 1, "ts_error": 1, "ts_data": 8, "ts_valid": 1},
        hold_until="!_end || `TICK(38000)",
        when="ts_valid",
        idle=40000,
    )
    got = back["ts_data"].astype(int)
    got = got[: len(got) // 188 * 188].reshape(-1, 188)
    assert len(got) >= 10
    assert not back["ts_error"].any()
    first = int(np.flatnonzero((packets == got[0]).all(axis=1))[0])
    assert (got == packets[first : first + len(got)]).all()


@pytest.mark.slow
def test_dab_finds_the_frame_by_itself(tmp_path: Path) -> None:
    rng = np.random.default_rng(6)
    symbols_n = 10
    clean, bits, ref = frames(rng=rng, count=4, symbols=symbols_n)
    clean = clean[6000:]
    # 625/128 times as many samples, at 10 MS/s
    size = len(clean) // 128 * 128
    spectrum = np.fft.fft(clean[:size])
    wide = np.zeros(size // 128 * 625, complex)
    half = size // 2
    wide[:half], wide[-half:] = spectrum[:half], spectrum[-half:]
    x = np.fft.ifft(wide) * len(wide) / size
    x = 3000 * x * np.exp(2j * np.pi * 20 / 10e6 * np.arange(len(x)))
    x = np.rint(x + rng.normal(0, 200, len(x)) + 1j * rng.normal(0, 200, len(x)))
    cos, sin = table()
    taps = low_pass(up=128, down=625, count=8191)
    load, n = tables({"tap_we": 1j * taps, "tw_we": cos + 1j * sin, "pr_we": 1j * ref})
    pad = np.zeros(len(x), dtype=int)
    out = drive(
        tmp=tmp_path,
        module="dab_ref",
        params={"SYMBOLS": symbols_n},
        inputs={k: (w, np.r_[v, pad]) for k, (w, v) in load.items()}
        | {
            "_go": (1, np.r_[np.zeros(n, dtype=int), pad + 1]),
            "in_valid": (1, "_go & `TICK(16)"),
            "in_re": (16, np.r_[np.zeros(n), x.real].astype(int)),
            "in_im": (16, np.r_[np.zeros(n), x.imag].astype(int)),
            "gain_mult": (18, 32768), "gain_sh": (5, 15), "run": (1, 1), "find": (1, 1), "arm": (1, 0), "start": (32, 0),
            "nco": (32, 0), "track_nco": (1, 1), "track_clock": (1, 1), "use_ref": (1, 1), "gc_go": (1, 0), "gc_adr": (7, 0),
        },
        outputs={
            "out_valid": 1, "s": 32, "r": 32, "soft_valid": 1, "soft_sym": 7, "soft_re": -4, "soft_im": -4, "lost": 1, "ovf": 1,
            "found": 1, "found_at": 32, "frame_shift": -8,
        },
        hold_until="!_go || `TICK(16)",
        when="out_valid | soft_valid | lost | ovf | found",
    )  # fmt: skip
    assert not out["lost"].any()
    assert not out["ovf"].any()
    on = out["soft_valid"] == 1
    soft = np.stack([out["soft_re"][on], out["soft_im"][on]], axis=1).astype(int)
    soft = (
        soft[: len(soft) // 1536 * 1536]
        .reshape(-1, 1536, 2)
        .transpose(0, 2, 1)
        .reshape(-1, 3072)
    )
    # the end of the second null symbol is the first one that is seen, the frame after it is the first one received
    want = bits[2:].reshape(-1, 3072)[: len(soft)]
    assert len(soft) > symbols_n
    assert ((soft < 0) == want).all()
    pair = out["out_valid"] == 1
    s, r = split(out["s"][pair]), split(out["r"][pair])
    first = int(np.flatnonzero(r)[0]) + symbols_n * SYM + NULL
    part = slice(first + 100, first + 5 * SYM)
    want, back = s[part], r[part]
    gain = np.vdot(want, back) / np.vdot(want, want)
    assert (
        10 * np.log10(np.mean(abs(back) ** 2) / np.mean(abs(back - gain * want) ** 2))
        > 25
    )
