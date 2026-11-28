"""3D-виды помещения (аксонометрия)."""
from __future__ import annotations

import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from . import common as C
from . import door
from . import geom
from .model import Room


def _quad(ax, pts, **kw):
    ax.add_collection3d(Poly3DCollection([pts], **kw))


def _box(ax, x, y, z, dx, dy, dz, face, edge, alpha=0.55, lw=1.0):
    p = [
        (x, y, z), (x + dx, y, z), (x + dx, y + dy, z), (x, y + dy, z),
        (x, y, z + dz), (x + dx, y, z + dz), (x + dx, y + dy, z + dz), (x, y + dy, z + dz),
    ]
    faces = [
        [p[0], p[1], p[2], p[3]], [p[4], p[5], p[6], p[7]],
        [p[0], p[1], p[5], p[4]], [p[2], p[3], p[7], p[6]],
        [p[0], p[3], p[7], p[4]], [p[1], p[2], p[6], p[5]],
    ]
    ax.add_collection3d(Poly3DCollection(faces, facecolors=face,
                                         alpha=alpha, edgecolors=edge,
                                         linewidths=lw))


def _floor_tiles(ax, room: Room, tile: float = 500.0) -> None:
    """Пол шахматкой — даёт масштаб и привязку к полу.

    Клетки считаются из габарита, неполные по краям обрезаются. Тона близкие,
    чтобы не спорить с содержимым помещения.
    """
    L, W = room.length, room.width
    cA, cB = "#e9ecef", "#bfc6cf"
    ny = int(np.ceil(W / tile))
    nx = int(np.ceil(L / tile))
    faces, colors = [], []
    for iy in range(ny):
        for ix in range(nx):
            x0, y0 = ix * tile, iy * tile
            x1, y1 = min(x0 + tile, L), min(y0 + tile, W)
            faces.append([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])
            colors.append(cB if (ix + iy) % 2 else cA)
    ax.add_collection3d(Poly3DCollection(faces, facecolors=colors,
                                         alpha=1.0, edgecolors="none"))


def _wall_planes(ax, room: Room) -> None:
    t = room.wall_thickness
    L, W, H = room.length, room.width, room.height

    # пол и потолок
    _floor_tiles(ax, room)
    _quad(ax, [(0, 0, H), (L, 0, H), (L, W, H), (0, W, H)],
          facecolors="#ffffff", alpha=0.12, edgecolors="#333", linewidths=1)

    # стены (с проёмом, если дверь в этой стене)
    for wall in ("front", "back", "left", "right"):
        f = geom.frame(room, wall)
        segs = [(0.0, f.s_max)]
        if room.door and room.door.get("wall") == wall:
            a, b = room.door_opening
            segs = [(0.0, a), (b, f.s_max)]
        for s1, s2 in segs:
            if s2 - s1 < 1:
                continue
            p = [f.pt(s1, 0), f.pt(s2, 0), f.pt(s2, 0), f.pt(s1, 0)]
            quad = [(p[0][0], p[0][1], 0), (p[1][0], p[1][1], 0),
                    (p[1][0], p[1][1], H), (p[0][0], p[0][1], H)]
            _quad(ax, quad, facecolors="#cfe2f3", alpha=0.28,
                  edgecolors="#444", linewidths=0.8)


def _door3d(ax, room: Room) -> None:
    if not room.door:
        return
    d = room.door
    f = geom.frame(room, d.get("wall", "front"))
    a, b = room.door_opening
    sw = door.swing(room)
    H = room.height
    if sw is None:
        return

    # створка в открытом положении (90°) — прямоугольник leaf × thickness
    pts = [f.pt(s, dd) for s, dd in sw.corners(a, 90.0)]
    _quad(ax, [(pts[0][0], pts[0][1], 0), (pts[1][0], pts[1][1], 0),
               (pts[2][0], pts[2][1], 0), (pts[3][0], pts[3][1], 0)],
          facecolors=C.C_DOOR, alpha=0.20, edgecolors="none")
    _quad(ax, [(pts[0][0], pts[0][1], H), (pts[1][0], pts[1][1], H),
               (pts[2][0], pts[2][1], H), (pts[3][0], pts[3][1], H)],
          facecolors=C.C_DOOR, alpha=0.20, edgecolors="none")
    for i in range(4):
        p, q = pts[i], pts[(i + 1) % 4]
        _quad(ax, [(p[0], p[1], 0), (q[0], q[1], 0),
                   (q[0], q[1], H), (p[0], p[1], H)],
              facecolors=C.C_DOOR, alpha=0.42, edgecolors="#5d3a1a",
              linewidths=1.2)

    # контур проёма
    for s in (a, b):
        p = f.pt(s, 0)
        ax.plot([p[0], p[0]], [p[1], p[1]], [0, H], color="#5d3a1a", lw=1.4)


