"""Проверки геометрических цепочек из описания помещения.

Если цепочка не сходится — сборка падает с понятным сообщением,
а не рисует молча неправильный чертёж.
"""
from __future__ import annotations

from .model import Room


class CheckError(RuntimeError):
    pass


def run(room: Room, strict: bool = True) -> list[str]:
    """Возвращает список предупреждений. При strict — кидает CheckError."""
    problems: list[str] = []
    warnings: list[str] = []

    # 1. Явные цепочки из конфига
    for c in room.checks:
        s = sum(c["parts"])
        if abs(s - c["total"]) > 1e-6:
            problems.append(
                f'{room.id}: цепочка «{c["label"]}» не сходится: '
                f'{" + ".join(str(p) for p in c["parts"])} = {s}, ожидалось {c["total"]} '
                f'(расхождение {s - c["total"]:+g} мм)'
            )

    # 2. Проём двери должен помещаться в стену
    if room.door:
        wall = room.door.get("wall", "front")
        a, b = room.door_opening
        wl = room.wall_length(wall)
        if a < 0:
            problems.append(f"{room.id}: дверь начинается до стены ({a} мм)")
        if b > wl + 1e-6:
            problems.append(
                f"{room.id}: проём двери выходит за стену: {b:.0f} > {wl:.0f} мм"
            )
        leaf = room.door.get("leaf")
        opening = room.door["opening"]
        if leaf and leaf > opening:
            warnings.append(
                f"{room.id}: полотно {leaf} мм шире проёма {opening} мм — "
                f"трактуется как радиус открывания, а не полотно"
            )

    # 3. Блок розеток не должен вылезать за стену и залезать на потолок
    sb = room.socket_block
    if sb:
        end = sb["offset_from_front"] + sb["length"]
        if end > room.length + 1e-6:
            problems.append(
                f"{room.id}: блок розеток выходит за правую стену: {end} > {room.length} мм"
            )
        top = sb["height_from_floor"] + sb["height"]
        if top > room.height + 1e-6:
            problems.append(
                f"{room.id}: блок розеток выше потолка: {top} > {room.height} мм"
            )
        if abs(top + sb.get("gap_to_ceiling", 0) - room.height) > 1e-6 and sb.get("gap_to_ceiling"):
            problems.append(
                f"{room.id}: блок розеток + зазор до потолка не равны высоте: "
                f"{top} + {sb['gap_to_ceiling']} != {room.height}"
            )

    # 4. Отверстия под трубу не должны пересекаться и выходить за габарит
    for h in room.feature("pipe_hole"):
        if h["height"] > room.height:
            problems.append(f"{room.id}: отверстие под трубу выше потолка")
        if h["width"] > room.wall_length(h["wall"]):
            problems.append(
                f"{room.id}: отверстие под трубу шире стены {h['wall']}"
            )
        if h.get("depth", 0) > room.wall_thickness:
            problems.append(
                f"{room.id}: глубина отверстия {h['depth']} мм больше толщины стены "
                f"{room.wall_thickness} мм"
            )
    holes = room.feature("pipe_hole")
    walls_used = [h["wall"] for h in holes]
    if len(walls_used) != len(set(walls_used)):
        problems.append(f"{room.id}: два отверстия под трубу в одной стене")

    # 5. Труба должна помещаться в отверстие
    p = room.pipe
    if p and holes:
        for h in holes:
            if p["height"] > h["height"]:
                problems.append(
                    f"{room.id}: труба {p['height']} мм не проходит в отверстие {h['height']} мм"
                )
            if p["width"] > h["width"]:
                problems.append(
                    f"{room.id}: труба {p['width']} мм не проходит в отверстие {h['width']} мм"
                )

    # 6. Мебель/короба внутри габарита
    for b in room.boxes:
        if b["x"] + b["length"] > room.length + 1e-6:
            problems.append(f"{room.id}: «{b['label']}» выходит за дальнюю стену")
        if b["y"] + b["width"] > room.width + 1e-6:
            problems.append(f"{room.id}: «{b['label']}» выходит за правую стену")
        if b["height"] > room.height + 1e-6:
            problems.append(f"{room.id}: «{b['label']}» выше потолка")

    if problems and strict:
        raise CheckError("\n".join(problems))
    return problems + warnings
