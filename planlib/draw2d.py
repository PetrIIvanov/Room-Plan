"""План помещения (вид сверху) с размерными цепочками.

Раскладка листа: смотришь на план так, будто стоишь у входа.
    вход (фронтальная стена) — снизу листа,
    дальняя стена            — сверху,
    левая стена              — слева,
    правая стена             — справа.

Поэтому координаты помещения (x вдоль длины, y вдоль ширины) переводятся
на лист транспонированием: S(x, y) = (y, x).
"""
from __future__ import annotations

import math

from matplotlib.patches import Rectangle, Arc, Circle, Polygon

from . import common as C
from . import door
from . import geom
from .model import Room


_ORIENT = "vertical"
_W = [0.0]  # ширина помещения (нужна для поворота в горизонтальную раскладку)


def _set_room(room: Room) -> None:
    _W[0] = room.width


def S(p) -> tuple[float, float]:
    """Координаты помещения -> координаты листа.

    Соглашение: «стоишь в проёме и смотришь внутрь» (вдоль +x). Тогда
    справа у входящего — y = 0, слева — y = width.

    vertical   — вход снизу, левая стена слева: x_листа = width - y, y_листа = x;
    horizontal — тот же вид, повёрнутый на 90° по часовой (печать A4):
                 вход слева, левая стена сверху: x_листа = x, y_листа = y.
    Зеркалирования нет ни в одной раскладке.
    """
    if _ORIENT == "horizontal":
        return (p[0], p[1])
    return (_W[0] - p[1], p[0])


def _ang(vec) -> float:
    """Угол направления на листе (0 — вправо, 90 — вверх)."""
    x0, y0 = S((0.0, 0.0))
    x1, y1 = S(vec)
    return math.degrees(math.atan2(y1 - y0, x1 - x0))


def _poly(ax, pts, **kw):
    ax.add_patch(Polygon([S(p) for p in pts], closed=True, **kw))


def _line(ax, p1, p2, **kw):
    ax.plot(*zip(S(p1), S(p2)), **kw)


def _room_rect(room: Room) -> tuple[float, float]:
    """Габарит помещения в координатах листа (ширина, высота)."""
    if _ORIENT == "horizontal":
        return (room.length, room.width)
    return (room.width, room.length)


# ------------------------------------------------------------------ стены
def _walls(ax, room: Room) -> None:
    t = room.wall_thickness
    rw, rh = _room_rect(room)

    ax.add_patch(Rectangle((0, 0), rw, rh, linewidth=C.LW_EDGE,
                           edgecolor="#222222", facecolor=C.C_ROOM, zorder=1))

    door_wall = room.door.get("wall") if room.door else None
    opening = room.door_opening if door_wall else None

    for wall in ("front", "back", "left", "right"):
        f = geom.frame(room, wall)
        segs = [(0.0, f.s_max)]
        if wall == door_wall:
            a, b = opening
            segs = [(0.0, a), (b, f.s_max)]
        for s1, s2 in segs:
            if s2 - s1 < 1:
                continue
            _poly(ax, f.rect(s1, s2, 0, t), linewidth=C.LW_WALL,
                  edgecolor="#4d4d4d", facecolor=C.C_WALL_FILL,
                  zorder=2, joinstyle="miter")

        if wall == door_wall:
            a, b = opening
            _line(ax, f.pt(a, 0), f.pt(b, 0), linestyle=(0, (4, 3)),
                  color=C.C_DOOR, lw=1.0, zorder=6)

    ax.add_patch(Rectangle((0, 0), rw, rh, linewidth=C.LW_EDGE,
                           edgecolor="#222222", facecolor="none", zorder=3))


