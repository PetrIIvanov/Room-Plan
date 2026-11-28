"""Система координат стены.

Для каждой стены задаём:
    origin — точка начала стены,
    t       — единичный вектор вдоль стены,
    n       — единичный вектор нормали НАРУЖУ.

pt(s, d) = origin + s*t + d*n
    s — расстояние вдоль стены от начала (мм),
    d — смещение по нормали наружу (мм, d>0 — вне помещения).
"""
from __future__ import annotations

import math

from .model import Room

# origin, t, n
_FRAMES = {
    "front": ((0.0, 0.0), (0.0, 1.0), (-1.0, 0.0)),
    "back":  ("L",        (0.0, 1.0), (1.0, 0.0)),
    "left":  ((0.0, 0.0), (1.0, 0.0), (0.0, -1.0)),
    "right": ("W",        (1.0, 0.0), (0.0, 1.0)),
}


class WallFrame:
    def __init__(self, room: Room, wall: str):
        origin, t, n = _FRAMES[wall]
        self.room = room
        self.wall = wall
        self.t = t
        self.n = n
        self.s_max = room.wall_length(wall)
        if origin == "L":
            self.origin = (room.length, 0.0)
        elif origin == "W":
            self.origin = (0.0, room.width)
        else:
            self.origin = origin

    def pt(self, s: float, d: float = 0.0) -> tuple[float, float]:
        ox, oy = self.origin
        return (ox + s * self.t[0] + d * self.n[0],
                oy + s * self.t[1] + d * self.n[1])

    def rect(self, s1: float, s2: float, d1: float, d2: float) -> list[tuple[float, float]]:
        return [self.pt(s1, d1), self.pt(s2, d1), self.pt(s2, d2), self.pt(s1, d2)]

    def angle_along(self, sign: float = 1.0) -> float:
        """Угол направления вдоль стены (в градусах, экранная система)."""
        return math.degrees(math.atan2(sign * self.t[1], sign * self.t[0]))

    def angle_normal(self, sign: float = 1.0) -> float:
        """Угол направления нормали наружу (sign=-1 — внутрь)."""
        return math.degrees(math.atan2(sign * self.n[1], sign * self.n[0]))


def frame(room: Room, wall: str) -> WallFrame:
    return WallFrame(room, wall)
