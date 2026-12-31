"""A DVB-T coder written from EN 300 744, a noisy channel for its cells, and dvbt_decoder: the transport stream must come back."""

from pathlib import Path

import numpy as np
import pytest
from rtl_bench import drive
from test_rtl_fec import convolve, rs_encode

RATES = {
    "1/2": ("X1 Y1", 1),
    "2/3": ("X1 Y1 Y2", 2),
    "3/4": ("X1 Y1 Y2 X3", 3),
    "5/6": ("X1 Y1 Y2 X3 Y4 X5", 5),
    "7/8": ("X1 Y1 Y2 Y3 Y4 X5 Y6 X7", 7),
}
DEMUX = {2: (0, 1), 4: (0, 2, 1, 3), 6: (0, 2, 4, 1, 3, 5)}
TURN = (0, 63, 105, 42, 21, 84)
WIRES = {
    11: ((0, 3), (4, 3, 9, 6, 2, 8, 1, 5, 7, 0)),
    13: ((0, 1, 4, 6), (7, 1, 4, 2, 9, 6, 8, 10, 0, 3, 11, 5)),
}


def outer_coder(*, packets: np.ndarray) -> np.ndarray:
    """Energy dispersal, Reed-Solomon and convolutional interleaver, as bits."""
    reg = [int(c) for c in "100101010000000"]
    words = []
    for n, packet in enumerate(packets):
        if n % 8 == 0:
            reg = [int(c) for c in "100101010000000"]
        row = []
        for i, byte in enumerate(packet):
            if i == 0 and n % 8 == 0:
                row.append(0xB8)
                continue
            mask = 0
            for _ in range(8):
                fed = reg[13] ^ reg[14]
                mask = mask << 1 | fed
                reg = [fed, *reg[:-1]]
            row.append(int(byte) if i == 0 else int(byte) ^ mask)
        words.append(rs_encode(data=row, n_par=16, first=0, bits=8))
    stream = np.concatenate(words)
    # what an earlier transmission left in the interleaver
    out = np.random.default_rng(1).integers(0, 256, len(stream), dtype=np.uint8)
    for n in range(len(stream)):
        src = n - (n % 12) * 17 * 12
        out[n] = stream[src] if src >= 0 else out[n]
    return np.unpackbits(out)