# ------------------------------------------------------------------ дверь
def _door(ax, room: Room) -> None:
    """Дверь: створка рисуется прямоугольником, дуга — след её дальней кромки.

    Всё положение берётся из planlib.door.Swing, поэтому «заходит ли дуга на
    стену» проверяется арифметикой (clearance), а не на глаз по картинке.
    """
    if not room.door:
        return
    d = room.door
    f = geom.frame(room, d.get("wall", "front"))
    t = room.wall_thickness
    a, b = room.door_opening
    depth = d.get("frame_depth", 0)
    sw = door.swing(room)
    if sw is None:
        return

    # откосы в теле стены
    if depth:
        dd = min(depth, t)
        for s in (a, b):
            _line(ax, f.pt(s, 0), f.pt(s, dd), color=C.C_DOOR, lw=1.0, zorder=5)
        _line(ax, f.pt(a, dd), f.pt(b, dd), color=C.C_DOOR, lw=0.8,
              linestyle=(0, (2, 2)), zorder=5)

    # элемент коробки — в остатке проёма у дальнего откоса
    fe = d.get("frame_element", 0)
    if fe:
        _poly(ax, f.rect(b - fe, b, 0, t), facecolor=C.C_DOOR, alpha=0.5,
              edgecolor=C.C_DOOR, lw=0.8, zorder=7)

    # закрытая створка — тонким пунктиром
    closed = [f.pt(s, dd) for s, dd in sw.corners(a, 0.0)]
    _poly(ax, closed, facecolor=C.C_DOOR, alpha=0.10,
          edgecolor=C.C_DOOR, lw=0.8, linestyle=(0, (3, 2)), zorder=6)

    # открытая створка — прямоугольник leaf × thickness
    opened = [f.pt(s, dd) for s, dd in sw.corners(a, 90.0)]
    _poly(ax, opened, facecolor=C.C_DOOR, alpha=0.45,
          edgecolor=C.C_DOOR, lw=1.2, zorder=7)

    # ось петли — в теле коробки
    hinge = S(f.pt(a, sw.hinge_offset))
    ax.add_patch(Circle(hinge, 16, facecolor="#d62728", edgecolor="white",
                        lw=0.8, zorder=9))

    # дуга — след дальней кромки створки (радиус = полотно)
    a1, a2 = sorted((_ang(f.t), _ang((f.n[0] * sw.sign, f.n[1] * sw.sign))))
    if a2 - a1 > 180:
        a1, a2 = a2, a1 + 360
    ax.add_patch(Arc(hinge, 2 * sw.leaf, 2 * sw.leaf, theta1=a1, theta2=a2,
                     edgecolor=C.C_DOOR, lw=1.3, linestyle=(0, (5, 3)),
                     zorder=6))

    # заход полотна в помещение: от плоскости стены до дальней кромки
    if sw.passage > 1:
        s_mid = a + sw.thickness / 2
        p_wall = S(f.pt(s_mid, 0))
        p_deep = S(f.pt(s_mid, sw.sign * sw.passage))
        ax.annotate("", xy=p_wall, xytext=p_deep,
                    arrowprops=dict(arrowstyle="<|-|>", lw=0.9, color="#1f77b4",
                                    shrinkA=0, shrinkB=0, mutation_scale=6),
                    zorder=8)
        mid = ((p_wall[0] + p_deep[0]) / 2, (p_wall[1] + p_deep[1]) / 2)
        ax.text(*mid, f"{sw.passage:g}", fontsize=6, color="#1f77b4",
                ha="center", va="center", zorder=12,
                bbox=dict(boxstyle="round,pad=0.15", facecolor="white",
                          edgecolor="none", alpha=0.85))


# --------------------------------------------------------------- объекты
def _features(ax, room: Room) -> None:
    t = room.wall_thickness

    sk = room.skirting
    if sk:
        th = sk["thickness"]
        for wall in ("front", "back", "left", "right"):
            f = geom.frame(room, wall)
            if room.door and room.door.get("wall") == wall:
                a, b = room.door_opening
                segs = [(0, a), (b, f.s_max)]
            else:
                segs = [(0, f.s_max)]
            for s1, s2 in segs:
                if s2 - s1 < 1:
                    continue
                _poly(ax, f.rect(s1, s2, -th, 0), facecolor="#c9c9c9",
                      alpha=0.7, edgecolor="none", zorder=3)

    for wall_name, wd in room.walls.items():
        if wd.get("decor"):
            f = geom.frame(room, wall_name)
            _line(ax, f.pt(0, -3), f.pt(f.s_max, -3), color=C.C_DECOR,
                  lw=6, alpha=0.85, solid_capstyle="butt", zorder=4)

    p = room.pipe
    if p:
        f = geom.frame(room, p["wall"])
        _poly(ax, f.rect(0, f.s_max, -p["width"], 0), facecolor=C.C_PIPE,
              alpha=0.5, edgecolor="#7b241c", lw=1.0, zorder=5)
        m = S(f.pt(f.s_max / 2, -p["width"] / 2))
        ax.text(*m, f"труба {p['height']:g}×{p['width']:g}",
                rotation=90 if p["wall"] == "back" else 0,
                ha="center", va="center", fontsize=6, color="#7b241c",
                fontweight="bold", zorder=9,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="white",
                          edgecolor="none", alpha=0.8))

    for h in room.feature("pipe_hole"):
        f = geom.frame(room, h["wall"])
        w = h["width"]
        # отверстие прорублено в теле стены у дальнего угла
        s1, s2 = f.hole_span(w)
        _poly(ax, f.rect(s1, s2, 0, t), facecolor=C.C_HOLE,
              alpha=0.6, edgecolor="#2c3e50", lw=1.0, hatch="////", zorder=8)

    sb = room.socket_block
    if sb:
        f = geom.frame(room, sb["wall"])
        s1 = f.s_for_x(sb["offset_from_front"])
        s2 = s1 + sb["length"]
        _line(ax, f.pt(s1, 0), f.pt(s2, 0), color=C.C_SOCKET, lw=7,
              solid_capstyle="butt", zorder=8)
        for s in (s1, s2):
            _line(ax, f.pt(s, 0), f.pt(s, t * 0.6), color=C.C_SOCKET,
                  lw=1.0, zorder=8)

    for b in room.boxes:
        _poly(ax, [(b["x"], b["y"]), (b["x"] + b["length"], b["y"]),
                   (b["x"] + b["length"], b["y"] + b["width"]),
                   (b["x"], b["y"] + b["width"])],
              facecolor=b.get("color", C.C_BOX), alpha=0.5,
              edgecolor=b.get("edge", "#555555"), lw=1.0, zorder=5)
        m = S((b["x"] + b["length"] / 2, b["y"] + b["width"] / 2))
        ax.text(*m, f"{b['label']}\n{b['length']:g}×{b['width']:g}",
                ha="center", va="center", fontsize=6.5,
                color=b.get("edge", "#333333"), zorder=9)