def _features3d(ax, room: Room) -> None:
    t = room.wall_thickness

    # плинтус
    sk = room.skirting
    if sk:
        th, hh = sk["thickness"], sk["height"]
        for wall in ("front", "back", "left", "right"):
            f = geom.frame(room, wall)
            segs = [(0.0, f.s_max)]
            if room.door and room.door.get("wall") == wall:
                a, b = room.door_opening
                segs = [(0.0, a), (b, f.s_max)]
            for s1, s2 in segs:
                if s2 - s1 < 1:
                    continue
                p = [f.pt(s1, 0), f.pt(s2, 0), f.pt(s2, -th), f.pt(s1, -th)]
                _quad(ax, [(p[0][0], p[0][1], 0), (p[1][0], p[1][1], 0),
                           (p[1][0], p[1][1], hh), (p[0][0], p[0][1], hh)],
                      facecolors="#bfbfbf", alpha=0.8, edgecolors="none")

    # труба
    p = room.pipe
    if p:
        f = geom.frame(room, p["wall"])
        x0, y0 = f.pt(0, -p["width"])
        x1, y1 = f.pt(f.s_max, 0)
        ax.add_collection3d(Poly3DCollection(
            [[(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)],
             [(x0, y0, p["height"]), (x1, y0, p["height"]),
              (x1, y1, p["height"]), (x0, y1, p["height"])],
             [(x0, y0, 0), (x1, y0, 0), (x1, y0, p["height"]), (x0, y0, p["height"])],
             [(x0, y1, 0), (x1, y1, 0), (x1, y1, p["height"]), (x0, y1, p["height"])]],
            facecolors=C.C_PIPE, alpha=0.6, edgecolors="#7b241c", linewidths=1.0))

    # блок розеток
    sb = room.socket_block
    if sb:
        f = geom.frame(room, sb["wall"])
        s1 = f.s_for_x(sb["offset_from_front"])
        s2 = s1 + sb["length"]
        z0, z1 = sb["height_from_floor"], sb["height_from_floor"] + sb["height"]
        p1 = f.pt(s1, 0)
        p2 = f.pt(s2, 0)
        _quad(ax, [(p1[0], p1[1], z0), (p2[0], p2[1], z0),
                   (p2[0], p2[1], z1), (p1[0], p1[1], z1)],
              facecolors=C.C_SOCKET, alpha=0.9, edgecolors="#8a6d0b", linewidths=1.2)

    # отверстия под трубу
    for h in room.feature("pipe_hole"):
        f = geom.frame(room, h["wall"])
        w, hh = h["width"], h["height"]
        s1, s2 = f.hole_span(w)
        p1 = f.pt(s1, 0)
        p2 = f.pt(s2, 0)
        _quad(ax, [(p1[0], p1[1], 0), (p2[0], p2[1], 0),
                   (p2[0], p2[1], hh), (p1[0], p1[1], hh)],
              facecolors="#2c3e50", alpha=0.55, edgecolors="#1b2631", linewidths=1.0)

    # декор
    for wall_name, wd in room.walls.items():
        if not wd.get("decor"):
            continue
        f = geom.frame(room, wall_name)
        p1 = f.pt(0, -1)
        p2 = f.pt(f.s_max, -1)
        _quad(ax, [(p1[0], p1[1], 0), (p2[0], p2[1], 0),
                   (p2[0], p2[1], room.height), (p1[0], p1[1], room.height)],
              facecolors=C.C_DECOR, alpha=0.22, edgecolors="none")

    # короба и мебель
    for b in room.boxes:
        _box(ax, b["x"], b["y"], 0, b["length"], b["width"], b["height"],
             b.get("color", C.C_BOX), b.get("edge", "#555555"), alpha=0.45)


def _labels(ax, room: Room) -> None:
    p = room.pipe
    if p:
        f = geom.frame(room, p["wall"])
        m = f.pt(f.s_max / 2, -p["width"] / 2)
        ax.text(m[0], m[1], p["height"] + 60, "труба", fontsize=7,
                color="#7b241c", ha="center", fontweight="bold")

    sb = room.socket_block
    if sb:
        f = geom.frame(room, sb["wall"])
        s1 = f.s_for_x(sb["offset_from_front"])
        m = f.pt(s1 + sb["length"] / 2, 0)
        ax.text(m[0], m[1], sb["height_from_floor"] + sb["height"] + 70,
                "розетки", fontsize=7, color="#8a6d0b", ha="center",
                fontweight="bold")

    for wall_name, wd in room.walls.items():
        if not wd.get("decor"):
            continue
        f = geom.frame(room, wall_name)
        m = f.pt(f.s_max / 2, -30)
        ax.text(m[0], m[1], room.height * 0.55, "декор", fontsize=7,
                color="#7d3c98", ha="center", fontweight="bold")


def draw(ax, room: Room, elev: float, azim: float, title: str) -> None:
    _wall_planes(ax, room)
    _features3d(ax, room)
    _door3d(ax, room)
    _labels(ax, room)

    t = room.wall_thickness
    ax.set_xlim(-t, room.length + t)
    ax.set_ylim(-t, room.width + t)
    ax.set_zlim(0, room.height)
    ax.set_box_aspect((room.length, room.width, room.height))
    ax.set_xlabel("X, мм", fontsize=7, labelpad=-4)
    ax.set_ylabel("Y, мм", fontsize=7, labelpad=-4)
    ax.set_zlabel("Z, мм", fontsize=7, labelpad=-4)
    ax.tick_params(labelsize=6, pad=-2)
    ax.view_init(elev=elev, azim=azim)
    ax.set_title(title, fontsize=11, fontweight="bold", pad=6)


VIEWS = [
    ("3D — общий вид", 24, -62),
    ("3D — вид от входа", 12, 158),
]


def render_png(room: Room, path: str, elev: float, azim: float,
               title: str, dpi: int = 170) -> None:
    import matplotlib.pyplot as plt

    C.setup_style()
    fig = plt.figure(figsize=(9.0, 8.0))
    ax = fig.add_subplot(111, projection="3d")
    draw(ax, room, elev, azim, title)
    fig.savefig(path, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
