"""Block SPICE benches: turns the nodes a block names in its Bench (ports, junctions, sub/NAME, supplies, 0,
private _names) into board net names, and gathers the blocks' sources and checks per bench."""

from collections.abc import Mapping
from types import MappingProxyType

SPICE_NODE_FIELDS: Mapping[str, int] = MappingProxyType(
    {
        "R": 2,
        "C": 2,
        "L": 2,
        "V": 2,
        "I": 2,
        "D": 2,
        "E": 4,
        "G": 4,
        "S": 4,
    }
)


def bench_node(*, tok: str, inst: str, points: dict[str, str], keep: set[str]) -> str:
    """A node of a block's bench line as a board net: 0 and supplies stay, a private _name gets the instance
    path in front, anything else is one of the block's ports or junctions (sub/NAME inside a sub-block)."""
    if tok in keep:
        return tok
    if tok.startswith("_"):
        return inst.replace("/", "_") + tok
    key = f"/{inst}/{tok}" if inst else f"/{tok}"
    if key not in points:
        raise ValueError(f"/{inst}: bench node {tok} names no port, junction or supply")
    return points[key]


def bench_line(*, line: str, inst: str, points: dict[str, str], keep: set[str]) -> str:
    """One SPICE source line with its node fields turned into board nets; . lines pass unchanged."""
    if line.startswith("."):
        return line
    toks = line.split()
    n = SPICE_NODE_FIELDS.get(toks[0][:1].upper(), -1)
    if n < 0 or len(toks) <= n:
        raise ValueError(
            f"/{inst}: bench line {line!r} is not a R C L V I D E G S element"
        )
    nodes = [
        bench_node(tok=t, inst=inst, points=points, keep=keep) for t in toks[1 : n + 1]
    ]
    return " ".join([toks[0], *nodes, *toks[n + 1 :]])


def bench_probe(*, text: str, inst: str, points: dict[str, str], keep: set[str]) -> str:
    """A check expression with each v(node) turned into the board net."""
    head, sep, rest = text.partition("v(")
    if not sep:
        return text
    node, close, tail = rest.partition(")")
    if not close:
        raise ValueError(f"/{inst}: unclosed v( in {text!r}")
    net = bench_node(tok=node, inst=inst, points=points, keep=keep)
    return f"{head}v({net})" + bench_probe(
        text=tail, inst=inst, points=points, keep=keep
    )


def collect_benches(
    *, benches: list[tuple[str, str, dict]], points: dict[str, str], keep: set[str]
) -> dict[str, dict]:
    """The blocks' bench parts per bench: source lines and checks with board net names (node, and v(...) in
    expr/pos/neg); an element or a check declared twice on the board is an error."""
    out: dict[str, dict] = {}
    for inst, local, b in benches:
        where = f"/{inst}/{local}"
        bench = out.setdefault(str(b["bench"]), {"sources": [], "checks": {}})
        for line in b["sources"]:
            new = bench_line(line=str(line), inst=inst, points=points, keep=keep)
            if not new.startswith(".") and new.split()[0].lower() in {
                s.split()[0].lower() for s in bench["sources"]
            }:
                raise ValueError(
                    f"{where}: bench element {new.split()[0]} is declared twice"
                )
            bench["sources"].append(new)
        for name, check in dict(b["checks"]).items():
            if name in bench["checks"]:
                raise ValueError(f"{where}: check {name!r} is declared twice")
            fields = dict(check)
            if "node" in fields:
                fields["node"] = bench_node(
                    tok=str(fields["node"]), inst=inst, points=points, keep=keep
                )
            for key in ("expr", "pos", "neg"):
                if key in fields:
                    fields[key] = bench_probe(
                        text=str(fields[key]), inst=inst, points=points, keep=keep
                    )
            bench["checks"][name] = fields
    return out
