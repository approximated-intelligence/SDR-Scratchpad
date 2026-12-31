"""The adaptive filter finds an echo path, removes it, and does so with every method that can be chosen at run time."""

from pathlib import Path

import numpy as np
import pytest
from rtl_bench import drive

N = 32
BLOCK = 2600
CLOCKS = 16  # per sample


def band_noise(*, rng: np.random.Generator, count: int, width: float) -> np.ndarray:
    spec = np.fft.fft(rng.standard_normal(count) + 1j * rng.standard_normal(count))
    spec[np.abs(np.fft.fftfreq(count)) > width / 2] = 0
    x = np.fft.ifft(spec)
    return x / np.sqrt(np.mean(np.abs(x) ** 2))


def signals(*, blocks: int, width: float, gain: float) -> tuple[np.ndarray, ...]:
    rng = np.random.default_rng(8)
    count = blocks * BLOCK
    x = np.rint(2500 / gain * band_noise(rng=rng, count=count, width=width))
    path = np.zeros(N, dtype=complex)
    path[[0, 3, 11, 25]] = gain * np.array([0.8, 0.3 - 0.4j, -0.2j, 0.15])
    other = 25 * band_noise(rng=rng, count=count, width=1.0)
    d = np.rint(np.convolve(x, path)[:count] + other)
    return x, d, path


def run(*, tmp: Path, x: np.ndarray, d: np.ndarray, extra: dict, **params: int) -> dict:
    rows = len(x) * CLOCKS
    valid = np.arange(rows) % CLOCKS == 0
    up = {k: np.repeat(v, CLOCKS) for k, v in (("x", x), ("d", d))}
    base = dict.fromkeys(
        ("sum_done", "sum_sig", "coef_we", "gain_we", "commit", "restart"), (1, 0)
    )
    base |= {
        "sum_lag": (5, 0),
        "coef_addr": (16, 0),
        "coef_re": (18, 0),
        "coef_im": (18, 0),
    }
    base |= {
        "gain_mult": (18, 0),
        "gain_sh": (5, 0),
        "commit_tag": (16, 0),
        "l_blk": (32, BLOCK),
    }
    base |= {"method": (2, 1), "forget": (4, 0), "ridge_sh": (5, 8), "step_sh": (4, 5)}
    return drive(
        tmp=tmp,
        module="adaptive_filter",
        params={"N_TAPS": N, "PAR": 4, "L_BLK": 4096, **params},
        inputs={
            **base,
            **extra,
            "in_valid": (1, valid),
            "x_re": (16, up["x"].real),
            "x_im": (16, up["x"].imag),
            "d_re": (16, up["d"].real),
            "d_im": (16, up["d"].imag),
        },
        outputs={
            "out_valid": 1,
            "e_re": -16,
            "e_im": -16,
            "y_re": -16,
            "y_im": -16,
            "sum_lost": 1,
            "load_err": 1,
            "ovf": 1,
            "failed": 1,
        },
        idle=60,
    )


def rest_db(*, out: dict, d: np.ndarray, block: int) -> float:
    v = out["out_valid"] == 1
    e = out["e_re"][v].astype(float) + 1j * out["e_im"][v].astype(float)
    y = out["y_re"][v].astype(float) + 1j * out["y_im"][v].astype(float)
    assert len(e) == len(d)
    assert np.abs(e + y - d).max() < 2
    part = slice(block * BLOCK, (block + 1) * BLOCK)
    return float(
        10 * np.log10(np.mean(np.abs(e[part]) ** 2) / np.mean(np.abs(d[part]) ** 2))
    )


@pytest.mark.parametrize("gain", [1.0, 6.0])
def test_exact_solution_removes_the_echo_after_two_blocks(
    tmp_path: Path, gain: float
) -> None:
    x, d, _ = signals(blocks=4, width=0.76, gain=gain)
    out = run(tmp=tmp_path, x=x, d=d, extra={})
    assert rest_db(out=out, d=d, block=1) > -1
    assert rest_db(out=out, d=d, block=2) < -35
    assert rest_db(out=out, d=d, block=3) < -35
    assert not out["sum_lost"].any()
    assert not out["load_err"].any()


def test_unstable_block_keeps_the_old_taps(tmp_path: Path) -> None:
    x, d, _ = signals(blocks=4, width=0.76, gain=1.0)
    out = run(tmp=tmp_path, x=x, d=d, extra={"ridge_sh": (5, 14)})
    assert out["failed"].sum() >= 1
    assert rest_db(out=out, d=d, block=3) < -35


