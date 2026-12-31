"""Drives one Verilog module from arrays, one row per clock, and returns every output of every clock."""

import os
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rtl/rom"
LAYERS = ("arith", "mem", "io", "dsp", "fec", "rx", "core")


def sources() -> list[str]:
    return [str(p) for d in LAYERS for p in sorted((ROOT / "rtl" / d).glob("*.v"))]


def run_text(
    *, tmp: Path, bench: str, top: str = "tb", extra: Sequence[str] = ()
) -> str:
    """extra: more files, relative to rtl, such as the board tops with the models of their cells."""
    files = [*sources(), *(str(ROOT / "rtl" / name) for name in extra)]
    path = tmp / f"{top}.v"
    path.write_text(bench, encoding="utf-8")
    # Verilator takes longer to build and runs up to 50 times faster; RTL_SIM=iverilog forces the other one
    if (
        os.environ.get("RTL_SIM", shutil.which("verilator") and "verilator")
        == "verilator"
    ):
        cmd = [
            "verilator",
            "--binary",
            "--timing",
            "-O3",
            "-Wno-lint",
            "-Wno-style",
            "-Wno-fatal",
            "-j",
            "2",
        ]
        cmd += [
            "--Mdir",
            str(tmp / top),
            "--top-module",
            top,
            "-o",
            "sim",
            str(path),
            *files,
        ]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        return subprocess.run(
            [str(tmp / top / "sim")],
            check=True,
            capture_output=True,
            text=True,
            cwd=ROM,
        ).stdout
    out = tmp / f"{top}.vvp"
    subprocess.run(
        ["iverilog", "-g2005", "-s", top, "-o", str(out), str(path), *files], check=True
    )
    done = subprocess.run(
        ["vvp", "-n", str(out)], check=True, capture_output=True, text=True, cwd=ROM
    )
    return done.stdout


def drive(
    *,
    tmp: Path,
    module: str,
    inputs: Mapping[str, tuple[int, Sequence[int] | np.ndarray | int | str]],
    outputs: Mapping[str, int],
    params: Mapping[str, int | str] | None = None,
    hold_until: str = "1'b1",
    idle: int = 0,
    idle_until: str = "",
    when: str = "1'b1",
) -> dict[str, np.ndarray]:
    """A row of the inputs stays until hold_until is true. Afterwards, idle clocks with all array inputs at zero.

    Outputs are taken just before the rising edge, together with the inputs of that clock. Negative widths are signed.
    Only clocks with `when` are returned. An input can be an expression; `TICK(n) is true once in n clocks.
    An input whose name begins with _ is not connected, hold_until and expressions can use it.
    """
    arrays = {
        k: np.asarray(v) for k, (_, v) in inputs.items() if not isinstance(v, int | str)
    }
    rows = max((len(a) for a in arrays.values()), default=0)
    width = sum(inputs[k][0] for k in arrays)
    lines = []
    for r in range(rows):
        word = 0
        for k, a in arrays.items():
            w = inputs[k][0]
            word = (word << w) | (int(a[r]) & ((1 << w) - 1))
        lines.append(f"{word:x}")
    (tmp / "in.hex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    decl, ports, high = [], [], width
    for k, (w, v) in inputs.items():
        if isinstance(v, int):
            decl.append(f"    wire [{w - 1}:0] {k} = {w}'d{v & ((1 << w) - 1)};")
        elif isinstance(v, str):
            decl.append(f"    wire [{w - 1}:0] {k} = {v};")
        else:
            decl.append(f"    wire [{w - 1}:0] {k} = row[{high - 1}:{high - w}];")
            high -= w
        if not k.startswith("_"):
            ports.append(f".{k}({k})")
    for k, w in outputs.items():
        decl.append(f"    wire {'signed ' if w < 0 else ''}[{abs(w) - 1}:0] {k};")
        ports.append(f".{k}({k})")
    values = ", ".join(
        f".{k}({v})" if isinstance(v, int) else f'.{k}("{v}")'
        for k, v in (params or {}).items()
    )
    stop = f"if ({idle_until}) idle = {idle};" if idle_until else ""
    bench = "\n".join(
        [
            "`timescale 1ns/1ps\n`define TICK(n) (ticks % (n) == 0)\nmodule tb;",
            "    reg clk = 0, rst = 1; always #5 clk = ~clk;",
            f"    reg [{width - 1}:0] rows [0:{max(rows - 1, 0)}]; reg [{width - 1}:0] row = 0;",
            "    integer n = 0, idle = 0, ticks = 0, f;\n    always @(posedge clk) #1 ticks = ticks + 1;",
            *decl,
            f"    {module} #({values}) dut (.clk(clk), .rst(rst), {', '.join(ports)});",
            f'    initial begin $readmemh("{tmp / "in.hex"}", rows); f = $fopen("{tmp / "out.txt"}");',
            "        repeat (4) @(posedge clk); #1 rst = 0; row = rows[0];",
            f"        while (idle < {idle} || n < {rows}) begin #8;",
            f'            if ({when}) $fdisplay(f, "{" ".join(["%0d"] * len(outputs))}", {", ".join(outputs)});',
            f"            if (n >= {rows}) begin idle = idle + 1; {stop} end",
            f"            else if ({hold_until}) n = n + 1;",
            f"            @(posedge clk); #1 row = (n < {rows}) ? rows[n] : 0; end",
            "        $finish; end\nendmodule\n",
        ]
    )
    run_text(tmp=tmp, bench=bench)
    text = (tmp / "out.txt").read_text(encoding="utf-8").splitlines()
    table = [[int(x) if x[-1] not in "xzXZ" else None for x in t.split()] for t in text]
    return {
        k: np.array([t[i] for t in table], dtype=object) for i, k in enumerate(outputs)
    }
