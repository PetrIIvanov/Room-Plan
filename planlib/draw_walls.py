"""Развёртки стен: каждая стена в плоскости, с высотными отметками.

Развёртка строится «изнутри помещения»: смотрят на стену со стороны комнаты.
Горизонталь — вдоль стены (s), вертикаль — высота (z).
"""
from __future__ import annotations

import math

from matplotlib.patches import Rectangle, Polygon, Circle

from . import common as C
from . import geom
from .model import Room

WALL_TITLES = {
    "front": "Фронтальная стена (вход)",
    "back": "Дальняя стена",
    "left": "Левая стена",
    "right": "Правая стена",
}


def _skirting(ax, room: Room, wall: str) -> None:
    sk = room.skirting
    if not sk:
        return
    f = geom.frame(room, wall)
    segs = [(0.0, f.s_max)]
    if room.door and room.door.get("wall") == wall:
        a, b = room.door_opening
        segs = [(0.0, a), (b, f.s_max)]
    for s1, s2 in segs:
        if s2 - s1 < 1:
            continue
        ax.add_patch(Rectangle((s1, 0), s2 - s1, sk["height"],
                               facecolor="#d0d0d0", edgecolor="#9a9a9a",
                               lw=0.5, zorder=3))


def _door(ax, room: Room, wall: str) -> None:
    if not room.door or room.door.get("wall") != wall:
        return
    d = room.door
    a, b = room.door_opening
    fe = d.get("frame_element", 0)

    # проём
    ax.add_patch(Rectangle((a, 0), b - a, room.height, facecolor="#f2f2f2",
                           edgecolor="none", zorder=2))
    for s in (a, b):
        ax.plot([s, s], [0, room.height], color=C.C_DOOR, lw=1.2, zorder=6)
    ax.plot([a, b], [room.height, room.height], color=C.C_DOOR, lw=1.2, zorder=6)

    # элемент коробки у дальнего откоса (снаружи проёма)
    if fe:
        ax.add_patch(Rectangle((b - fe, 0), fe, room.height, facecolor=C.C_DOOR,
                               alpha=0.45, edgecolor=C.C_DOOR, lw=0.8, zorder=7))

    # подпись
    ax.annotate(
        f"проём {d['opening']:g}\nпроход {d.get('clear_passage', 0):g}\n"
        f"открывание {'наружу' if d.get('swing') == 'outward' else 'внутрь'}",
        xy=((a + b) / 2, room.height * 0.62),
        xytext=((a + b) / 2, room.height * 0.62),
        ha="center", va="center", fontsize=6.5, color="#6d4c1f", zorder=9,
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white",
                  edgecolor=C.C_DOOR, alpha=0.9, lw=0.6),
    )
    # высота проёма в задании не указана — показываем как есть, до потолка
    ax.text((a + b) / 2, room.height + 40, "высота проёма не задана",
            ha="center", va="bottom", fontsize=5.5, color="#8a6d3b",
            style="italic", zorder=9)

    # цепочка по проёму: до / проём / после
    f = geom.frame(room, wall)
    wl = f.s_max
    C.dim_h(ax, 0, a, -150, f"{a:g}", fs=6, above=False)
    C.dim_h(ax, a, b, -150, f"{b - a:g}", fs=6, above=False)
    if wl - b > 1:
        C.dim_h(ax, b, wl, -150, f"{wl - b:g}", fs=6, above=False)

    # элемент коробки подписываем текстом внутри проёма
    if fe:
        ax.annotate(f"коробка {fe:g}", xy=(b - fe / 2, room.height * 0.10),
                    xytext=(a + (b - a) * 0.30, room.height * 0.10),
                    fontsize=5.5, color=C.C_DOOR, ha="left", va="center",
                    zorder=9,
                    arrowprops=dict(arrowstyle="-|>", lw=0.6, color=C.C_DOOR,
                                    shrinkA=0, shrinkB=0, mutation_scale=5))


