"""The code tables in the repository are exactly what tools/rebuild_codes.py computes from the program output."""

from pathlib import Path

import rebuild_codes


def test_tables_follow_from_the_program_output(tmp_path: Path) -> None:
    assert rebuild_codes.main(tmp_path) == 0
    made = [p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.is_file()]
    assert len(made) == 19
    differ = [
        str(p)
        for p in made
        if (tmp_path / p).read_bytes() != (rebuild_codes.ROOT / p).read_bytes()
    ]
    assert not differ
