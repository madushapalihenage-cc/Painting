"""Minimal SVG line-art reader: path, line, polyline, polygon, rect, circle, ellipse.

Transforms are not supported: in Inkscape, select everything and use Path > Object to Path
before saving, so shapes carry plain coordinates. Arcs are drawn as straight lines.
Each shape is painted in the paint nearest to its stroke colour (or its fill colour when it
has no stroke); shapes are traced as lines, not filled.
"""
from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET

import numpy as np

from .image_to_strokes import fit_rect, nearest_paint, paint_area
from .strokes import Stroke, color_order

_NUM = r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"
_TOKEN = re.compile(rf"([MmLlHhVvCcSsQqTtAaZz])|({_NUM})")
_NAMED = {"black": (0, 0, 0), "red": (255, 0, 0), "green": (0, 128, 0), "blue": (0, 0, 255),
          "yellow": (255, 255, 0), "orange": (255, 165, 0), "brown": (165, 42, 42),
          "grey": (128, 128, 128), "gray": (128, 128, 128), "purple": (128, 0, 128)}


def _color(el) -> tuple | None:
    style = dict(kv.split(":", 1) for kv in el.get("style", "").split(";") if ":" in kv)
    style = {k.strip(): v.strip() for k, v in style.items()}
    for key in ("stroke", "fill"):
        v = style.get(key, el.get(key))
        if not v or v == "none":
            continue
        v = v.lower()
        if v.startswith("#"):
            v = v[1:]
            if len(v) == 3:
                v = "".join(c * 2 for c in v)
            return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
        m = re.match(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", v)
        if m:
            return tuple(int(g) for g in m.groups())
        if v in _NAMED:
            return _NAMED[v]
    return (0, 0, 0)


def _bezier(p0, p1, p2, p3=None, n=16):
    t = np.linspace(0, 1, n)[1:, None]
    if p3 is None:
        return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def parse_path(d: str) -> list[np.ndarray]:
    toks = [(c, float(n) if n else None) for c, n in _TOKEN.findall(d)]
    toks = [c if c else n for c, n in toks]
    polys, cur, pos, start, i = [], [], np.zeros(2), np.zeros(2), 0
    cmd, last_ctrl = None, None

    def nums(k):
        nonlocal i
        vals = toks[i:i + k]
        if len(vals) < k or any(isinstance(v, str) for v in vals):
            raise ValueError("bad path data")
        i += k
        return np.array(vals, dtype=float)

    while i < len(toks):
        if isinstance(toks[i], str):
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                if cur:
                    cur.append(start.copy())
                    polys.append(np.array(cur))
                cur, pos = [], start.copy()
                continue
        elif cmd is None:
            raise ValueError("path must start with a command")
        rel = cmd.islower()
        base = pos if rel else np.zeros(2)
        c = cmd.upper()
        ctrl = None
        if c == "M":
            if len(cur) > 1:
                polys.append(np.array(cur))
            pos = base + nums(2)
            start, cur = pos.copy(), [pos.copy()]
            cmd = "l" if rel else "L"
        elif c == "L":
            pos = base + nums(2)
            cur.append(pos.copy())
        elif c == "H":
            pos = np.array([(pos[0] if rel else 0) + nums(1)[0], pos[1]])
            cur.append(pos.copy())
        elif c == "V":
            pos = np.array([pos[0], (pos[1] if rel else 0) + nums(1)[0]])
            cur.append(pos.copy())
        elif c in "CS":
            if c == "C":
                p1 = base + nums(2)
            else:
                p1 = 2 * pos - last_ctrl if last_ctrl is not None else pos.copy()
            p2, p3 = base + nums(2), base + nums(2)
            cur += list(_bezier(pos, p1, p2, p3))
            pos, ctrl = p3, p2
        elif c in "QT":
            if c == "Q":
                p1 = base + nums(2)
            else:
                p1 = 2 * pos - last_ctrl if last_ctrl is not None else pos.copy()
            p2 = base + nums(2)
            cur += list(_bezier(pos, p1, p2))
            pos, ctrl = p2, p1
        elif c == "A":  # approximate arcs with a straight line to the end point
            v = nums(7)
            pos = base + v[5:7]
            cur.append(pos.copy())
        last_ctrl = ctrl
    if len(cur) > 1:
        polys.append(np.array(cur))
    return polys


def _f(el, name, default=0.0):
    v = el.get(name)
    return float(re.match(_NUM, v).group()) if v else default


def _shape_polys(el, tag) -> list[np.ndarray]:
    if tag == "path":
        return parse_path(el.get("d", ""))
    if tag == "line":
        return [np.array([[_f(el, "x1"), _f(el, "y1")], [_f(el, "x2"), _f(el, "y2")]])]
    if tag in ("polyline", "polygon"):
        v = [float(n) for n in re.findall(_NUM, el.get("points", ""))]
        p = np.array(v[: len(v) // 2 * 2]).reshape(-1, 2)
        if tag == "polygon" and len(p):
            p = np.vstack([p, p[:1]])
        return [p] if len(p) > 1 else []
    if tag == "rect":
        x, y, w, h = _f(el, "x"), _f(el, "y"), _f(el, "width"), _f(el, "height")
        return [np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]])]
    if tag in ("circle", "ellipse"):
        cx, cy = _f(el, "cx"), _f(el, "cy")
        rx = _f(el, "r") if tag == "circle" else _f(el, "rx")
        ry = _f(el, "r") if tag == "circle" else _f(el, "ry")
        t = np.linspace(0, 2 * math.pi, 48)
        return [np.stack([cx + rx * np.cos(t), cy + ry * np.sin(t)], axis=1)]
    return []


def svg_to_strokes(cfg: dict, svg_path: str, paper_w: float, paper_h: float) -> list[Stroke]:
    root = ET.parse(svg_path).getroot()
    shapes = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        for poly in _shape_polys(el, tag):
            shapes.append((_color(el), poly))
    if not shapes:
        return []
    allp = np.vstack([p for _, p in shapes])
    lo, hi = allp.min(axis=0), allp.max(axis=0)
    size = np.maximum(hi - lo, 1e-6)
    s, ox, oy = fit_rect(size[0], size[1], paint_area(cfg, paper_w, paper_h))
    colors = nearest_paint(cfg, [c for c, _ in shapes])
    # line art: never leave a line unpainted even when it is close to the paper colour
    darkest = color_order(cfg)[-1]
    order = {c: i for i, c in enumerate(color_order(cfg))}
    strokes = []
    for (_, poly), col in zip(shapes, colors):
        col = int(col) if col >= 0 else darkest
        pts = (poly - lo) * s + np.array([ox, oy])
        strokes.append(Stroke(col, pts, "outline"))
    strokes.sort(key=lambda st: order[st.color])
    return strokes
