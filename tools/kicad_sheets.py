"""Hierarchical KiCad 10 schematic from the compiled library netlist: every library block is one sheet file.

Each block becomes <block>.kicad_sch (the top block becomes the board's root file). A block used twice is one
file with one sheet symbol per use, and its symbols carry one reference per use, as KiCad does for repeated
sheets. Inside a sheet the connections follow the block's own text:
- a pin on one of the block's ports gets a hierarchical label with the port's name, and the parent sheet
  symbol has a sheet pin of that name;
- a pin on one of the block's junctions gets a local label with the junction's name, but if the net also has a port,
  of this block or of a sub-block, the port names it and the junction's name is a plain text on the sheet;
- a pin tied to a supply gets a power symbol with the supply's name (supplies are the only global names);
- pins joined without a name in this block are wired together on their own wire lane;
- a sheet pin that this block leaves open gets a no-connect mark.
KiCad prefers a local label to a hierarchical one, so this keeps the names of tools/hier_netlist.py (supply, else the
shallowest port, else the junction, else Net-(REF-PadN)) and kicad-cli exports the compiler's net names.
"""

import uuid
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

import sexpdata
from hier_netlist import FlatNetlist

GRID = 2.54
X0 = 25.4
STUB = 2.54
LANE_X = 76.2
KEYWORDS = frozenset(
    {
        "yes",
        "no",
        "hide",
        "passive",
        "power_in",
        "power_out",
        "bidirectional",
        "line",
        "default",
        "background",
        "none",
        "solid",
        "left",
        "right",
        "bottom",
        "top",
    }
)
TEXT_HEADS = frozenset(
    {
        "symbol",
        "lib_id",
        "name",
        "number",
        "reference",
        "page",
        "uuid",
        "generator",
        "generator_version",
        "paper",
        "label",
        "hierarchical_label",
        "text",
        "project",
        "path",
        "pin",
    }
)
NUMERIC_HEADS = frozenset(
    {"at", "xy", "size", "start", "end", "width", "length", "version", "unit"}
)


def font(*extra: list) -> list:
    """The effects of a 1.27 mm text, plus justify or hide."""
    return ["effects", ["font", ["size", 1.27, 1.27]], *extra]


class Endpoint(NamedTuple):
    """A connection point in one sheet: a pad of a part (kind pin) or a sheet pin of a child block."""

    kind: str
    owner: str
    name: str


class Sheet(NamedTuple):
    """How one block instance connects: the label (or wire lane) on each endpoint, label pairs to join, and the
    junctions whose net a port names, as (label or lane, junction)."""

    conn: dict[Endpoint, tuple[str, str]]
    joins: list[tuple[tuple[str, str], tuple[str, str]]]
    notes: list[tuple[tuple[str, str], str]]


class Hierarchy(NamedTuple):
    """Instance paths ('' is the board), their blocks, parts, children, ports and junctions."""

    block: dict[str, str]
    parts: dict[str, list[tuple[str, str]]]
    children: dict[str, list[str]]
    ports: dict[str, list[str]]
    junctions: dict[str, list[str]]


def _convert(*, node: object, head: str = "", idx: int = 0) -> object:
    """Plain trees to sexpdata: list heads and keyword atoms become symbols, numeric fields become numbers."""
    if isinstance(node, list):
        if not node:
            return []
        first = str(node[0])
        return [
            sexpdata.Symbol(first),
            *(
                _convert(node=item, head=first, idx=i)
                for i, item in enumerate(node[1:], start=1)
            ),
        ]
    if isinstance(node, sexpdata.Symbol):
        return node
    if isinstance(node, float):
        return int(node) if node.is_integer() else round(node, 4)
    if isinstance(node, str):
        if head in NUMERIC_HEADS:
            return _convert(node=float(node))
        if head == "pin" and idx in (1, 2) and node in KEYWORDS:
            return sexpdata.Symbol(node)
        if head in TEXT_HEADS or head == "property":
            return node
        return sexpdata.Symbol(node) if node in KEYWORDS else node
    return node


def emit(node: list) -> str:
    """One KiCad s-expression document."""
    return sexpdata.dumps(_convert(node=node)) + "\n"


