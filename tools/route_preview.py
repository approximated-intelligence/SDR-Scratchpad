"""Routing preview for a placed, unrouted board: one-layer negotiated-congestion (PathFinder) grid router per
side. Every non-plane net with two or more pads on that side is routed on a grid; nets that still share cells
after the last pass are conflicts. Writes a PNG (pads grey, keepouts light grey, each net its own colour,
conflicts red) and prints a summary: nets, dropped nets, open connections and the conflict hot spots by 5 mm tile.
Plane nets, clearances and CLOSED body keepouts come from the design, as for the DSN export.

    python3 tools/route_preview.py PLACED.kicad_pcb DESIGN.py B out.png
"""

import argparse
import sys as _sys
import time
from collections import Counter
from pathlib import Path

for _p in ("/usr/lib/python3/dist-packages", "/usr/local/lib/python3/dist-packages"):
    if _p not in _sys.path:
        _sys.path.append(_p)

import numpy as np
import pcbnew
from dsn_layers import body_keepouts
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, distance_transform_edt
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from ssot import board_geometry, fab_rules, load_design

OFFSETS = (
    (-1, 0, 1.0),
    (1, 0, 1.0),
    (0, -1, 1.0),
    (0, 1, 1.0),
    (-1, -1, 1.414),
    (-1, 1, 1.414),
    (1, -1, 1.414),
    (1, 1, 1.414),
)


def side_pads(
    board: pcbnew.BOARD, layer: int
) -> list[tuple[str, list[tuple[float, float]]]]:
    """Net name and outline (mm) of every pad with copper on layer."""
    out: list[tuple[str, list[tuple[float, float]]]] = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if not pad.IsOnLayer(layer):
                continue
            poly = pad.GetEffectivePolygon(layer)
            for k in range(poly.OutlineCount()):
                ol = poly.Outline(k)
                pts = [
                    (pcbnew.ToMM(ol.CPoint(i).x), pcbnew.ToMM(ol.CPoint(i).y))
                    for i in range(ol.PointCount())
                ]
                out.append((pad.GetNetname(), pts))
    return out


def side_keepouts(
    board: pcbnew.BOARD, data: dict, side: str
) -> list[list[tuple[float, float]]]:
    """CLOSED body keepouts of this side, from the same rule as the DSN export."""
    routing = [
        n
        for n in board_geometry(data)["layers"]
        if data["board"]["layer"][n].get("tracks", True)
    ]
    want = routing[0] if side == "F" else routing[-1]
    out: list[list[tuple[float, float]]] = []
    for ko in body_keepouts(board, dict(data["parts"]), routing):
        match ko:
            case ["keepout", _, ["polygon", str(layer), _, *coords]] if layer == want:
                v = [float(str(c)) / 1000.0 for c in coords]
                out.append([(v[i], -v[i + 1]) for i in range(0, len(v), 2)])
    return out


