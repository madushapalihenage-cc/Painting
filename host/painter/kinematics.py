"""Two-link (SCARA) arm maths. Must match firmware/src/kinematics.h."""
from __future__ import annotations

import math
from dataclasses import dataclass


class Unreachable(ValueError):
    pass


@dataclass
class Arm:
    l1: float
    l2: float
    elbow_sign: int = -1
    shoulder_limits: tuple = (55.0, 235.0)
    elbow_limits: tuple = (-165.0, 0.0)

    @classmethod
    def from_config(cls, cfg: dict) -> "Arm":
        a = cfg["arm"]
        return cls(a["l1"], a["l2"], a.get("elbow_sign", -1),
                   tuple(a["shoulder_limits"]), tuple(a["elbow_limits"]))

    def ik(self, x: float, y: float) -> tuple[float, float]:
        """Brush position (mm) -> (shoulder, elbow) angles in degrees. Raises Unreachable."""
        r2 = x * x + y * y
        c = (r2 - self.l1 ** 2 - self.l2 ** 2) / (2 * self.l1 * self.l2)
        if c > 1.0 + 1e-9 or c < -1.0 - 1e-9:
            raise Unreachable(f"({x:.1f}, {y:.1f}) is out of reach")
        c = max(-1.0, min(1.0, c))
        t2 = self.elbow_sign * math.acos(c)
        t1 = math.atan2(y, x) - math.atan2(self.l2 * math.sin(t2), self.l1 + self.l2 * math.cos(t2))
        s = math.degrees(t1) % 360.0
        e = math.degrees(t2)
        lo, hi = self.shoulder_limits
        # bring the shoulder angle into the window if it is there modulo 360
        if s > hi and s - 360.0 >= lo:
            s -= 360.0
        if not (lo - 1e-6 <= s <= hi + 1e-6):
            raise Unreachable(f"({x:.1f}, {y:.1f}) needs shoulder {s:.1f} deg, limits {lo}..{hi}")
        elo, ehi = self.elbow_limits
        if not (elo - 1e-6 <= e <= ehi + 1e-6):
            raise Unreachable(f"({x:.1f}, {y:.1f}) needs elbow {e:.1f} deg, limits {elo}..{ehi}")
        return s, e

    def fk(self, shoulder_deg: float, elbow_deg: float) -> tuple[float, float]:
        t1 = math.radians(shoulder_deg)
        t2 = math.radians(elbow_deg)
        return (self.l1 * math.cos(t1) + self.l2 * math.cos(t1 + t2),
                self.l1 * math.sin(t1) + self.l2 * math.sin(t1 + t2))

    def reachable(self, x: float, y: float) -> bool:
        try:
            self.ik(x, y)
            return True
        except Unreachable:
            return False