def test_gradient_steps_converge(tmp_path: Path) -> None:
    x, d, _ = signals(blocks=9, width=1.0, gain=1.0)
    out = run(tmp=tmp_path, x=x, d=d, extra={"method": (2, 2)})
    rest = [rest_db(out=out, d=d, block=b) for b in range(2, 9)]
    assert rest[-1] < -30
    assert rest[0] > rest[1] > rest[2]


def test_averaged_sums_are_a_block_rls(tmp_path: Path) -> None:
    x, d, _ = signals(blocks=5, width=0.76, gain=1.0)
    out = run(tmp=tmp_path, x=x, d=d, extra={"forget": (4, 2)})
    assert rest_db(out=out, d=d, block=4) < -35


def test_glide_reaches_the_same_taps(tmp_path: Path) -> None:
    x, d, _ = signals(blocks=5, width=0.76, gain=1.0)
    out = run(tmp=tmp_path, x=x, d=d, extra={}, RAMP_F=5, RAMP_STEP=16)
    assert rest_db(out=out, d=d, block=4) < -35


def test_more_multipliers_change_no_bit(tmp_path: Path) -> None:
    """Products from three instead of four multipliers in sums and filter, three lanes instead of one in the solver."""
    x, d, _ = signals(blocks=1, width=0.76, gain=6.0)
    short = {"l_blk": (32, 1200)}
    for name in ("few", "many"):
        (tmp_path / name).mkdir()
    few = run(tmp=tmp_path / "few", x=x, d=d, extra=short)
    many = run(tmp=tmp_path / "many", x=x, d=d, extra=short, MUL3=1, PAR_SOLVE=3)
    for name in ("e_re", "e_im", "y_re", "y_im"):
        a, b = (out[name][out["out_valid"] == 1] for out in (few, many))
        assert np.array_equal(a, b)
        assert len(a) == len(x) and (name[0] == "e" or np.any(a[2400:]))


def test_rotations_solve_too(tmp_path: Path) -> None:
    """They take about one block here, so the taps come a block later."""
    x, d, _ = signals(blocks=4, width=0.76, gain=1.0)
    out = run(tmp=tmp_path, x=x, d=d, extra={"method": (2, 3)}, SOLVER=2)
    assert rest_db(out=out, d=d, block=3) < -35
    assert not out["failed"].any()


def test_waiting_samples_get_the_taps_of_their_own_block(tmp_path: Path) -> None:
    """The solver takes less than 800 samples. Already the first block comes out clean, a block and 800 samples late."""
    x, d, _ = signals(blocks=3, width=0.76, gain=1.0)
    late = BLOCK + 800
    out = run(tmp=tmp_path, x=x, d=d, extra={}, L_BLK=BLOCK, WAIT=800, PAR_SOLVE=3)
    v = out["out_valid"] == 1
    e, y = (out[k + "_re"][v] + 1j * out[k + "_im"][v] for k in "ey")
    want = np.r_[np.zeros(late), d[:-late]]
    assert np.abs(e + y - want).max() < 2
    first = slice(late, late + BLOCK)
    assert np.mean(np.abs(e[first]) ** 2) < 10**-3.5 * np.mean(np.abs(want[first]) ** 2)


def test_a_block_with_two_signals_gives_no_taps(tmp_path: Path) -> None:
    """Another echo path from the middle of block 2 on, with its notice: block 4 keeps the old taps, block 5 has the ones from block 3 alone,
    although the solver averages."""
    x, d, _ = signals(blocks=6, width=0.76, gain=1.0)
    turn = 5 * BLOCK // 2
    d[turn:] = np.rint(-0.7j * np.roll(x, 7))[turn:]
    notice = np.zeros(len(x) * CLOCKS, dtype=int)
    notice[turn * CLOCKS : (turn + 40) * CLOCKS] = 1
    extra = {"restart": (1, notice), "forget": (4, 2)}
    out = run(tmp=tmp_path, x=x, d=d, extra=extra)
    assert rest_db(out=out, d=d, block=4) > -3
    assert rest_db(out=out, d=d, block=5) < -35


def test_lattice_works_sample_by_sample(tmp_path: Path) -> None:
    """Four stages, a memory of 512 samples: five memories after the start the echoes are 40 dB down."""
    n, stages, clocks = 3000, 4, 16
    rng = np.random.default_rng(6)
    x = np.rint(4000 * band_noise(rng=rng, count=n, width=0.76))
    d = np.rint(np.convolve(x, [0.5, 0.15j, -0.05])[:n])
    up = {k: np.repeat(v, clocks) for k, v in (("x", x), ("d", d))}
    out = drive(
        tmp=tmp_path,
        module="lattice_filter",
        params={"N_TAPS": stages, "T": clocks, "ACC_W": 56},
        inputs={
            "forget": (5, 9),
            "ridge_sh": (5, 14),
            "l_blk": (32, 512),
            "in_valid": (1, np.arange(n * clocks) % clocks == 0),
            "x_re": (16, up["x"].real),
            "x_im": (16, up["x"].imag),
            "d_re": (16, up["d"].real),
            "d_im": (16, up["d"].imag),
        },
        outputs={"out_valid": 1, "e_re": -16, "e_im": -16, "y_re": -16, "y_im": -16},
        idle=60,
    )
    v = out["out_valid"] == 1
    e, y = (out[k + "_re"][v] + 1j * out[k + "_im"][v] for k in "ey")
    late = (5 * stages + 8) // clocks + 2
    assert np.array_equal((y + e)[late:], d[: n - late])
    assert np.mean(np.abs(e[-400:]) ** 2) < 1e-4 * np.mean(np.abs(d) ** 2)


