"""Every decoder corrects what its code allows and says so when it can not."""

import itertools
from pathlib import Path

import numpy as np
import pytest
from rtl_bench import ROM, drive

GOLAY_P = [
    int(x, 16) for x in (ROM / "golay24_p.hex").read_text(encoding="utf-8").split()
]


def golay(data: int) -> int:
    check = sum(((data & p).bit_count() & 1) << r for r, p in enumerate(GOLAY_P))
    return data << 12 | check


def test_golay_corrects_every_pattern_of_three(tmp_path: Path) -> None:
    rng = np.random.default_rng(1)
    flips = [f for n in range(4) for f in itertools.combinations(range(24), n)]
    four = [tuple(rng.choice(24, 4, replace=False)) for _ in range(300)]
    data = rng.integers(0, 4096, len(flips) + len(four))
    words = [
        golay(int(d)) ^ sum(1 << int(b) for b in f)
        for d, f in zip(data, flips + four, strict=True)
    ]
    # a word waits while the decoder is busy, so every second row is empty
    rows = np.zeros(2 * len(words), dtype=object)
    rows[::2] = words
    out = drive(
        tmp=tmp_path,
        module="golay24",
        inputs={"in_valid": (1, np.arange(len(rows)) % 2 == 0), "cw_in": (24, rows)},
        outputs={"busy": 1, "done": 1, "uncorr": 1, "data_out": 12, "cw_enc": 24},
        hold_until="!busy",
        idle=40,
    )
    done = out["done"] == 1
    assert list(out["uncorr"][done]) == [0] * len(flips) + [1] * len(four)
    assert list(out["data_out"][done][: len(flips)]) == list(data[: len(flips)])


CODES = {
    "PSK31": (5, (0x19, 0x17)),
    "K = 7, 133 first": (7, (0x6D, 0x4F)),
    "DVB-T": (7, (0x4F, 0x6D)),
    "DAB": (7, (0x6D, 0x4F, 0x53, 0x6D)),
}


def convolve(*, bits: np.ndarray, polys: tuple[int, ...]) -> np.ndarray:
    state, out = 0, []
    for b in bits:
        state = (state << 1 | int(b)) & 0x7F
        out.append([(state & p).bit_count() & 1 for p in polys])
    return np.array(out)


@pytest.mark.parametrize("module", ["viterbi_conv", "viterbi_serial"])
@pytest.mark.parametrize("name", CODES)
def test_viterbi(tmp_path: Path, name: str, module: str) -> None:
    _, polys = CODES[name]
    rng = np.random.default_rng(2)
    frames = []
    for length in (40, 700):
        bits = np.r_[rng.integers(0, 2, length), np.zeros(6, dtype=int)]
        frames.append(bits)
    soft, flush = [], []
    for bits in frames:
        level = 1.0 - 2.0 * convolve(bits=bits, polys=polys)
        noisy = np.clip(
            np.round(4 * (level + 0.6 * rng.standard_normal(level.shape))), -7, 7
        )
        for row in noisy.astype(int):
            row_all = [*row, *[0] * (4 - len(polys))]
            soft.append(sum((int(v) & 15) << 4 * i for i, v in enumerate(row_all)))
            flush.append(0)
        flush[-1] = 1
        soft.append(0)
        flush.append(0)
    valid = np.ones(len(soft), dtype=int)
    valid[np.flatnonzero(flush) + 1] = 0
    poly = sum(p << 7 * i for i, p in enumerate(polys))
    out = drive(
        tmp=tmp_path,
        module=module,
        params={"TB_LEN": 64},
        inputs={
            "clr": (1, 0),
            "poly": (28, poly),
            "sym_valid": (1, valid),
            "llr": (16, soft),
            "flush": (1, flush),
        },
        outputs={"busy": 1, "bit_valid": 1, "bit_out": 1},
        hold_until="!busy",
        idle=5000,
    )
    got = out["bit_out"][out["bit_valid"] == 1]
    sent = np.concatenate(frames)
    assert len(got) == len(sent)
    assert np.count_nonzero(got != sent) == 0


def fano_code(*, bits: np.ndarray) -> np.ndarray:
    state, out = 0, []
    for b in bits:
        state = (state << 1 | int(b)) & 0xFFFFFFFF
        out.append([(state & p).bit_count() & 1 for p in (0xF2D05351, 0xE4613C47)])
    return np.array(out)


