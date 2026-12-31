"""DAB mode I frames with random bits through dab_remod: the soft bits and the clean signal must come back."""

from pathlib import Path

import numpy as np
from rtl_bench import drive
from test_rtl_fec import convolve

N, SYM, NULL = 2048, 2552, 2656


def carriers() -> np.ndarray:
    """Place in the transform of QPSK symbol n: the frequency interleaver of EN 300 401 for mode I."""
    d, out = 0, []
    for _ in range(N):
        if 256 <= d <= 1792 and d != 1024:
            out.append((d - 1024) % N)
        d = (13 * d + 511) % N
    return np.array(out)


def frames(
    *, rng: np.random.Generator, count: int, symbols: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Signal of rms 1, bits (frame, symbol, bit) and phase reference in quarter turns, carrier -768 first."""
    place = carriers()
    k = np.r_[-768:0, 1:769]
    ref = rng.integers(0, 4, 1536)
    bits = rng.integers(0, 2, (count, symbols - 1, 3072))
    sent = []
    for f in range(count):
        cell = np.zeros(N, complex)
        cell[k % N] = 1j**ref
        spectra = [cell]
        for row in bits[f]:
            cell = cell.copy()
            cell[place] *= ((1 - 2 * row[:1536]) + 1j * (1 - 2 * row[1536:])) / np.sqrt(
                2
            )
            spectra.append(cell)
        t = np.fft.ifft(np.array(spectra), axis=1) * N / np.sqrt(1536)
        sent += [np.hstack([t[:, -(SYM - N) :], t]).ravel(), np.zeros(NULL)]
    return np.concatenate(sent), bits, ref


def table() -> tuple[np.ndarray, np.ndarray]:
    a = 2 * np.pi * np.arange(512) / N
    return np.rint((2**17 - 1) * np.cos(a)).astype(int), np.rint(
        (2**17 - 1) * np.sin(a)
    ).astype(int)


def test_dab_frames_come_back(tmp_path: Path) -> None:
    rng = np.random.default_rng(5)
    symbols, count, late = 6, 5, 40
    clean, bits, ref = frames(rng=rng, count=count, symbols=symbols)
    t = np.arange(len(clean))
    # an echo, 30 Hz too high, a start that is 40 samples late, 14 dB signal to noise
    echo = clean + 0.4j * np.r_[np.zeros(37), clean[:-37]]
    air = 3000 * echo * np.exp(2j * np.pi * (30 / 2.048e6 * t + 0.1))
    sigma = 3000 / np.sqrt(2) * 10 ** (-14 / 20)
    x = np.rint(
        air + sigma * (rng.standard_normal(len(t)) + 1j * rng.standard_normal(len(t)))
    )[late:]
    cos, sin = table()
    load = 1540
    pad = np.zeros(load, dtype=int)
    head = np.arange(load)
    out = drive(
        tmp=tmp_path,
        module="dab_remod",
        params={"SYMBOLS": symbols},
        inputs={
            "run": (1, np.r_[pad, np.ones(len(x), dtype=int)]),
            "tw_we": (1, np.r_[(head < 512).astype(int), 0 * t[late:]]),
            "pr_we": (1, np.r_[(head < 1536).astype(int), 0 * t[late:]]),
            "tab_addr": (16, np.r_[head, 0 * t[late:]]),
            "tab_a": (18, np.r_[cos, pad[512:], 0 * t[late:]]),
            # the phase reference has only two bits and shares the word with the sine
            "tab_b": (18, np.r_[(sin & ~3) | ref[:512], ref[512:], pad[1536:], 0 * t[late:]]),
            "in_re": (16, np.r_[pad, x.real.astype(int)]),
            "in_im": (16, np.r_[pad, x.imag.astype(int)]),
            "in_valid": (1, "run & `TICK(70)"),
            "nco": (32, 0),
            "track_nco": (1, 1),
            "track_clock": (1, 1),
        },
        outputs={
            "out_valid": 1, "out_re": -16, "out_im": -16, "soft_valid": 1, "soft_sym": 7, "soft_n": 11, "soft_re": -4, "soft_im": -4,
            "sym_valid": 1, "sym_freq": -32, "frame_shift": -8, "late": 1, "ovf": 1,
        },
        hold_until="!run || `TICK(70)",
        when="out_valid | soft_valid | sym_valid | late | ovf",
    )  # fmt: skip
    assert not out["late"].any()
    assert not out["ovf"].any()
    on = out["soft_valid"] == 1
    soft = np.stack([out["soft_re"][on], out["soft_im"][on]], axis=1).astype(int)
    soft = (
        soft[: len(soft) // 1536 * 1536]
        .reshape(-1, 1536, 2)
        .transpose(0, 2, 1)
        .reshape(-1, 3072)
    )
    want = bits.reshape(-1, 3072)[: len(soft)]
    assert len(soft) >= (count - 1) * (symbols - 1)
    errors = ((soft < 0) != want).mean(axis=1)
    assert errors[: symbols - 1].max() < 0.02
    assert errors[symbols - 1 :].max() < 0.01
    tuned = out["sym_freq"][out["sym_valid"] == 1][-1] * 2.048e6 / 2**32
    assert abs(tuned - 30) < 2
    # 40 samples late, and the echo moves the mean delay by 6
    assert out["frame_shift"][out["sym_valid"] == 1][-1] in (-1, 0, 1)
    y = (out["out_re"] + 1j * out["out_im"])[out["out_valid"] == 1].astype(complex)[
        2 * SYM :
    ]
    frame = symbols * SYM + NULL
    sent = clean * np.exp(2j * np.pi * 30 / 2.048e6 * t)
    for f in range(1, count - 1):
        a, b = f * frame + 300, f * frame + symbols * SYM - 300
        want, back = sent[a + late - 6 : b + late - 6], y[a:b]
        gain = np.vdot(want, back) / np.vdot(want, want)
        clean_db = 10 * np.log10(
            np.mean(abs(gain * want) ** 2) / np.mean(abs(back - gain * want) ** 2)
        )
        assert clean_db > 28
        assert not y[f * frame + symbols * SYM + 100 : (f + 1) * frame - 100].any()


def vectors() -> list[int]:
    """Puncturing vectors 1 to 24: each has one more coded bit per 8 data bits than the one before it."""
    kept = [1] * 8
    out = []
    for level in (2, 3, 4):
        for group in (0, 4, 2, 6, 1, 5, 3, 7):
            kept[group] = level
            out.append(int("".join("1" * k + "0" * (4 - k) for k in kept), 2))
    return out


def channel_code(
    *, data: np.ndarray, parts: list[tuple[int, int]], tail: int
) -> np.ndarray:
    """Energy dispersal, code 133 171 145 133 and puncturing of one frame of bits."""
    reg, mask = [1] * 9, []
    for _ in data:
        fed = reg[8] ^ reg[4]
        mask.append(fed)
        reg = [fed, *reg[:8]]
    coded = convolve(
        bits=np.r_[data ^ np.array(mask), np.zeros(6, dtype=int)],
        polys=(0x6D, 0x4F, 0x53, 0x6D),
    ).ravel()
    keep = "".join(f"{v:032b}" * 4 * n for n, v in parts) + f"{tail:024b}"
    assert len(keep) == len(coded)
    return coded[np.frombuffer(keep.encode(), dtype=np.uint8) == ord("1")]


def test_dab_decoder_gives_the_bytes_back(tmp_path: Path) -> None:
    rng = np.random.default_rng(8)
    v = vectors()
    tail = 0xCCCCCC
    first, units, n_frames = 100, 24, 20
    # 32 kbit/s at rate 1/2 in 24 units, and the fast information channel at rate 1/3
    msc = [(21, v[7]), (3, v[6])]
    fic = [(21, v[15]), (3, v[14])]
    logical = rng.integers(0, 2, (n_frames, 768))
    sent = np.array([channel_code(data=d, parts=msc, tail=tail) for d in logical])
    assert sent.shape[1] == units * 64
    late = np.array([int(f"{i % 16:04b}"[::-1], 2) for i in range(units * 64)])
    info = rng.integers(0, 2, (n_frames // 4 * 4, 768))
    rows = []
    for frame in range(n_frames // 4):
        coded = np.concatenate(
            [
                channel_code(data=d, parts=fic, tail=tail)
                for d in info[4 * frame : 4 * frame + 4]
            ]
        )
        for sym in range(1, 76):
            bits = rng.integers(0, 2, 3072)
            use = np.zeros(1536, dtype=bool)
            if sym <= 3:
                bits, use[:] = coded[3072 * (sym - 1) : 3072 * sym], True
            else:
                cif, row = 4 * frame + (sym - 4) // 18, (sym - 4) % 18
                place = np.arange(units * 64) + first * 64 - row * 3072
                here = (place >= 0) & (place < 3072)
                source = cif - late[here]
                old = source >= 0
                bits[place[here][old]] = sent[source[old], np.flatnonzero(here)[old]]
                use[place[here] % 1536] = True
            use[1535] = True
            n = np.flatnonzero(use)
            level = (
                np.rint(3.5 * (1 - 2 * bits) + rng.normal(0, 2.2, 3072))
                .clip(-7, 7)
                .astype(int)
            )
            rows.append(np.stack([0 * n + sym, n, level[n], level[n + 1536]], axis=1))
    cells = np.concatenate(rows)
    table = [(i, x) for base, parts in ((0, msc), (16, fic)) for i, x in
             [(base + k, parts[k][0] if k < len(parts) else 0) for k in range(4)]
             + [(base + 4 + k, p[1]) for k, p in enumerate(parts)] + [(base + 8, tail)]]  # fmt: skip
    pad, body = np.zeros(len(table), dtype=int), np.zeros(len(cells), dtype=int)
    out = drive(
        tmp=tmp_path,
        module="dab_decoder",
        inputs={
            "set_we": (1, np.r_[pad + 1, body]),
            "set_addr": (5, np.r_[[a for a, _ in table], body]),
            "set_data": (32, np.r_[[int(x) for _, x in table], body]),
            "_go": (1, np.r_[pad, body + 1]),
            "soft_valid": (1, "_go & `TICK(48)"),
            "soft_sym": (7, np.r_[pad, cells[:, 0]]),
            "soft_n": (11, np.r_[pad, cells[:, 1]]),
            "soft_re": (4, np.r_[pad, cells[:, 2]]),
            "soft_im": (4, np.r_[pad, cells[:, 3]]),
            "on": (1, 1),
            "cu_first": (10, first),
            "cu_count": (10, units),
        },
        outputs={
            "out_valid": 1,
            "out_fic": 1,
            "out_first": 1,
            "out_last": 1,
            "out_data": 8,
            "lost": 1,
        },
        hold_until="!_go || `TICK(48)",
        when="out_valid | lost",
        idle=50000,
    )
    assert not out["lost"].any()
    for channel, want in ((1, info), (0, logical)):
        on = out["out_fic"] == channel
        got = out["out_data"][on].astype(int).reshape(-1, 96)
        assert len(got) == (len(want) if channel else n_frames - 15)
        assert (got == np.packbits(want.astype(np.uint8), axis=1)[: len(got)]).all()
        assert (out["out_first"][on].reshape(-1, 96)[:, 0] == 1).all()
        assert (out["out_last"][on].reshape(-1, 96)[:, 95] == 1).all()
