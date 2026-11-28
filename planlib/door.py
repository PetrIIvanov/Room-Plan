"""Аналитика открывания двери — без «на глаз по картинке».

Створка — жёсткий прямоугольник ``leaf × thickness``, вращающийся вокруг оси
петли. Ось петли лежит НЕ на внутренней плоскости стены, а в теле коробки:
на ``hinge_offset`` наружу по нормали. Поэтому в помещение створка заходит на
``leaf - hinge_offset`` (кладовая №2: 690 - 70 = 620).

Отсюда всё считается формулами, а не подбором:

* ``passage``  — насколько створка заходит в помещение при открывании на 90°;
* ``radius``   — радиус дальней наружной кромки створки, hypot(leaf, thickness);
* ``wall_reach`` — самое дальнее по стене место, где створка может оказаться
  в плоскости стены (d = 0): sqrt(radius² - hinge_offset²);
* ``clearance`` — запас до дальнего откоса: opening - wall_reach.
  Отрицательный — створка бьёт по косяку.

Координаты створки задаются в системе стены: ``(s, d)``, где ``s`` — вдоль
стены, ``d`` — по нормали наружу (``d > 0`` — вне помещения).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .model import Room

# Допуск: расхождение меньше 2 мм считаем замерным шумом, а не конфликтом.
CLEARANCE_TOL = 2.0


@dataclass
class Swing:
    opening: float        # проём в стене
    leaf: float           # полотно (ширина створки)
    thickness: float      # толщина створки
    hinge_offset: float   # ось петли наружу от внутренней плоскости стены
    sign: float           # -1 — открывание внутрь, +1 — наружу

    # ---------------- производные ----------------
    @property
    def radius(self) -> float:
        """Радиус, который описывает дальний наружный угол створки."""
        return math.hypot(self.leaf, self.thickness)

    @property
    def passage(self) -> float:
        """На сколько створка заходит в помещение при открывании на 90°."""
        return self.leaf - self.hinge_offset

    @property
    def wall_reach(self) -> float:
        """Дальняя точка створки в плоскости стены, от оси петли."""
        return math.sqrt(max(self.radius ** 2 - self.hinge_offset ** 2, 0.0))

    @property
    def clearance(self) -> float:
        """Запас до дальнего откоса. < 0 — створка бьёт по косяку."""
        return self.opening - self.wall_reach

    @property
    def hits_wall(self) -> bool:
        return self.clearance < -CLEARANCE_TOL

    # ---------------- геометрия створки ----------------
    def corners(self, s0: float, angle_deg: float = 90.0) -> list[tuple[float, float]]:
        """Углы створки в системе стены при повороте на ``angle_deg``.

        ``angle_deg = 0``   — закрыта (вдоль стены),
        ``angle_deg = 90``  — открыта (перпендикулярно стене).
        """
        phi = math.radians(angle_deg)
        ux, uy = math.cos(phi), self.sign * math.sin(phi)
        vx, vy = -self.sign * math.sin(phi), self.sign * math.cos(phi)
        pts = []
        for u, v in ((0, 0), (self.leaf, 0),
                     (self.leaf, self.thickness), (0, self.thickness)):
            pts.append((s0 + u * ux + v * vx,
                        self.hinge_offset + u * uy + v * vy))
        return pts

    def far_edge(self, s0: float, angle_deg: float) -> tuple[float, float]:
        """Точка дальней кромки створки (u = leaf, v = 0) — её след и есть дуга."""
        return self.corners(s0, angle_deg)[1]


def swing(room: Room) -> Swing | None:
    d = room.door
    if not d:
        return None
    opening = float(d["opening"])
    leaf = float(d.get("leaf") or opening)
    thickness = float(d.get("leaf_thickness", 50))
    hinge_offset = float(d.get("hinge_offset", 0))
    sign = -1.0 if d.get("swing", "inward") == "inward" else 1.0
    return Swing(opening, leaf, thickness, hinge_offset, sign)
