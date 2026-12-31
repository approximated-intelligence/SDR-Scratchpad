"""The board as KiCad sheets: one sheet per block, labels chosen from the block's own names."""

from pathlib import Path

import pytest
import sexpdata
from generate_kicad_sch import parse_ssot
from kicad_sheets import Endpoint, board_sheets, hierarchy, sheet_of
from ssot import (
    _load_raw,
    discover_designs,
    exception_refs,
    library_board,
    load_design,
)

SRC = Path(__file__).resolve().parent.parent / "src"


def board(design: Path):
    _, _, flat = library_board(
        data=_load_raw(design_path=design), src_dir=design.parent
    )
    return flat, hierarchy(flat=flat, skip=set())


@pytest.fixture(scope="module")
def usb5v():
    return board(SRC / "trx_v4_usb5v" / "board.py")


def test_every_instance_is_a_sheet_of_its_block(usb5v) -> None:
    flat, h = usb5v
    assert h.block[""] == "trx_v4"
    assert h.block["rx/mixer/i_filter"] == h.block["rx/mixer/q_filter"] == "anti_alias"
    assert "rx/mixer" in h.children["rx"]
    assert sum(len(refs) for refs in h.parts.values()) == len(flat.parts)


def test_labels_follow_the_block_text(usb5v) -> None:
    flat, h = usb5v
    conn = sheet_of(inst="rx/mixer/i_filter", h=h, flat=flat).conn
    kinds = {kind for kind, _ in conn.values()}
    assert {"hier", "local", "power"} <= kinds
    assert ("hier", "OUT") in conn.values()
    assert ("power", "GND") in conn.values()
    top = sheet_of(inst="", h=h, flat=flat).conn
    assert all(kind in ("lane", "power", "local", "open") for kind, _ in top.values())
    assert top[Endpoint(kind="sheet", owner="lo", name="CLK0")][0] == "lane"


def test_a_port_names_the_net_of_a_junction(usb5v) -> None:
    """KiCad would take the junction's label, the compiler takes the port."""
    flat, h = usb5v
    sheet = sheet_of(inst="audio_amp", h=h, flat=flat)
    assert flat.point_nets["/audio_amp/out_l"] == "/audio_amp/left/IN"
    assert ("local", "out_l") not in sheet.conn.values()
    assert "out_l" in [j for _, j in sheet.notes]


@pytest.mark.parametrize(
    "design", discover_designs(src_dir=SRC), ids=lambda p: p.parent.name
)
def test_all_uses_of_a_block_share_one_sheet(design: Path) -> None:
    flat, h = board(design)
    seen: dict[str, object] = {}
    for inst, block in h.block.items():
        sheet = sheet_of(inst=inst, h=h, flat=flat)
        assert seen.setdefault(block, sheet) == sheet, inst


def drawn(text: str, block: str) -> tuple[list, dict[tuple, set], set]:
    """The wires of a sheet file, what sits at each point (part pins, sheet pins, names), and the no-connect points."""
    doc = sexpdata.loads(text)
    head = lambda n: str(n[0]) if isinstance(n, list) and n else ""
    get = lambda n, name: next(c for c in n if head(c) == name)
    libs = {}
    for sym in get(doc, "lib_symbols")[1:]:
        pins = [
            p
            for unit in sym
            if head(unit) == "symbol"
            for p in unit
            if head(p) == "pin"
        ]
        libs[sym[1]] = {str(get(p, "number")[1]): get(p, "at")[1:3] for p in pins}
    wires, at, closed = [], {}, set()
    put = lambda x, y, what: at.setdefault((round(x, 2), round(y, 2)), set()).add(what)
    for n in doc:
        match head(n):
            case "wire":
                wires.append([tuple(xy[1:3]) for xy in get(n, "pts")[1:]])
            case "label" | "hierarchical_label" as kind:
                put(*get(n, "at")[1:3], ("name", kind, n[1]))
            case "no_connect":
                closed.add(tuple(get(n, "at")[1:3]))
            case "symbol":
                lib = get(n, "lib_id")[1]
                x, y = get(n, "at")[1:3]
                for pad, (px, py) in libs[lib].items():
                    if lib.startswith("TRX:PWR_"):
                        if lib != "TRX:PWR_FLAG":
                            put(x + px, y - py, ("name", "power", lib[8:]))
                    else:
                        put(
                            x + px,
                            y - py,
                            ("pin", lib.removeprefix(f"TRX:{block}_"), pad),
                        )
            case "sheet":
                name = next(
                    c[2] for c in n if head(c) == "property" and c[1] == "Sheetname"
                )
                for p in n:
                    if head(p) == "pin":
                        put(*get(p, "at")[1:3], ("sheet", name, p[1]))
    return wires, at, closed


