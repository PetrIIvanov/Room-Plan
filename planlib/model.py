"""Загрузка описания помещения и производные величины.

Все размеры внутри модели — в МИЛЛИМЕТРАХ.
План (вид сверху), система координат:
    x = 0            — фронтальная стена (вход)
    x = length       — дальняя стена
    y = 0            — левая стена
    y = width        — правая стена
    z = 0            — пол, z = height — потолок
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

WALLS = ("front", "back", "left", "right")


@dataclass
class Room:
    id: str
    name: str
    length: float
    width: float
    height: float
    wall_thickness: float
    door: dict
    walls: dict
    features: list
    boxes: list
    checks: list
    notes: list
    ceiling: dict
    raw: dict

    # ---------- производные ----------
    @property
    def area_m2(self) -> float:
        return self.length * self.width / 1e6

    @property
    def volume_m3(self) -> float:
        return self.length * self.width * self.height / 1e9

    def wall_length(self, wall: str) -> float:
        return self.width if wall in ("front", "back") else self.length

    @property
    def door_opening(self) -> tuple[float, float]:
        """Интервал проёма вдоль стены (мм от начала стены)."""
        d = self.door
        a = d.get("offset_from_start", 0)
        return a, a + d["opening"]

    def feature(self, kind: str) -> list[dict]:
        return [f for f in self.features if f.get("type") == kind]

    def feature_one(self, kind: str) -> dict | None:
        found = self.feature(kind)
        return found[0] if found else None

    # --- конкретные объекты ---
    @property
    def socket_block(self) -> dict | None:
        return self.feature_one("socket_block")

    @property
    def pipe(self) -> dict | None:
        return self.feature_one("pipe")

    @property
    def skirting(self) -> dict | None:
        return self.feature_one("skirting")

    def socket_rect(self) -> tuple[float, float, float, float] | None:
        """Прямоугольник блока розеток на плане: (x, y, w, h) в мм."""
        b = self.socket_block
        if not b:
            return None
        if b["wall"] == "right":
            return (b["offset_from_front"], self.width - 0, b["length"], 0)
        return None

    def pipe_rect(self) -> tuple[float, float, float, float] | None:
        """Труба на плане: (x, y, dx, dy)."""
        p = self.pipe
        if not p:
            return None
        if p["wall"] == "back":
            return (self.length - p["width"], 0, p["width"], self.width)
        return None


def load(path: str) -> Room:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    size = d["size"]
    return Room(
        id=d["id"],
        name=d["name"],
        length=float(size["length"]),
        width=float(size["width"]),
        height=float(size["height"]),
        wall_thickness=float(d.get("wall_thickness", 100)),
        door=d.get("door", {}),
        walls=d.get("walls", {}),
        features=d.get("features", []),
        boxes=d.get("boxes", []),
        checks=d.get("checks", []),
        notes=d.get("notes", []),
        ceiling=d.get("ceiling", {}),
        raw=d,
    )


def load_all(directory: str) -> list[Room]:
    rooms = []
    for name in sorted(os.listdir(directory)):
        if name.endswith(".json"):
            rooms.append(load(os.path.join(directory, name)))
    return rooms
