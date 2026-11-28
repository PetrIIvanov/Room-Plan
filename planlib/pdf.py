"""Печатный PDF: A4 landscape, масштаб 1:20.

Состав:
    стр. 1 — план с размерами
    стр. 2..5 — развёртки стен
    стр. 6..7 — 3D-виды
    стр. 8 — примечания и ведомость
"""
from __future__ import annotations

from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from . import common as C
from . import door
from . import draw2d, draw_walls, draw3d
from .model import Room

A4_LANDSCAPE = (297.0, 210.0)  # мм
SCALE = 20.0                   # 1:20
MARGIN = 12.0                  # мм
TITLE_H = 16.0                 # мм


def _page():
    fig = plt.figure(figsize=(A4_LANDSCAPE[0] / 25.4, A4_LANDSCAPE[1] / 25.4))
    return fig


def _frame(fig, room: Room, caption: str, page_no: int, total: int) -> None:
    """Рамка листа, штамп и колонтитулы (в координатах листа, мм)."""
    W, H = A4_LANDSCAPE
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_axis_off()

    ax.add_patch(Rectangle((MARGIN, MARGIN), W - 2 * MARGIN, H - 2 * MARGIN,
                           facecolor="none", edgecolor="#222222", lw=1.0))
    # линия штампа
    ax.plot([MARGIN, W - MARGIN], [MARGIN + TITLE_H, MARGIN + TITLE_H],
            color="#222222", lw=0.8)

    ax.text(MARGIN + 4, MARGIN + TITLE_H * 0.52, f"{room.name} — {caption}",
            fontsize=9, fontweight="bold", va="center", color="#111111")
    ax.text(W - MARGIN - 4, MARGIN + TITLE_H * 0.52,
            f"М 1:{SCALE:g}   A4   {page_no}/{total}   размеры в мм",
            fontsize=7, va="center", ha="right", color="#555555")


def _mm_to_fig(fig, ax, w_mm, h_mm):
    """Помещает axes в лист так, чтобы 1 мм модели = 1/SCALE мм листа."""
    W, H = A4_LANDSCAPE
    avail_w = W - 2 * MARGIN - 10
    avail_h = H - 2 * MARGIN - TITLE_H - 10
    fig_w = w_mm / SCALE
    fig_h = h_mm / SCALE
    k = min(1.0, avail_w / fig_w, avail_h / fig_h)
    fig_w *= k
    fig_h *= k
    x0 = (W - fig_w) / 2
    y0 = MARGIN + TITLE_H + (avail_h - fig_h) / 2 + 2
    ax.set_position([x0 / W, y0 / H, fig_w / W, fig_h / H])
    return k


def _plan_page(pdf, room: Room, page_no: int, total: int) -> None:
    fig = _page()
    _frame(fig, room, "План", page_no, total)

    # для печати длину кладём по горизонтали — тогда 1:20 влезает на A4
    draw2d._ORIENT = "horizontal"
    xmin, xmax, ymin, ymax = draw2d.extent(room)
    w_model = xmax - xmin
    h_model = ymax - ymin

    ax = fig.add_axes([0, 0, 1, 1])
    _mm_to_fig(fig, ax, w_model, h_model)
    draw2d.draw(ax, room, with_title=False, orient="horizontal")
    pdf.savefig(fig)
    plt.close(fig)


def _wall_page(pdf, room: Room, wall: str, page_no: int, total: int) -> None:
    fig = _page()
    _frame(fig, room, draw_walls.WALL_TITLES.get(wall, wall), page_no, total)

    w_model = room.wall_length(wall) + 900
    h_model = room.height + 800
    ax = fig.add_axes([0, 0, 1, 1])
    _mm_to_fig(fig, ax, w_model, h_model)
    draw_walls.draw_wall(ax, room, wall)
    ax.set_title("")
    ax.set_title("")
    pdf.savefig(fig)
    plt.close(fig)


def _view_page(pdf, room: Room, elev, azim, title, page_no, total) -> None:
    fig = _page()
    _frame(fig, room, title, page_no, total)
    ax = fig.add_axes([0.06, 0.10, 0.88, 0.74], projection="3d")
    draw3d.draw(ax, room, elev, azim, "")
    pdf.savefig(fig)
    plt.close(fig)


