"""Feeds dvbt_remod with DVB-T symbols: two symbols later they must come out again, in phase and without the noise."""

import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
RTL = sorted(p for d in ("dsp", "mem", "ofdm") for p in (ROOT / "rtl" / d).glob("*.v"))
SYM = 2048 + 256
CORDIC = 1.646760258
GAIN = 2048 / 128 * CORDIC**2 / 2  # what the module puts out for one cell of size 1
pytestmark = pytest.mark.skipif(
    shutil.which("iverilog") is None, reason="needs iverilog"
)

DVBT = """dvbt_remod #(.LOG2_N(11)) dut (.clk(clk), .rst(rst), .run(run), .nco(32'd0), .sp0(2'd0), .dc_zero(1'b0),
        .track_clock(1'b0), .tw_we(tw_we), .tw_first(first), .eq_we(eq_we), .eq_first(first), .tab_a(ta), .tab_b(tb),
        .in_valid(iv), .in_re(ir), .in_im(ii), .out_valid(ov), .out_re(qr), .out_im(qi), .row_first(4'd0),
        .row_auto(1'b0), .row_done(1'b0), .row_adr(8'd0), .late(late));"""

TB = """
module tb;
    reg clk = 0, rst = 1, run = 0, tw_we = 0, eq_we = 0, first = 0, iv = 0;
    reg [17:0] ta = 0, tb = 0;
    reg signed [15:0] ir = 0, ii = 0;
    wire ov, late;
    wire signed [15:0] qr, qi;
    always #5 clk = ~clk;
    reg [35:0] tw[0:512-1], eq[0:1705-1];
    reg [31:0] x[0:6911-1];
    INST
    integer i;
    integer f;
    always @(negedge clk) if (ov) $fwrite(f, "%0d %0d\\n", qr, qi);
    always @(negedge clk) if (run && late === 1'b1) $fwrite(f, "late\\n");
    initial begin
        $readmemh("tw.hex", tw); $readmemh("eq.hex", eq); $readmemh("x.hex", x);
        f = $fopen("out.txt", "w");
        repeat (4) @(negedge clk);
        rst = 0;
        for (i = 0; i < 512; i = i + 1) begin
            tw_we = 1; first = (i == 0); {ta, tb} = tw[i]; @(negedge clk);
        end
        tw_we = 0;
        for (i = 0; i < 1705; i = i + 1) begin
            eq_we = 1; first = (i == 0); {ta, tb} = eq[i]; @(negedge clk);
        end
        eq_we = 0; run = 1; @(negedge clk);
        for (i = 0; i < 6911; i = i + 1) begin
            iv = 1; {ir, ii} = x[i]; @(negedge clk);
            iv = 0; repeat (i >= 2304 && i < 5900 ? 12 : 1) @(negedge clk);
        end
        $fclose(f);
        $finish;
    end
endmodule
""".replace("INST", DVBT)


def words(*, re_part: np.ndarray, im_part: np.ndarray, width: int) -> str:
    mask = (1 << width) - 1
    pairs = zip(re_part.astype(int).tolist(), im_part.astype(int).tolist(), strict=True)
    return "".join(f"{(a & mask) << width | (b & mask):x}\n" for a, b in pairs)


def simulate(*, tmp: Path, x: np.ndarray, eq: int) -> np.ndarray:
    a = 2 * np.pi * np.arange(512) / 2048
    q = 2**17 - 1
    cos, sin = np.rint(q * np.cos(a)), np.rint(q * np.sin(a))
    flat = np.full(1705, eq)
    (tmp / "tw.hex").write_text(words(re_part=cos, im_part=sin, width=18))
    (tmp / "eq.hex").write_text(words(re_part=flat, im_part=0 * flat, width=18))
    (tmp / "x.hex").write_text(
        words(re_part=np.rint(x.real), im_part=np.rint(x.imag), width=16)
    )
    (tmp / "tb.v").write_text(TB)
    cmd = ["iverilog", "-g2005", "-s", "tb", "-o", "tb.vvp", "tb.v", *map(str, RTL)]
    subprocess.run(cmd, cwd=tmp, check=True)
    subprocess.run(["vvp", "tb.vvp"], cwd=tmp, check=True, capture_output=True)
    text = (tmp / "out.txt").read_text()
    assert "late" not in text
    out = np.array(text.split(), dtype=float).reshape(-1, 2)
    return out[:, 0] + 1j * out[:, 1]


def dvbt_cells(*, rng: np.random.Generator, count: int) -> np.ndarray:
    """2K symbols in units of half the 64-QAM grid, carriers -852 to 852, pilots and TPS as in EN 300 744."""
    source = (ROOT / "rtl/ofdm/dvbt_remod.v").read_text(encoding="utf-8")
    pilots, tps = (
        [int(k) for k in re.findall(r"11'd(\d+)", m)]
        for m in re.findall(r"\n([^\n]*): carrier = 2'b(?:01|10);", source)
    )
    k = np.arange(1705)
    reg, prbs = 0x7FF, []
    for _ in k:
        prbs.append(reg >> 10)
        reg = (reg << 1 & 0x7FF) | (reg >> 10 ^ reg >> 8) & 1
    sign = 1 - 2 * np.array(prbs)
    level = np.arange(-7, 8, 2)
    cells = rng.choice(level, (count, 1705)) + 1j * rng.choice(level, (count, 1705))
    for n in range(count):
        cells[n, tps] = sign[tps] * np.sqrt(42) * (1 - 2 * (n & 1))
        known = np.isin(k, [*pilots, 1704]) | (k % 12 == 3 * (n % 4))
        cells[n, known] = sign[known] * np.sqrt(42) * 4 / 3
    return cells


@pytest.mark.slow
def test_dvbt_remod_returns_clean_symbols(tmp_path: Path) -> None:
    rng = np.random.default_rng(2)
    bins = np.zeros((3, 2048), complex)
    bins[:, np.arange(-852, 853)] = dvbt_cells(rng=rng, count=3)
    t = np.fft.ifft(bins, axis=1) * 2048
    clean = GAIN * np.hstack([t[:, -256:], t]).ravel()
    # a constant phase and a slow turn must come back as well
    clean = clean * np.exp(
        1j * (0.3 + 2 * np.pi * 0.004 * np.arange(len(clean)) / 2048)
    )
    noise = rng.normal(0, 60, (2, len(clean)))
    eq = round(2048 * 2**14 / (64 * CORDIC**2 * GAIN))
    got = simulate(tmp=tmp_path, x=clean + noise[0] + 1j * noise[1], eq=eq)
    # the phase is known from the middle of the first symbol on
    part = slice(1152, 2280)
    want, back = clean[part], got[2 * SYM :][part]
    error = np.sum(np.abs(back - want) ** 2)
    assert 10 * np.log10(np.sum(np.abs(want) ** 2) / error) > 38
    assert np.sum(np.abs(noise[:, part]) ** 2) > 3 * error