# ------------------------------------------------------------ размеры
def _dim_chain(ax, room: Room, wall: str, parts, dist: float, fs=6.5):
    """Цепочка размеров вдоль стены; dist > 0 — снаружи помещения."""
    f = geom.frame(room, wall)
    cx, cy = S((room.length / 2, room.width / 2))
    s = 0.0
    for length in parts:
        if length < 1:
            s += length
            continue
        (x1, y1), (x2, y2) = S(f.pt(s, dist)), S(f.pt(s + length, dist))
        s += length
        if abs(y2 - y1) < 1e-6:
            C.dim_h(ax, x1, x2, y1, f"{length:g}", fs=fs, above=(y1 >= cy))
        else:
            C.dim_v(ax, y1, y2, x1, f"{length:g}", fs=fs, left=(x1 < cx))


def _dim_plan(room: Room) -> dict:
    """Раскладка размеров: стена -> список (звенья, отступ снаружи)."""
    t = room.wall_thickness
    door = room.door or {}
    door_wall = door.get("wall")
    sb = room.socket_block
    sb_wall = sb["wall"] if sb else None

    leaf = (door.get("leaf") or door.get("opening", 0)) if door else 0
    lvl_obj = t + 130
    plan: dict[str, list] = {}

    # габарит длины — на боковой стене, свободной от объектов
    len_wall = next((w for w in ("right", "left")
                     if w not in (door_wall, sb_wall)), "right")
    plan.setdefault(len_wall, []).append(([room.length], t + 150))

    # габарит ширины — на дальней (или фронтальной) стене
    wid_wall = next((w for w in ("back", "front")
                     if w not in (door_wall, sb_wall)), "back")
    plan.setdefault(wid_wall, []).append(([room.width], t + 150))

    # цепочка двери — снаружи, за дугой открывания
    if door:
        a, b = room.door_opening
        wl = room.wall_length(door_wall)
        plan.setdefault(door_wall, []).append(
            ([a, b - a, wl - b], t + leaf + 150))

    # цепочка блока розеток
    if sb:
        f = geom.frame(room, sb_wall)
        s1 = f.s_for_x(sb["offset_from_front"])
        s2 = s1 + sb["length"]
        plan.setdefault(sb_wall, []).append(
            ([s1, s2 - s1, room.wall_length(sb_wall) - s2], lvl_obj))

    return plan


