"""Ground fills after routing, all from the design: a copper pour on every signal layer whose board layer entry
declares "pour" (the net), and a grid of stitching vias from the stitch_grid rule that ties those pours to the
In1 plane. Pours cover the board inset by the edge clearance, drop islands and are filled by the caller. Grid
vias go only where they keep clearance from every foreign track, via and pad, from all holes and from every
part courtyard, so they never land under a body, in a pad or in a keepout. Two more rules are optional:
stitch_track_fence sets ground vias along both sides of the tracks of the net classes it names, and stitch_pad_vias
gives the ground pads of the parts on such nets more than one via."""

import math
import subprocess
import sys as _sys
from fnmatch import fnmatchcase
from pathlib import Path

for _p in ("/usr/lib/python3/dist-packages", "/usr/local/lib/python3/dist-packages"):
    if _p not in _sys.path:
        _sys.path.append(_p)

import pcbnew
from ssot import board_geometry, fab_rules, schema_views


def _rect(board: pcbnew.BOARD, inset_mm: float) -> tuple[float, float, float, float]:
    """Board outline in mm, shrunk by inset_mm on every side."""
    bb = board.GetBoardEdgesBoundingBox()
    return (
        pcbnew.ToMM(bb.GetLeft()) + inset_mm,
        pcbnew.ToMM(bb.GetTop()) + inset_mm,
        pcbnew.ToMM(bb.GetRight()) - inset_mm,
        pcbnew.ToMM(bb.GetBottom()) - inset_mm,
    )


def refill_with_rules(board_path: Path) -> None:
    """Fills the zones of a saved board again, with its net classes and its .kicad_dru: the filler of the Python
    interface knows neither, so its gap to an RF track would be the zone's own small one."""
    report = board_path.with_suffix(".refill.rpt")
    subprocess.run(
        ["kicad-cli", "pcb", "drc", "--refill-zones", "--save-board"]
        + ["--output", str(report), str(board_path)],
        check=True,
        capture_output=True,
    )
    report.unlink(missing_ok=True)


def add_outer_pours(board: pcbnew.BOARD, data: dict) -> list[str]:
    """One zone per signal layer that declares "pour"; returns the layers poured."""
    fr = fab_rules(data)
    x0, y0, x1, y1 = _rect(board, fr["edge_clearance_mm"])
    done: list[str] = []
    for lname in board_geometry(data)["layers"]:
        match data["board"]["layer"][lname]:
            case {"type": "signal", "pour": str(net)}:
                pass
            case _:
                continue
        ni = board.FindNet(net)
        if ni is None:
            raise ValueError(f"pour on {lname}: net {net!r} not on the board")
        z = pcbnew.ZONE(board)
        z.SetLayer(board.GetLayerID(lname))
        z.SetNet(ni)
        z.SetMinThickness(pcbnew.FromMM(fr["min_track_mm"]))
        z.SetLocalClearance(pcbnew.FromMM(fr["min_clearance_mm"]))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetAssignedPriority(0)
        ol = z.Outline()
        ol.NewOutline()
        for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ol.Append(pcbnew.FromMM(px), pcbnew.FromMM(py))
        board.Add(z)
        done.append(lname)
    return done


class ViaPlacer:
    """Adds vias of one net where they keep clearance from every foreign track, via and pad, from all holes and
    keepouts; the caller says whether part courtyards are forbidden too."""

    def __init__(self, board: pcbnew.BOARD, data: dict, rule: dict) -> None:
        self.board, self.fr = board, fab_rules(data)
        self.net = board.FindNet(str(rule["net"]))
        if self.net is None:
            raise ValueError(f"stitching: net {rule['net']!r} not on the board")
        self.via_mm, self.drill_mm = float(rule["via_mm"]), float(rule["drill_mm"])
        r = self.via_mm / 2
        self.copper_clr = pcbnew.FromMM(r + self.fr["min_clearance_mm"])
        self.hole_clr = pcbnew.FromMM(r + self.fr["hole_clearance_mm"])
        code = self.net.GetNetCode()
        self.foreign = [t for t in board.GetTracks() if t.GetNetCode() != code]
        self.own_vias = [
            t.GetPosition()
            for t in board.GetTracks()
            if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == code
        ]
        self.pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
        self.no_via = [
            z.Outline()
            for z in [
                *board.Zones(),
                *(z for fp in board.GetFootprints() for z in fp.Zones()),
            ]
            if z.GetIsRuleArea() and z.GetDoNotAllowVias()
        ]
        self.yards = []
        for fp in board.GetFootprints():
            fp.BuildCourtyardCaches()
            for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                cy = fp.GetCourtyard(lay)
                if cy.OutlineCount():
                    bb = cy.BBox()
                    bb.Inflate(pcbnew.FromMM(r))
                    self.yards.append(bb)
        self.edge = _rect(board, self.fr["edge_clearance_mm"] + r)

    def add(
        self, *, x_mm: float, y_mm: float, near_parts: bool = False, gap_mm: float = 0.0
    ) -> bool:
        """One via at the place, if it fits: outside every courtyard unless near_parts, gap_mm from the next own via."""
        x0, y0, x1, y1 = self.edge
        if not (x0 <= x_mm <= x1 and y0 <= y_mm <= y1):
            return False
        pos = pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))
        apart = pcbnew.FromMM(max(self.via_mm + self.fr["hole_to_hole_mm"], gap_mm))
        if (
            (not near_parts and any(bb.Contains(pos) for bb in self.yards))
            or any(ol.Contains(pos) for ol in self.no_via)
            or any(
                p.HitTest(pos, self.hole_clr if p.HasHole() else self.copper_clr)
                for p in self.pads
            )
            or any(t.HitTest(pos, self.copper_clr) for t in self.foreign)
            or any((v - pos).EuclideanNorm() < apart for v in self.own_vias)
        ):
            return False
        via = pcbnew.PCB_VIA(self.board)
        via.SetPosition(pos)
        via.SetWidth(pcbnew.FromMM(self.via_mm))
        via.SetDrill(pcbnew.FromMM(self.drill_mm))
        via.SetNet(self.net)
        self.board.Add(via)
        self.own_vias.append(pos)
        return True