@pytest.mark.parametrize("sigma", [0.0, 0.55, 0.75])
def test_fano_finds_the_message_in_noise(tmp_path: Path, sigma: float) -> None:
    rng = np.random.default_rng(int(sigma * 100))
    bits = np.r_[rng.integers(0, 2, 50), np.zeros(31, dtype=int)]
    level = 1.0 - 2.0 * fano_code(bits=bits)
    soft = np.clip(
        np.round(4 * (level + sigma * rng.standard_normal(level.shape))), -7, 7
    )
    out = drive(
        tmp=tmp_path,
        module="fano_seq",
        inputs={
            "sym_we": (1, [1] * 81 + [0]),
            "sym_addr": (7, [*range(81), 0]),
            "s0_in": (4, [*soft[:, 0].astype(int), 0]),
            "s1_in": (4, [*soft[:, 1].astype(int), 0]),
            "start": (1, [0] * 81 + [1]),
        },
        outputs={"done": 1, "timeout": 1, "bits_out": 81},
        idle=200000,
        idle_until="done",
    )
    assert out["done"][-2] == 1 or out["done"][-1] == 1
    assert out["timeout"][-1] == 0
    assert out["bits_out"][-1] == sum(int(b) << i for i, b in enumerate(bits))


def gf_tables(*, bits: int) -> tuple[list[int], list[int]]:
    poly, order = (0x43, 63) if bits == 6 else (0x11D, 255)
    exp, log, x = [], [0] * 256, 1
    for i in range(order):
        exp.append(x)
        log[x] = i
        x <<= 1
        if x > order:
            x ^= poly
    return exp * 3, log


def rs_encode(*, data: list[int], n_par: int, first: int, bits: int) -> list[int]:
    exp, log = gf_tables(bits=bits)

    def mul(a: int, b: int) -> int:
        return exp[log[a] + log[b]] if a and b else 0

    gen = [1]
    for r in range(n_par):
        root = exp[first + r]
        gen = [a ^ mul(b, root) for a, b in zip([*gen, 0], [0, *gen], strict=True)]
    rest = [*data, *[0] * n_par]
    for i in range(len(data)):
        lead = rest[i]
        for j, g in enumerate(gen):
            rest[i + j] ^= mul(lead, g)
    return [*data, *rest[len(data) :]]


RS_CODES = {
    "DVB-T": (8, 204, 16, 0, 16),
    "DAB+": (8, 120, 10, 0, 10),
    "FX.25": (8, 255, 16, 1, 16),
    "JT65": (6, 63, 51, 3, 50),
}


@pytest.mark.parametrize("name", RS_CODES)
def test_reed_solomon(tmp_path: Path, name: str) -> None:
    bits, n, n_par, first, used = RS_CODES[name]
    t = used // 2
    rng = np.random.default_rng(3)
    sent, received, wrong = [], [], [0, 1, t - 1, t, t + 3, t, 0]
    for count in wrong:
        data = [int(v) for v in rng.integers(0, 1 << bits, n - n_par)]
        word = rs_encode(data=data, n_par=n_par, first=first, bits=bits)
        hurt = list(word)
        for p in rng.choice(n, count, replace=False):
            hurt[p] ^= int(rng.integers(1, 1 << bits))
        sent.append(hurt if count > t else word)
        received.extend(hurt)
    last = np.arange(len(received)) % n == n - 1
    out = drive(
        tmp=tmp_path,
        module="rs_decoder",
        params={"T_MAX": max(t, 8)},
        inputs={
            "gf64": (1, int(bits == 6)),
            "n_par": (6 if t > 8 else 5, used),
            "first_root": (8, first),
            "in_valid": (1, np.ones(len(received), dtype=int)),
            "in_data": (8, received),
            "in_last": (1, last),
            "out_ready": (1, 1),
        },
        outputs={
            "in_ready": 1,
            "out_valid": 1,
            "out_data": 8,
            "out_last": 1,
            "uncorr": 1,
            "err_count": 6,
        },
        hold_until="in_ready",
        idle=30000,
    )
    v = out["out_valid"] == 1
    words = np.array(out["out_data"][v]).reshape(-1, n)
    ends = v & (out["out_last"] == 1)
    assert list(out["uncorr"][ends]) == [int(c > t) for c in wrong]
    assert words.tolist() == sent
    assert [
        c for c, w in zip(out["err_count"][ends], wrong, strict=True) if w <= t
    ] == [w for w in wrong if w <= t]
    if name == "DVB-T":
        # a packet has to be done before the next one is in, at 31.67 Mbit/s and 160 MHz
        ready_after = np.flatnonzero(ends)
        assert np.diff(ready_after).max() < 204 * 8 / 31.67e6 * 160e6
