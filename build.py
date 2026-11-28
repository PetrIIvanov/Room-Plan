#!/usr/bin/env python3
"""Сборка чертежей кладовых.

    python build.py                 # все помещения из rooms/
    python build.py kladovaya-2     # только одно
    python build.py --check-only    # только проверить цепочки

Результат — в out/<id>/: план, развёртки, 3D, интерактивный HTML, PDF,
плюс out/index.html с переключателем помещений.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from planlib import checks, draw2d, draw3d, draw_walls, html3d, model, pdf

ROOT = os.path.dirname(os.path.abspath(__file__))
ROOMS_DIR = os.path.join(ROOT, "rooms")
OUT_DIR = os.path.join(ROOT, "out")

WALLS = ("front", "left", "right", "back")


def build_room(room: model.Room, out_root: str, warnings: list[str]) -> dict:
    d = os.path.join(out_root, room.id)
    os.makedirs(d, exist_ok=True)

    print(f"\n=== {room.name} ({room.id})")
    print(f"    {room.length:g} × {room.width:g} × {room.height:g} мм, "
          f"{room.area_m2:.2f} м²")

    draw2d.render_png(room, os.path.join(d, "plan.png"))
    print("    план          plan.png")

    for w in WALLS:
        draw_walls.render_png(room, w, os.path.join(d, f"wall_{w}.png"))
    print("    развёртки     wall_{front,left,right,back}.png")

    for i, (title, elev, azim) in enumerate(draw3d.VIEWS, 1):
        draw3d.render_png(room, os.path.join(d, f"3d_{i}.png"), elev, azim, title)
    print("    3D            3d_1.png, 3d_2.png")

    html3d.render(room, os.path.join(d, "index.html"))
    print("    интерактив    index.html")

    pages = pdf.render(room, os.path.join(d, f"{room.id}.pdf"), warnings)
    print(f"    печать        {room.id}.pdf ({pages} стр., A4, 1:20)")

    return {
        "id": room.id,
        "name": room.name,
        "length": room.length,
        "width": room.width,
        "height": room.height,
        "area": room.area_m2,
        "warnings": warnings,
    }


INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Кладовые — чертежи</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
         margin: 0; padding: 34px 28px; background: #f4f5f7; color: #1f2328; }
  h1 { font-size: 24px; font-weight: 650; margin: 0 0 6px;
       letter-spacing: -0.015em; }
  .sub { color: #6b7280; font-size: 13px; margin-bottom: 26px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
          gap: 18px; max-width: 1200px; }
  .card { background: #fff; border: 1px solid #e3e6ea; border-radius: 10px;
          padding: 18px; }
  .card h2 { margin: 0 0 4px; font-size: 16px; font-weight: 620; }
  .dims { color: #6b7280; font-size: 12.5px; margin-bottom: 14px;
          font-variant-numeric: tabular-nums; }
  .links { display: flex; flex-wrap: wrap; gap: 8px; }
  a.btn { display: inline-block; padding: 7px 13px; border-radius: 7px;
          border: 1px solid #d8dce1; background: #fbfbfc; color: #1f2328;
          text-decoration: none; font-size: 12.5px; font-weight: 500; }
  a.btn:hover { background: #f0f2f5; border-color: #c3c9d0; }
  a.btn.primary { background: #1f2328; border-color: #1f2328; color: #fff; }
  a.btn.primary:hover { background: #33383f; }
  .warn { margin-top: 12px; padding: 9px 11px; border-radius: 7px;
          background: #fff8e6; border: 1px solid #f0dca6; color: #7a5c14;
          font-size: 11.5px; line-height: 1.45; }
  .thumb { width: 100%; height: 130px; object-fit: cover; object-position: center;
           border-radius: 7px; border: 1px solid #e9ecef; margin-bottom: 12px;
           background: #fafbfc; }
</style>
</head>
<body>
<h1>Кладовые — чертежи</h1>
<div class="sub">Планы, развёртки стен, 3D и печатные листы A4 в масштабе 1:20</div>
<div class="grid">
%(cards)s
</div>
</body>
</html>
"""

CARD_TEMPLATE = """  <div class="card">
    <img class="thumb" src="%(id)s/plan.png" alt="%(name)s">
    <h2>%(name)s</h2>
    <div class="dims">%(length)g × %(width)g × %(height)g мм · %(area).2f м²</div>
    <div class="links">
      <a class="btn primary" href="%(id)s/index.html">3D-модель</a>
      <a class="btn" href="%(id)s/plan.png">План</a>
      <a class="btn" href="%(id)s/wall_left.png">Развёртки</a>
      <a class="btn" href="%(id)s/%(id)s.pdf">PDF 1:20</a>
    </div>%(warn)s
  </div>"""


def build_index(items: list[dict], out_root: str) -> None:
    cards = []
    for it in items:
        warn = ""
        if it["warnings"]:
            warn = ('\n    <div class="warn">'
                    + "<br>".join(w.replace("<", "&lt;") for w in it["warnings"])
                    + "</div>")
        cards.append(CARD_TEMPLATE % {**it, "warn": warn})
    html = INDEX_TEMPLATE.replace("%(cards)s", "\n".join(cards))
    with open(os.path.join(out_root, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nСводная страница: {os.path.join(out_root, 'index.html')}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Сборка чертежей кладовых")
    ap.add_argument("rooms", nargs="*", help="id помещений (по умолчанию все)")
    ap.add_argument("--check-only", action="store_true",
                    help="только проверить контрольные цепочки")
    ap.add_argument("--out", default=OUT_DIR)
    args = ap.parse_args()

    all_rooms = model.load_all(ROOMS_DIR)
    if not all_rooms:
        print("Нет файлов в rooms/", file=sys.stderr)
        return 1

    if args.rooms:
        wanted = set(args.rooms)
        selected = [r for r in all_rooms if r.id in wanted]
        missing = wanted - {r.id for r in selected}
        if missing:
            print(f"Не найдено: {', '.join(sorted(missing))}", file=sys.stderr)
            return 1
    else:
        selected = all_rooms

    # ---- проверки ----
    print("Проверка контрольных цепочек")
    failed = False
    for r in selected:
        try:
            warns = checks.run(r, strict=True)
        except checks.CheckError as e:
            print(f"  ✗ {e}", file=sys.stderr)
            failed = True
            continue
        print(f"  ✓ {r.id}")
        for w in warns:
            print(f"    ! {w}")
    if failed:
        return 2
    if args.check_only:
        return 0

    os.makedirs(args.out, exist_ok=True)
    items = []
    for r in selected:
        warns = checks.run(r, strict=False)
        items.append(build_room(r, args.out, warns))

    if items:
        build_index(items, args.out)

    print("\nГотово.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
