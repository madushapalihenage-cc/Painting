"""A brush stroke: a polyline painted in one colour."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Stroke:
    color: int                 # index into config["paints"]
    points: np.ndarray         # (N, 2) mm
    kind: str = "fill"         # "fill" or "outline"

    def length(self) -> float:
        if len(self.points) < 2:
            return 0.0
        return float(np.linalg.norm(np.diff(self.points, axis=0), axis=1).sum())

    def reversed(self) -> "Stroke":
        return Stroke(self.color, self.points[::-1].copy(), self.kind)

    def to_dict(self):
        return {"color": self.color, "kind": self.kind,
                "points": np.round(self.points, 3).tolist()}

    @classmethod
    def from_dict(cls, d):
        return cls(d["color"], np.asarray(d["points"], dtype=float), d.get("kind", "fill"))


def color_order(cfg: dict) -> list[int]:
    """Paint indices ordered light to dark (watercolour layering)."""
    def lum(i):
        r, g, b = cfg["paints"][i]["rgb"]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    return sorted(range(len(cfg["paints"])), key=lum, reverse=True)
