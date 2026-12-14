"""Rigid 2D transforms (rotation + shift)."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class Rigid2D:
    """p' = R(theta) @ p + (tx, ty)."""
    theta: float = 0.0  # radians
    tx: float = 0.0
    ty: float = 0.0

    def apply(self, pts):
        pts = np.asarray(pts, dtype=float)
        c, s = math.cos(self.theta), math.sin(self.theta)
        x, y = pts[..., 0], pts[..., 1]
        return np.stack([c * x - s * y + self.tx, s * x + c * y + self.ty], axis=-1)

    def to_dict(self):
        return {"theta_deg": math.degrees(self.theta), "tx": self.tx, "ty": self.ty}

    @classmethod
    def from_dict(cls, d):
        return cls(math.radians(d.get("theta_deg", 0.0)), d.get("tx", 0.0), d.get("ty", 0.0))

    @classmethod
    def from_two_points(cls, a0, b0, a1, b1) -> "Rigid2D":
        """The rigid transform taking a0 -> a1 and b0 -> b1 (best fit: rotation from the
        direction of a->b, shift so the midpoints coincide)."""
        a0, b0, a1, b1 = (np.asarray(p, dtype=float) for p in (a0, b0, a1, b1))
        v0, v1 = b0 - a0, b1 - a1
        theta = math.atan2(v1[1], v1[0]) - math.atan2(v0[1], v0[0])
        theta = (theta + math.pi) % (2 * math.pi) - math.pi
        m0, m1 = (a0 + b0) / 2, (a1 + b1) / 2
        c, s = math.cos(theta), math.sin(theta)
        rm0 = np.array([c * m0[0] - s * m0[1], s * m0[0] + c * m0[1]])
        t = m1 - rm0
        return cls(theta, float(t[0]), float(t[1]))
