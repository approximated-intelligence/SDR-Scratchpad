"""Each design is a directory src/<design> with board.py and links to exactly the library files it uses."""

import shutil
from pathlib import Path

import pytest
from link_library import KINDS, link_design
from ssot import discover_designs, load_design

SRC = Path(__file__).resolve().parent.parent / "src"
DESIGNS = discover_designs(src_dir=SRC)


def links_in(folder: Path) -> dict[str, Path]:
    found = [*folder.glob("*.py"), *(p for k in KINDS for p in folder.glob(f"{k}/*"))]
    return {
        p.relative_to(folder).as_posix(): p.readlink() for p in found if p.is_symlink()
    }


@pytest.fixture
def src(tmp_path: Path) -> Path:
    """A copy of src to change links in."""
    return shutil.copytree(SRC, tmp_path / "src", symlinks=True)


@pytest.mark.parametrize("design", DESIGNS, ids=lambda p: p.parent.name)
def test_links_are_up_to_date(design: Path, src: Path) -> None:
    """If this fails after an import was added or removed, run `make links`."""
    copy = src / design.parent.name
    before = links_in(copy)
    assert before
    link_design(design=copy / "board.py", lib_dir=src / "library")
    assert links_in(copy) == before


def test_missing_and_unused_links_are_repaired(src: Path) -> None:
    folder = src / DESIGNS[0].parent.name
    before = links_in(folder)
    unused = next(
        p.name
        for p in (src / "library" / "blocks").glob("*.py")
        if f"blocks/{p.name}" not in before
    )
    (folder / "blocks" / unused).symlink_to(f"../../library/blocks/{unused}")
    (folder / "parts" / "passives.py").unlink()
    link_design(design=folder / "board.py", lib_dir=src / "library")
    assert links_in(folder) == before


def test_a_file_of_the_designs_own_replaces_the_library_file(src: Path) -> None:
    folder = src / DESIGNS[0].parent.name
    own = folder / "parts" / "passives.py"
    text = own.read_text(encoding="utf-8") + "\n"
    own.unlink()
    own.write_text(text, encoding="utf-8")
    link_design(design=folder / "board.py", lib_dir=src / "library")
    assert not own.is_symlink()
    assert own.read_text(encoding="utf-8") == text
    assert load_design(folder / "board.py")["parts"]
