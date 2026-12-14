"""Split a big sheet into overlapping arm-sized tiles and tell the user where to put the base.

Coordinates:
  sheet: origin at the far-left corner of the paper, X right, Y toward you.
  arm:   origin on the shoulder axis, X right, Y forward (toward the far edge).
The base always sits on the near side of the tile it paints. Tiles are painted from the
far edge toward you, so the base stands on paper that has not been painted yet.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from shapely.geometry import LineString, MultiLineString, Polygon, box
from shapely.ops import unary_union

from .image_to_strokes import paint_area
from .strokes import Stroke

BIG = 1e5


@dataclass
class Tile:
    index: int          # 1-based, in painting order
    row: int
    col: int
    x: float            # sheet rectangle of the tile
    y: float
    w: float
    h: float
    y0: float           # shoulder axis to near edge of tile
    cell: Polygon = None  # the part of the sheet this tile is responsible for
    strokes: list = field(default_factory=list)

    @property
    def shoulder(self) -> tuple[float, float]:
        """Nominal shoulder position in sheet coordinates."""
        return (self.x + self.w / 2, self.y + self.h + self.y0)

    def arm_to_sheet(self, pts) -> np.ndarray:
        pts = np.asarray(pts, dtype=float)
        cx, by = self.shoulder
        return np.stack([cx + pts[..., 0], by - pts[..., 1]], axis=-1)

    def sheet_to_arm(self, pts) -> np.ndarray:
        pts = np.asarray(pts, dtype=float)
        cx, by = self.shoulder
        return np.stack([pts[..., 0] - cx, by - pts[..., 1]], axis=-1)

    def marks(self, cfg: dict, paper_w: float, paper_h: float) -> dict:
        b = cfg["base"]
        out = {}
        for label, key, kind in (("L", "pointer_left", "pointer"), ("R", "pointer_right", "pointer"),
                                 ("A", "align_a", "align"), ("B", "align_b", "align")):
            sx, sy = self.arm_to_sheet(b[key])
            out[f"{label}{self.index}"] = {
                "x": round(float(sx), 1), "y": round(float(sy), 1), "kind": kind,
                "on_sheet": bool(0 <= sx <= paper_w and 0 <= sy <= paper_h)}
        return out

    def to_dict(self, cfg, paper_w, paper_h) -> dict:
        return {"index": self.index, "row": self.row, "col": self.col,
                "rect": [self.x, self.y, self.w, self.h], "y0": self.y0,
                "cell": [list(map(float, p)) for p in self.cell.exterior.coords],
                "marks": self.marks(cfg, paper_w, paper_h),
                "strokes": [s.to_dict() for s in self.strokes]}

    @classmethod
    def from_dict(cls, d) -> "Tile":
        x, y, w, h = d["rect"]
        t = cls(d["index"], d["row"], d["col"], x, y, w, h, d["y0"], Polygon(d["cell"]))
        t.strokes = [Stroke.from_dict(s) for s in d["strokes"]]
        return t


def _positions(start: float, length: float, tile: float, overlap: float) -> list[float]:
    if length <= tile:
        return [start + (length - tile) / 2]
    n = math.ceil((length - overlap) / (tile - overlap))
    step = (length - tile) / (n - 1)
    return [start + i * step for i in range(n)]


def _zigzag(pos: float, amp: float, period: float, vertical: bool) -> np.ndarray:
    # covers sheets up to 4 m; the ends are joined to far-away corners by _side()
    k = np.arange(0, int(2 * 5000 / period) + 1)
    along = -1000 + k * period / 2
    across = pos + amp * np.where(k % 2 == 0, 1.0, -1.0)
    pts = np.stack([across, along], axis=1) if vertical else np.stack([along, across], axis=1)
    return pts


def _side(seam: np.ndarray, vertical: bool, after: bool) -> Polygon:
    """Region on one side of a seam: right (vertical, after) / below (horizontal, after)."""
    far = BIG if after else -BIG
    if vertical:
        ring = list(map(tuple, seam)) + [(far, seam[-1, 1]), (far, seam[0, 1])]
    else:
        ring = list(map(tuple, seam)) + [(seam[-1, 0], far), (seam[0, 0], far)]
    return Polygon(ring).buffer(0)


def make_tiles(cfg: dict, paper_w: float, paper_h: float) -> list[Tile]:
    t = cfg["tile"]
    tw, th, ov = t["width"], t["height"], t["overlap"]
    ax, ay, aw, ah = paint_area(cfg, paper_w, paper_h)
    xs = _positions(ax, aw, tw, ov)
    ys = _positions(ay, ah, th, ov)

    def seams(pos, size, vertical):
        out = []
        for a, b in zip(pos, pos[1:]):
            actual_overlap = a + size - b
            amp = max(0.0, min(t.get("seam_stagger", 0), actual_overlap / 2 - 1))
            out.append(_zigzag((a + size + b) / 2, amp, t.get("seam_period", 24), vertical))
        return out

    vseams, hseams = seams(xs, tw, True), seams(ys, th, False)
    sheet = box(0, 0, paper_w, paper_h)
    tiles = []
    idx = 0
    for r, y in enumerate(ys):            # far edge (top of sheet) first
        for c, x in enumerate(xs):
            idx += 1
            cell = sheet.intersection(box(x, y, x + tw, y + th))
            if c > 0:
                cell = cell.intersection(_side(vseams[c - 1], True, True))
            if c < len(xs) - 1:
                cell = cell.intersection(_side(vseams[c], True, False))
            if r > 0:
                cell = cell.intersection(_side(hseams[r - 1], False, True))
            if r < len(ys) - 1:
                cell = cell.intersection(_side(hseams[r], False, False))
            if cell.geom_type != "Polygon":   # keep the biggest piece (should not happen)
                cell = max(getattr(cell, "geoms", [cell]), key=lambda g: g.area)
            tiles.append(Tile(idx, r, c, x, y, tw, th, t["y0"], cell))
    return tiles


def _lines(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom]
    if isinstance(geom, MultiLineString):
        return list(geom.geoms)
    if hasattr(geom, "geoms"):
        return [g for sub in geom.geoms for g in _lines(sub)]
    return []


def assign_strokes(tiles: list[Tile], strokes: list[Stroke], min_piece_mm: float = 0.5) -> None:
    """Cut every stroke at the tile seams and give each piece to its tile."""
    for tile in tiles:
        tile.strokes = []
    for s in strokes:
        if len(s.points) < 2:
            continue
        line = LineString(s.points)
        for tile in tiles:
            if not line.intersects(tile.cell):
                continue
            for piece in _lines(line.intersection(tile.cell)):
                if piece.length >= min_piece_mm:
                    tile.strokes.append(Stroke(s.color, np.asarray(piece.coords), s.kind))


def coverage(tiles: list[Tile]):
    return unary_union([t.cell for t in tiles])
