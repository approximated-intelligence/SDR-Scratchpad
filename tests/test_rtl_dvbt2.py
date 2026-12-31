"""DVB-T2: the transform that does four words per clock, and the symbols that must come out clean again."""

import shutil
from pathlib import Path

import dvbt2_setup
import numpy as np
import pytest
from rtl_bench import drive, run_text
from rtl_bus import Bus, pairs, recorded
from test_broadcast_core import TAPS, tune, wide
from test_rtl_receivers import low_pass, split, tables

pytestmark = pytest.mark.skipif(
    shutil.which("iverilog") is None, reason="needs iverilog"
)


def words(*, z: np.ndarray, width: int) -> str:
    mask = (1 << width) - 1
    pairs = zip(
        np.rint(z.real).astype(int).tolist(),
        np.rint(z.imag).astype(int).tolist(),
        strict=True,
    )
    return "".join(f"{(a & mask) << width | (b & mask):x}\n" for a, b in pairs)


def twiddles(*, log2_n: int) -> np.ndarray:
    coarse = np.arange(256) / 256
    fine = np.arange(1 << (log2_n - 8)) / (1 << log2_n)
    return (2**17 - 1) * np.exp(2j * np.pi * np.concatenate([coarse, fine]))


def simulate(*, tmp: Path, bench: str) -> np.ndarray:
    run_text(tmp=tmp, bench=bench.replace("DIR", str(tmp)))
    out = np.loadtxt(tmp / "out.txt", ndmin=2)
    return out[:, 0] + 1j * out[:, 1]


FFT_TB = """
module tb;
    localparam L = LOG2, N = 1 << L, T = 256 + (1 << (L - 8));
    reg clk = 0, rst = 1, tw_we = 0, start = 0, we = 0;
    always #5 clk = ~clk;
    reg [35:0] tw[0:T-1], x[0:N-1];
    reg [35:0] d = 0;
    wire [35:0] q;
    wire busy, ovf;
    integer i, f, clocks = 0;
    dvbt2_mem #(.LOG2_N(L), .HALV_F(HF), .HALV_I(HI)) dut (
        .clk(clk), .rst(rst), .tw_we(tw_we), .tw_addr(i[15:0]), .tw_cos(d[35:18]), .tw_sin(d[17:0]), .swap(1'b0), .start(start),
        .inverse(1'bINV), .busy(busy), .ovf(ovf), .io_we(1'b0), .io_wadr({L{1'b0}}), .io_wdata(36'd0), .io_radr({L{1'b0}}), .io_rdata(),
        .we(we), .wadr(i[L-1:0]), .wdata(d), .radr(i[L-1:0]), .rdata(q)
    );
    wire signed [17:0] re = q[35:18], im = q[17:0];
    always @(negedge clk) if (ovf === 1'b1) $finish;
    initial begin
        $readmemh("DIR/tw.hex", tw); $readmemh("DIR/x.hex", x);
        f = $fopen("DIR/out.txt", "w"); i = 0;
        repeat (4) @(negedge clk);
        rst = 0;
        for (i = 0; i < T; i = i + 1) begin tw_we = 1; d = tw[i]; @(negedge clk); end
        tw_we = 0;
        for (i = 0; i < N; i = i + 1) begin we = 1; d = x[i]; @(negedge clk); end
        we = 0; start = 1; @(negedge clk); start = 0;
        while (busy) begin clocks = clocks + 1; @(negedge clk); end
        for (i = 0; i < N; i = i + 1) begin @(negedge clk); $fwrite(f, "%0d %0d\\n", re, im); end
        $fwrite(f, "%0d 0\\n", clocks);
        $fclose(f);
        $finish;
    end
endmodule
"""


