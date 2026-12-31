"""What a reader of the Verilog would otherwise learn from comments: parameter limits, latencies, level, order and error bits."""

import json
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted((ROOT / "rtl").glob("*/*.v"))
CORES = [p for p in FILES if p.parent.name not in ("tb", "board")]
TOPS = (
    "hf_core",
    "broadcast_core",
    "rx_node_digital_top",
    "rx_node_if_fdm_top",
    "trx_v4_fpga_top",
)
ROM = ROOT / "rtl/rom"
GAIN = 1.646760258
needs_iverilog = pytest.mark.skipif(
    shutil.which("iverilog") is None, reason="needs Icarus Verilog"
)
needs_yosys = pytest.mark.skipif(shutil.which("yosys") is None, reason="needs Yosys")

Values = dict[str, int]
# what the modules need from their parameters to work, checked for every instance in every design that we build
LIMITS: dict[str, dict[str, Callable[[Values], bool]]] = {
    "resample_poly": {
        "odd number of taps": lambda p: p["N_TAPS"] % 2 == 1,
        "word index fits 16 bits": lambda p: p["N_TAPS"] + p["UP"] * p["PAR"] < 2**16,
    },
    "ddc": {
        "oscillator period fits lo_period": lambda p: 1 <= p["LO_PERIOD"] <= 255,
        "second divider at least 1": lambda p: p["DOWN2"] >= 1,
    },
    "beamformer": {
        "2 to 4 antennas": lambda p: 2 <= p["N_ANT"] <= 4,
        "N_SUM = N_ANT squared": lambda p: p["N_SUM"] == p["N_ANT"] ** 2,
    },
    "cordic_unscaled": {"angle table has 24 bits": lambda p: p["ZW"] == 24},
    "fft_inplace": {
        "at least 8 points": lambda p: p["LOG2_N"] >= 3,
        "no more halvings than stages": lambda p: (
            max(p["HALV_F"], p["HALV_I"]) <= p["LOG2_N"]
        ),
    },
    "requant": {"rounding mode 0 to 3": lambda p: 0 <= p["ROUND"] <= 3},
    "guard_corr": {
        "whole bins": lambda p: p["SYM_LEN"] % p["BIN"] == 0,
        "lag shorter than a symbol": lambda p: p["LAG"] < p["SYM_LEN"],
    },
    "dvbt_remod": {"2K or 8K": lambda p: p["LOG2_N"] in (11, 13)},
    "dvbt2_ref": {
        "16K or 32K": lambda p: p["LOG2_N"] in (14, 15),
        "a guard interval of 1/128 to 1/4": lambda p: 2 <= p["MAX_GUARD"] <= 64,
    },
    "fft_quad": {
        "fine table has 2 to 128 words": lambda p: 9 <= p["LOG2_N"] <= 15,
        "no more than two halvings per pass": lambda p: (
            max(p["HALV_F"], p["HALV_I"]) <= p["LOG2_N"] + p["LOG2_N"] % 2
        ),
    },
    "ddc_serial": {
        "odd number of taps": lambda p: p["N_TAPS"] % 2 == 1,
        "oscillator period fits lo_period": lambda p: 1 <= p["LO_PERIOD"] <= 255,
    },
    "ref_corr": {
        "samples last long enough": lambda p: 16 * p["STEP"] >= 10 * p["N_ANT"] + 14,
    },
    "viterbi_conv": {"constraint length 3 or more": lambda p: p["K_LEN"] >= 3},
    "viterbi_serial": {"constraint length 3 or more": lambda p: p["K_LEN"] >= 3},
    "fano_seq": {
        "step counter fits a 32-bit parameter": lambda p: p["MAX_STEPS"] < 2**31
    },
    "fft_mixed_235": {
        "length has only the factors 2, 3 and 5": lambda p: (
            pow(30, 32, p["N_FFT"]) == 0
        ),
    },
    "sample_recorder": {"at least 8 words": lambda p: p["AW"] >= 3},
}


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_misspelled_names_are_errors(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("`default_nettype none\n")
    assert not re.search(r'"[^"\n]*/[^"\n]*\.hex"', text), "tables without a folder"
    comments = " ".join(re.findall(r"//.*|/\*.*?\*/", text, flags=re.DOTALL))
    assert not re.search(
        r"synopsys|synthesis (on|off)|translate_|verilator|yosys", comments
    )


@needs_iverilog
@pytest.mark.parametrize("top", TOPS)
def test_works_without_comments(tmp_path: Path, top: str) -> None:
    for path in FILES:
        bare = re.sub(r"//.*|/\*.*?\*/", "", path.read_text(encoding="utf-8"))
        (tmp_path / path.name).write_text(bare, encoding="utf-8")
    cmd = ["iverilog", "-g2005", "-t", "null", "-s", top]
    subprocess.run([*cmd, *map(str, tmp_path.glob("*.v"))], check=True)


@needs_yosys
@pytest.mark.slow
@pytest.mark.parametrize(
    ("top", "params"),
    [
        *((top, {}) for top in TOPS),
        *((top, {"N_ANT": 4}) for top in TOPS if top.startswith("rx_node")),
        ("rx_node_digital_top", {"T2": 1, "LOG2_N": 14}),
        ("rx_node_if_fdm_top", {"T2": 1, "LOG2_N": 15}),
    ],
)
def test_parameters_are_within_limits(
    tmp_path: Path, top: str, params: dict[str, int]
) -> None:
    files = [str(p) for p in FILES if p.parent.name != "tb"]
    sets = " ".join(f"-chparam {k} {v}" for k, v in params.items())
    out = tmp_path / "design.json"
    chip = (
        ""
        if top in ("hf_core", "trx_v4_fpga_top")
        else "read_verilog -lib +/xilinx/cells_sim.v +/xilinx/cells_xtra.v; "
    )
    script = f"read_verilog {' '.join(files)}; {chip}hierarchy -check -top {top} {sets}; proc; write_json {out}"
    subprocess.run(["yosys", "-q", "-p", script], cwd=ROM, check=True)
    seen = set()
    for key, module in json.loads(out.read_text())["modules"].items():
        name = next((n for n in LIMITS if n in key.split("\\")), None)
        if name is None:
            continue
        seen.add(name)
        values = {
            k: int(v, 2)
            for k, v in module["parameter_default_values"].items()
            if set(v) <= {"0", "1"}
        }
        for text, holds in LIMITS[name].items():
            assert holds(values), f"{name}: {text}, got {values}"
    assert "requant" in seen


def simulate(*, tmp_path: Path, body: str) -> list[list[int]]:
    """Runs a bench made of body and returns the numbers of its lines that begin with OUT."""
    bench = tmp_path / "bench.v"
    bench.write_text(
        "`default_nettype none\nmodule bench; reg clk = 0, rst = 1; always #5 clk = ~clk; integer i, j;\n"
        f"{body}\nendmodule\n",
        encoding="utf-8",
    )
    vvp = tmp_path / "bench.vvp"
    cmd = ["iverilog", "-g2005", "-s", "bench", "-o", str(vvp), str(bench)]
    subprocess.run([*cmd, *map(str, CORES)], check=True)
    run = subprocess.run(
        ["vvp", str(vvp)], cwd=ROM, check=True, capture_output=True, text=True
    )
    return [
        [int(w) for w in ln.split()[1:]]
        for ln in run.stdout.splitlines()
        if ln.startswith("OUT")
    ]


@needs_iverilog
@pytest.mark.parametrize(
    ("name", "gain", "clocks"),
    [("cordic_unscaled", GAIN, 17), ("cordic_scaled", 1.0, 19)],
)
def test_cordic_level_and_latency(
    tmp_path: Path, name: str, gain: float, clocks: int
) -> None:
    width, fraction = (22, 4) if name == "cordic_unscaled" else (18, 1)
    body = f"""reg v = 0, vec = 0; reg signed [17:0] x = 60000, y = -30000; reg [31:0] ph = 32'h2AAAAAAA;
    wire ov; wire signed [{width - 1}:0] ox, oy; wire signed [23:0] oz;
    {name} dut (.clk(clk), .rst(rst), .in_valid(v), .out_valid(ov), .in_vec(vec), .in_x(x), .in_y(y), .in_phase(ph),
        .out_x(ox), .out_y(oy), .out_z(oz));
    initial begin
        repeat (3) @(negedge clk); rst = 0; repeat (30) @(negedge clk);
        for (j = 0; j < 2; j = j + 1) begin
            vec = j; if (j == 1) ph = 0; v = 1; @(negedge clk); v = 0; x = 0; y = 0; i = 1;
            while (!ov) begin @(negedge clk); i = i + 1; end
            $display("OUT %0d %0d %0d %0d", i, ox, oy, oz); x = 60000; y = -30000;
        end
        $finish;
    end"""
    rotated, vector = simulate(tmp_path=tmp_path, body=body)
    z = 60000 - 30000j
    assert rotated[0] == vector[0] == clocks
    want = z * np.exp(2j * np.pi * 0x2AAAAAAA / 2**32) * gain
    assert abs(complex(*rotated[1:3]) / fraction - want) < 6
    assert abs(vector[1] / fraction - abs(z) * gain) < 6
    assert abs(vector[3] / 2**24 * 2 * np.pi - np.angle(z)) < 1e-4


@needs_iverilog
def test_multiplier_latencies(tmp_path: Path) -> None:
    body = """reg v = 0; wire mv, lv; wire signed [15:0] re, im; wire signed [17:0] ly;
    complex_mul_round m (.clk(clk), .rst(rst), .in_valid(v), .x_re(16'sd1000), .x_im(16'sd0), .w_re(16'sd16384),
        .w_im(-16'sd16384), .out_valid(mv), .y_re(re), .y_im(im), .ovf());
    lerp l (.clk(clk), .rst(rst), .in_valid(v), .x0(18'sd100), .x1(18'sd200), .w(11'd512), .out_valid(lv), .y(ly), .ovf());
    initial begin
        repeat (3) @(negedge clk); rst = 0; v = 1; @(negedge clk); v = 0;
        for (i = 1; i < 9; i = i + 1) begin
            if (mv | lv) $display("OUT %0d %0d %0d %0d %0d %0d", i, mv, lv, re, im, ly); @(negedge clk);
        end
        $finish;
    end"""
    assert simulate(tmp_path=tmp_path, body=body) == [[4, 1, 1, 500, -500, 150]]


def reversed_bits(*, bits: int) -> np.ndarray:
    return np.array([int(f"{n:0{bits}b}"[::-1], 2) for n in range(1 << bits)])


@needs_iverilog
@pytest.mark.parametrize("name", ["fft_sorted", "fft_unsorted"])
def test_fft_order(tmp_path: Path, name: str) -> None:
    n = 64
    rng = np.random.default_rng(5)
    x = rng.integers(-40000, 40000, (2, n)) + 1j * rng.integers(-40000, 40000, (2, n))
    turn = 2 * np.pi * np.arange(n // 4) / n
    twiddle = np.rint((2**17 - 1) * np.exp(1j * turn))
    for file, words in (("x.hex", x.ravel()), ("tw.hex", twiddle)):
        lines = [
            f"{(int(w.real) & 0x3FFFF) << 18 | int(w.imag) & 0x3FFFF:x}" for w in words
        ]
        (tmp_path / file).write_text("\n".join(lines))
    body = f"""reg [35:0] x[0:{2 * n - 1}], tw[0:{n // 4 - 1}], d = 0; reg we = 0, twe = 0, go = 0, inv = 0;
    reg [15:0] a = 0; wire busy; wire signed [17:0] re, im;
    {name} #(.LOG2_N(6), .HALV_F(6), .HALV_I(6)) dut (.clk(clk), .rst(rst), .tw_we(twe), .tw_addr(a), .tw_cos(d[35:18]),
        .tw_sin(d[17:0]), .start(go), .inverse(inv), .busy(busy), .we(we), .waddr(a[5:0]), .wdata(d), .raddr(a[5:0]),
        .rdata({{re, im}}), .ovf());
    initial begin
        $readmemh("{tmp_path}/x.hex", x); $readmemh("{tmp_path}/tw.hex", tw); repeat (3) @(negedge clk); rst = 0;
        for (i = {n // 4 - 1}; i >= 0; i = i - 1) begin twe = 1; a = i; d = tw[i]; @(negedge clk); end
        twe = 0;
        for (j = 0; j < 2; j = j + 1) begin
            inv = j;
            for (i = 0; i < {n}; i = i + 1) begin we = 1; a = i; d = x[j*{n}+i]; @(negedge clk); end
            we = 0; go = 1; @(negedge clk); go = 0; @(negedge clk); while (busy) @(negedge clk);
            for (i = 0; i < {n}; i = i + 1) begin a = i; @(negedge clk); $display("OUT %0d %0d", re, im); end
        end
        $finish;
    end"""
    out = simulate(tmp_path=tmp_path, body=body)
    got = np.array([complex(*w) for w in out]).reshape(2, n)
    order = np.arange(n) if name == "fft_sorted" else reversed_bits(bits=6)
    forward = np.fft.fft(x[0]) / n
    inverse = np.fft.ifft(x[1][order])
    assert np.abs(got[0] - forward[order]).max() < 8
    assert np.abs(got[1] - inverse).max() < 8


@needs_iverilog
def test_transmitter_has_level_one(tmp_path: Path) -> None:
    body = """reg v = 0; wire ov, clip; wire signed [15:0] re, im; wire [15:0] env; reg signed [15:0] x = 12000;
    tx_mod dut (.clk(clk), .rst(rst), .tx_en(1'b1), .freq_word(32'd0), .in_valid(v), .bb_re(x), .bb_im(x), .ovf(clip),
        .out_valid(ov), .rf_re(re), .rf_im(im), .polar_env(env), .polar_phase());
    initial begin
        repeat (3) @(negedge clk); rst = 0; repeat (25) @(negedge clk);
        v = 1; @(negedge clk); v = 0; while (!ov) @(negedge clk); $display("OUT %0d %0d %0d", re, im, env); $finish;
    end"""
    ((re_part, im_part, env),) = simulate(tmp_path=tmp_path, body=body)
    assert abs(complex(re_part, im_part) - (12000 + 12000j)) < 4
    assert abs(env - 12000 * 2**0.5) < 4
