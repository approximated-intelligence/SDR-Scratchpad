"""The FT8 decoder cores and the mixed-radix FFT, simulated with Icarus Verilog against numpy models."""

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rtl/rom"
N, K = 174, 91
CLOCK = "reg clk = 0, rst = 1; always #5 clk = ~clk; integer i, j, f;"

pytestmark = pytest.mark.skipif(
    shutil.which("iverilog") is None, reason="needs Icarus Verilog"
)


def simulate(
    *, tmp_path: Path, sources: tuple[str, ...], bench: str, stimuli: list[str]
) -> list[list[str]]:
    """Runs a bench that reads stim.hex and prints result lines; returns their words."""
    (tmp_path / "stim.hex").write_text("\n".join(stimuli) + "\n", encoding="utf-8")
    text = bench.replace("STIM", str(tmp_path / "stim.hex"))
    (tmp_path / "bench.v").write_text(text, encoding="utf-8")
    vvp = tmp_path / "bench.vvp"
    files = [*(str(ROOT / s) for s in sources), str(tmp_path / "bench.v")]
    subprocess.run(["iverilog", "-g2005", "-o", str(vvp), *files], check=True)
    run = subprocess.run(
        ["vvp", str(vvp)], cwd=ROM, check=True, capture_output=True, text=True
    )
    return [ln.split()[1:] for ln in run.stdout.splitlines() if ln.startswith("OUT")]


def generator() -> np.ndarray:
    rows = (ROM / "ft8_174_91_g.hex").read_text(encoding="utf-8").split()
    return np.array([[int(b) for b in r] for r in rows], dtype=np.int64)


def checks() -> np.ndarray:
    ends = [int(x, 16) for x in (ROM / "ft8_174_91_row_end.hex").read_text().split()]
    cols = [int(x, 16) for x in (ROM / "ft8_174_91_edge_col.hex").read_text().split()]
    h = np.zeros((N - K, N), dtype=np.int64)
    for r, (a, b) in enumerate(zip([0, *ends], ends, strict=False)):
        h[r, cols[a:b]] = 1
    return h


def noisy_llrs(
    *, rng: np.random.Generator, count: int, sigma: float
) -> tuple[np.ndarray, np.ndarray]:
    words = rng.integers(0, 2, (count, K)) @ generator() % 2
    soft = (1 - 2 * words) + rng.normal(0, sigma, words.shape)
    return words, np.clip(np.rint(soft * 8), -31, 31).astype(int)


def to_bits(text: str) -> np.ndarray:
    return np.array([int(b) for b in reversed(text)])


def basis_positions(*, llr: np.ndarray) -> list[int]:
    """Greedy most reliable independent columns, then the others, both by falling |LLR|."""
    order = sorted(range(N), key=lambda n: -abs(int(llr[n])))
    g = generator()
    pivots: dict[int, int] = {}
    chosen = []
    for n in order:
        v = int("".join(map(str, g[:, n])), 2)
        while v and v.bit_length() in pivots:
            v ^= pivots[v.bit_length()]
        if v:
            pivots[v.bit_length()] = v
            chosen.append(n)
    return chosen + [n for n in order if n not in set(chosen)]


def reencode(*, llr: np.ndarray, basis: list[int], mask: np.ndarray) -> np.ndarray:
    """The codeword whose bits on the basis are the hard decisions with the masked ones flipped."""
    a = np.concatenate(
        (generator()[:, basis].T, ((llr[basis] < 0) ^ mask).astype(int)[:, None]), 1
    )
    for c in range(K):
        p = c + int(np.argmax(a[c:, c]))
        a[[c, p]] = a[[p, c]]
        hit = a[:, c].astype(bool)
        hit[c] = False
        a[hit] ^= a[c]
    return a[:, K] @ generator() % 2


def test_tables_describe_one_code() -> None:
    assert not (generator() @ checks().T % 2).any()