@pytest.mark.parametrize("log2_n", [10, 11])
@pytest.mark.parametrize("inverse", [0, 1])
def test_four_words_per_clock(tmp_path: Path, log2_n: int, inverse: int) -> None:
    n = 1 << log2_n
    rng = np.random.default_rng(log2_n)
    x = np.rint(rng.normal(0, 12000, n)) + 1j * np.rint(rng.normal(0, 12000, n))
    order = np.array([int(f"{i:0{log2_n}b}"[::-1], 2) for i in range(n)])
    halvings = log2_n // 2 + 1
    (tmp_path / "tw.hex").write_text(words(z=twiddles(log2_n=log2_n), width=18))
    (tmp_path / "x.hex").write_text(words(z=x[order] if inverse else x, width=18))
    bench = FFT_TB.replace("LOG2,", f"{log2_n},").replace("INV", str(inverse))
    bench = bench.replace("HF", str(halvings)).replace("HI", str(halvings))
    got = simulate(tmp=tmp_path, bench=bench)
    want = np.fft.ifft(x) * n if inverse else np.fft.fft(x)[order]
    want /= 2**halvings
    assert got[-1].real < (log2_n + 1) // 2 * (n // 4 + 25)
    error = np.mean(np.abs(got[:-1] - want) ** 2)
    assert 10 * np.log10(np.mean(np.abs(want) ** 2) / error) > 75


# symbols of 1024 with the pilots of 32768: P2, two of data, a closing one, a gap
N = 1024
HALF = 420
GUARD = 128
SYM = N + GUARD
GAP = 100
FRAME = 4
DX, DY = 6, 2
CORDIC = 1.646760258
A_OUT = 13273 * CORDIC**2 / 2**6 / 2  # what comes out for one cell of size 1

REMOD_TB = """
module tb;
    localparam L = LOG2, T = 256 + (1 << (L - 8)), C = CARRIERS, S = SAMPLES;
    reg clk = 0, rst = 1, run = 0, tw_we = 0, eq_we = 0, kind_we = 0, pn_we = 0, iv = 0;
    always #5 clk = ~clk;
    reg [35:0] tw[0:T-1], eq[0:C-1], kind[0:C-1], pn[0:0];
    reg [31:0] x[0:S-1];
    reg [35:0] d = 0;
    reg signed [15:0] ir = 0, ii = 0;
    wire ov, oe, late, ovf, sv, tick;
    wire signed [15:0] qr, qi;
    wire [47:0] pe, pr;
    integer i = 0, f, clocks = 0, from = 0;
    dvbt2_remod #(.LOG2_N(L)) dut (
        .clk(clk), .rst(rst), .run(run), .nco(32'd0), .qam(2'd3), .guard(7'd32), .frame_len(12'd4), .gap(13'd100), .n_p2(4'd1),
        .closing(1'b1), .half(C[L:1]), .recip(18'dRECIP), .dx(5'd6), .dy(5'd2), .m_mid(7'd0), .m_low(7'd0), .prbs_mid(11'dMID),
        .prbs_low(11'h7FF), .amp_sp(18'd17697), .amp_cp(18'd35395), .dc_zero(1'b0), .track_clock(1'b0), .tw_we(tw_we), .tw_addr(i[15:0]),
        .eq_we(eq_we), .eq_addr(i[15:0]), .kind_we(kind_we), .pn_we(pn_we), .tab_a(d[35:18]), .tab_b(d[17:0]), .in_valid(iv), .in_re(ir),
        .in_im(ii), .tick(tick), .out_valid(ov), .out_end(oe), .out_re(qr), .out_im(qi), .row_first(7'd0), .row_auto(1'b1), .row_done(1'b0),
        .row_adr({(L - 3) {1'b0}}), .late(late), .ovf(ovf), .sym_valid(sv), .mer_err_pwr(pe), .mer_ref_pwr(pr)
    );
    always @(negedge clk) begin
        if (ov) $fwrite(f, "%0d %0d\\n", qr, qi);
        if (ov & oe) $fwrite(f, "99999 0\\n");
        if (run & (late | ovf)) begin $fwrite(f, "-99999 %0d\\n", late); $finish; end
    end
    initial begin
        $readmemh("DIR/tw.hex", tw); $readmemh("DIR/eq.hex", eq); $readmemh("DIR/kind.hex", kind); $readmemh("DIR/pn.hex", pn); $readmemh("DIR/x.hex", x);
        f = $fopen("DIR/out.txt", "w");
        repeat (4) @(negedge clk);
        rst = 0;
        for (i = 0; i < T; i = i + 1) begin tw_we = 1; d = tw[i]; @(negedge clk); end
        tw_we = 0;
        for (i = 0; i < C; i = i + 1) begin eq_we = 1; d = eq[i]; @(negedge clk); end
        eq_we = 0;
        for (i = 0; i < C; i = i + 1) begin kind_we = 1; d = kind[i]; @(negedge clk); end
        kind_we = 0; i = 0; pn_we = 1; d = pn[0]; @(negedge clk);
        pn_we = 0; run = 1; @(negedge clk);
        for (i = 0; i < S; i = i + 1) begin
            iv = 1; {ir, ii} = x[i]; @(negedge clk);
            iv = 0; repeat (5) @(negedge clk);
        end
        repeat (30) @(negedge clk);
        $fclose(f);
        $finish;
    end
endmodule
"""