def class_nets(data: dict, patterns: list[str]) -> set[str]:
    """The nets of every net class whose name matches one of the patterns."""
    return {
        str(n)
        for name, c in data["net_classes"].items()
        if any(fnmatchcase(name, p) for p in patterns)
        for n in c["nets"]
    }


def add_track_fences(board: pcbnew.BOARD, data: dict) -> int:
    """Ground vias on both sides of the tracks the stitch_track_fence rule names, offset_mm outside the gap to the
    pour; returns how many were placed."""
    rule = schema_views(data)["stitching"].get("track_fence")
    if rule is None:
        return 0
    nets = class_nets(data, rule["net_classes"])
    place = ViaPlacer(board, data, rule)
    pitch, placed = float(rule["pitch_mm"]), 0
    for t in list(board.GetTracks()):
        if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetname() not in nets:
            continue
        ax, ay, bx, by = (
            pcbnew.ToMM(v)
            for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
        )
        length = math.hypot(bx - ax, by - ay)
        if length < pitch / 2:
            continue
        ux, uy = (bx - ax) / length, (by - ay) / length
        off = pcbnew.ToMM(t.GetWidth()) / 2 + float(rule["gap_mm"] + rule["offset_mm"])
        n = max(1, round(length / pitch))
        for k in range(n):
            s = (k + 0.5) * length / n
            for side in (-off, off):
                placed += place.add(
                    x_mm=ax + ux * s - uy * side,
                    y_mm=ay + uy * s + ux * side,
                    gap_mm=pitch * 0.6,
                )
    return placed


def add_pad_vias(board: pcbnew.BOARD, data: dict) -> int:
    """More ground vias at the ground pads of the parts on the nets the stitch_pad_vias rule names, until each pad has
    per_pad of them within reach_mm of its edge; returns how many were placed."""
    rule = schema_views(data)["stitching"].get("pad_vias")
    if rule is None:
        return 0
    nets = class_nets(data, rule["net_classes"])
    place = ViaPlacer(board, data, rule)
    reach, want, placed = float(rule["reach_mm"]), int(rule["per_pad"]), 0
    step = place.via_mm / 2 + place.fr["min_clearance_mm"]
    for fp in board.GetFootprints():
        if fp.IsDNP() or not any(p.GetNetname() in nets for p in fp.Pads()):
            continue
        for p in fp.Pads():
            if p.GetNetname() != rule["net"] or p.HasHole():
                continue
            box = p.GetBoundingBox()
            x0, y0, x1, y1 = (
                pcbnew.ToMM(v)
                for v in (box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom())
            )
            grown = p.GetBoundingBox()
            grown.Inflate(pcbnew.FromMM(reach + place.via_mm / 2))
            have = sum(grown.Contains(v) for v in place.own_vias)
            c = fp.GetPosition()
            cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
            ring = [
                (x, y)
                for d in (step, step + place.fr["min_clearance_mm"])
                for x in (x0 - d, (x0 + x1) / 2, x1 + d)
                for y in (y0 - d, (y0 + y1) / 2, y1 + d)
                if not (x0 < x < x1 and y0 < y < y1)
            ]
            # away from the part first, so that the vias leave room for the track to its other pads
            for x, y in sorted(ring, key=lambda q: -math.dist(q, (cx, cy))):
                if have >= want:
                    break
                if place.add(x_mm=x, y_mm=y, near_parts=True):
                    have, placed = have + 1, placed + 1
    return placed


def add_grid_stitching(board: pcbnew.BOARD, data: dict) -> int:
    """Stitching vias on the stitch_grid rule's pitch wherever they fit; returns how many were placed."""
    grid = schema_views(data)["stitching"]["grid"]
    place, pitch = ViaPlacer(board, data, grid), float(grid["pitch_mm"])
    x0, y0, x1, y1 = _rect(
        board,
        place.fr["edge_clearance_mm"] + place.via_mm / 2 + float(grid["edge_inset_mm"]),
    )
    nx, ny = int((x1 - x0) // pitch), int((y1 - y0) // pitch)
    ox, oy = x0 + ((x1 - x0) - nx * pitch) / 2, y0 + ((y1 - y0) - ny * pitch) / 2

    return sum(
        place.add(x_mm=ox + i * pitch, y_mm=oy + j * pitch)
        for i in range(nx + 1)
        for j in range(ny + 1)
    )