class Grid:
    """Board raster at pitch g mm: pad labels, nets, blocked cells and the routing state."""

    def __init__(self, board: pcbnew.BOARD, data: dict, side: str, g: float) -> None:
        bb = board.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
        self.g = g
        self.W = int(np.ceil(pcbnew.ToMM(bb.GetWidth()) / g)) + 1
        self.H = int(np.ceil(pcbnew.ToMM(bb.GetHeight()) / g)) + 1
        fr = fab_rules(data)
        half_track = pcbnew.ToMM(board.GetDesignSettings().GetCurrentTrackWidth()) / 2
        pad_clr, edge_clr = (
            fr["min_clearance_mm"] + half_track,
            fr["edge_clearance_mm"] + half_track,
        )
        planes = {
            str(d["net"])
            for d in data["board"]["layer"].values()
            if isinstance(d, dict) and d.get("tracks") is False
        }
        pads = side_pads(board, pcbnew.F_Cu if side == "F" else pcbnew.B_Cu)
        img = Image.new("I", (self.W, self.H), -1)
        dr = ImageDraw.Draw(img)
        for i, (_n, poly) in enumerate(pads):
            if len(poly) >= 3:
                dr.polygon(self.px(poly), fill=i, outline=i)
        pad_lab = np.array(img, dtype=np.int32)
        self.net_names = sorted({n for n, _p in pads if n})
        nid = {n: k for k, n in enumerate(self.net_names)}
        pad_net = np.array(
            [nid[n] if n else -1 for n, _p in pads] or [-1], dtype=np.int32
        )
        self.padmask = pad_lab >= 0
        self.cell_net = np.where(self.padmask, pad_net[np.maximum(pad_lab, 0)], -2)
        dist, (iy, ix) = distance_transform_edt(~self.padmask, return_indices=True)
        self.near_net = self.cell_net[iy, ix]
        self.near_close = dist * g < pad_clr + 1e-9
        ko = Image.new("1", (self.W, self.H), 0)
        kd = ImageDraw.Draw(ko)
        for poly in side_keepouts(board, data, side):
            kd.polygon(self.px(poly), fill=1)
        yy, xx = np.mgrid[0 : self.H, 0 : self.W]
        edge = (
            np.minimum.reduce([xx, yy, self.W - 1 - xx, self.H - 1 - yy]) * g < edge_clr
        )
        plane_ids = [nid[n] for n in planes if n in nid]
        self.blocked = (np.array(ko, dtype=bool) & ~self.padmask) | edge
        self.blocked |= np.isin(self.near_net, [*plane_ids, -1]) & self.near_close
        nets: dict[int, list[int]] = {}
        for i, (n, _p) in enumerate(pads):
            if n and n not in planes:
                nets.setdefault(nid[n], []).append(i)
        self.pad_cells = {
            i: np.flatnonzero((pad_lab == i).ravel()) for v in nets.values() for i in v
        }
        nets = {n: [i for i in v if self.pad_cells[i].size] for n, v in nets.items()}
        self.nets = {n: v for n, v in nets.items() if len(v) >= 2}
        self.hist = np.zeros(self.H * self.W)
        self.occ = np.zeros(self.H * self.W, dtype=np.int32)

    def px(self, pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [((x - self.x0) / self.g, (y - self.y0) / self.g) for x, y in pts]

    def footprint(self, cells: np.ndarray) -> np.ndarray:
        """Cells of a path grown by one cell: the track width the next nets must keep off."""
        m = np.zeros(self.H * self.W, bool)
        m[cells] = True
        return np.flatnonzero(
            binary_dilation(m.reshape(self.H, self.W), np.ones((3, 3), bool)).ravel()
        )

    def route(self, n: int, pres: float, margin_mm: float) -> tuple[np.ndarray, int]:
        """Steiner tree of net n inside its pad bounding box plus margin; returns cells and failed pads."""
        pids, W = self.nets[n], self.W
        ys, xs = np.divmod(np.concatenate([self.pad_cells[i] for i in pids]), W)
        m = int(margin_mm / self.g)
        ya, yb = max(ys.min() - m, 0), min(ys.max() + m, self.H - 1)
        xa, xb = max(xs.min() - m, 0), min(xs.max() + m, W - 1)
        h, w = yb - ya + 1, xb - xa + 1
        sub = np.ix_(np.arange(ya, yb + 1), np.arange(xa, xb + 1))
        foreign = (
            self.near_close[sub]
            & (self.near_net[sub] != n)
            & (self.near_net[sub] >= -1)
        ) | self.blocked[sub]
        foreign &= self.cell_net[sub] != n
        gidx = (
            np.arange(ya, yb + 1)[:, None] * W + np.arange(xa, xb + 1)[None, :]
        ).ravel()
        cost = (1.0 + self.hist[gidx]) * (1.0 + pres * self.occ[gidx])
        cost[foreign.ravel()] = np.inf
        r, c = np.mgrid[0:h, 0:w]
        src, dst, wt = [], [], []
        for dy, dx, ln in OFFSETS:
            ok = (r + dy >= 0) & (r + dy < h) & (c + dx >= 0) & (c + dx < w)
            s, t = (r * w + c)[ok], ((r + dy) * w + (c + dx))[ok]
            cw = cost[t] * ln
            good = np.isfinite(cw) & np.isfinite(cost[s])
            src.append(s[good])
            dst.append(t[good])
            wt.append(cw[good])
        a = csr_matrix(
            (np.concatenate(wt), (np.concatenate(src), np.concatenate(dst))),
            shape=(h * w, h * w),
        )
        loc = {i: np.flatnonzero(np.isin(gidx, self.pad_cells[i])) for i in pids}
        tree, todo, path, fails = set(loc[pids[0]].tolist()), list(pids[1:]), set(), 0
        while todo:
            dist_, pred = dijkstra(
                a,
                indices=np.fromiter(tree, int),
                min_only=True,
                return_predecessors=True,
            )[:2]
            best = min(todo, key=lambda i: dist_[loc[i]].min())
            tgt = int(loc[best][np.argmin(dist_[loc[best]])])
            todo.remove(best)
            if not np.isfinite(dist_[tgt]):
                fails += 1
                continue
            k = tgt
            while k >= 0 and k not in tree:
                path.add(k)
                k = int(pred[k])
            tree |= path | set(loc[best].tolist())
        return (gidx[np.fromiter(path, int)] if path else np.zeros(0, int)), fails


def preview(
    *,
    pcb: Path,
    design: Path,
    side: str,
    out_png: Path,
    iters: int,
    g: float,
    margin_mm: float,
    grow: float,
) -> int:
    """Routes one side, writes the picture and returns the number of open connections."""
    gr = Grid(pcbnew.LoadBoard(str(pcb)), load_design(design), side, g)
    print(
        f"grid {gr.W}x{gr.H} at {g} mm, nets {len(gr.nets)}, connections {sum(len(v) - 1 for v in gr.nets.values())}",
        flush=True,
    )
    paths: dict[int, tuple[np.ndarray, np.ndarray, int]] = {}
    order, t0 = sorted(gr.nets, key=lambda n: len(gr.nets[n])), time.time()
    for it in range(iters):
        pres = 0.5 * grow**it
        for n in order:
            if n in paths:
                gr.occ[paths[n][1]] -= 1
            cells, f = gr.route(n, pres, margin_mm)
            fp = gr.footprint(cells) if cells.size else cells
            paths[n] = (cells, fp, f)
            gr.occ[fp] += 1
        conf = sum(
            1 for c, _fp, _f in paths.values() if c.size and (gr.occ[c] > 1).any()
        )
        gr.hist[gr.occ > 1] += 1.0
        print(
            f"iter {it}: nets in conflict {conf}, blocked connections {sum(f for *_x, f in paths.values())}, {time.time() - t0:.0f}s",
            flush=True,
        )
        if conf == 0:
            break
    alive, occ2, dropped = dict(paths), np.zeros(gr.H * gr.W, np.int32), []
    for _c, fp, _f in alive.values():
        occ2[fp] += 1
    while bad := {
        n: int((occ2[c] > 1).sum())
        for n, (c, _fp, _f) in alive.items()
        if c.size and (occ2[c] > 1).any()
    }:
        n = max(bad, key=lambda k: bad[k])
        occ2[alive.pop(n)[1]] -= 1
        dropped.append(n)
    open_conn = sum(f for *_x, f in alive.values()) + sum(
        len(gr.nets[n]) - 1 for n in dropped
    )
    print(
        f"RESULT side {side}: nets {len(gr.nets)}, dropped nets {len(dropped)}, open connections {open_conn}",
        flush=True,
    )
    print("dropped:", sorted(gr.net_names[n] for n in dropped), flush=True)
    cc = np.zeros((gr.H, gr.W), bool)
    for c, _fp, _f in paths.values():
        if c.size:
            cc.ravel()[c[gr.occ[c] > 1]] = True
    ys, xs = np.nonzero(cc)
    hot = Counter(
        zip((xs * g + gr.x0) // 5 * 5, (ys * g + gr.y0) // 5 * 5, strict=True)
    )
    print(
        "conflict cells by 5 mm tile (x, y):",
        [((float(x), float(y)), k) for (x, y), k in hot.most_common(12)],
        flush=True,
    )
    rgb = np.full((gr.H, gr.W, 3), 255, np.uint8)
    rgb[gr.padmask] = (150, 150, 150)
    rgb[gr.blocked & ~gr.padmask] = (225, 225, 225)
    rng = np.random.default_rng(3)
    for c, _fp, _f in paths.values():
        rgb.reshape(-1, 3)[c] = rng.integers(0, 180, 3)
    rgb[cc] = (255, 0, 0)
    if side == "B":
        rgb = rgb[:, ::-1]
    img = Image.new("RGB", (gr.W, gr.H + 40), (255, 255, 255))
    img.paste(Image.fromarray(rgb), (0, 40))
    dr = ImageDraw.Draw(img)
    west, east = ("E", "W") if side == "B" else ("W", "E")
    title = (
        "BOTTOM, seen from below (mirrored)" if side == "B" else "TOP, seen from above"
    )
    dr.text((8, 12), f"{west}  <", fill=(0, 0, 0), font_size=18)
    dr.text((gr.W - 40, 12), f">  {east}", fill=(0, 0, 0), font_size=18)
    dr.text(
        (gr.W // 2 - 160, 12),
        f"{title}: {open_conn} open",
        fill=(0, 0, 0),
        font_size=18,
    )
    img.save(out_png)
    print(
        f"wrote {out_png} (bottom side mirrored, as seen from below)"
        if side == "B"
        else f"wrote {out_png}",
        flush=True,
    )
    return open_conn


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("pcb", type=Path, help="placed .kicad_pcb")
    ap.add_argument(
        "design", type=Path, help="design file the board was generated from"
    )
    ap.add_argument("side", choices=("F", "B"))
    ap.add_argument("out_png", type=Path)
    ap.add_argument("--iters", type=int, default=12, help="negotiation passes")
    ap.add_argument("--grid-mm", type=float, default=0.1)
    ap.add_argument(
        "--margin-mm", type=float, default=6.0, help="search box around each net's pads"
    )
    ap.add_argument(
        "--grow",
        type=float,
        default=1.6,
        help="present-congestion cost growth per pass",
    )
    ns = ap.parse_args()
    preview(
        pcb=ns.pcb,
        design=ns.design,
        side=ns.side,
        out_png=ns.out_png,
        iters=ns.iters,
        g=ns.grid_mm,
        margin_mm=ns.margin_mm,
        grow=ns.grow,
    )


if __name__ == "__main__":
    main()
