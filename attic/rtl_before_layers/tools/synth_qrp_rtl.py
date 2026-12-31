from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import MappingProxyType

RTL_DIRS_BY_TOP = MappingProxyType(
    {
        "if_fdm_streamer": ("dsp", "mem", "ofdm", "io", "top"),
        "hf_digimode_top": ("dsp", "mem", "io", "fec", "top"),
    }
)
OUT_JSONL = Path("rtl_synth_stats.jsonl")

TARGETS = (
    (
        "FDM-3Ant-BRAM",
        "if_fdm_streamer",
        {"N_ANT": 3, "PAR_NULL": 2, "BYPASS_BF": 0, "OF_EXT_MEM": 0},
    ),
    (
        "FDM-3Ant-ExtMem",
        "if_fdm_streamer",
        {"N_ANT": 3, "PAR_NULL": 2, "BYPASS_BF": 0, "OF_EXT_MEM": 1},
    ),
    (
        "FDM-2Ant-Bypass",
        "if_fdm_streamer",
        {"N_ANT": 2, "PAR_NULL": 1, "BYPASS_BF": 1, "OF_EXT_MEM": 0},
    ),
    (
        "HF-Digi-FT8",
        "hf_digimode_top",
        {"LDPC_N": 174, "LDPC_K": 91, "LDPC_EDGE": 539, "FFT_N": 288, "FFT_STG": 7},
    ),
    (
        "HF-Digi-CCSDS",
        "hf_digimode_top",
        {"LDPC_N": 256, "LDPC_K": 128, "LDPC_EDGE": 1024, "FFT_N": 300, "FFT_STG": 5},
    ),
)


def run_yosys(
    top: str, params: dict[str, int], vfiles: list[str], tmp: Path, vendor: str
) -> tuple[dict[str, int], dict[str, int], float]:
    t0 = time.perf_counter()
    jpath = tmp / f"{top}_{vendor}.json"
    p_str = " ".join(f"-set {k} {v}" for k, v in params.items())
    cmd = (
        f"synth_xilinx -family xc7 -top {top}"
        if vendor == "xilinx"
        else f"synth_gowin -top {top}"
    )
    ys = f"read_verilog {' '.join(vfiles)}\nchparam {p_str} {top}\n{cmd}\ntee -q -o {jpath} stat -json\n"
    res = subprocess.run(
        ["yosys", "-Q", "-p", ys], capture_output=True, check=False, text=True
    )
    if res.returncode != 0:
        raise RuntimeError(f"Yosys failed for {top} ({vendor}):\n{res.stderr}")
    mods = json.loads(jpath.read_text(encoding="utf-8"))["modules"]
    cells = (mods.get(top) or next(iter(mods.values())))["num_cells_by_type"]
    summary = {
        "LUT": sum(v for k, v in cells.items() if k.startswith("LUT")),
        "FF": sum(v for k, v in cells.items() if k.startswith(("FD", "DFF"))),
        "LUTRAM": sum(v for k, v in cells.items() if k.startswith(("RAM32", "RAM64"))),
        "BRAM": cells.get("RAMB36E1", 0)
        + (cells.get("RAMB18E1", 0) + 1) // 2
        + sum(v for k, v in cells.items() if k.startswith("BSRAM")),
        "DSP": cells.get("DSP48E1", 0)
        + sum(v for k, v in cells.items() if k.startswith(("MULT", "PADD"))),
    }
    return summary, cells, round(time.perf_counter() - t0, 2)


def main() -> int:
    rtl = Path("rtl")

    def files_for(t: str) -> list[str]:
        return [
            str(p) for d in RTL_DIRS_BY_TOP[t] for p in sorted((rtl / d).glob("*.v"))
        ]

    print(
        f"{'Design':<17} | {'Xil LUT':>7} {'FF':>7} {'BRAM':>5} {'DSP':>4} | {'Gow LUT':>7} {'FF':>7} {'BSRAM':>5} {'MULT':>4}",
        flush=True,
    )
    print("-" * 84, flush=True)
    records: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        for label, top, params in TARGETS:
            xs, xc, xt = run_yosys(top, params, files_for(top), Path(td), "xilinx")
            gs, gc, gt = run_yosys(top, params, files_for(top), Path(td), "gowin")
            print(
                f"{label:<17} | {xs['LUT']:>7} {xs['FF']:>7} {xs['BRAM']:>5} {xs['DSP']:>4} | {gs['LUT']:>7} {gs['FF']:>7} {gs['BRAM']:>5} {gs['DSP']:>4}",
                flush=True,
            )
            for vendor, summ, cells, dt in (
                ("xilinx", xs, xc, xt),
                ("gowin", gs, gc, gt),
            ):
                records.append(
                    json.dumps(
                        {
                            "label": label,
                            "top": top,
                            "vendor": vendor,
                            "params": params,
                            "summary": summ,
                            "elapsed_s": dt,
                            "cells_by_type": cells,
                        }
                    )
                )
    fd, tmp = tempfile.mkstemp(dir=".", suffix=".jsonl")
    os.close(fd)
    Path(tmp).write_text("\n".join(records) + "\n", encoding="utf-8")
    os.replace(tmp, OUT_JSONL)
    print(f"\nSaved {len(records)} records to {OUT_JSONL}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
