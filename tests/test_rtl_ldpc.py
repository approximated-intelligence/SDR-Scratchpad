"""One LDPC decoder for FT8, FST4, FST4W and MSK144: the tables of each code are written while it runs."""

from pathlib import Path

import numpy as np
import pytest
from rtl_bench import ROM, drive


def code(*, name: str) -> tuple[np.ndarray, list[int], list[int]]:
    """Generator, row ends and columns. The ROMs of FST4, FST4W and MSK144 are a download of their own."""
    parts = [ROM / f"{name}_{part}.hex" for part in ("row_end", "edge_col", "g")]
    missing = [p.name for p in parts if not p.exists()]
    if missing:
        pytest.skip(f"put {', '.join(missing)} from the LDPC matrices zip into rtl/rom")
    ends = [
        int(x, 16)
        for x in (ROM / f"{name}_row_end.hex").read_text(encoding="utf-8").split()
    ]
    cols = [
        int(x, 16)
        for x in (ROM / f"{name}_edge_col.hex").read_text(encoding="utf-8").split()
    ]
    rows = (ROM / f"{name}_g.hex").read_text(encoding="utf-8").split()
    return np.array([[int(b) for b in r] for r in rows]), ends, cols


@pytest.mark.parametrize(
    ("name", "k", "n", "sigma"),
    [
        ("ft8_174_91", 91, 174, 0.6),
        ("fst4_240_101", 101, 240, 0.68),
        ("fst4w_240_74", 74, 240, 0.75),
        ("msk144_128_90", 90, 128, 0.45),
    ],
)
def test_every_code_in_one_decoder(
    tmp_path: Path, name: str, k: int, n: int, sigma: float
) -> None:
    g, ends, cols = code(name=name)
    assert g.shape == (k, n)
    h = np.zeros((n - k, n), dtype=int)
    for r, (a, b) in enumerate(zip([0, *ends], ends, strict=False)):
        h[r, cols[a:b]] = 1
    assert not (g @ h.T % 2).any()
    assert (g[:, :k] == np.eye(k, dtype=int)).all()
    rng = np.random.default_rng(3)
    words = rng.integers(0, 2, (6, k)) @ g % 2
    soft = np.clip(
        np.rint(8 * ((1 - 2 * words) + rng.normal(0, sigma, words.shape))), -31, 31
    ).astype(int)
    assert all(((soft < 0) != words).any(axis=1))
    # tables, then six times: load, start, wait, read
    rows = [(1, 0, i, x, 0, 0, 0, 0, 0) for i, x in enumerate(ends)]
    rows += [(1, 1, i, x, 0, 0, 0, 0, 0) for i, x in enumerate(cols)]
    for s in soft:
        rows += [(0, 0, 0, 0, 1, i, int(x), 0, 0) for i, x in enumerate(s)]
        rows += [(0, 0, 0, 0, 0, 0, 0, 1, 0)]
        rows += [(0, 0, 0, 0, 0, i, 0, 0, 1) for i in range(n)]
    names = (
        "tab_we",
        "tab_sel",
        "tab_addr",
        "tab_data",
        "llr_we",
        "_a",
        "llr_in",
        "start",
        "_read",
    )
    widths = (1, 1, 16, 16, 1, 8, 6, 1, 1)
    columns = np.array(rows).T
    out = drive(
        tmp=tmp_path,
        module="ldpc_decoder",
        params={"N_BITS": 240, "N_CHK": 166, "N_EDGE": 720},
        inputs={a: (w, c) for a, w, c in zip(names, widths, columns, strict=True)}
        | {"llr_addr": (8, "_a"), "out_addr": (8, "_a"), "n_chk": (8, n - k)},
        outputs={"out_bit": 1, "valid_cw": 1, "busy": 1, "tab_err": 1},
        hold_until="!busy",
        when="tab_err | (_read & !busy)",
        idle=2,
    )
    assert not out["tab_err"].any()
    assert out["valid_cw"].all()
    assert (out["out_bit"].reshape(6, n) == words).all()


