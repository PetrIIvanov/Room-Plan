"""Общие настройки matplotlib и помощники для чертежей."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Arc, Circle
from matplotlib.lines import Line2D

MM = 1.0  # внутри модели всё в мм; на чертеже рисуем тоже в мм

# --- палитра ---
C_WALL = "#8d8d8d"
C_WALL_FILL = "#cfcfcf"
C_ROOM = "#ffffff"
C_DOOR = "#8b5a2b"
C_DECOR = "#c8a2c8"
C_SOCKET = "#e0b020"
C_PIPE = "#c0392b"
C_HOLE = "#7f8c8d"
C_DIM = "#2c3e50"
C_NOTE = "#34495e"
C_BOX = "#a0a0a0"

# --- стили линий ---
LW_WALL = 1.4
LW_EDGE = 1.0
LW_DIM = 0.8

FS_DIM = 7
FS_LABEL = 7.5
FS_TITLE = 13
FS_NOTE = 7

PLT_RC = {
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.unicode_minus": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "figure.dpi": 110,
}


def setup_style() -> None:
    plt.rcParams.update(PLT_RC)


def new_figure(width_mm: float, height_mm: float, dpi: int = 150):
    """Фигура с габаритом в миллиметрах чертежа (для точного масштаба)."""
    fig = plt.figure(figsize=(width_mm / 25.4, height_mm / 25.4), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    return fig, ax


def dim_h(ax, x1, x2, y, text, color=C_DIM, fs=FS_DIM, offset=0, above=True, lw=LW_DIM):
    """Горизонтальная размерная линия со стрелками и подписью."""
    span = abs(x2 - x1)
    if span < 90:
        # совсем короткое звено: стрелки не помещаются — только засечки
        ax.plot([x1, x2], [y, y], color=color, lw=lw)
        ax.plot([x1, x1], [y - 12, y + 12], color=color, lw=lw * 0.6)
        ax.plot([x2, x2], [y - 12, y + 12], color=color, lw=lw * 0.6)
        ax.text((x1 + x2) / 2, y + (14 if above else -14), text,
                ha="center", va="bottom" if above else "top",
                fontsize=fs, color=color, zorder=12)
        return
    if span < 140:
        # короткое звено: по ГОСТ стрелки ставят снаружи звена
        s = 1.0 if x2 >= x1 else -1.0
        ax.plot([x1, x2], [y, y], color=color, lw=lw)
        for xe, xo in ((x1, x1 - 45 * s), (x2, x2 + 45 * s)):
            ax.annotate("", xy=(xe, y), xytext=(xo, y),
                        arrowprops=dict(arrowstyle="-|>", lw=lw, color=color,
                                        shrinkA=0, shrinkB=0, mutation_scale=6))
        ax.plot([x1, x1], [y - 12, y + 12], color=color, lw=lw * 0.6)
        ax.plot([x2, x2], [y - 12, y + 12], color=color, lw=lw * 0.6)
        ax.text((x1 + x2) / 2, y + (8 if above else -8), text,
                ha="center", va="bottom" if above else "top",
                fontsize=fs, color=color)
        return
    ax.annotate(
        "",
        xy=(x1, y),
        xytext=(x2, y),
        arrowprops=dict(arrowstyle="<|-|>", lw=lw, color=color,
                        shrinkA=0, shrinkB=0, mutation_scale=6),
    )
    ax.plot([x1, x1], [y - 12, y + 12], color=color, lw=lw * 0.6)
    ax.plot([x2, x2], [y - 12, y + 12], color=color, lw=lw * 0.6)
    ax.text((x1 + x2) / 2, y + (7 if above else -7), text, ha="center",
            va="bottom" if above else "top", fontsize=fs, color=color)


def dim_v(ax, y1, y2, x, text, color=C_DIM, fs=FS_DIM, lw=LW_DIM, left=True):
    """Вертикальная размерная линия."""
    span = abs(y2 - y1)
    off = 22 if span < 90 else 12
    tx = x - off if left else x + off
    ha = "right" if left else "left"
    if span < 90:
        # совсем короткое звено: стрелки не помещаются — только засечки
        ax.plot([x, x], [y1, y2], color=color, lw=lw)
    elif span < 140:
        # короткое звено: стрелки снаружи
        s = 1.0 if y2 >= y1 else -1.0
        ax.plot([x, x], [y1, y2], color=color, lw=lw)
        for ye, yo in ((y1, y1 - 45 * s), (y2, y2 + 45 * s)):
            ax.annotate("", xy=(x, ye), xytext=(x, yo),
                        arrowprops=dict(arrowstyle="-|>", lw=lw, color=color,
                                        shrinkA=0, shrinkB=0, mutation_scale=6))
    else:
        ax.annotate(
            "",
            xy=(x, y1),
            xytext=(x, y2),
            arrowprops=dict(arrowstyle="<|-|>", lw=lw, color=color,
                            shrinkA=0, shrinkB=0, mutation_scale=6),
        )
    ax.plot([x - 12, x + 12], [y1, y1], color=color, lw=lw * 0.6)
    ax.plot([x - 12, x + 12], [y2, y2], color=color, lw=lw * 0.6)
    short = span < 280
    ax.text(tx, (y1 + y2) / 2, text, ha=ha, va="center", fontsize=fs,
            color=color, rotation=0 if short else 90)


def title(ax, text, sub=None):
    ax.set_title(text, fontsize=FS_TITLE, fontweight="bold", color="#1a1a1a", pad=14)
    if sub:
        ax.text(0.5, 1.005, sub, transform=ax.transAxes, ha="center", va="bottom",
                fontsize=FS_LABEL, color="#666666")