def _decor(ax, room: Room, wall: str) -> None:
    wd = room.walls.get(wall) or {}
    if not wd.get("decor"):
        return
    f = geom.frame(room, wall)
    ax.add_patch(Rectangle((0, 0), f.s_max, room.height, facecolor=C.C_DECOR,
                           alpha=0.16, edgecolor="none", zorder=1))
    # штриховка «декор»
    for x in range(0, int(f.s_max), 60):
        ax.plot([x, x + 30], [0, room.height], color=C.C_DECOR, lw=0.5,
                alpha=0.45, zorder=2)
    ax.text(f.s_max / 2, room.height * 0.5, "ДЕКОР — НАВЕСКА ЗАПРЕЩЕНА",
            ha="center", va="center", fontsize=9, color="#7d3c98",
            fontweight="bold", rotation=0, zorder=8,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor=C.C_DECOR, alpha=0.85, lw=0.8))


def _socket_block(ax, room: Room, wall: str) -> None:
    sb = room.socket_block
    if not sb or sb.get("wall") != wall:
        return
    f = geom.frame(room, sb["wall"])
    # offset_from_front отсчитывается от фронтальной стены, а s=0 у боковых
    # стен — на левом крае развёртки, поэтому переводим через координату x
    s1 = f.s_for_x(sb["offset_from_front"])
    s2 = s1 + sb["length"]
    z0 = sb["height_from_floor"]
    z1 = z0 + sb["height"]

    ax.add_patch(Rectangle((s1, z0), s2 - s1, sb["height"],
                           facecolor=C.C_SOCKET, alpha=0.85,
                           edgecolor="#8a6d0b", lw=1.2, zorder=7))
    # две розетки условно
    for k in (0.3, 0.7):
        ax.add_patch(Circle((s1 + (s2 - s1) * k, z0 + sb["height"] / 2),
                            9, facecolor="white", edgecolor="#8a6d0b",
                            lw=0.8, zorder=8))

    # привязки: одна цепочка по низу — от фронтальной стены / блок / до дальней
    C.dim_h(ax, 0, s1, -60, f"{s1:g}", fs=6, above=False)
    C.dim_h(ax, s1, s2, -60, f"{sb['length']:g}", fs=6, above=False)
    C.dim_h(ax, s2, f.s_max, -60, f"{f.s_max - s2:g}", fs=6, above=False)
    C.dim_v(ax, 0, z0, s2 + 55, f"{z0:g}", fs=6, left=False)
    C.dim_v(ax, z0, z1, s2 + 55, f"{sb['height']:g}", fs=6, left=False)
    gap = sb.get("gap_to_ceiling")
    if gap:
        C.dim_v(ax, z1, room.height, s2 + 55, f"{gap:g}", fs=6, left=False)


def _pipe(ax, room: Room, wall: str) -> None:
    p = room.pipe
    if not p or p.get("wall") != wall:
        return
    f = geom.frame(room, p["wall"])
    ax.add_patch(Rectangle((0, 0), f.s_max, p["height"],
                           facecolor=C.C_PIPE, alpha=0.55,
                           edgecolor="#7b241c", lw=1.0, zorder=5))
    ax.text(f.s_max / 2, p["height"] / 2,
            f"труба {p['height']:g}×{p['width']:g}", ha="center", va="center",
            fontsize=7, color="#7b241c", fontweight="bold", zorder=9)


def _holes(ax, room: Room, wall: str) -> None:
    for h in room.feature("pipe_hole"):
        if h.get("wall") != wall:
            continue
        f = geom.frame(room, wall)
        w, hh = h["width"], h["height"]
        # отверстие примыкает к дальнему углу — позиция задаётся смыслом
        s1, s2 = f.hole_span(w)
        ax.add_patch(Rectangle((s1, 0), s2 - s1, hh, facecolor="#ffffff",
                               edgecolor="#2c3e50", lw=1.4, zorder=8,
                               hatch="////"))
        # подпись — слева от отверстия, выше его
        ax.text(s1 - 60, hh + 90, f"отверстие {w:g}×{hh:g}",
                ha="right", va="bottom", fontsize=6, color="#2c3e50",
                zorder=9,
                bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                          edgecolor="none", alpha=0.9))
        C.dim_v(ax, 0, hh, s1 - 55, f"{hh:g}", fs=6, left=True)
        # ширину отверстия показываем ниже уровня пола — там свободно
        C.dim_h(ax, s1, s2, -110, f"{w:g}", fs=6, above=False)