def _notes_page(pdf, room: Room, warnings: list[str], page_no: int, total: int) -> None:
    fig = _page()
    _frame(fig, room, "Примечания и ведомость", page_no, total)
    ax = fig.add_axes([0, 0, 1, 1])
    W, H = A4_LANDSCAPE
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_axis_off()

    x = MARGIN + 8
    y = H - MARGIN - 16

    ax.text(x, y, "Основные размеры", fontsize=10, fontweight="bold")
    y -= 7
    rows = [
        ("Длина / ширина / высота",
         f"{room.length:g} × {room.width:g} × {room.height:g} мм"),
        ("Площадь по габаритам", f"{room.area_m2:.2f} м²"),
        ("Объём", f"{room.volume_m3:.2f} м³"),
        ("Толщина стен", f"{room.wall_thickness:g} мм"),
    ]
    if room.door:
        d = room.door
        sw = door.swing(room)
        rows += [
            ("Дверной проём", f"{d['opening']:g} мм"),
            ("Полотно / толщина",
             f"{sw.leaf:g} / {sw.thickness:g} мм" if sw else "—"),
            ("Чистый проход", f"{d.get('clear_passage', 0):g} мм"),
        ]
        if sw:
            rows += [
                ("Ось петли",
                 f"{sw.hinge_offset:g} мм в тело коробки"),
                ("Радиус открывания",
                 f"{sw.radius:.0f} мм (запас {sw.clearance:+.0f} мм)"),
            ]
        fe = d.get("frame_element", 0)
        fd = d.get("frame_depth", 0)
        if fe or fd:
            parts = []
            if fe:
                parts.append(f"элемент {fe:g} мм")
            if fd:
                parts.append(f"глубина {fd:g} мм")
            rows.append(("Коробка", ", ".join(parts)))
        rows.append(("Открывание",
                     "наружу" if d.get("swing") == "outward" else "внутрь"))
    sb = room.socket_block
    if sb:
        rows.append(("Блок розеток",
                     f"{sb['length']:g}×{sb['height']:g} мм, "
                     f"H={sb['height_from_floor']:g} мм"))
    p = room.pipe
    if p:
        rows.append(("Труба", f"{p['height']:g}×{p['width']:g} мм"))
    for h in room.feature("pipe_hole"):
        rows.append((f"Отверстие ({draw_walls.WALL_TITLES.get(h['wall'], h['wall']).lower()})",
                     f"{h['width']:g}×{h['height']:g} мм, "
                     f"глубина {h.get('depth', 0):g} мм"))
    sk = room.skirting
    if sk:
        rows.append(("Плинтус", f"{sk['thickness']:g}×{sk['height']:g} мм"))

    for k, v in rows:
        ax.text(x, y, k, fontsize=8, color="#555555")
        ax.text(x + 95, y, v, fontsize=8, color="#111111")
        y -= 5.6

    y -= 5
    ax.text(x, y, "Примечания", fontsize=10, fontweight="bold")
    y -= 6.5
    for n in room.notes:
        ax.text(x, y, f"— {n}", fontsize=7.6, color="#333333")
        y -= 4.8

    if warnings:
        y -= 4
        ax.text(x, y, "Требует сверки", fontsize=10, fontweight="bold",
                color="#8a5a00")
        y -= 6.5
        for w in warnings:
            ax.text(x, y, f"! {w}", fontsize=7.6, color="#8a5a00")
            y -= 4.8

    pdf.savefig(fig)
    plt.close(fig)


def render(room: Room, path: str, warnings: list[str] | None = None) -> int:
    C.setup_style()
    warnings = warnings or []
    walls = ("front", "left", "right", "back")
    total = 1 + len(walls) + len(draw3d.VIEWS) + 1

    with PdfPages(path) as pdf:
        n = 1
        _plan_page(pdf, room, n, total)
        n += 1
        for w in walls:
            _wall_page(pdf, room, w, n, total)
            n += 1
        for title, elev, azim in draw3d.VIEWS:
            _view_page(pdf, room, elev, azim, title, n, total)
            n += 1
        _notes_page(pdf, room, warnings, n, total)

        info = pdf.infodict()
        info["Title"] = f"{room.name} — чертежи"
        info["Subject"] = "План, развёртки стен, 3D"
    return total
