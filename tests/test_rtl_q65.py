"""Q65: frame, check bits and code against the worked example of the G4JNT description, and the decoder on noisy tones."""

from pathlib import Path

import numpy as np
import pytest
from rtl_bench import ROOT, run_text

EXAMPLE = [13, 63, 22, 63, 36, 8, 6, 57, 56, 24, 38, 26, 0, 47, 38]
CHECKS = [
    int(v)
    for v in [
        "47",
        "55",
        "8",
        "44",
        "22",
        "22",
        "14",
        "35",
        "19",
        "23",
        "3",
        "58",
        "29",
        "33",
        "61",
        "55",
        "55",
        "15",
        "51",
        "21",
        "11",
        "3",
        "28",
        "40",
        "40",
        "60",
        "34",
        "59",
        "4",
        "30",
        "8",
        "4",
        "34",
        "46",
        "40",
        "51",
        "33",
        "33",
        "6",
        "15",
        "17",
        "28",
        "46",
        "30",
        "43",
        "32",
        "24",
        "25",
        "26",
        "36",
    ]
]
# telemetry 7FEDCBA98765432101 as the program of the inventors of Q65 prints it
WORD = [
    int(v)
    for v in [
        "63",
        "61",
        "46",
        "23",
        "20",
        "48",
        "59",
        "10",
        "33",
        "36",
        "8",
        "3",
        "16",
        "15",
        "5",
        "15",
        "63",
        "40",
        "60",
        "57",
        "36",
        "0",
        "54",
        "11",
        "19",
        "2",
        "8",
        "5",
        "42",
        "27",
        "0",
        "6",
        "49",
        "34",
        "42",
        "33",
        "17",
        "20",
        "8",
        "24",
        "38",
        "51",
        "29",
        "32",
        "35",
        "13",
        "31",
        "26",
        "50",
        "9",
        "26",
        "0",
        "11",
        "27",
        "48",
        "29",
        "34",
        "43",
        "1",
        "26",
        "41",
        "8",
        "52",
        "48",
        "60",
    ]
]
TONES = [
    int(v)
    for v in [
        "0",
        "64",
        "62",
        "47",
        "24",
        "21",
        "49",
        "60",
        "0",
        "11",
        "34",
        "0",
        "0",
        "37",
        "0",
        "9",
        "4",
        "17",
        "16",
        "64",
        "41",
        "0",
        "0",
        "61",
        "58",
        "0",
        "0",
        "37",
        "1",
        "55",
        "12",
        "20",
        "0",
        "3",
        "0",
        "9",
        "6",
        "0",
        "43",
        "28",
        "1",
        "7",
        "50",
        "35",
        "43",
        "0",
        "34",
        "18",
        "21",
        "0",
        "9",
        "25",
        "39",
        "52",
        "0",
        "30",
        "33",
        "36",
        "14",
        "0",
        "32",
        "0",
        "27",
        "51",
        "10",
        "0",
        "27",
        "1",
        "0",
        "12",
        "28",
        "49",
        "30",
        "0",
        "35",
        "0",
        "44",
        "2",
        "27",
        "42",
        "9",
        "53",
        "49",
        "61",
        "0",
    ]
]
BENCH = """`timescale 1ns/1ps
module tb;
    reg clk = 0, rst = 1; always #5 clk = ~clk;
    reg [9:0] t[0:50]; reg [15:0] p[0:%d]; integer n, w, f;
    reg tw = 0, iw = 0, go = 0; reg [5:0] ta = 0; reg [9:0] td = 0; reg [12:0] a = 0; reg [15:0] d = 0; reg [3:0] oa = 0;
    wire busy, done, valid, fw, fs, fd; wire [5:0] it, od, fa, fo; wire signed [17:0] fi; wire signed [23:0] fq;
    gf64_ra_decoder dut (.clk(clk), .rst(rst), .tab_we(tw), .tab_addr(ta), .tab_data(td), .in_we(iw), .in_addr(a), .in_data(d), .start(go),
        .max_iter(6'd30), .busy(busy), .done(done), .valid(valid), .iterations(it), .out_addr(oa), .out_data(od), .fht_we(fw),
        .fht_in_addr(fa), .fht_in(fi), .fht_start(fs), .fht_done(fd), .fht_out_addr(fo), .fht_out(fq));
    fht_engine #(.IN_W(18)) u_h (.clk(clk), .rst(rst), .in_valid(fw), .in_addr(fa), .in_data(fi), .start(fs), .busy(), .done(fd), .out_addr(fo), .out_data(fq));
    initial begin
        $readmemh("%s", t); $readmemh("%s", p); f = $fopen("%s");
        repeat (4) @(posedge clk); #1 rst = 0;
        for (n = 0; n < 51; n = n + 1) begin tw = 1; ta = n; td = t[n]; @(posedge clk); #1; end
        tw = 0;
        for (w = 0; w < %d; w = w + 1) begin
            for (n = 0; n < 4160; n = n + 1) begin iw = 1; a = n; d = p[4160 * w + n]; @(posedge clk); #1; end
            iw = 0; go = 1; @(posedge clk); #1 go = 0;
            while (busy) @(posedge clk);
            #1 $fwrite(f, "%%0d %%0d %%0d", valid, it, $time / 10);
            for (n = 0; n < 15; n = n + 1) begin oa = n; #1 $fwrite(f, " %%0d", od); end
            $fwrite(f, "\\n");
            @(posedge clk); #1;
        end
        $finish;
    end
endmodule
"""


