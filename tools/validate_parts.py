import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_lcsc_bom import check_spec_match, lookup_lcsc_sqlite, open_catalog

"Validates all LCSC part numbers in src/library/parts/*.py against jlcpcb-components.sqlite3."
import ast
from typing import NamedTuple

PARTS_DIR = Path("src/library/parts")


class PartSpec(NamedTuple):
    file: str
    cls_name: str
    lcsc: str
    value: str
    footprint: str
    desc: str


def _extract_parts() -> list[PartSpec]:
    specs: list[PartSpec] = []
    for py_file in sorted(PARTS_DIR.glob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            kw_map: dict[str, str] = {}
            for kw in node.keywords:
                if (
                    kw.arg
                    and isinstance(kw.value, ast.Constant)
                    and isinstance(kw.value.value, str)
                ):
                    kw_map[kw.arg] = kw.value.value
            if "lcsc" not in kw_map:
                continue
            desc = ""
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Name)
                    and (dec.func.id == "description")
                    and dec.args
                    and isinstance(dec.args[0], ast.Constant)
                    and isinstance(dec.args[0].value, str)
                ):
                    desc = dec.args[0].value
            specs.append(
                PartSpec(
                    file=py_file.name,
                    cls_name=node.name,
                    lcsc=kw_map["lcsc"],
                    value=kw_map.get("value", ""),
                    footprint=kw_map.get("footprint", ""),
                    desc=desc,
                )
            )
    return specs


def main() -> None:
    conn = open_catalog()
    by_code: dict[str, list[str]] = defaultdict(list)
    mismatches = 0
    specs = _extract_parts()
    for spec in specs:
        by_code[spec.lcsc].append(f"{spec.file}:{spec.cls_name}")
        info = lookup_lcsc_sqlite(conn, spec.lcsc)
        if info["status"] != "OK":
            print(
                f"MISSING  | {spec.cls_name:24s} | {spec.lcsc:10s} | Not in SQLite (Global Sourcing?)",
                flush=True,
            )
            continue
        err = (
            check_spec_match(
                comment=spec.value, fp=spec.footprint, info=info, des=spec.cls_name
            )
            if spec.footprint
            else None
        )
        if err:
            mismatches += 1
            print(
                f"MISMATCH | {spec.cls_name:24s} | {spec.lcsc:10s} | {info['mpn']:22s} -> {err}",
                flush=True,
            )
        else:
            print(
                f"OK       | {spec.cls_name:24s} | {spec.lcsc:10s} | {info['mpn']:22s} | {info['package']}",
                flush=True,
            )
    for code, owners in sorted(by_code.items()):
        if len(owners) > 1:
            mismatches += 1
            print(f"DUPLICATE| {code:24s} | shared by {owners}", flush=True)
    print(
        f"\nChecked {len(specs)} parts; {mismatches} mismatches/duplicates.", flush=True
    )
    if mismatches:
        sys.exit(1)


if __name__ == "__main__":
    main()