def uid(*parts: str) -> str:
    """Stable uuid from names, so a rebuild of the same design gives the same files."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "trx-sheet:" + "/".join(parts)))


def hierarchy(*, flat: FlatNetlist, skip: set[str]) -> Hierarchy:
    """Splits the compiled netlist back into its block instances."""
    block = {k.strip("/"): v for k, v in flat.instance_blocks.items()}
    parts: dict[str, list[tuple[str, str]]] = {inst: [] for inst in block}
    for key, gref in flat.ref_of.items():
        inst, _, ref = key.rpartition("/")
        if gref not in skip:
            parts[inst].append((ref, gref))
    children = {inst: [] for inst in block}
    for inst in block:
        if inst:
            children[inst.rpartition("/")[0]].append(inst)
    ports: dict[str, list[str]] = {inst: [] for inst in block}
    for key in flat.port_types:
        inst, _, name = key.strip("/").rpartition("/")
        ports[inst].append(name)
    junctions: dict[str, list[str]] = {inst: [] for inst in block}
    for key in flat.point_nets:
        inst, _, name = key.strip("/").rpartition("/")
        if inst in block and name not in ports[inst]:
            junctions[inst].append(name)
    return Hierarchy(
        block=block, parts=parts, children=children, ports=ports, junctions=junctions
    )


def sheet_of(*, inst: str, h: Hierarchy, flat: FlatNetlist) -> Sheet:
    """Chooses the label on every endpoint of one instance from the names its block gives each net."""
    net_of = {tok: name for name, toks in flat.nets.items() for tok in toks}
    point = lambda name: flat.point_nets[f"/{inst}/{name}" if inst else f"/{name}"]
    groups: dict[str, list[Endpoint]] = {}
    for ref, gref in h.parts[inst]:
        for tok in sorted(t for t in net_of if t.startswith(f"{gref}.")):
            ep = Endpoint(kind="pin", owner=ref, name=tok.partition(".")[2])
            groups.setdefault(net_of[tok], []).append(ep)
    for child in h.children[inst]:
        for port in h.ports[child]:
            ep = Endpoint(kind="sheet", owner=child.rpartition("/")[2], name=port)
            groups.setdefault(flat.point_nets[f"/{child}/{port}"], []).append(ep)
    names: dict[str, list[tuple[str, str]]] = {}
    for p in h.ports[inst]:
        names.setdefault(point(p), []).append(("hier", p))
    ported = {net for net, eps in groups.items() if any(e.kind == "sheet" for e in eps)}
    ported |= set(names) | set(flat.supplies)
    told: dict[str, list[str]] = {}
    for j in sorted(h.junctions[inst]):
        if point(j) in ported:
            told.setdefault(point(j), []).append(j)
        else:
            names.setdefault(point(j), []).append(("local", j))
    conn: dict[Endpoint, tuple[str, str]] = {}
    joins: list[tuple[tuple[str, str], tuple[str, str]]] = []
    notes: list[tuple[tuple[str, str], str]] = []
    for net in names:
        groups.setdefault(net, [])
    for net in sorted(groups):
        eps = groups[net]
        if net in names:
            mark, *rest = names[net]
            joins.extend((mark, other) for other in rest)
        elif net in flat.supplies:
            mark = ("power", net)
        elif len(eps) > 1:
            mark = ("lane", "|".join(f"{e.owner}.{e.name}" for e in sorted(eps)))
        else:
            mark = ("open", "")
        conn.update(dict.fromkeys(eps, mark))
        notes.extend((mark, j) for j in told.get(net, ()))
    return Sheet(conn=conn, joins=joins, notes=notes)


class Page(NamedTuple):
    """One sheet file being drawn: its items, embedded library symbols, and the endpoints' positions."""

    items: list
    libs: dict[str, list]
    at: dict[Endpoint, tuple[float, float]]


def wire(a: tuple[float, float], b: tuple[float, float], key: str) -> list:
    return [
        "wire",
        ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]],
        ["stroke", ["width", 0], ["type", "default"]],
        ["uuid", uid("wire", key, f"{a}", f"{b}")],
    ]


def label(kind: str, name: str, at: tuple[float, float], key: str) -> list:
    head = "label" if kind == "local" else "hierarchical_label"
    shape = [] if kind == "local" else [["shape", "bidirectional"]]
    return [
        head,
        name,
        *shape,
        ["at", at[0], at[1], 0],
        font(["justify", "left", "bottom"]),
        ["uuid", uid(head, key, name, f"{at}")],
    ]


