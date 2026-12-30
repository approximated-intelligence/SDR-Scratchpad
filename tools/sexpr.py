"""S-expression AST wrapper backed by sexpdata (supports KiCad and Specctra DSN)."""

import re
from pathlib import Path

import sexpdata

SExpr = str | int | float | list["SExpr"]


def _to_plain(obj: object) -> SExpr:
    if isinstance(obj, list):
        return [_to_plain(item) for item in obj]
    if isinstance(obj, sexpdata.Symbol):
        val = obj.value()
        return '"' if val == "__DQUOTE__" else val
    return obj if isinstance(obj, (int, float)) else str(obj)


def _to_sexp(node: SExpr) -> object:
    """Converts SExpr AST to sexpdata objects, quoting Specctra DSN strings with delimiters (: ' " whitespace)."""
    if isinstance(node, list):
        if len(node) == 2 and node == ["string_quote", '"']:
            return [sexpdata.Symbol("string_quote"), sexpdata.Symbol('"')]
        return [_to_sexp(item) for item in node]
    if isinstance(node, (int, float)):
        return node
    if node == "" or any(ch.isspace() or ch in "()\":'" for ch in node):
        return node
    return sexpdata.Symbol(node)


def parse_sexpr(txt: str) -> list[SExpr]:
    """Parses KiCad and Specctra DSN S-expressions into nested Python lists via sexpdata."""
    fixed = txt.replace('(string_quote ")', "(string_quote __DQUOTE__)")
    return [_to_plain(item) for item in sexpdata.loads(f"({fixed})")]


def child(node: list[SExpr], head: str) -> list[SExpr] | None:
    """Returns the first child list whose car equals head."""
    for item in node[1:]:
        if isinstance(item, list) and item and (next(iter(item)) == head):
            return item
    return None


def emit_sexpr(node: SExpr) -> str:
    """Serializes an S-expression AST back to balanced text via sexpdata."""
    return sexpdata.dumps(_to_sexp(node))


def python_name(*, name: str, pad: str) -> str:
    """A KiCad pin name as a Python name: D+ is D_P, D- is D_N, QH' is QH_PRIME, ~{OE} is OE, 1 or no name is P_1."""
    for sign, word in (("+", "_P"), ("-", "_N"), ("'", "_PRIME")):
        name = name.replace(sign, word)
    words = "_".join(
        w for w in "".join(c if c.isalnum() else "_" for c in name).split("_") if w
    )
    return words if words.isidentifier() else f"P_{words or pad}"


def symbol_in(*, text: str, name: str) -> list[SExpr] | None:
    """One symbol of a library. Only its text is parsed, whole libraries take seconds."""
    start, depth = text.find(f'(symbol "{name}"'), 0
    for m in (
        re.compile(r'"(?:[^"\x5c]|\x5c.)*"|[()]').finditer(text, start)
        if start >= 0
        else ()
    ):
        depth += {"(": 1, ")": -1}.get(m[0], 0)
        if depth == 0:
            node = parse_sexpr(text[start : m.end()])[0]
            return node if isinstance(node, list) else None
    return None


def read_kicad_symbol(
    *, lib_dir: Path, lib_name: str, sym_name: str
) -> tuple[str, list[tuple[str, str, str, str]]]:
    sym_p = lib_dir / f"{lib_name}.kicad_sym"
    if not sym_p.exists():
        raise FileNotFoundError(f"KiCad symbol library not found: {sym_p}")
    text = sym_p.read_text(encoding="utf-8")

    if symbol_in(text=text, name=sym_name) is None:
        raise KeyError(f"symbol {sym_name!r} not found in {sym_p}")
    chain: list[list[SExpr]] = []
    cur = sym_name
    while cur:
        s = symbol_in(text=text, name=cur)
        if s is None:
            raise KeyError(f"parent symbol {cur!r} not found in {sym_p}")
        chain.append(s)
        cur = next(
            (
                str(x[1])
                for x in s[2:]
                if isinstance(x, list) and len(x) >= 2 and (x[0] == "extends")
            ),
            "",
        )
    fp = next(
        (
            str(p[2])
            for s in chain
            for p in s[2:]
            if isinstance(p, list)
            and len(p) >= 3
            and (p[0] == "property")
            and (p[1] == "Footprint")
            and str(p[2])
        ),
        "",
    )
    rows: list[tuple[str, str, str, str]] = []
    valid = frozenset(
        (
            "power_in",
            "power_out",
            "input",
            "output",
            "bidirectional",
            "tri_state",
            "open_collector",
            "open_emitter",
            "passive",
            "no_connect",
        )
    )
    for s in reversed(chain):
        for sub in s[2:]:
            if not (isinstance(sub, list) and sub and (sub[0] == "symbol")):
                continue
            for it in sub[2:]:
                if not (isinstance(it, list) and len(it) >= 3 and (it[0] == "pin")):
                    continue
                etype = str(it[1])
                pname = next(
                    (
                        str(x[1])
                        for x in it[2:]
                        if isinstance(x, list) and len(x) >= 2 and (x[0] == "name")
                    ),
                    "",
                )
                pnum = next(
                    (
                        str(x[1])
                        for x in it[2:]
                        if isinstance(x, list) and len(x) >= 2 and (x[0] == "number")
                    ),
                    "",
                )
                ident = python_name(name=pname, pad=pnum)
                rows.append(
                    (
                        ident,
                        pnum,
                        pname or ident,
                        etype if etype in valid else "bidirectional",
                    )
                )
    return (fp, rows)