def _dimensions(ax, room: Room) -> None:
    t = room.wall_thickness
    plan = _dim_plan(room)

    for wall, entries in plan.items():
        for parts, dist in entries:
            _dim_chain(ax, room, wall, parts, dist)

    sb = room.socket_block
    if sb:
        f = geom.frame(room, sb["wall"])
        s1 = f.s_for_x(sb["offset_from_front"])
        mx, my = S(f.pt(s1 + sb["length"] / 2, 0))
        cx, cy = S((room.length / 2, room.width / 2))
        tx = mx + (cx - mx) * 0.42
        ty = my + (cy - my) * 0.42
        ax.annotate(
            f"розетки {sb['length']:g}×{sb['height']:g}\n"
            f"H = {sb['height_from_floor']:g} от пола\n"
            f"до потолка {sb.get('gap_to_ceiling', 0):g}",
            xy=(mx, my), xytext=(tx, ty),
            fontsize=6.5, color="#8a6d0b", ha="center", va="center",
            arrowprops=dict(arrowstyle="-|>", lw=0.7, color="#8a6d0b"),
            zorder=10,
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white",
                      edgecolor="#e6d49a", alpha=0.92, lw=0.6),
        )

    # --- подписи стен: за самым дальним размером на этой стене ---
    labels = {
        "front": "ВХОД\n(фронтальная стена)",
        "back": "ДАЛЬНЯЯ СТЕНА",
        "left": "ЛЕВАЯ СТЕНА",
        "right": "ПРАВАЯ СТЕНА",
    }
    colors = {"front": "#6d4c1f", "back": "#2c3e50",
              "left": "#7d3c98", "right": "#8a6d0b"}
    for wall, text in labels.items():
        dist = max((d for _p, d in plan.get(wall, [])), default=t + 150) + 140
        f = geom.frame(room, wall)
        p = S(f.pt(f.s_max / 2, dist))
        ang = _ang(f.t) % 180
        rot = 0 if ang < 45 or ang > 135 else 90
        ax.text(*p, text, ha="center", va="center", fontsize=6.5,
                color=colors[wall], fontweight="bold", rotation=rot, zorder=9)

    # --- декор ---
    for wall_name, wd in room.walls.items():
        if not wd.get("decor"):
            continue
        f = geom.frame(room, wall_name)
        m = S(f.pt(f.s_max / 2, -t * 0.45))
        ang = _ang(f.t) % 180
        rot = 0 if ang < 45 or ang > 135 else 90
        ax.text(*m, "декор — навеска запрещена", ha="center", va="center",
                fontsize=6, color="#7d3c98", style="italic",
                rotation=rot, zorder=8)

    # --- отверстия под трубу: подпись внутри помещения, с выноской ---
    for h in room.feature("pipe_hole"):
        f = geom.frame(room, h["wall"])
        w = h["width"]
        s1, s2 = f.hole_span(w)
        sc = (s1 + s2) / 2
        anchor = S(f.pt(sc, -t * 0.5))
        tx, ty = S(f.pt(sc - 320, -t - 260))
        ax.annotate(
            f"отверстие\n{w:g}×{h['height']:g}",
            xy=anchor, xytext=(tx, ty),
            ha="center", va="center", fontsize=5.5, color="#2c3e50",
            zorder=9,
            arrowprops=dict(arrowstyle="-", lw=0.6, color="#2c3e50",
                            shrinkA=0, shrinkB=0),
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                      edgecolor="#c7cdd4", alpha=0.95, lw=0.5),
        )


def extent(room: Room) -> tuple[float, float, float, float]:
    """Габарит содержимого плана на листе: (xmin, xmax, ymin, ymax)."""
    t = room.wall_thickness
    plan = _dim_plan(room)

    pts = []
    for wall in ("front", "back", "left", "right"):
        dist = max((d for _p, d in plan.get(wall, [])), default=t + 150) + 130
        f = geom.frame(room, wall)
        for s in (0.0, f.s_max):
            pts.append(S(f.pt(s, dist)))
    for p in ((0, 0), (room.length, 0),
              (room.length, room.width), (0, room.width)):
        pts.append(S(p))

    if room.door:
        sw = door.swing(room)
        f = geom.frame(room, room.door.get("wall", "front"))
        a, _ = room.door_opening
        if sw is not None:
            for ang in (0.0, 45.0, 90.0):
                for s, dd in sw.corners(a, ang):
                    pts.append(S(f.pt(s, dd)))

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs) - 60, max(xs) + 60, min(ys) - 60, max(ys) + 60


def draw(ax, room: Room, with_dims: bool = True, with_title: bool = True,
         orient: str = "vertical") -> None:
    global _ORIENT
    _ORIENT = orient
    _set_room(room)

    _walls(ax, room)
    _features(ax, room)
    _door(ax, room)
    if with_dims:
        _dimensions(ax, room)

    xmin, xmax, ymin, ymax = extent(room)
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_aspect("equal")
    ax.set_axis_off()
    if with_title:
        ax.set_title(f"План — {room.name}", fontsize=C.FS_TITLE,
                     fontweight="bold", pad=18)


def render_png(room: Room, path: str, dpi: int = 170) -> None:
    import matplotlib.pyplot as plt

    C.setup_style()
    draw_ax_kw = dict(orient="vertical")
    _save(room, path, dpi, draw_ax_kw)


def _save(room, path, dpi, kw):
    import matplotlib.pyplot as plt

    global _ORIENT
    _ORIENT = kw.get("orient", "vertical")
    _set_room(room)
    xmin, xmax, ymin, ymax = extent(room)
    w, h = xmax - xmin, ymax - ymin
    fig, ax = plt.subplots(figsize=(min(10.0, max(4.0, 8.5 * w / max(h, 1))), 9.5))
    draw(ax, room, orient=kw.get("orient", "vertical"))
    fig.savefig(path, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