def test_ldpc_decoder(tmp_path: Path) -> None:
    rng = np.random.default_rng(1)
    clean, clean_llr = noisy_llrs(rng=rng, count=12, sigma=0.5)
    _, noise = noisy_llrs(rng=rng, count=2, sigma=9.0)
    llrs = np.concatenate((clean_llr, noise))
    bench = f"""module bench; {CLOCK}
    reg [5:0] stim[0:{llrs.size - 1}]; reg we = 0, go = 0; reg [7:0] a = 0; reg [5:0] d = 0;
    wire busy, done, ok, b; reg [{N - 1}:0] w;
    ldpc_decoder dut (.n_chk(7'd0), .tab_we(1'b0), .tab_sel(1'b0), .tab_addr(16'd0), .tab_data(16'd0), .tab_err(), .clk(clk), .rst(rst), .llr_we(we), .llr_addr(a), .llr_in(d), .start(go),
        .busy(busy), .done(done), .valid_cw(ok), .out_addr(a), .out_bit(b));
    initial begin
        $readmemh("STIM", stim); repeat (3) @(negedge clk); rst = 0;
        for (f = 0; f < {len(llrs)}; f = f + 1) begin
            for (i = 0; i < {N}; i = i + 1) begin we = 1; a = i; d = stim[f*{N}+i]; @(negedge clk); end
            we = 0; go = 1; @(negedge clk); go = 0; while (!done) @(negedge clk);
            for (i = 0; i < {N}; i = i + 1) begin a = i; #1 w[i] = b; end
            $display("OUT %b %b", ok, w); @(negedge clk);
        end
        $finish;
    end endmodule"""
    out = simulate(
        tmp_path=tmp_path,
        sources=("rtl/fec/ldpc_decoder.v",),
        bench=bench,
        stimuli=[f"{int(v) & 63:x}" for v in llrs.ravel()],
    )
    assert [ok for ok, _ in out] == ["1"] * len(clean) + ["0"] * len(noise)
    for word, (_, got) in zip(clean, out, strict=False):
        assert (to_bits(got) == word).all()


def test_gauss_and_osd_match_the_model(tmp_path: Path) -> None:
    rng = np.random.default_rng(2)
    _words, llrs = noisy_llrs(rng=rng, count=3, sigma=0.7)
    llrs[2, :5] = -32
    masks = np.zeros((4, K), dtype=bool)
    masks[1, K - 1] = masks[2, 3] = masks[3, 0] = masks[3, K - 2] = True
    lines = [f"{int(v) & 63:x}" for v in llrs.ravel()]
    set_masks = " ".join(
        f"pat[{i}] = {K}'b{''.join('1' if b else '0' for b in m[::-1])};"
        for i, m in enumerate(masks)
    )
    bench = f"""module bench; {CLOCK}
    reg [5:0] stim[0:{llrs.size - 1}]; reg we = 0, go = 0, pv = 0; reg [7:0] a = 0; reg [5:0] d = 0;
    reg [{K - 1}:0] pat[0:3]; reg [{K - 1}:0] mask;
    wire busy, done, hb, rdy, cv; wire [7:0] sa, oc; wire [{K - 1}:0] sr; wire [14:0] sc; wire [{N - 1}:0] cw;
    osd_basis g (.clk(clk), .rst(rst), .llr_we(we), .llr_addr(a), .llr_in(d), .start(go), .busy(busy), .done(done),
        .sys_addr(sa), .sys_row(sr), .hard_bit(hb), .ord_col(oc));
    osd_reencode o (.clk(clk), .rst(rst), .llr_we(we), .llr_addr(a), .llr_in(d), .pat_valid(pv), .pat_mask(mask),
        .pat_ready(rdy), .cand_valid(cv), .cand_score(sc), .cand_cw(cw), .sys_addr(sa), .sys_row(sr), .ord_col(oc));
    initial begin
        {set_masks}
        $readmemh("STIM", stim); repeat (3) @(negedge clk); rst = 0;
        for (f = 0; f < {len(llrs)}; f = f + 1) begin
            for (i = 0; i < {N}; i = i + 1) begin we = 1; a = i; d = stim[f*{N}+i]; @(negedge clk); end
            we = 0; go = 1; @(negedge clk); go = 0; while (!done) @(negedge clk);
            for (j = 0; j < {len(masks)}; j = j + 1) begin
                mask = pat[j]; pv = 1; @(negedge clk); pv = 0; mask = 0;
                while (!cv) @(negedge clk);
                $display("OUT %0d %b", sc, cw); while (!rdy) @(negedge clk);
            end
        end
        $finish;
    end endmodule"""
    out = simulate(
        tmp_path=tmp_path,
        sources=("rtl/fec/osd_basis.v", "rtl/fec/osd_reencode.v"),
        bench=bench,
        stimuli=lines,
    )
    assert len(out) == len(llrs) * len(masks)
    for f, llr in enumerate(llrs):
        # -32 has no positive twin; the core ranks it with -31
        basis = basis_positions(llr=np.clip(llr, -31, 31))[:K]
        for i, mask in enumerate(masks):
            want = reencode(llr=llr, basis=basis, mask=mask)
            score, got = out[f * len(masks) + i]
            assert (to_bits(got) == want).all()
            assert int(score) == int(np.abs(llr)[want != (llr < 0)].sum())


