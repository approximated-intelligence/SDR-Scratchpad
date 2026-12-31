"""Table of the chip resources from the statistics that Yosys wrote, one file per design: see rtl-synth in the Makefile."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import MappingProxyType

KINDS = MappingProxyType(
    {
        "LUT": ("LUT", "SB_LUT"),
        "FF": ("FD", "SB_DFF"),
        "LUT RAM": ("RAM32", "RAM64"),
        "multipliers": ("DSP", "SB_MAC"),
    }
)


def row(*, path: Path) -> str:
    modules = json.loads(path.read_text(encoding="utf-8"))["modules"]
    # flattened: the largest one is the whole design
    cells = max(
        (m["num_cells_by_type"] for m in modules.values()),
        key=lambda c: sum(c.values()),
    )

    def total(*heads: str) -> int:
        return sum(n for name, n in cells.items() if name.startswith(heads))

    # two halves of a block RAM count as one
    blocks = total("RAMB36", "SB_RAM") + (total("RAMB18") + 1) // 2
    values = [
        path.stem.removeprefix("fpga_"),
        *(total(*heads) for heads in KINDS.values()),
        blocks,
    ]
    return f"| {' | '.join(map(str, values))} |"


if __name__ == "__main__":
    print(f"| {' | '.join(['design', *KINDS, 'block RAM'])} |", flush=True)
    print("|" + " --- |" * (len(KINDS) + 2), flush=True)
    for name in sys.argv[1:]:
        print(row(path=Path(name)), flush=True)