def test_early_taps_reach_before_the_reference(tmp_path: Path) -> None:
    x, d, _ = signals(blocks=4, width=0.76, gain=1.0)
    ahead = np.r_[d[4:], np.zeros(4)]
    out = run(tmp=tmp_path, x=x, d=ahead, extra={}, EARLY=4)
    assert rest_db(out=out, d=np.r_[np.zeros(4), ahead[:-4]], block=3) < -35


def loads(*, rows: int, sets: dict[int, np.ndarray]) -> dict:
    """The processor writes each set of taps from its clock on, one word per clock, then commits them."""
    names = ("coef_we", "coef_addr", "coef_re", "coef_im", "gain_we", "commit")
    cols = {k: np.zeros(rows, dtype=int) for k in names}
    for start, taps in sets.items():
        part = slice(start, start + N)
        w = np.rint(taps * 2**16)
        cols["coef_we"][part] = 1
        cols["coef_addr"][part] = np.arange(N)
        cols["coef_re"][part], cols["coef_im"][part] = w.real, w.imag
        cols["gain_we"][start] = cols["commit"][start + N + 1] = 1
    widths = {"coef_addr": 16, "coef_re": 18, "coef_im": 18}
    return {
        **{k: (widths.get(k, 1), v) for k, v in cols.items()},
        "method": (2, 0),
        "gain_mult": (18, 65536),
        "gain_sh": (5, 15),
    }


def test_processor_solves(tmp_path: Path) -> None:
    """The same sums, solved with numpy and written as the processor does: block 0 solves for block 2."""
    x, d, path = signals(blocks=4, width=0.76, gain=1.0)
    rows = len(x) * CLOCKS
    start = BLOCK * CLOCKS + 200
    done = np.zeros(rows, dtype=int)
    done[[start, start + BLOCK * CLOCKS, start + 2 * BLOCK * CLOCKS]] = 1
    extra = {**loads(rows=rows, sets={start: path}), "sum_done": (1, done)}
    out = run(tmp=tmp_path, x=x, d=d, extra=extra)
    assert rest_db(out=out, d=d, block=1) > -1
    assert rest_db(out=out, d=d, block=2) < -35
    assert not out["sum_lost"].any()
    assert not out["load_err"].any()


@pytest.mark.parametrize("at_border", [0, 1])
def test_taps_switch_when_they_are_ready_or_at_the_border(
    tmp_path: Path, at_border: int
) -> None:
    """Two sets of taps, committed in the middle of blocks 0 and 1. With AT_BORDER = 0 the next sample has them, with 1 the next block.
    Every sample is filtered with one whole set: with none before the first, never with a mixture."""
    short = 500
    x, d, first = (v[: 3 * short] for v in signals(blocks=1, width=0.76, gain=1.0))
    second = 1j * first[::-1]
    starts = [CLOCKS * at + 5 for at in (short // 3, short + short // 2)]
    sets = dict(zip(starts, (first, second), strict=True))
    out = run(
        tmp=tmp_path,
        x=x,
        d=d,
        extra={**loads(rows=len(x) * CLOCKS, sets=sets), "l_blk": (32, short)},
        SOLVER=0,
        AT_BORDER=at_border,
    )
    # the commit follows the last tap; it holds for the first sample after its clock
    ready = [(start + N + 1) // CLOCKS + 1 for start in starts]
    turns = [short, 2 * short] if at_border else ready
    want = np.zeros(len(x), dtype=complex)
    want[turns[0] :] = np.convolve(x, first)[turns[0] : len(x)]
    want[turns[1] :] = np.convolve(x, second)[turns[1] : len(x)]
    v = out["out_valid"] == 1
    y, e = (out[k + "_re"][v] + 1j * out[k + "_im"][v] for k in "ye")
    assert len(y) == len(x)
    assert np.abs(y - want).max() < 2
    assert np.abs(e + y - d).max() < 2
    assert not out["load_err"].any()
