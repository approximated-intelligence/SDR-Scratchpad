"""Ground vias after routing, and the spacing rules between net classes, on a small board without parts."""

import itertools
import json
import math
import subprocess
from pathlib import Path

import pytest

pcbnew = pytest.importorskip("pcbnew", reason="needs the Python module of KiCad")

from generate_kicad_sch import build_design_dru, build_netclass_defs
from ground_fills import add_outer_pours, add_track_fences, refill_with_rules
from ssot import load_design

DESIGN = Path(__file__).resolve().parent.parent / "src/rx_node_digital_3/board.py"
RF, DIGITAL, FAR = "/ch1/RF", "/adc1/D1_0", "/adc1/D1_1"
TRACKS = {RF: (30.0, 0.36), DIGITAL: (30.7, 0.12), FAR: (40.0, 0.12)}


@pytest.fixture(scope="module")
def board(tmp_path_factory: pytest.TempPathFactory) -> tuple[pcbnew.BOARD, Path, int]:
    data = load_design(DESIGN)
    path = tmp_path_factory.mktemp("vias") / "b.kicad_pcb"
    path.with_suffix(".kicad_dru").write_text(build_design_dru(DESIGN))
    classes = {
        n: [c] for n in TRACKS for c, d in data["net_classes"].items() if n in d["nets"]
    }
    b = pcbnew.CreateEmptyBoard()
    b.SetCopperLayerCount(4)
    mm = pcbnew.FromMM
    edge = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
    edge.SetStart(pcbnew.VECTOR2I(mm(10), mm(10)))
    edge.SetEnd(pcbnew.VECTOR2I(mm(60), mm(60)))
    edge.SetLayer(pcbnew.Edge_Cuts)
    b.Add(edge)
    for name in TRACKS:
        b.Add(pcbnew.NETINFO_ITEM(b, name))
    for name, (y, width) in TRACKS.items():
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(mm(20), mm(y)))
        t.SetEnd(pcbnew.VECTOR2I(mm(50), mm(y)))
        t.SetWidth(mm(width))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(b.FindNet(name))
        b.Add(t)
    pcbnew.SaveBoard(str(path), b)
    # saving a board writes a project file of its own, so this one comes after it
    path.with_suffix(".kicad_pro").write_text(
        json.dumps(
            {
                "net_settings": {
                    "classes": build_netclass_defs(DESIGN),
                    "netclass_assignments": classes,
                }
            }
        )
    )
    b = pcbnew.LoadBoard(str(path))
    b.Add(pcbnew.NETINFO_ITEM(b, "GND"))
    add_outer_pours(b, data)
    placed = add_track_fences(b, data)
    pro = path.with_suffix(".kicad_pro").read_text()
    pcbnew.SaveBoard(str(path), b)
    path.with_suffix(".kicad_pro").write_text(pro)
    refill_with_rules(path)
    return pcbnew.LoadBoard(str(path)), path, placed


def test_fence_follows_the_rf_track_only(
    board: tuple[pcbnew.BOARD, Path, int],
) -> None:
    b, _, placed = board
    vias = [
        (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
        for t in b.GetTracks()
        if t.Type() == pcbnew.PCB_VIA_T
    ]
    # 30 mm at 1.8 mm pitch; the digital track 0.7 mm below takes the place of that side
    assert len(vias) == placed == 17
    assert all(math.isclose(y, 30.0 - 0.18 - 0.25 - 0.4, abs_tol=1e-3) for _, y in vias)
    xs = sorted(x for x, _ in vias)
    assert max(right - left for left, right in itertools.pairwise(xs)) < 2.0


def test_pour_keeps_the_coplanar_gap(board: tuple[pcbnew.BOARD, Path, int]) -> None:
    b, _, _ = board
    zone = next(z for z in b.Zones() if z.GetLayer() == pcbnew.F_Cu)
    fill = zone.GetFilledPolysList(pcbnew.F_Cu)

    def copper(dy: float) -> bool:
        return fill.Contains(
            pcbnew.VECTOR2I(pcbnew.FromMM(35.3), pcbnew.FromMM(30.0 - dy))
        )

    assert not copper(0.18 + 0.24)
    assert copper(0.18 + 0.27)


def test_drc_reports_digital_next_to_rf(board: tuple[pcbnew.BOARD, Path, int]) -> None:
    _, path, _ = board
    out = path.with_suffix(".json")
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--format",
            "json",
            "--output",
            str(out),
            str(path),
        ],
        check=True,
        capture_output=True,
    )
    found = [
        v["description"]
        for v in json.loads(out.read_text())["violations"]
        if v["type"] == "clearance"
    ]
    assert len(found) == 1
    assert "ClassSpacing_rf_to_digital" in found[0]