def t2_cells(
    *, rng: np.random.Generator, pn: np.ndarray, half: int = HALF
) -> tuple[np.ndarray, np.ndarray, int]:
    """One frame of cells with the pilots of EN 302 755, the kind table and the pilot sequence in the middle."""
    k = np.arange(2 * half + 1)
    reg, prbs, mid = 0x7FF, [], 0
    for n in k:
        mid = reg if n == half else mid
        prbs.append(reg >> 10)
        reg = (reg << 1 & 0x7FF) | (reg >> 10 ^ reg >> 8) & 1
    w = np.array(prbs)
    continual = rng.choice(k[1:-1], 15, replace=False)
    level = np.arange(-15, 16, 2) / np.sqrt(170)
    cells = rng.choice(level, (FRAME, len(k))) + 1j * rng.choice(level, (FRAME, len(k)))
    scattered = [k % 6 == 0, k % 12 == 6, k % 12 == 0, k % 6 == 0]
    for n in range(FRAME):
        sign = 1 - 2 * (w ^ pn[n])
        if n in (1, 2):
            cells[n, continual] = sign[continual] * 8 / 3
            scattered[n][[0, -1]] = True
        size = np.sqrt(31) / 5 if n == 0 else 4 / 3
        cells[n, scattered[n]] = sign[scattered[n]] * size
    # reserved tones carry anything and move with the scattered pilots
    free = k[(k % 6 == 1) & (k < 2 * half - 10)][::40]
    kind = np.isin(k, continual).astype(int)
    kind[free] |= 2
    for n in (1, 2):
        at = free + 6 * (n % 2)
        at = at[~np.isin(at, continual)]
        cells[n, at] = 0.7 * np.exp(2j * np.pi * rng.random(len(at)))
    return cells, kind, mid


