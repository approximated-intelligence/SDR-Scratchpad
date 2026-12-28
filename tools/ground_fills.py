"""Ground fills after routing, all from the design: a copper pour on every signal layer whose board layer entry
declares "pour" (the net), and a grid of stitching vias from the stitch_grid rule that ties those pours to the
In1 plane. Pours cover the board inset by the edge clearance, drop islands and are filled by the caller. Grid
vias go only where they keep clearance from every foreign track, via and pad, from all holes and from every
part courtyard, so they never land under a body, in a pad or in a keepout."""

import sys as _sys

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


def add_grid_stitching(board: pcbnew.BOARD, data: dict) -> int:
    """Stitching vias on the stitch_grid rule's pitch wherever they fit; returns how many were placed."""
    grid = schema_views(data)["stitching"]["grid"]
    fr = fab_rules(data)
    net = board.FindNet(str(grid["net"]))
    if net is None:
        raise ValueError(f"stitch_grid: net {grid['net']!r} not on the board")
    pitch, via_mm, drill_mm = (
        float(grid["pitch_mm"]),
        float(grid["via_mm"]),
        float(grid["drill_mm"]),
    )
    r = via_mm / 2
    x0, y0, x1, y1 = _rect(
        board, fr["edge_clearance_mm"] + r + float(grid["edge_inset_mm"])
    )
    copper_clr = pcbnew.FromMM(r + fr["min_clearance_mm"])
    hole_clr = pcbnew.FromMM(r + fr["hole_clearance_mm"])
    body_clr = pcbnew.FromMM(r)
    foreign = [t for t in board.GetTracks() if t.GetNetCode() != net.GetNetCode()]
    own_vias = [
        t
        for t in board.GetTracks()
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == net.GetNetCode()
    ]
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    no_via = [
        z.Outline()
        for z in [
            *board.Zones(),
            *(z for fp in board.GetFootprints() for z in fp.Zones()),
        ]
        if z.GetIsRuleArea() and z.GetDoNotAllowVias()
    ]
    yards = []
    for fp in board.GetFootprints():
        fp.BuildCourtyardCaches()
        for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            cy = fp.GetCourtyard(lay)
            if cy.OutlineCount():
                bb = cy.BBox()
                bb.Inflate(body_clr)
                yards.append(bb)
    placed = 0
    nx, ny = int((x1 - x0) // pitch), int((y1 - y0) // pitch)
    ox, oy = x0 + ((x1 - x0) - nx * pitch) / 2, y0 + ((y1 - y0) - ny * pitch) / 2
    for i in range(nx + 1):
        for j in range(ny + 1):
            pos = pcbnew.VECTOR2I(
                pcbnew.FromMM(ox + i * pitch), pcbnew.FromMM(oy + j * pitch)
            )
            if any(bb.Contains(pos) for bb in yards):
                continue
            if any(ol.Contains(pos) for ol in no_via):
                continue
            if any(
                p.HitTest(pos, hole_clr if p.HasHole() else copper_clr) for p in pads
            ):
                continue
            if any(t.HitTest(pos, copper_clr) for t in foreign):
                continue
            if any(
                (v.GetPosition() - pos).EuclideanNorm()
                < pcbnew.FromMM(via_mm + fr["hole_to_hole_mm"])
                for v in own_vias
            ):
                continue
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pos)
            via.SetWidth(pcbnew.FromMM(via_mm))
            via.SetDrill(pcbnew.FromMM(drill_mm))
            via.SetNet(net)
            board.Add(via)
            own_vias.append(via)
            placed += 1
    return placed