def inner_coder(*, bits: np.ndarray, rate: str) -> np.ndarray:
    names, period = RATES[rate]
    bits = bits[: len(bits) // period * period]
    pairs = convolve(bits=bits, polys=(0x4F, 0x6D)).reshape(-1, period, 2)
    picks = [(int(n[1]) - 1, int(n[0] == "Y")) for n in names.split()]
    return np.stack([pairs[:, i, xy] for i, xy in picks], axis=1).ravel()


def places(*, log2_n: int) -> np.ndarray:
    taps, wires = WIRES[log2_n]
    size, cells = 1 << log2_n, 1512 << (log2_n - 11)
    reg, out = 0, []
    for i in range(size):
        if i == 2:
            reg = 1
        elif i > 2:
            fed = sum(reg >> t & 1 for t in taps) & 1
            reg = reg >> 1 | fed << (log2_n - 2)
        h = (i % 2) << (log2_n - 1) | sum(
            (reg >> b & 1) << w for b, w in enumerate(wires)
        )
        if h < cells:
            out.append(h)
    assert sorted(out) == list(range(cells))
    return np.array(out)


def symbols(*, bits: np.ndarray, v: int, log2_n: int) -> np.ndarray:
    """Interleaved cells in units of half the level distance, one row per symbol, lowest carrier first."""
    cells = 1512 << (log2_n - 11)
    count = len(bits) // (cells * v)
    b = np.zeros((count, cells, v), dtype=int)
    for d, e in enumerate(DEMUX[v]):
        b[:, :, e] = bits[: count * cells * v].reshape(count, cells, v)[:, :, d]
    block = b.reshape(count, -1, 126, v)
    a = np.stack([np.roll(block[..., e], -TURN[e], axis=2) for e in range(v)], axis=-1)
    a = a.reshape(count, cells, v)
    out = np.zeros_like(a)
    h = places(log2_n=log2_n)
    out[0::2][:, h] = a[0::2]
    out[1::2] = a[1::2][:, h]
    level = {
        1: lambda y: 1 - 2 * y[0],
        2: lambda y: (1 - 2 * y[0]) * (3 - 2 * y[1]),
        3: lambda y: (1 - 2 * y[0]) * np.choose(2 * y[1] + y[2], [7, 5, 1, 3]),
    }[v // 2]
    re = level([out[..., 2 * i] for i in range(v // 2)])
    im = level([out[..., 2 * i + 1] for i in range(v // 2)])
    return re + 1j * im


@pytest.mark.parametrize(
    ("v", "rate", "log2_n", "snr_db"),
    [
        (2, "1/2", 11, 5.0),
        (4, "3/4", 11, 14.0),
        (6, "2/3", 13, 18.5),
        (6, "5/6", 11, 22.0),
        (6, "7/8", 11, 23.5),
    ],
)
def test_transport_stream_comes_back(
    tmp_path: Path, v: int, rate: str, log2_n: int, snr_db: float
) -> None:
    rng = np.random.default_rng(11)
    packets = rng.integers(0, 256, (34, 188))
    packets[:, 0] = 0x47
    # the stream does not have to begin with a packet
    bits = np.r_[rng.integers(0, 2, 37), outer_coder(packets=packets)]
    sent = symbols(bits=inner_coder(bits=bits, rate=rate), v=v, log2_n=log2_n)
    power = {2: 2, 4: 10, 6: 42}[v]
    sigma = np.sqrt(power / 2 / 10 ** (snr_db / 10))
    noisy = sent + sigma * (
        rng.standard_normal(sent.shape) + 1j * rng.standard_normal(sent.shape)
    )
    cells = np.clip(np.rint(3373 * noisy.view(float)), -131071, 131071).view(complex)
    count, width = sent.shape
    upper = width // 2 + 7
    gap = 26 * width  # 8 MHz channel at 160 MHz: 27 clocks per cell
    rows = count * (width + gap)
    valid, low, end, odd = np.zeros((4, rows), dtype=int)
    re, im = np.zeros((2, rows), dtype=int)
    for n in range(count):
        at = n * (width + gap)
        part = slice(at, at + width)
        valid[part] = 1
        low[at + upper : at + width] = 1
        order = np.r_[cells[n, width - upper :], cells[n, : width - upper]]
        re[part], im[part] = order.real, order.imag
        end[at + width + 3] = 1
        odd[at : at + width + gap] = n % 2
    out = drive(
        tmp=tmp_path,
        module="dvbt_decoder",
        params={"LOG2_N": log2_n},
        inputs={
            "qam": (2, v // 2 - 1),
            "rate": (3, list(RATES).index(rate)),
            "cell_valid": (1, valid),
            "cell_low": (1, low),
            "cell_re": (18, re),
            "cell_im": (18, im),
            "sym_end": (1, end),
            "sym_odd": (1, odd),
        },
        outputs={
            "locked": 1,
            "ts_valid": 1,
            "ts_first": 1,
            "ts_error": 1,
            "ts_data": 8,
            "lost": 1,
        },
        idle=20000,
    )
    on = out["ts_valid"] == 1
    got = np.array(
        out["ts_data"][on][: np.count_nonzero(on) // 188 * 188].reshape(-1, 188),
        dtype=int,
    )
    assert not (out["lost"] == 1).any()
    assert not (out["ts_error"][on] == 1).any()
    assert len(got) >= 4
    first = int(np.flatnonzero((packets == got[0]).all(axis=1))[0])
    assert (got == packets[first : first + len(got)]).all()
