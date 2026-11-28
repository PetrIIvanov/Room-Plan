"""Система координат стены.

Для каждой стены задаём:
    origin — точка начала стены,
    t       — единичный вектор вдоль стены,
    n       — единичный вектор нормали НАРУЖУ.

pt(s, d) = origin + s*t + d*n
    s — расстояние вдоль стены от начала (мм),
    d — смещение по нормали наружу (мм, d>0 — вне помещения).

Инвариант для развёрток: s = 0 всегда у ЛЕВОГО края стены, если смотреть на неё
изнутри помещения. Тогда развёртка совпадает с видом на стену и ничего не надо
зеркалить. Соглашение о сторонах — «стоишь в проёме и смотришь внутрь»:
левая стена — та, что слева у входящего (y = width), правая — y = 0.
"""
from __future__ import annotations

import math

from .model import Room

# origin, t, n
_FRAMES = {
    # вход: смотрим внутрь вдоль +x; слева у входящего y = width
    "front": ((0.0, 0.0), (0.0, 1.0), (-1.0, 0.0)),
    "back":  ("LW",       (0.0, -1.0), (1.0, 0.0)),
    "left":  ("W",        (1.0, 0.0), (0.0, 1.0)),
    "right": ("L0",       (-1.0, 0.0), (0.0, -1.0)),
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
        elif origin == "LW":
            self.origin = (room.length, room.width)
        elif origin == "L0":
            self.origin = (room.length, 0.0)
        else:
            self.origin = origin

    def pt(self, s: float, d: float = 0.0) -> tuple[float, float]:
        ox, oy = self.origin
        return (ox + s * self.t[0] + d * self.n[0],
                oy + s * self.t[1] + d * self.n[1])

    def rect(self, s1: float, s2: float, d1: float, d2: float) -> list[tuple[float, float]]:
        return [self.pt(s1, d1), self.pt(s2, d1), self.pt(s2, d2), self.pt(s1, d2)]

    def s_for_x(self, x: float) -> float:
        """s, при котором точка стены имеет координату x (для боковых стен)."""
        if abs(self.t[0]) < 1e-9:
            return 0.0
        return (x - self.origin[0]) / self.t[0]

    def s_for_y(self, y: float) -> float:
        """s, при котором точка стены имеет координату y (для фронта/дальней)."""
        if abs(self.t[1]) < 1e-9:
            return 0.0
        return (y - self.origin[1]) / self.t[1]

    def span_x(self, x1: float, x2: float) -> tuple[float, float]:
        """Интервал s по диапазону x (только для боковых стен)."""
        return tuple(sorted((self.s_for_x(x1), self.s_for_x(x2))))  # type: ignore[return-value]

    def span_y(self, y1: float, y2: float) -> tuple[float, float]:
        """Интервал s по диапазону y (только для фронтальной/дальней)."""
        return tuple(sorted((self.s_for_y(y1), self.s_for_y(y2))))  # type: ignore[return-value]

    def s_back(self) -> float:
        """s у дальнего по x конца стены."""
        x0 = self.pt(0.0, 0.0)[0]
        x1 = self.pt(self.s_max, 0.0)[0]
        return 0.0 if x0 > x1 else self.s_max

    def hole_span(self, width: float) -> tuple[float, float]:
        """Интервал s для отверстия, примыкающего к дальнему углу.

        Отверстия прорублены у дальней стены, поэтому их положение задаётся
        смыслом («у дальнего угла»), а не номером конца оси s.
        """
        sb = self.s_back()
        d = -1.0 if self.t[0] > 0 else 1.0
        return tuple(sorted((sb, sb + d * width)))  # type: ignore[return-value]

    def angle_along(self, sign: float = 1.0) -> float:
        """Угол направления вдоль стены (в градусах, экранная система)."""
        return math.degrees(math.atan2(sign * self.t[1], sign * self.t[0]))

    def angle_normal(self, sign: float = 1.0) -> float:
        """Угол направления нормали наружу (sign=-1 — внутрь)."""
        return math.degrees(math.atan2(sign * self.n[1], sign * self.n[0]))


def frame(room: Room, wall: str) -> WallFrame:
    return WallFrame(room, wall)