def note(words: str, at: tuple[float, float], key: str) -> list:
    """A plain text, which names no net."""
    return [
        "text",
        words,
        ["exclude_from_sim", "no"],
        ["at", at[0], at[1], 0],
        font(["justify", "left", "bottom"]),
        ["uuid", uid("text", key, words)],
    ]


def power_lib(name: str) -> list:
    """A power symbol whose hidden power-input pin carries the supply name, so the net is global."""
    lib = f"PWR_{name}"
    return [
        "symbol",
        f"TRX:{lib}",
        ["power"],
        ["pin_names", ["offset", 0]],
        ["exclude_from_sim", "yes"],
        ["in_bom", "no"],
        ["on_board", "no"],
        [
            "property",
            "Reference",
            "#PWR",
            ["at", 0, -3.81, 0],
            font(["hide", "yes"]),
        ],
        ["property", "Value", name, ["at", 0, -2.54, 0], font()],
        ["property", "Footprint", "", ["at", 0, 0, 0], font(["hide", "yes"])],
        ["property", "Datasheet", "", ["at", 0, 0, 0], font(["hide", "yes"])],
        [
            "symbol",
            f"{lib}_0_1",
            [
                "polyline",
                ["pts", ["xy", 0, 0], ["xy", 0, -1.27]],
                ["stroke", ["width", 0], ["type", "default"]],
                ["fill", ["type", "none"]],
            ],
        ],
        [
            "symbol",
            f"{lib}_1_1",
            [
                "pin",
                "power_in",
                "line",
                ["at", 0, 0, 90],
                ["length", 0],
                ["hide", "yes"],
                ["name", name, font()],
                ["number", "1", font()],
            ],
        ],
    ]


def flag_lib() -> list:
    """KiCad's PWR_FLAG: a power-output pin that tells ERC a supply net is driven (it names no net)."""
    return [
        "symbol",
        "TRX:PWR_FLAG",
        ["power"],
        ["pin_numbers", ["hide", "yes"]],
        ["pin_names", ["offset", 0], ["hide", "yes"]],
        ["exclude_from_sim", "yes"],
        ["in_bom", "no"],
        ["on_board", "no"],
        [
            "property",
            "Reference",
            "#FLG",
            ["at", 0, 1.905, 0],
            font(["hide", "yes"]),
        ],
        ["property", "Value", "PWR_FLAG", ["at", 0, 3.81, 0], font()],
        ["property", "Footprint", "", ["at", 0, 0, 0], font(["hide", "yes"])],
        ["property", "Datasheet", "", ["at", 0, 0, 0], font(["hide", "yes"])],
        [
            "symbol",
            "PWR_FLAG_0_1",
            [
                "polyline",
                [
                    "pts",
                    ["xy", 0, 0],
                    ["xy", 0, 1.27],
                    ["xy", -1.016, 1.905],
                    ["xy", 0, 2.54],
                    ["xy", 1.016, 1.905],
                    ["xy", 0, 1.27],
                ],
                ["stroke", ["width", 0], ["type", "default"]],
                ["fill", ["type", "none"]],
            ],
        ],
        [
            "symbol",
            "PWR_FLAG_1_1",
            [
                "pin",
                "power_out",
                "line",
                ["at", 0, 0, 90],
                ["length", 0],
                ["name", "pwr", font()],
                ["number", "1", font()],
            ],
        ],
    ]


def power_symbol(
    *,
    lib: str,
    value: str,
    at: tuple[float, float],
    key: str,
    refs: list[tuple[str, str]],
) -> list:
    """One placed power symbol or PWR_FLAG with its per-use references."""
    return [
        "symbol",
        ["lib_id", f"TRX:{lib}"],
        ["at", at[0], at[1], 0],
        ["unit", 1],
        ["exclude_from_sim", "yes"],
        ["in_bom", "no"],
        ["on_board", "no"],
        ["uuid", uid(key, "symbol")],
        [
            "property",
            "Reference",
            refs[0][1],
            ["at", at[0], at[1] - 3.81, 0],
            font(["hide", "yes"]),
        ],
        ["property", "Value", value, ["at", at[0] + 1.27, at[1] - 1.27, 0], font()],
        ["pin", "1", ["uuid", uid(key, "pin")]],
        instances(refs),
    ]


