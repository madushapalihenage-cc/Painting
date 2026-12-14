"""Turn a picture into brush strokes in sheet coordinates (mm)."""
from __future__ import annotations

import cv2
import numpy as np

from .strokes import Stroke, color_order

PX_PER_MM = 2.0


def fit_rect(content_w: float, content_h: float, area: tuple) -> tuple[float, float, float]:
    """Scale and offset to fit content (w, h) centred into area (x, y, w, h).
    Returns (scale, offset_x, offset_y)."""
    ax, ay, aw, ah = area
    s = min(aw / content_w, ah / content_h)
    return s, ax + (aw - content_w * s) / 2, ay + (ah - content_h * s) / 2


def paint_area(cfg: dict, paper_w: float, paper_h: float) -> tuple:
    m = cfg["painting"].get("margin", 15)
    return (m, m, paper_w - 2 * m, paper_h - 2 * m)


def _lab(rgb_list) -> np.ndarray:
    arr = np.asarray(rgb_list, dtype=np.uint8).reshape(-1, 1, 3)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float)


def nearest_paint(cfg: dict, rgb_colors) -> np.ndarray:
    """Index of the nearest paint for each colour, or -1 when the paper colour is nearest."""
    targets = [p["rgb"] for p in cfg["paints"]] + [cfg.get("paper_rgb", [250, 250, 250])]
    tl = _lab(targets)
    cl = _lab(rgb_colors)
    d = np.linalg.norm(cl[:, None, :] - tl[None, :, :], axis=2)
    idx = d.argmin(axis=1)
    idx[idx == len(cfg["paints"])] = -1
    return idx


def label_image(cfg: dict, rgb: np.ndarray, n_colors: int) -> np.ndarray:
    """Per-pixel paint index (-1 = leave the paper bare)."""
    small = cv2.bilateralFilter(rgb, 9, 40, 9)
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    k = max(1, min(n_colors + 1, len(lab)))  # +1 so the paper usually gets its own cluster
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, labels, centres = cv2.kmeans(lab, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    centres_rgb = cv2.cvtColor(np.clip(centres, 0, 255).astype(np.uint8).reshape(-1, 1, 3),
                               cv2.COLOR_LAB2RGB).reshape(-1, 3)
    mapping = nearest_paint(cfg, centres_rgb)
    return mapping[labels.reshape(rgb.shape[:2])]


def _runs(row: np.ndarray):
    """Start/end (exclusive) indices of True runs in a 1D bool array."""
    d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def hatch_mask(mask: np.ndarray, color: int, spacing_mm: float, brush_mm: float,
               min_mm: float, px_to_mm) -> list[Stroke]:
    """Fill a mask with back-and-forth strokes, chained into zig-zags where rows overlap."""
    h, w = mask.shape
    step = max(1, int(round(spacing_mm * PX_PER_MM)))
    trim = brush_mm / 2.0
    chains = []  # each: dict(points=list, row=int, end_x=float, dir=+1/-1)
    done = []
    for row in range(step // 2, h, step):
        y = px_to_mm(0, row)[1]
        new_chains = []
        for a, b in _runs(mask[row]):
            x0 = px_to_mm(a - 0.5, row)[0] + trim
            x1 = px_to_mm(b - 0.5, row)[0] - trim
            if x1 - x0 < min_mm:
                if (b - a) / PX_PER_MM >= brush_mm * 0.75:  # narrow but brush-wide: a dab
                    xc = (x0 + x1) / 2
                    x0, x1 = xc - min_mm / 2, xc + min_mm / 2
                else:
                    continue
            joined = None
            for ch in chains:
                if ch["used"]:
                    continue
                near = x1 if ch["dir"] > 0 else x0
                overlap = min(x1, ch["x1"]) - max(x0, ch["x0"])
                if overlap > brush_mm and abs(near - ch["end_x"]) <= 3 * spacing_mm:
                    joined = ch
                    break
            if joined:
                joined["used"] = True
                if joined["dir"] > 0:
                    joined["points"] += [(x1, y), (x0, y)]
                    joined.update(dir=-1, end_x=x0)
                else:
                    joined["points"] += [(x0, y), (x1, y)]
                    joined.update(dir=1, end_x=x1)
                joined.update(x0=x0, x1=x1)
                new_chains.append(joined)
            else:
                new_chains.append({"points": [(x0, y), (x1, y)], "dir": 1, "end_x": x1,
                                   "x0": x0, "x1": x1, "used": True})
        kept = {id(ch) for ch in new_chains}
        done += [ch for ch in chains if id(ch) not in kept]
        for ch in new_chains:
            ch["used"] = False
        chains = new_chains
    done += chains
    return [Stroke(color, np.asarray(ch["points"], dtype=float), "fill") for ch in done]


def outline_mask(mask: np.ndarray, color: int, brush_mm: float, px_to_mm) -> list[Stroke]:
    r = max(1, int(round(brush_mm / 2 * PX_PER_MM)))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    inner = cv2.erode(mask.astype(np.uint8), kernel)
    contours, _ = cv2.findContours(inner, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in contours:
        c = cv2.approxPolyDP(c, 0.5 * PX_PER_MM, True).reshape(-1, 2)
        if len(c) < 2:
            continue
        pts = np.array([px_to_mm(px, py) for px, py in c] + [px_to_mm(*c[0])])
        s = Stroke(color, pts, "outline")
        if s.length() >= 3 * brush_mm:
            out.append(s)
    return out


def image_to_strokes(cfg: dict, image_path: str, paper_w: float, paper_h: float,
                     n_colors: int = 5) -> list[Stroke]:
    bgr = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise FileNotFoundError(image_path)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return rgb_to_strokes(cfg, rgb, paper_w, paper_h, n_colors)


def rgb_to_strokes(cfg: dict, rgb: np.ndarray, paper_w: float, paper_h: float,
                   n_colors: int = 5) -> list[Stroke]:
    p = cfg["painting"]
    ih, iw = rgb.shape[:2]
    scale, ox, oy = fit_rect(iw, ih, paint_area(cfg, paper_w, paper_h))
    out_w = max(1, int(round(iw * scale * PX_PER_MM)))
    out_h = max(1, int(round(ih * scale * PX_PER_MM)))
    rgb = cv2.resize(rgb, (out_w, out_h), interpolation=cv2.INTER_AREA)
    labels = label_image(cfg, rgb, n_colors)

    def px_to_mm(px, py):
        return (ox + (px + 0.5) / PX_PER_MM, oy + (py + 0.5) / PX_PER_MM)

    brush = p["brush_width"]
    k = max(1, int(round(brush / 2 * PX_PER_MM)))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    strokes: list[Stroke] = []
    for color in color_order(cfg):
        mask = (labels == color).astype(np.uint8)
        if not mask.any():
            continue
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel).astype(bool)
        strokes += hatch_mask(mask, color, p["hatch_spacing"], brush, p["min_stroke_mm"], px_to_mm)
        if p.get("outline", True):
            strokes += outline_mask(mask, color, brush, px_to_mm)
    return strokes
