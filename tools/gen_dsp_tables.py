from __future__ import annotations

import math
import os
import sys
import tempfile
from pathlib import Path


def factorize_235(n: int) -> list[int]:
    radices: list[int] = []
    rem = n
    for r in (5, 3, 2):
        while rem % r == 0:
            radices.append(r)
            rem //= r
    if rem != 1:
        raise ValueError(f"N={n} is not 2^a * 3^b * 5^c")
    return radices


def mixed_radix_digit_reverse(n: int, radices: list[int]) -> list[int]:
    out = [0] * n
    for idx in range(n):
        v, rev = idx, 0
        for r in radices:
            rev = rev * r + (v % r)
            v //= r
        out[idx] = rev
    return out


def write_hex_atomic(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".hex")
    os.close(fd)
    Path(tmp).write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def small_dft_words(*, tw_w: int) -> list[str]:
    scale, mask = 1 << (tw_w - 1), (1 << tw_w) - 1
    turns = [(r, -2.0 * math.pi * k / r) for r in (2, 3, 5) for k in range(r)]
    pairs = [
        (round(math.cos(a) / r * scale) & mask, round(math.sin(a) / r * scale) & mask)
        for r, a in turns
    ]
    return [f"{c << tw_w | s:0{(tw_w * 2 + 3) // 4}x}" for c, s in pairs]


def emit_fft235_roms(*, n_fft: int, out_dir: Path, prefix: str, tw_w: int = 18) -> None:
    radices = factorize_235(n_fft)
    scale = (1 << (tw_w - 2)) - 1
    mask = (1 << tw_w) - 1
    stage_words: list[str] = []
    tw_words: list[str] = []
    stride = 1
    for r in radices:
        tw_base = len(tw_words)
        group_sz = stride * r
        n_groups = n_fft // group_sz
        # Pack {radix[3:0], stride[13:0], tw_base[13:0]} into 32-bit word
        stage_words.append(
            f"{((r & 0xF) << 28) | ((stride & 0x3FFF) << 14) | (tw_base & 0x3FFF):08x}"
        )
        for j in range(stride):
            for m in range(1, r):
                ang = -2.0 * math.pi * (j * m * n_groups) / n_fft
                c_i = round(math.cos(ang) * scale) & mask
                s_i = round(math.sin(ang) * scale) & mask
                tw_words.append(f"{(c_i << tw_w) | s_i:0{(tw_w * 2 + 3) // 4}x}")
        stride = group_sz
    if not tw_words:
        tw_words.append("0")
    rev = mixed_radix_digit_reverse(n_fft, radices)
    write_hex_atomic(out_dir / f"{prefix}_stages.hex", stage_words)
    write_hex_atomic(out_dir / f"{prefix}_tw.hex", tw_words)
    write_hex_atomic(out_dir / f"{prefix}_rev.hex", [f"{v:x}" for v in rev])
    write_hex_atomic(out_dir / f"{prefix}_kernel.hex", small_dft_words(tw_w=tw_w))


def main() -> int:
    out_dir = Path("data/rom")
    for n in (60, 120, 240, 288, 300, 384, 480, 600, 768, 960, 1200, 1536, 2048):
        emit_fft235_roms(n_fft=n, out_dir=out_dir, prefix=f"fft_{n}")
    print(f"SUCCESS: wrote mixed-radix 2/3/5 ROMs to {out_dir}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