def instances(paths: list[tuple[str, str]]) -> list:
    rows = [["path", path, ["reference", ref], ["unit", 1]] for path, ref in paths]
    return ["instances", ["project", "", *rows]]


def draw_block(
    *,
    block: str,
    insts: list[str],
    h: Hierarchy,
    flat: FlatNetlist,
    rows: dict[str, dict[str, str]],
    path_of: dict[str, str],
    page_of: dict[str, int],
    pwr: list[int],
    flagged: set[str],
) -> list:
    """Draws one block file from its first instance; every other instance must connect the same way."""
    from generate_kicad_pcb import get_verified_footprint
    from generate_kicad_sch import is_spice_modeled, make_lib_symbol, spice_sim_props

    first = insts[0]
    sheet = sheet_of(inst=first, h=h, flat=flat)
    for other in insts[1:]:
        if sheet_of(inst=other, h=h, flat=flat) != sheet:
            raise ValueError(
                f"block {block}: instances /{first} and /{other} connect differently, one sheet cannot show both"
            )
    page = Page(items=[], libs={}, at={})
    y = 25.4
    pads: dict[str, list[str]] = {}
    for ep in sheet.conn:
        if ep.kind == "pin":
            pads.setdefault(ep.owner, []).append(ep.name)
    grefs = {inst: dict(h.parts[inst]) for inst in insts}
    for ref, gref in h.parts[first]:
        if ref not in pads:
            raise ValueError(f"block {block}: part {ref} has no connected pin")
        row = rows[gref]
        twins = [rows[grefs[inst][ref]] for inst in insts]
        shared = ("Footprint", "LCSC Part #", "SpiceModel", "SpiceValue", "SpicePins")
        for inst, twin in zip(insts, twins, strict=True):
            if any(twin[k] != row[k] for k in shared):
                raise ValueError(
                    f"block {block}: {ref} differs between /{first} and /{inst}"
                )
        values = list(dict.fromkeys(t["Comment"] for t in twins))
        modeled = is_spice_modeled(spice_model=row["SpiceModel"], fp=row["Footprint"])
        if len(values) > 1 and modeled:
            raise ValueError(
                f"block {block}: simulated part {ref} has different values in its uses: {values}"
            )
        value = " / ".join(values)
        lib_name = f"{block}_{ref}"
        prefix = "".join(c for c in ref if c.isalpha()) or "U"
        fp = row["Footprint"]
        verified = get_verified_footprint(gref, fp)
        sch_fp = "" if verified.startswith("Custom:") else verified
        filt = f"*{sch_fp.split(':', 1)[-1]}*" if sch_fp else "*"
        sym, pin_xy = make_lib_symbol(
            lib_name=lib_name,
            top_name=f"TRX:{lib_name}",
            pin_nums=pads[ref],
            fp_filter=filt,
            ref_prefix=prefix,
        )
        if not isinstance(sym, list):
            raise TypeError(f"block {block}: library symbol {lib_name} is not a list")
        page.libs[lib_name] = sym
        height = max(5.08, (len(pads[ref]) + 1) * GRID)
        cy = round(y + height / 2 + GRID, 2)
        page.items.append(
            [
                "symbol",
                ["lib_id", f"TRX:{lib_name}"],
                ["at", X0, cy, 0],
                ["unit", 1],
                [
                    "exclude_from_sim",
                    "no" if modeled else "yes",
                ],
                ["in_bom", "yes"],
                ["on_board", "yes"],
                ["uuid", uid(block, "symbol", ref)],
                [
                    "property",
                    "Reference",
                    gref,
                    ["at", X0, cy - height / 2 - 1.27, 0],
                    font(),
                ],
                [
                    "property",
                    "Value",
                    value,
                    ["at", X0, cy + height / 2 + 1.27, 0],
                    font(),
                ],
                [
                    "property",
                    "Footprint",
                    sch_fp,
                    ["at", X0, cy, 0],
                    font(["hide", "yes"]),
                ],
                [
                    "property",
                    "LCSC",
                    row["LCSC Part #"],
                    ["at", X0, cy, 0],
                    font(["hide", "yes"]),
                ],
                *spice_sim_props(
                    des=gref,
                    val=row["Comment"],
                    x=X0,
                    y=cy,
                    spice_model=row["SpiceModel"],
                    spice_value=row["SpiceValue"],
                    fp=fp,
                    sim_pins=row["SpicePins"],
                ),
                *(
                    ["pin", pad, ["uuid", uid(block, ref, "pin", pad)]]
                    for pad in pads[ref]
                ),
                instances([(path_of[i], grefs[i][ref]) for i in insts]),
            ]
        )
        for pad in pads[ref]:
            px, py = pin_xy[pad]
            page.at[Endpoint("pin", ref, pad)] = (round(X0 + px, 2), round(cy - py, 2))
        y += height + 2 * GRID
    for child in h.children[first]:
        name = child.rpartition("/")[2]
        ports = h.ports[child]
        height = (len(ports) + 1) * GRID
        top = round(y + GRID, 2)
        x = X0 - 5.08
        pins = []
        for i, port in enumerate(ports):
            at = (round(x + 12.7, 2), round(top + GRID * (i + 1), 2))
            page.at[Endpoint("sheet", name, port)] = at
            pins.append(
                [
                    "pin",
                    port,
                    sexpdata.Symbol("bidirectional"),
                    ["at", at[0], at[1], 0],
                    ["uuid", uid(block, name, "sheet pin", port)],
                    font(["justify", "right"]),
                ]
            )
        page.items.append(
            [
                "sheet",
                ["at", x, top],
                ["size", 12.7, height],
                ["stroke", ["width", 0.1524], ["type", "solid"]],
                ["fill", ["color", 0, 0, 0, 0.0]],
                ["uuid", uid(block, "sheet", name)],
                [
                    "property",
                    "Sheetname",
                    name,
                    ["at", x, top - 1.27, 0],
                    font(["justify", "left", "bottom"]),
                ],
                [
                    "property",
                    "Sheetfile",
                    f"{h.block[child]}.kicad_sch",
                    ["at", x, top + height + 1.27, 0],
                    font(["justify", "left", "top"]),
                ],
                *pins,
                [
                    "instances",
                    [
                        "project",
                        "",
                        *(
                            [
                                "path",
                                path_of[i],
                                ["page", str(page_of[f"{i}/{name}" if i else name])],
                            ]
                            for i in insts
                        ),
                    ],
                ],
            ]
        )
        y += height + 3 * GRID
    lanes: dict[str, list[Endpoint]] = {}
    column = 0
    for ep, (kind, name) in sorted(sheet.conn.items()):
        x, py = page.at[ep]
        end = (round(x + STUB, 2), py)
        key = f"{ep.owner}.{ep.name}"
        match kind:
            case "local" | "hier":
                page.items[len(page.items) :] = [
                    wire((x, py), end, key),
                    label(kind, name, end, key),
                ]
            case "power":
                page.libs[f"PWR_{name}"] = power_lib(name)
                refs = []
                for _ in insts:
                    pwr[0] += 1
                    refs.append(f"#PWR{pwr[0]:04d}")
                page.items[len(page.items) :] = [
                    wire((x, py), end, key),
                    power_symbol(
                        lib=f"PWR_{name}",
                        value=name,
                        at=end,
                        key=f"{block} power {key}",
                        refs=list(zip((path_of[i] for i in insts), refs, strict=True)),
                    ),
                ]
                if name not in flagged:
                    flagged.add(name)
                    page.libs["PWR_FLAG"] = flag_lib()
                    flags = [
                        f"#FLG{n:04d}"
                        for n in range(pwr[0] - len(insts) + 1, pwr[0] + 1)
                    ]
                    page.items.append(
                        power_symbol(
                            lib="PWR_FLAG",
                            value="PWR_FLAG",
                            at=end,
                            key=f"{block} flag {key}",
                            refs=list(
                                zip((path_of[i] for i in insts), flags, strict=True)
                            ),
                        )
                    )
            case "lane":
                lanes.setdefault(name, []).append(ep)
            case _:
                page.items.append(
                    ["no_connect", ["at", x, py], ["uuid", uid(block, "nc", key)]]
                )
    lane_y = round(y + 2 * GRID, 2)
    for k, (key, eps) in enumerate(sorted(lanes.items())):
        ly = round(lane_y + GRID * k, 2)
        xs = []
        for ep in sorted(eps, key=lambda e: page.at[e][1]):
            x, py = page.at[ep]
            lx = round(X0 + LANE_X + GRID * column, 2)
            column += 1
            xs.append(lx)
            page.items[len(page.items) :] = [
                wire((x, py), (lx, py), key),
                wire((lx, py), (lx, ly), key),
            ]
        page.items[len(page.items) :] = [
            wire((a, ly), (b, ly), key) for a, b in pairwise(xs)
        ]
        told = [j for mark, j in sheet.notes if mark == ("lane", key)]
        if told:
            page.items.append(note(", ".join(told), (max(xs), ly), key))
    join_y = round(lane_y + GRID * (len(lanes) + 2), 2)
    for i, (a, b) in enumerate(sheet.joins):
        jy = round(join_y + 2 * GRID * i, 2)
        left, right = (X0, jy), (round(X0 + 25.4, 2), jy)
        key = f"join {a[1]} {b[1]}"
        page.items[len(page.items) :] = [
            wire(left, right, key),
            label(*a, left, key),
            label(*b, right, key),
        ]
    others = [(m, j) for m, j in sheet.notes if m[0] in ("hier", "power")]
    note_y = round(join_y + 2 * GRID * (len(sheet.joins) + 1), 2)
    for i, ((_, name), j) in enumerate(others):
        page.items.append(note(f"{j} is {name}", (X0, round(note_y + GRID * i, 2)), j))
    width = round(X0 + LANE_X + GRID * (column + 4), 2)
    height = round(note_y + GRID * (len(others) + 2), 2)
    return [
        "kicad_sch",
        ["version", "20250114"],
        ["generator", "ssot_gen"],
        ["generator_version", "10.0"],
        ["uuid", uid("file", block)],
        ["paper", "User", max(width, 297.0), max(height, 210.0)],
        ["lib_symbols", *page.libs.values()],
        *page.items,
    ]