@pytest.mark.slow
@pytest.mark.parametrize(("log2_n", "half"), [(10, 420), (14, 6816), (15, 13632)])
def test_dvbt2_symbols_come_out_clean(tmp_path: Path, log2_n: int, half: int) -> None:
    """The long ones are the sizes of a real transmitter; they need Verilator."""
    if log2_n > 10 and shutil.which("verilator") is None:
        pytest.skip("needs Verilator")
    rng = np.random.default_rng(5)
    pn = rng.integers(0, 2, FRAME)
    cells, kind, mid = t2_cells(rng=rng, pn=pn, half=half)
    n_fft = 1 << log2_n
    guard = n_fft // 8
    sym = n_fft + guard
    size = 13273 * CORDIC**2 / 2 ** ((log2_n + 3) // 2) / 2
    bins = np.zeros((FRAME, n_fft), complex)
    bins[:, np.arange(-half, half + 1)] = cells
    t = np.fft.ifft(bins, axis=1) * n_fft * size
    frame = np.hstack([t[:, -guard:], t]).ravel()
    junk = 3000 * np.exp(2j * np.pi * rng.random(GAP))
    clean = np.concatenate([frame, junk, frame[: 2 * sym + 1]])
    clean *= np.exp(1j * (0.3 + 2 * np.pi * 0.001 * np.arange(len(clean)) / n_fft))
    noise = rng.normal(0, 25, (2, len(clean)))
    x = clean + noise[0] + 1j * noise[1]
    flat = 13273 * 2**14 / (n_fft / 2 ** ((log2_n - 1) // 2) * CORDIC**2 * size)
    for name, z in {
        "tw": twiddles(log2_n=log2_n),
        "eq": np.full(2 * half + 1, flat, complex),
        "kind": 1j * kind,
        "pn": 1j * np.array([pn @ (1 << np.arange(FRAME))]),
    }.items():
        (tmp_path / f"{name}.hex").write_text(words(z=z, width=18))
    (tmp_path / "x.hex").write_text(words(z=x, width=16))
    bench = REMOD_TB.replace("SAMPLES", str(len(x))).replace("MID", str(mid))
    bench = bench.replace("RECIP", str(round(2**26 / half)))
    bench = bench.replace("LOG2,", f"{log2_n},").replace("CARRIERS", str(2 * half + 1))
    got = simulate(tmp=tmp_path, bench=bench)
    assert -99999 not in got.real
    ends = np.flatnonzero(got.real == 99999)
    assert ends.tolist() == [(2 + FRAME) * sym]
    got = got[2 * sym : ends[0]].reshape(FRAME, sym)
    want = clean[: FRAME * sym].reshape(FRAME, sym)
    seen = (noise[0] + 1j * noise[1])[: FRAME * sym].reshape(FRAME, sym)
    for n in range(FRAME):
        # the phase is known from the middle of the first symbol on
        part = slice(n_fft // 2 + guard if n == 0 else 0, sym)
        error = np.mean(np.abs(got[n, part] - want[n, part]) ** 2)
        inside = np.mean(np.abs(seen[n]) ** 2) * (2 * half + 1) / n_fft
        # decided symbols lose the noise, the others keep what is inside the band
        ratio = 10 * np.log10(error / inside)
        assert ratio < (-10 if n in (1, 2) else 2), (n, ratio)


def test_p1_is_found_with_its_carrier_offset(tmp_path: Path) -> None:
    rng = np.random.default_rng(3)
    spec = np.zeros(1024, complex)
    spec[rng.choice(np.arange(-426, 427), 384, replace=False)] = 1
    spec *= rng.choice([-1, 1], 1024)
    a = np.fft.ifft(spec) * 1024 / np.sqrt(384)
    t = np.arange(2048)
    turn = np.exp(2j * np.pi * t / 1024)
    p1 = np.concatenate([a[:542], a, a[542:]])
    p1[:542] *= turn[:542]
    p1[1566:] *= turn[1566:]
    x = rng.normal(0, 0.7, (2, 3900))
    x = x[0] + 1j * x[1]
    # 0 dB above other symbols and noise of the same size, 3000 rms
    x[1000:3048] = 0.8 * p1 + 0.6 * x[1000:3048]
    offset = 1.2e-4
    x = 3000 * x * np.exp(2j * np.pi * offset * np.arange(len(x)))
    n = np.arange(len(x))
    row = {"in_re": (16, np.rint(x.real)), "in_im": (16, np.rint(x.imag))}
    got = drive(
        tmp=tmp_path,
        module="p1_find",
        inputs=row
        | {
            "number": (32, n),
            "in_valid": (1, "`TICK(12) && n < 3900"),
            "go": (1, "`TICK(12) && n == 1"),
            "span": (32, 2600),
        },
        outputs={"done": 1, "place": 32, "peak_re": -32, "peak_im": -32},
        hold_until="`TICK(12)",
        when="`TICK(12) && done",
    )
    assert abs(int(got["place"][-1]) - 3048) <= 1
    angle = np.angle(int(got["peak_re"][-1]) + 1j * int(got["peak_im"][-1]))
    found = (angle / (2 * np.pi) - 542 / 1024) / 1024
    error = (found - offset + 0.5 / 1024) % (1 / 1024) - 0.5 / 1024
    assert abs(error) < 1e-5


BEGIN = 320 + 2048  # first sample behind P1, at 64/7 MS/s
DELAY = (2 * SYM + 2048) * 35 // 32


def two_frames() -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """P1 and symbols of 1024, twice, at 10 MS/s; then the sequence of the frame, the kind table, the pilot sequence in the middle."""
    rng = np.random.default_rng(8)
    pn = dvbt2_setup.frame_bits(count=FRAME).astype(int)
    cells, kind, mid = t2_cells(rng=rng, pn=pn)
    bins = np.zeros((FRAME, N), complex)
    bins[:, np.arange(-HALF, HALF + 1)] = cells
    t = np.fft.ifft(bins, axis=1) * N * A_OUT
    frame = np.hstack([t[:, -GUARD:], t]).ravel()
    a = np.fft.ifft(np.r_[np.ones(1), rng.choice([-1, 0, 1], 1023)]) * 1024 * 250
    turn = np.exp(2j * np.pi * np.arange(2048) / 1024)
    p1 = np.concatenate([a[:542] * turn[:542], a, a[542:] * turn[1566:]])
    lead = np.zeros(320)
    clean = np.concatenate([lead, p1, frame, p1, frame, np.zeros(512)])
    assert len(lead) + 2048 == BEGIN
    assert len(clean) % 32 == 0
    spec = np.fft.fft(clean)
    half = len(spec) // 2
    more = len(spec) * 3 // 32
    air = np.fft.ifft(np.r_[spec[:half], np.zeros(more), spec[half:]]) * 35 / 32
    return air, pn, kind, mid


@pytest.mark.slow
def test_dvbt2_from_10_ms_to_the_clean_signal(tmp_path: Path) -> None:
    rng = np.random.default_rng(9)
    air, pn, kind, mid = two_frames()
    x = np.rint(air + 40 * (rng.normal(size=len(air)) + 1j * rng.normal(size=len(air))))
    flat = 13273 * 2**14 / (64 * CORDIC**2 * A_OUT)
    load, size = tables(
        {
            "a_we": 1j * low_pass(up=32, down=35, count=895),
            "b_we": 1j * low_pass(up=35, down=32, count=895),
            "tw_we": np.rint(twiddles(log2_n=10)),
            "eq_we": np.full(2 * HALF + 1, round(flat)),
            "kind_we": 1j * kind,
            "pn_we": 1j * np.array([pn @ (1 << np.arange(FRAME))]),
        }
    )
    pad = np.zeros(len(x), dtype=int)
    order = np.arange(size + len(x)) == size
    out = drive(
        tmp=tmp_path,
        module="dvbt2_ref",
        params={"LOG2_N": 10},
        inputs={k: (w, np.r_[v, pad]) for k, (w, v) in load.items()}
        | {
            "run": (1, 1), "arm": (1, order.astype(int)), "start": (32, BEGIN), "p1_go": (1, order.astype(int)), "p1_span": (32, 5000),
            "_go": (1, np.r_[np.zeros(size, dtype=int), pad + 1]), "in_valid": (1, "_go & `TICK(16)"),
            "in_re": (16, np.r_[np.zeros(size), x.real].astype(int)), "in_im": (16, np.r_[np.zeros(size), x.imag].astype(int)),
            "a_mult": (18, 32768), "a_sh": (5, 15), "b_mult": (18, 32768), "b_sh": (5, 15), "use_ref": (1, 1), "nco": (32, 0),
            "delay": (32, DELAY), "qam": (2, 3), "guard": (7, 32), "frame_len": (12, FRAME), "gap": (13, 2048),
            "n_p2": (4, 1), "closing": (1, 1), "half": (10, HALF), "recip": (18, round(2**26 / HALF)), "dx": (5, DX), "dy": (5, DY),
            "m_mid": (7, 0), "m_low": (7, 0), "prbs_mid": (11, mid), "prbs_low": (11, 0x7FF), "amp_sp": (18, 17697), "amp_cp": (18, 35395),
            "dc_zero": (1, 0), "track_clock": (1, 0), "row_first": (7, 0), "row_auto": (1, 1), "row_done": (1, 0), "row_adr": (7, 0),
        },
        outputs={"out_valid": 1, "s": 32, "r": 32, "lost": 1, "ovf": 1, "p1_done": 1, "p1_place": 32},
        hold_until="!_go || `TICK(16)",
        when="out_valid | lost | ovf",
    )  # fmt: skip
    assert not out["lost"].any()
    assert not out["ovf"].any()
    assert out["p1_done"][-1] == 1
    assert abs(int(out["p1_place"][-1]) - BEGIN) <= 1
    s, r = split(out["s"])[DELAY:], split(out["r"])[DELAY:]
    assert abs(s - x[: len(s)]).max() == 0
    # symbols 1 and 2 are decided. P1 is zero in the clean signal
    at = [round((BEGIN + SYM * n) * 35 / 32) for n in range(5)]
    part = slice(at[1] + 30, at[3] - 30)
    # inside the band; what symbols have outside does not pass the resamplers
    size = part.stop - part.start
    inside = abs(np.fft.fftfreq(size)) < 0.36
    window = np.hanning(size)
    want, back, seen = (np.fft.fft(w[part] * window)[inside] for w in (air, r, x))
    level = np.vdot(want, back) / np.vdot(want, want)
    assert abs(level - 1) < 0.01
    error = np.mean(abs(back - level * want) ** 2)
    assert error < np.mean(abs(seen - want) ** 2) / 10
    assert abs(r[at[4] + 40 : at[4] + 2200]).max() < 5


@pytest.mark.slow
def test_dvbt2_through_the_registers(tmp_path: Path) -> None:
    rng = np.random.default_rng(10)
    air, _, kind, mid = two_frames()
    amp = np.array([1.0, 0.7 * np.exp(1.1j), 0.5 * np.exp(-0.4j)])
    # to 50 MS/s, 10 MHz up, 14 bits
    spec = np.fft.fft(air)
    half = len(spec) // 2
    fast = np.fft.ifft(np.r_[spec[:half], np.zeros(4 * len(spec)), spec[half:]]) * 5
    level = 6500 / abs(fast).max()
    carrier = fast * np.exp(2j * np.pi * np.arange(len(fast)) / 5) * level
    adc = np.real(carrier[:, None] * amp) + rng.normal(0, 3, (len(fast), 3))
    # the band edges come out of the tuner weaker
    k = np.arange(-HALF, HALF + 1)
    droop = np.exp(-2j * np.pi * np.outer(k / 1120 / 5, np.arange(75) - 37)) @ TAPS
    flat = 13273 * 2**14 / (64 * CORDIC**2 * A_OUT * 4 * level) / droop.real * 2**17
    bus = Bus()
    tune(bus=bus, band=0, period=5, cycles=1)
    # a small signal set up with the program for the real ones
    sig = dvbt2_setup.Signal(
        log2_n=10,
        half=HALF,
        k_ext=0,
        prbs_skip=0,
        guard=32,
        dx=DX,
        dy=DY,
        size_p2=np.sqrt(31) / 5,
        size_scattered=4 / 3,
        size_continual=8 / 3,
        continual=tuple(np.flatnonzero(kind & 1).tolist()),
        reserved=tuple(np.flatnonzero(kind & 2).tolist()),
        closing=True,
        qam=3,
        frame_len=FRAME,
    )
    assert sig.delay == DELAY
    assert (0x1B4, mid | 0x7FF << 16) in dvbt2_setup.settings(sig=sig)
    writes = [
        *dvbt2_setup.tables(sig=sig),
        *dvbt2_setup.two_values(address=0xCC, z=flat + 0j),
        *dvbt2_setup.settings(sig=sig),
        (0xDC, BEGIN),
        (0x18, 4),
        (0x14, 0b100101),
        (0x1C, 1 << 4 | 1 << 5),
    ]
    for address, value in writes:
        bus.put(address=address, value=value)
    # antennas against the clean signal, for samples of the second symbol
    begin = BEGIN * 35 // 32
    bus.until(sample=5 * (begin + SYM * 35 // 32 + 50))
    bus.put(address=0x1C, value=1 << 11)
    bus.until(sample=len(adc) - 1)
    bus.get(address=0x08)
    bus.get(address=0x1000)
    bus.get(address=0x1060)
    bus.get(address=0x106C)
    bus.get(address=0x100C)
    bus.get(address=0x1200, count=16)
    params = {"HAS": 0b11000010, "T2": 1, "LOG2_N": 10}
    got = bus.run(tmp=tmp_path, params=params, adc=np.rint(adc).astype(int))
    assert got[0] == 0
    assert got[1] >> 3 & 1 == 1
    assert abs(got[2] - BEGIN) <= 1
    # the sums reach into the closing symbol, which is as received
    # row of the first symbol, and the place of the last one by its number
    assert got[3] >> 16 == got[4] >> 16 == 0
    assert got[3] & 0xFFFF == (got[4] & 0xFFFF) % FRAME
    w = wide(got[5:])
    ratio = (w[0::2] + 1j * w[1::2])[:3]
    assert abs(ratio / ratio[0] - amp).max() < 0.01
    s, r = pairs(recorded(tmp=tmp_path)).reshape(-1, 2).T[:, DELAY:]
    part = slice(begin + 1300, begin + 3700)
    size = part.stop - part.start
    inside = abs(np.fft.fftfreq(size)) < 0.36
    want, back = (np.fft.fft(z[part] * np.hanning(size))[inside] for z in (air, r))
    error = np.mean(abs(back - np.vdot(want, back) / np.vdot(want, want) * want) ** 2)
    assert 10 * np.log10(np.mean(abs(want) ** 2) / error) > 45
    assert abs(np.vdot(s[part], r[part])) / np.linalg.norm(s[part]) > 0.99 * (
        np.linalg.norm(r[part])
    )