def _boxes(ax, room: Room, wall: str) -> None:
    """Проекции коробов/мебели на стену — только для примыкающих к ней."""
    L, W = room.length, room.width
    eps = 60.0
    f = geom.frame(room, wall)
    for b in room.boxes:
        x1, x2 = b["x"], b["x"] + b["length"]
        y1, y2 = b["y"], b["y"] + b["width"]

        if wall == "left":
            if abs(W - y2) > eps:
                continue
            s1, s2 = f.span_x(x1, x2)
        elif wall == "right":
            if abs(y1) > eps:
                continue
            s1, s2 = f.span_x(x1, x2)
        elif wall == "front":
            if abs(x1) > eps:
                continue
            s1, s2 = f.span_y(y1, y2)
        else:  # back
            if abs(L - x2) > eps:
                continue
            s1, s2 = f.span_y(y1, y2)

        if s2 - s1 < 1:
            continue
        ax.add_patch(Rectangle((s1, 0), s2 - s1, b["height"],
                               facecolor=b.get("color", C.C_BOX), alpha=0.25,
                               edgecolor=b.get("edge", "#555555"),
                               lw=0.7, linestyle=(0, (3, 2)), zorder=4))
        # узкая проекция — подпись не влезает в одну строку
        narrow = (s2 - s1) < 520
        label = b["label"].replace(" ", "\n") if narrow else b["label"]
        ax.text((s1 + s2) / 2, b["height"] / 2, label, ha="center",
                va="center", fontsize=5.0 if narrow else 5.5,
                color="#333333", alpha=0.9, zorder=9)


def draw_wall(ax, room: Room, wall: str, with_dims: bool = True) -> None:
    f = geom.frame(room, wall)
    s_max = f.s_max
    H = room.height

    # Все развёртки строятся в одном направлении: s=0 — у фронтальной стены.
    # Так их удобно сверять с планом и между собой.
    ax.add_patch(Rectangle((0, 0), s_max, H, facecolor="#fbfbfb",
                           edgecolor="none", zorder=0))

    _decor(ax, room, wall)
    _skirting(ax, room, wall)
    _boxes(ax, room, wall)
    _pipe(ax, room, wall)
    _socket_block(ax, room, wall)
    _holes(ax, room, wall)
    _door(ax, room, wall)

    # контур
    ax.add_patch(Rectangle((0, 0), s_max, H, facecolor="none",
                           edgecolor="#333333", lw=1.4, zorder=10))

    # габаритные размеры
    C.dim_h(ax, 0, s_max, -320, f"{s_max:g}", fs=7)
    C.dim_v(ax, 0, H, s_max + 150, f"{H:g}", fs=7, left=False)

    # уровень пола
    ax.plot([-140, s_max + 70], [0, 0], color="#333333", lw=1.6, zorder=11)
    ax.text(-150, 0, "0.000", ha="right", va="center", fontsize=6, color="#333")

    ax.set_xlim(-340, s_max + 380)
    ax.set_ylim(-470, H + 170)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(f"{WALL_TITLES.get(wall, wall)} — {room.name}",
                 fontsize=11, fontweight="bold", pad=12)


def render_png(room: Room, wall: str, path: str, dpi: int = 170) -> None:
    import matplotlib.pyplot as plt

    C.setup_style()
    aspect = room.wall_length(wall) / room.height
    w_in = min(12.0, max(4.5, 7.0 * aspect))
    fig, ax = plt.subplots(figsize=(w_in, 7.2))
    draw_wall(ax, room, wall)
    fig.savefig(path, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