def build_sheets(
    *, flat: FlatNetlist, rows: list[dict[str, str]], root_name: str, skip: set[str]
) -> tuple[dict[str, str], str]:
    """All sheet files (file name to text, the root as <root_name>.kicad_sch) and the symbol library text."""
    h = hierarchy(flat=flat, skip=skip)
    by_ref = {r["Designator"]: r for r in rows}
    order = list(h.block)
    page_of = {inst: i + 1 for i, inst in enumerate(order)}
    path_of: dict[str, str] = {"": "/" + uid("root", root_name)}
    for inst in order[1:]:
        parent, _, name = inst.rpartition("/")
        path_of[inst] = f"{path_of[parent]}/{uid(h.block[parent], 'sheet', name)}"
    by_block: dict[str, list[str]] = {}
    for inst in order:
        by_block.setdefault(h.block[inst], []).append(inst)
    if len(by_block[h.block[""]]) != 1:
        raise ValueError(f"the board block {h.block['']} is also used as a sub-block")
    files: dict[str, str] = {}
    libs: dict[str, list] = {}
    pwr = [0]
    flagged: set[str] = set()
    root_uuid = uid("root", root_name)
    for block, insts in by_block.items():
        doc = draw_block(
            block=block,
            insts=insts,
            h=h,
            flat=flat,
            rows=by_ref,
            path_of=path_of,
            page_of=page_of,
            pwr=pwr,
            flagged=flagged,
        )
        for item in doc:
            if isinstance(item, list) and item and item[0] == "lib_symbols":
                for sym in item[1:]:
                    libs[str(sym[1]).removeprefix("TRX:")] = sym
        if insts == [""]:
            doc[4] = ["uuid", root_uuid]
            doc.append(["sheet_instances", ["path", "/", ["page", "1"]]])
            files[f"{root_name}.kicad_sch"] = emit([*doc, ["embedded_fonts", "no"]])
        else:
            files[f"{block}.kicad_sch"] = emit([*doc, ["embedded_fonts", "no"]])
    lib_doc = [
        "kicad_symbol_lib",
        ["version", "20241209"],
        ["generator", "ssot_gen"],
        ["generator_version", "10.0"],
        *([sym[0], name, *sym[2:]] for name, sym in libs.items()),
    ]
    return (files, emit(lib_doc))


def board_sheets(
    *, design: Path, rows: list[dict[str, str]], root_name: str, skip: set[str]
) -> tuple[dict[str, str], str]:
    """Compiles the design's library netlist and draws it as sheets (see build_sheets)."""
    from ssot import _load_raw, library_board

    _, _, flat = library_board(
        data=_load_raw(design_path=design), src_dir=design.parent
    )
    return build_sheets(flat=flat, rows=rows, root_name=root_name, skip=skip)