def groups(wires: list, at: dict[tuple, set]) -> list[set]:
    """What the wires join. A point on a wire is joined to it, two wires that only cross are not."""
    up: dict[object, object] = {}

    def root(n: object) -> object:
        while up.setdefault(n, n) != n:
            n = up[n]
        return n

    rows: dict[float, set] = {}
    cols: dict[float, set] = {}
    for x, y in {*at, *(p for w in wires for p in w)}:
        rows.setdefault(y, set()).add(x)
        cols.setdefault(x, set()).add(y)
    for (x0, y0), (x1, y1) in wires:
        assert x0 == x1 or y0 == y1
        on = (
            [(x, y0) for x in rows[y0] if min(x0, x1) <= x <= max(x0, x1)]
            if y0 == y1
            else [(x0, y) for y in cols[x0] if min(y0, y1) <= y <= max(y0, y1)]
        )
        for p in on:
            up[root(p)] = root((x0, y0))
    out: dict[object, set] = {}
    for p, what in at.items():
        out.setdefault(root(p), set()).update(what)
    return list(out.values())


@pytest.mark.parametrize(
    "name", ["trx_v4_usb5v", "trx_v4_fpga", "rx_node_digital_4", "rx_node_if_fdm_4"]
)
def test_the_drawing_joins_what_the_block_joins(name: str) -> None:
    """Wires that touch are one net in KiCad: a long symbol must not reach into the next one of its column."""
    design = SRC / name / "board.py"
    rows, _ = parse_ssot(design)
    skip = exception_refs(data=load_design(design), tag="schematic", kind="skip")
    files, _ = board_sheets(design=design, rows=rows, root_name="ROOT", skip=skip)
    flat, _ = board(design)
    h = hierarchy(flat=flat, skip=skip)
    for block, inst in {b: i for i, b in reversed(h.block.items())}.items():
        wires, at, closed = drawn(
            files[f"{block if inst else 'ROOT'}.kicad_sch"], block
        )
        sheet = sheet_of(inst=inst, h=h, flat=flat)
        want: dict[object, set] = {}
        for ep, mark in sheet.conn.items():
            what = (ep.kind, ep.owner, ep.name)
            want.setdefault(what if mark[0] == "open" else mark, set()).add(what)
        got = groups(wires, at)
        ends = [{w for w in g if w[0] != "name"} for g in got]
        assert sorted(map(sorted, want.values())) == _merged(ends, got), block
        marked = {w for p in closed for w in at[p]}
        assert marked == {
            (e.kind, e.owner, e.name) for e, m in sheet.conn.items() if m[0] == "open"
        }


def _merged(ends: list[set], got: list[set]) -> list[list]:
    """Groups under one name are one net, a group never carries two names of parts."""
    by_name: dict[object, set] = {}
    for end, group in zip(ends, got, strict=True):
        names = {w for w in group if w[0] == "name"}
        if end:
            assert len(names) <= 1, group
            by_name.setdefault(next(iter(names), min(end)), set()).update(end)
    return sorted(map(sorted, by_name.values()))