def steps() -> list[tuple[int, int]]:
    rom = ROOT / "rtl/rom"
    names = [rom / f"q65_65_15_ra_{part}.hex" for part in ("idx", "wlog")]
    if not all(n.exists() for n in names):
        pytest.skip(
            f"{names[0].name} and {names[1].name} are not in rtl/rom, they come in the archive with the code tables"
        )
    idx, log = (
        [int(w, 16) for w in n.read_text(encoding="utf-8").split()] for n in names
    )
    return list(zip(idx, log, strict=True))


def times_power(*, a: int, power: int) -> int:
    for _ in range(power):
        a = a << 1 ^ (0x43 if a & 32 else 0)
    return a


def encode(*, message: list[int]) -> list[int]:
    acc, out = 0, list(message)
    for i, w in steps():
        acc ^= times_power(a=message[i], power=w)
        out.append(acc)
    assert out.pop() == 0
    return out


def check_symbols(*, symbols: list[int]) -> list[int]:
    rest = 0
    for bit in [*(s >> k & 1 for s in symbols for k in range(6)), *[0] * 12]:
        rest = rest << 1 | bit
        rest ^= 0x180F if rest >> 12 else 0
    return [
        sum((v >> k & 1) << 5 - k for k in range(6)) for v in (rest >> 6, rest & 63)
    ]


def test_example_of_the_description() -> None:
    assert check_symbols(symbols=EXAMPLE[:13]) == EXAMPLE[13:]
    assert encode(message=EXAMPLE) == EXAMPLE + CHECKS


def test_real_frame() -> None:
    assert check_symbols(symbols=WORD[:13]) == WORD[13:15]
    assert encode(message=WORD[:15]) == WORD
    sync = [
        int(v, 16)
        for v in (ROOT / "rtl/rom/q65_sync_pos.hex").read_text(encoding="utf-8").split()
    ]
    rest = iter(WORD[:13] + WORD[15:])
    assert [0 if n in sync else next(rest) + 1 for n in range(85)] == TONES


def test_noisy_tones(tmp_path: Path) -> None:
    rng = np.random.default_rng(65)
    count, snr = 5, 10 ** (5.0 / 10)
    words, rows = [], []
    for k in range(count):
        symbols = EXAMPLE[:13] if k == 0 else [int(v) for v in rng.integers(0, 64, 13)]
        word = encode(message=symbols + check_symbols(symbols=symbols))
        words.append(word)
        noise = (rng.normal(size=(65, 64)) + 1j * rng.normal(size=(65, 64))) / np.sqrt(
            2
        )
        # the last word is noise alone
        noise[np.arange(65), word] += (
            np.sqrt(snr) * np.exp(2j * np.pi * rng.random(65)) * (k < count - 1)
        )
        power = abs(noise) ** 2
        # likelihood of a tone of known strength in noise of power 1
        like = np.i0(2 * np.sqrt(snr * power))
        power[13:15], like[13:15] = 0, 0
        wrong = (power.argmax(axis=1) != word).sum() - 2
        assert k == count - 1 or wrong >= 5, "the test has to be a test"
        rows.append(
            np.rint(65535 * like / np.maximum(like.max(axis=1, keepdims=True), 1e-9))
            .astype(int)
            .ravel()
        )
    (tmp_path / "t.hex").write_text(
        "\n".join(f"{i << 6 | w:x}" for i, w in steps()) + "\n", encoding="utf-8"
    )
    (tmp_path / "p.hex").write_text(
        "\n".join(f"{v:x}" for v in np.concatenate(rows)) + "\n", encoding="utf-8"
    )
    names = (tmp_path / "t.hex", tmp_path / "p.hex", tmp_path / "out.txt")
    run_text(tmp=tmp_path, bench=BENCH % (count * 4160 - 1, *names, count))
    out = [
        [int(v) for v in line.split()]
        for line in names[2].read_text(encoding="utf-8").splitlines()
    ]
    print([o[:3] for o in out])
    assert [o[0] for o in out] == [1] * (count - 1) + [0]
    for o, w in zip(out[:-1], words, strict=False):
        assert o[3:] == w[:15]