def table_writes(*, n: int) -> str:
    """The tables of length n as writes; the twiddles keep 16 of their 18 bits."""
    out = []
    for sel, name in enumerate(("stages", "tw", "rev")):
        for i, w in enumerate((ROM / f"fft_{n}_{name}.hex").read_text().split()):
            v = int(w, 16)
            word = (v >> 20) << 16 | (v >> 2 & 0xFFFF) if name == "tw" else v
            out.append(
                f"twe = 1; sel = {sel}; ta = {i}; td = 32'd{word}; @(negedge clk);"
            )
    return "\n".join([*out, "twe = 0;"])


@pytest.mark.parametrize(
    ("n", "built"), [(60, 60), (288, 288), (300, 300), (60, 288), (120, 300)]
)
def test_fft_mixed_235(tmp_path: Path, n: int, built: int) -> None:
    rng = np.random.default_rng(n)
    t = np.arange(n)
    noise = rng.integers(-60000, 60000, (2, n)) + 1j * rng.integers(
        -60000, 60000, (2, n)
    )
    tone = 90000 * np.exp(2j * np.pi * 7 * t / n)
    square = 131071 * np.sign(np.cos(2 * np.pi * (t + 0.5) / n)) * (1 + 1j)
    blocks = np.rint(np.array([*noise, tone, square]))
    stages = len((ROM / f"fft_{n}_stages.hex").read_text().split())
    roms = ", ".join(
        f'.{p}_ROM("fft_{built}_{s}.hex")'
        for p, s in (
            ("STAGE", "stages"),
            ("TW", "tw"),
            ("REV", "rev"),
            ("KERN", "kernel"),
        )
    )
    size = len((ROM / f"fft_{built}_stages.hex").read_text().split())
    count, used, load = (0, 0, "") if n == built else (n, stages, table_writes(n=n))
    bench = f"""module bench; {CLOCK}
    reg twe = 0; reg [1:0] sel = 0; reg [15:0] ta = 0; reg [31:0] td = 0;
    reg [35:0] stim[0:{blocks.size - 1}]; reg we = 0, go = 0, inv = 0; reg [$clog2({built})-1:0] a = 0; reg [35:0] d = 0;
    wire busy, done; wire signed [17:0] re, im;
    fft_mixed_235 #(.N_FFT({built}), .N_STAGES({size}), {roms}) dut (.clk(clk), .rst(rst), .n_fft({count}), .n_stages({used}),
        .tab_we(twe), .tab_sel(sel), .tab_addr(ta), .tab_data(td), .tab_err(), .in_valid(we), .in_addr(a),
        .in_re(d[35:18]), .in_im(d[17:0]), .start(go), .inverse(inv), .busy(busy), .done(done), .out_addr(a), .out_re(re), .out_im(im));
    initial begin
        $readmemh("STIM", stim); repeat (3) @(negedge clk); rst = 0;
        {load}
        for (f = 0; f < {len(blocks)}; f = f + 1) begin
            for (i = 0; i < {n}; i = i + 1) begin we = 1; a = i; d = stim[f*{n}+i]; @(negedge clk); end
            we = 0;
            for (j = 0; j < 2; j = j + 1) begin
                inv = j; go = 1; @(negedge clk); go = 0; while (!done) @(negedge clk);
                for (i = 0; i < {n}; i = i + 1) begin a = i; @(negedge clk); $display("OUT %0d %0d", re, im); end
            end
        end
        $finish;
    end endmodule"""
    lines = [
        f"{(int(v.real) & 0x3FFFF) << 18 | (int(v.imag) & 0x3FFFF):x}"
        for v in blocks.ravel()
    ]
    out = simulate(
        tmp_path=tmp_path,
        sources=("rtl/dsp/fft_mixed_235.v",),
        bench=bench,
        stimuli=lines,
    )
    got = np.array([int(r) + 1j * int(i) for r, i in out]).reshape(len(blocks), 2, n)
    want = np.stack((np.fft.fft(blocks) / n, np.fft.ifft(blocks)), axis=1)
    assert np.abs(got - want).max() < (8 if n == built else 12)
