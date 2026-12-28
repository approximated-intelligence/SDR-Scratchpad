"""Compare two hardware component/block libraries semantically via AST."""
from __future__ import annotations

import ast
import copy
from pathlib import Path
import sys


def _normalize(stmt: ast.stmt) -> str:
    """Return canonical AST source ignoring @description decorators."""
    node = copy.deepcopy(stmt)
    if isinstance(node, ast.ClassDef):
        node.decorator_list = [
            d for d in node.decorator_list
            if not (isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "description")
        ]
    return ast.unparse(node)


def _defs_in_file(path: Path) -> dict[str, tuple[ast.stmt, str]]:
    """Return {symbol: (stmt, normalized_src)} for classes and assignments."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    out: dict[str, tuple[ast.stmt, str]] = {}
    for stmt in tree.body:
        match stmt:
            case ast.ClassDef(name=name):
                out[name] = (stmt, _normalize(stmt))
            case ast.Assign(targets=[ast.Name(id=name)]):
                out[name] = (stmt, _normalize(stmt))
    return out


def _diff_class_members(dst_cls: ast.ClassDef, src_cls: ast.ClassDef) -> tuple[list[str], list[str]]:
    """Return (members_only_in_src, differing_members) for two ClassDefs."""
    d_mem = {t.id: ast.unparse(s) for s in dst_cls.body if isinstance(s, ast.Assign) for t in s.targets if isinstance(t, ast.Name)}
    s_mem = {t.id: ast.unparse(s) for s in src_cls.body if isinstance(s, ast.Assign) for t in s.targets if isinstance(t, ast.Name)}
    only_src = sorted(set(s_mem) - set(d_mem))
    diffs = [f"{k}: dst={d_mem[k]} | src={s_mem[k]}" for k in sorted(set(s_mem) & set(d_mem)) if s_mem[k] != d_mem[k]]
    return only_src, diffs


def inspect_subdir(*, dst_lib: Path, src_lib: Path, sub: str) -> None:
    """Print new files and real electrical/structural differences for sub."""
    dst_files = {p.name: p for p in sorted((dst_lib / sub).glob("*.py")) if p.name != "__init__.py"}
    src_files = {p.name: p for p in sorted((src_lib / sub).glob("*.py")) if p.name != "__init__.py"}
    print(f"=== {sub.upper()} ({len(set(src_files) - set(dst_files))} new, {len(set(src_files) & set(dst_files))} overlap) ===", flush=True)
    for name in sorted(set(src_files) & set(dst_files)):
        d_defs, s_defs = _defs_in_file(dst_files[name]), _defs_in_file(src_files[name])
        only_src = sorted(set(s_defs) - set(d_defs))
        conflicts = [k for k in sorted(set(s_defs) & set(d_defs)) if s_defs[k][1] != d_defs[k][1]]
        if not only_src and not conflicts:
            print(f"  [EQUIV] {name}", flush=True)
            continue
        print(f"  [DIFF] {name}:", flush=True)
        if only_src:
            print(f"    add classes: {', '.join(only_src)}", flush=True)
        for sym in conflicts:
            d_stmt, s_stmt = d_defs[sym][0], s_defs[sym][0]
            if isinstance(d_stmt, ast.ClassDef) and isinstance(s_stmt, ast.ClassDef):
                m_add, m_diff = _diff_class_members(d_stmt, s_stmt)
                print(f"    class {sym}: head_same={d_defs[sym][1].splitlines()[0] == s_defs[sym][1].splitlines()[0]}, add_members={m_add}, diff_members={m_diff}", flush=True)
            else:
                print(f"    {sym}: dst={d_defs[sym][1]} | src={s_defs[sym][1]}", flush=True)


def main(argv: list[str]) -> None:
    """CLI entry point: inspect_lib_merge.py DST_LIB SRC_LIB."""
    if len(argv) != 3:
        raise SystemExit("Usage: inspect_lib_merge.py DST_LIB SRC_LIB")
    inspect_subdir(dst_lib=Path(argv[1]), src_lib=Path(argv[2]), sub="parts")
    inspect_subdir(dst_lib=Path(argv[1]), src_lib=Path(argv[2]), sub="blocks")


if __name__ == "__main__":
    main(sys.argv)
