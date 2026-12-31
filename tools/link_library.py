"""Links the library files each design uses into its directory: src/<design>/board.py is the design,
src/<design>/parts/, src/<design>/blocks/ and the extended base are links into src/library.

    uv run python3 tools/link_library.py        (or: make links)

The files a design uses are its base, its top block, the blocks in library.replace, and everything these
import. A regular file in place of a link is a version of that design's own; it is kept, and its imports are
followed too. Links that nothing uses any more are removed. The library itself is never changed.
"""

import argparse
import ast
import os
from pathlib import Path

from ssot import _load_raw, _read_design

KINDS = ("parts", "blocks")


def imports_of(path: Path) -> set[str]:
    """The library files a part or block file imports, as blocks/NAME.py or parts/NAME.py."""
    found: set[str] = set()
    for node in ast.parse(path.read_text(encoding="utf-8"), filename=str(path)).body:
        match node:
            case ast.ImportFrom(module=str() as module, names=names):
                kind, _, name = module.partition(".")
                if kind in KINDS:
                    stems = [name] if name else [a.name for a in names]
                    found.update(f"{kind}/{stem}.py" for stem in stems)
    return found


def source_of(*, design_dir: Path, lib_dir: Path, name: str) -> Path:
    """The design's own file if there is one, else the library's."""
    own = design_dir / name
    if own.exists() and not own.is_symlink():
        return own
    if not (lib_dir / name).exists():
        raise FileNotFoundError(f"{design_dir}: {name} is not in {lib_dir}")
    return lib_dir / name


def base_files(*, design: Path, lib_dir: Path) -> set[str]:
    """The extended base designs, as boards/NAME.py."""
    found: set[str] = set()
    todo = [design]
    while todo:
        parents = _read_design(todo.pop()).get("extends", ())
        for parent in [parents] if isinstance(parents, str) else parents:
            name = f"boards/{parent}.py"
            if name not in found:
                found.add(name)
                todo.append(lib_dir / name)
    return found


def swapped_parts(*, lib_dir: Path, assembly: dict) -> set[str]:
    """The part files behind the parts that the assembly tables put in place of others."""
    names = {str(p) for t in assembly.values() for p in t.get("parts", {}).values()}
    return {
        f"parts/{path.name}"
        for path in (lib_dir / "parts").glob("*.py")
        for node in ast.parse(path.read_text(encoding="utf-8")).body
        if isinstance(node, ast.ClassDef) and node.name in names
    }


def library_files(*, design: Path, lib_dir: Path, library: dict) -> set[str]:
    """Every part and block file the design's top block and block replacements need."""
    replace = dict(library.get("replace", {}))
    todo = {f"blocks/{b}.py" for b in (library["top"], *replace, *replace.values())}
    found: set[str] = set()
    while todo:
        name = todo.pop()
        found.add(name)
        src = source_of(design_dir=design.parent, lib_dir=lib_dir, name=name)
        todo |= imports_of(src) - found
    return found


def set_link(*, link: Path, target: Path) -> bool:
    """Points link at target with a relative path; False if it already does or is a file of the design's own."""
    rel = os.path.relpath(target, link.parent)
    if link.is_symlink():
        if os.readlink(link) == rel:
            return False
    elif link.exists():
        return False
    link.parent.mkdir(exist_ok=True)
    tmp = link.with_name(f".tmp_{link.name}")
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(rel)
    os.replace(tmp, link)
    return True


def link_design(*, design: Path, lib_dir: Path) -> tuple[int, int, int]:
    """Brings one design's links up to date; returns how many it has, were set and were removed."""
    here = design.parent
    links = {
        here / Path(name).name: lib_dir / name
        for name in base_files(design=design, lib_dir=lib_dir)
    }
    fresh = sum(set_link(link=link, target=target) for link, target in links.items())
    data = _load_raw(design_path=design)
    files = library_files(design=design, lib_dir=lib_dir, library=data["library"])
    files |= swapped_parts(lib_dir=lib_dir, assembly=data.get("assembly", {}))
    more = {here / name: lib_dir / name for name in files}
    fresh += sum(set_link(link=link, target=target) for link, target in more.items())
    links |= more
    stale = [
        p
        for folder in (here, *(here / kind for kind in KINDS))
        for p in folder.glob("*.py")
        if p.is_symlink() and p not in links
    ]
    for p in stale:
        p.unlink()
    return (len(links), fresh, len(stale))


def unused_blocks(*, src_dir: Path) -> list[str]:
    """The library blocks that no design uses. The links have to be up to date."""
    used = {
        p.name
        for design in src_dir.glob("*/board.py")
        for p in design.parent.glob("blocks/*.py")
    }
    blocks = {p.name for p in (src_dir / "library" / "blocks").glob("*.py")}
    return sorted(name[:-3] for name in blocks - used - {"__init__.py"})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-dir", type=Path, default=Path("src"))
    ns = ap.parse_args()
    for design in sorted(ns.src_dir.glob("*/board.py")):
        total, fresh, stale = link_design(design=design, lib_dir=ns.src_dir / "library")
        print(
            f"SUCCESS: {design.parent}: {total} library files, {fresh} links set, {stale} removed",
            flush=True,
        )
    unused = ", ".join(unused_blocks(src_dir=ns.src_dir))
    print(f"Blocks no design uses: {unused or 'none'}", flush=True)


if __name__ == "__main__":
    main()