# telemetry messages and their tones on the air, as the program of the inventors of MSK144 prints them
MSK144_FRAMES = [
    (
        "7AED0BE7CC02712F68",
        (
            "110000100100101100111011011011010000010111111101010110011100001001110011"
            "101101100010011010010110110000001110100001000101101001001001101011101000"
        ),
    ),
    (
        "3F92AF5524D58BC0F7",
        (
            "110000111101010000111010101101101010101110001111101010001100001101101101"
            "110101110110010010011110101111000010101011111000100110011110011001100001"
        ),
    ),
    (
        "3039B26A58B40B0FED",
        (
            "110000111111010111000000111110000010100010000110111011011100001101101111"
            "011101010011100010010110001111001010111111111100001101011110110010001001"
        ),
    ),
]


@pytest.mark.parametrize(("message", "tones"), MSK144_FRAMES)
def test_msk144_table_against_real_frames(message: str, tones: str) -> None:
    g, ends, cols = code(name="msk144_128_90")
    bits = [0]
    for k, tone in enumerate(tones):
        bits.append(bits[k] ^ int(tone) ^ k & 1)
    assert bits.pop() == bits[0]
    assert bits[:8] == bits[56:64] == [0, 1, 1, 1, 0, 0, 1, 0]
    word = np.array(bits[8:56] + bits[64:])
    assert "".join(map(str, word[:71])) == f"{int(message, 16):071b}"
    assert (word[:90] @ g % 2 == word).all()
    starts = [0, *ends[:-1]]
    assert not any(word[cols[a:b]].sum() % 2 for a, b in zip(starts, ends, strict=True))


# message, check bits and tones, as the simulator of the inventors of FST4 and FST4W prints them
FST4_FRAMES = [
    (
        "fst4_240_101",
        "00110101011110111101011100011110111110010010000101101110110101000101000101101",
        "111100010001101100100010",
        (
            "01321023021112322112012322310301132321231032011011011322303021310113110132210132"
            "10232020100211222112103132010010002310320122223330310313132003030133200301321023"
        ),
    ),
    (
        "fst4_240_101",
        "00101010001011011110110101100000000000011110001001101111010010100110010101101",
        "100000010001010010110010",
        (
            "01321023033303212321130000012303132210231032013313111320003033113103203101100132"
            "10233302011032333013220113331033122310320130003130010203202220113003220001321023"
        ),
    ),
    (
        "fst4w_240_74",
        "00001001000011011100010111001011011001000111000111",
        "011111101101100011110010",
        (
            "01321023003100212011203213101201212232231032011302203330023300321033222031110132"
            "10233103132023203123200020320210112310320131322202311120302220223232112101321023"
        ),
    ),
    (
        "fst4w_240_74",
        "01101000100010010100001000111011011001011001010011",
        "011010000100100110111101",
        (
            "01321023133030311003023213113110213301231032010313221033103220200110320313100132"
            "10233203201032023010031122221023102310320133232230302210031323120130310001321023"
        ),
    ),
]
SCRAMBLE = (
    "01001010010111101000100110110100101100001000101001111001010101011011111000101"
)


@pytest.mark.parametrize(("name", "message", "check", "tones"), FST4_FRAMES)
def test_fst4_tables_against_real_frames(
    name: str, message: str, check: str, tones: str
) -> None:
    g, ends, cols = code(name=name)
    assert [tones[k : k + 8] for k in range(0, 160, 38)] == [
        "01321023",
        "23103201",
        "01321023",
        "23103201",
        "01321023",
    ]
    cells = "".join(tones[k : k + 30] for k in range(8, 160, 38))
    word = np.array([int(b) for c in cells for b in ("00", "01", "11", "10")[int(c)]])
    sent = message
    if name == "fst4_240_101":
        sent = "".join(
            str(int(a) ^ int(b)) for a, b in zip(message, SCRAMBLE, strict=True)
        )
    assert "".join(map(str, word[: len(sent)])) in (sent, message)
    rest = 0
    for b in [*word[: len(sent)], *[0] * 24]:
        rest = rest << 1 | int(b)
        rest ^= 0x100065B if rest >> 24 else 0
    assert (
        f"{rest:024b}" == "".join(map(str, word[len(sent) : len(sent) + 24])) == check
    )
    assert (word[: len(g)] @ g % 2 == word).all()
    starts = [0, *ends[:-1]]
    assert not any(word[cols[a:b]].sum() % 2 for a, b in zip(starts, ends, strict=True))
