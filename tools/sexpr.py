"""S-expression AST wrapper backed by sexpdata (supports KiCad and Specctra DSN)."""
from pathlib import Path
import sexpdata
SExpr = str | int | float | list['SExpr']

def _to_plain(obj: object) -> SExpr:
    if isinstance(obj, list):
        return [_to_plain(item) for item in obj]
    if isinstance(obj, sexpdata.Symbol):
        val = obj.value()
        return '"' if val == '__DQUOTE__' else val
    return obj if isinstance(obj, (int, float)) else str(obj)

def _to_sexp(node: SExpr) -> object:
    """Converts SExpr AST to sexpdata objects, quoting Specctra DSN strings with delimiters (: ' " whitespace)."""
    if isinstance(node, list):
        if len(node) == 2 and node == ['string_quote', '"']:
            return [sexpdata.Symbol('string_quote'), sexpdata.Symbol('"')]
        return [_to_sexp(item) for item in node]
    if isinstance(node, (int, float)):
        return node
    if node == '' or any((ch.isspace() or ch in '()":\'' for ch in node)):
        return node
    return sexpdata.Symbol(node)

def parse_sexpr(txt: str) -> list[SExpr]:
    """Parses KiCad and Specctra DSN S-expressions into nested Python lists via sexpdata."""
    fixed = txt.replace('(string_quote ")', '(string_quote __DQUOTE__)')
    return [_to_plain(item) for item in sexpdata.loads(f'({fixed})')]

def child(node: list[SExpr], head: str) -> list[SExpr] | None:
    """Returns the first child list whose car equals head."""
    for item in node[1:]:
        if isinstance(item, list) and item and (next(iter(item)) == head):
            return item
    return None

def emit_sexpr(node: SExpr) -> str:
    """Serializes an S-expression AST back to balanced text via sexpdata."""
    return sexpdata.dumps(_to_sexp(node))

def read_kicad_symbol(*, lib_dir: Path, lib_name: str, sym_name: str) -> tuple[str, list[tuple[str, str, str, str]]]:
    sym_p = lib_dir / f'{lib_name}.kicad_sym'
    if not sym_p.exists():
        raise FileNotFoundError(f'KiCad symbol library not found: {sym_p}')
    lib = parse_sexpr(sym_p.read_text(encoding='utf-8'))[0]
    syms = {str(s[1]): s for s in lib[1:] if isinstance(s, list) and len(s) >= 2 and (s[0] == 'symbol')}
    if sym_name not in syms:
        raise KeyError(f'symbol {sym_name!r} not found in {sym_p}')
    chain: list[list[object]] = []
    cur = sym_name
    while cur:
        s = syms.get(cur)
        if s is None:
            raise KeyError(f'parent symbol {cur!r} not found in {sym_p}')
        chain.append(s)
        cur = next((str(x[1]) for x in s[2:] if isinstance(x, list) and len(x) >= 2 and (x[0] == 'extends')), '')
    fp = next((str(p[2]) for s in chain for p in s[2:] if isinstance(p, list) and len(p) >= 3 and (p[0] == 'property') and (p[1] == 'Footprint') and str(p[2])), '')
    rows: list[tuple[str, str, str, str]] = []
    valid = frozenset(('power_in', 'power_out', 'input', 'output', 'bidirectional', 'tri_state', 'open_collector', 'open_emitter', 'passive', 'no_connect'))
    for s in reversed(chain):
        for sub in s[2:]:
            if not (isinstance(sub, list) and sub and (sub[0] == 'symbol')):
                continue
            for it in sub[2:]:
                if not (isinstance(it, list) and len(it) >= 3 and (it[0] == 'pin')):
                    continue
                etype = str(it[1])
                pname = next((str(x[1]) for x in it[2:] if isinstance(x, list) and len(x) >= 2 and (x[0] == 'name')), '')
                pnum = next((str(x[1]) for x in it[2:] if isinstance(x, list) and len(x) >= 2 and (x[0] == 'number')), '')
                ident = ''.join((c if c.isalnum() else '_' for c in pname)).strip('_') or f'P_{pnum}'
                rows.append((ident, pnum, pname or ident, etype if etype in valid else 'bidirectional'))
    return (fp, rows)
