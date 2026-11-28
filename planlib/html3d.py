"""Интерактивная 3D-страница (three.js) для помещения.

Геометрия передаётся из Python в виде JSON — никаких захардкоженных
размеров внутри HTML.

Система координат three.js: x — длина, y — высота, z — ширина. В модели
(x — длина, y — ширина, z — высота), поэтому при передаче оси переставляются.

ВАЖНО про разворот z. Если положить модель как есть (z_three = y_мод), то
получается отображение (x, y, z) -> (x, z, y), определитель которого равен −1:
это ОТРАЖЕНИЕ, а не поворот. Из-за него левая и правая стены менялись местами
при любом ракурсе. Поэтому ширина переводится с разворотом:

    z_three = width − y_мод

Это поворот на 90° вокруг оси x плюс перенос, определитель +1: сцена
остаётся правой, а помещение — в положительном октанте. Функция zc() ниже
единственное место, где делается этот пересчёт.
"""
from __future__ import annotations

import json

from . import door
from . import geom
from .model import Room

TEMPLATE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%(title)s</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
<style>
  * { box-sizing: border-box; }
  body { font-family: -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
         margin: 0; background: #f4f5f7; color: #1f2328; }
  header { padding: 22px 28px 10px; }
  h1 { margin: 0 0 4px; font-size: 22px; font-weight: 650; letter-spacing: -0.01em; }
  .sub { color: #6b7280; font-size: 13px; }
  .wrap { display: grid; grid-template-columns: 1fr 300px; gap: 18px;
          padding: 0 28px 28px; align-items: start; }
  @media (max-width: 900px) { .wrap { grid-template-columns: 1fr; } }
  #view { height: 640px; background: #fff; border: 1px solid #e3e6ea;
          border-radius: 10px; overflow: hidden; position: relative; }
  .panel { background: #fff; border: 1px solid #e3e6ea; border-radius: 10px;
           padding: 16px; font-size: 13px; }
  .panel h2 { margin: 0 0 10px; font-size: 12px; text-transform: uppercase;
              letter-spacing: 0.06em; color: #6b7280; font-weight: 600; }
  dl { display: grid; grid-template-columns: auto 1fr; gap: 6px 12px; margin: 0; }
  dt { color: #6b7280; }
  dd { margin: 0; text-align: right; font-variant-numeric: tabular-nums; }
  .legend { margin-top: 16px; display: grid; gap: 7px; }
  .li { display: flex; align-items: center; gap: 9px; }
  .sw { width: 14px; height: 14px; border-radius: 3px; flex: none;
        border: 1px solid rgba(0,0,0,.12); }
  .notes { margin: 16px 0 0; padding-left: 18px; color: #4b5563; font-size: 12px;
           line-height: 1.55; }
  .notes li { margin-bottom: 5px; }
  .hint { position: absolute; left: 12px; bottom: 12px; background: rgba(255,255,255,.92);
          border: 1px solid #e3e6ea; border-radius: 7px; padding: 7px 11px;
          font-size: 11.5px; color: #6b7280; }
  .warn { margin-top: 14px; padding: 9px 11px; border-radius: 7px;
          background: #fff8e6; border: 1px solid #f0dca6; color: #7a5c14;
          font-size: 12px; line-height: 1.45; }
</style>
</head>
<body>
<header>
  <h1>%(title)s</h1>
  <div class="sub">%(subtitle)s</div>
</header>
<div class="wrap">
  <div id="view"><div class="hint">ЛКМ — вращение · ПКМ — сдвиг · колесо — масштаб</div></div>
  <div class="panel">
    <h2>Параметры</h2>
    <dl id="spec"></dl>
    <h2 style="margin-top:18px">Обозначения</h2>
    <div class="legend" id="legend"></div>
    <ul class="notes" id="notes"></ul>
  </div>
</div>
<script>
const DATA = %(data)s;

const view = document.getElementById('view');
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf7f8fa);

const W = DATA.length, D = DATA.width, H = DATA.height;

const camera = new THREE.PerspectiveCamera(48, view.clientWidth / view.clientHeight, 1, 200000);
// Камера снаружи у входа (x < 0), чуть справа от оси и выше центра. При таком
// ракурсе левая стена модели (y = width -> z = 0) видна слева на экране —
// как при взгляде из проёма внутрь. Дистанция подобрана так, чтобы помещение
// целиком попадало в кадр при aspect ≈ 1.55 (проверено для обеих комнат).
const diag = Math.sqrt(W * W + D * D + H * H);
const camDist = Math.max(4000, diag * 1.1);
const camDir = new THREE.Vector3(-1, 0.25, -0.15).normalize();
const camTarget = new THREE.Vector3(W * 0.45, H * 0.45, zc(D * 0.5));
camera.position.copy(camTarget).addScaledVector(camDir, camDist);
camera.lookAt(camTarget);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(view.clientWidth, view.clientHeight);
view.appendChild(renderer.domElement);

const controls = new THREE.OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.target.copy(camTarget);
controls.update();

scene.add(new THREE.AmbientLight(0xffffff, 0.5));
// свет тоже в координатах three.js: основной — сверху со стороны входа,
// заполняющий — с противоположной стороны.
// Сумма (ambient + d1 + d2) не должна превышать 1.0: иначе освещённые грани
// упираются в белый и теряют цвет — именно так «исчезала» шахматка пола
// при взгляде сверху (было 0.72 + 0.62 + 0.30 = 1.64).
const d1 = new THREE.DirectionalLight(0xffffff, 0.3);
d1.position.set(-W * 0.4, H * 2.2, zc(D * 1.6));
scene.add(d1);
const d2 = new THREE.DirectionalLight(0xffffff, 0.18);
d2.position.set(W * 1.4, H * 0.8, zc(-D * 0.4));
scene.add(d2);

// Оси three.js: x = длина, y = высота, z = ширина.
// Модель (x, y_ширина, z_высота) -> three (x, z_высота, width − y_ширина).
// Разворот z обязателен: без него (x,y,z)->(x,z,y) даёт определитель −1,
// то есть отражение — и левая/правая стены меняются местами (см. докстринг).
function zc(y) { return D - y; }
// p — точка модели (x, y_ширина) на плоскости; возвращает (x, z) three.js
function toScene(p) { return [p[0], zc(p[1])]; }

function mat(color, opacity) {
  return new THREE.MeshLambertMaterial({
    color: new THREE.Color(color), transparent: true,
    opacity: opacity === undefined ? 1 : opacity,
    side: THREE.DoubleSide, depthWrite: opacity === undefined || opacity >= 0.95
  });
}
// короб: x — длина, y — ширина (модель), z — низ по высоте
function box(x, y, z, w, d, h, material) {
  const g = new THREE.BoxGeometry(w, h, d);
  const m = new THREE.Mesh(g, material);
  m.position.set(x + w / 2, z + h / 2, zc(y + d / 2));
  scene.add(m);
  return m;
}
// плоская панель в плоскости стены: p1, p2 — (x, y) модели, z0..z1 — высоты
function panel(p1, p2, z0, z1, material) {
  const g = new THREE.BufferGeometry();
  const a = toScene(p1), b = toScene(p2);
  const v = new Float32Array([
    a[0], z0, a[1],
    b[0], z0, b[1],
    b[0], z1, b[1],
    a[0], z0, a[1],
    b[0], z1, b[1],
    a[0], z1, a[1],
  ]);
  g.setAttribute('position', new THREE.BufferAttribute(v, 3));
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, material);
  scene.add(m);
  return m;
}

const M = {
  ceiling: mat(0xffffff, 0.16),
  wall:    mat(0xc9d8e8, 0.22),
  door:    mat(0x8b5a2b, 0.45),
  pipe:    mat(0xc0392b, 0.7),
  hole:    mat(0x2c3e50, 0.55),
  socket:  mat(0xe0b020, 0.92),
  skirting:mat(0xbdbdbd, 0.85),
  decor:   mat(0xc8a2c8, 0.18),
  box:     mat(0xa8a8a8, 0.4),
};

// пол: шахматка 500×500 — даёт масштаб и привязку к полу.
// Клетки неполного размера по краям обрезаются по габариту помещения.
const TILE = 500;
const FLOOR_A = 0xe9ecef, FLOOR_B = 0xbfc6cf;
const ny = Math.ceil(D / TILE), nx = Math.ceil(W / TILE);
for (let iy = 0; iy < ny; iy++) {
  for (let ix = 0; ix < nx; ix++) {
    const x0 = ix * TILE, y0 = iy * TILE;
    const x1 = Math.min(x0 + TILE, W), y1 = Math.min(y0 + TILE, D);
    const col = ((ix + iy) & 1) ? FLOOR_B : FLOOR_A;
    // ВАЖНО: без индексов BufferGeometry читает вершины ТРОЙКАМИ как
    // треугольники. Обход по рёбрам (4 пары вершин = 8 точек) даёт мусорную
    // геометрию и клетка не рисуется — нужны ровно два треугольника (6 вершин).
    const q = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(toScene);
    // MeshBasicMaterial, а не Lambert: пол не должен зависеть от освещения.
    // С Lambert при взгляде сверху грани упирались в белый и шахматка
    // сливалась в однородное поле.
    const m = new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide });
    const g = new THREE.BufferGeometry();
    const v = [
      q[0][0], 0, q[0][1], q[1][0], 0, q[1][1], q[2][0], 0, q[2][1],
      q[0][0], 0, q[0][1], q[2][0], 0, q[2][1], q[3][0], 0, q[3][1],
    ];
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(v), 3));
    g.computeVertexNormals();
    scene.add(new THREE.Mesh(g, m));
  }
}
box(0, 0, H, W, D, 1, M.ceiling);

// стены (с учётом проёма)
DATA.walls.forEach(w => {
  w.segments.forEach(seg => {
    panel(seg[0], seg[1], 0, H, M.wall);
  });
});

// дверное полотно (открытое) — прямоугольник по четырём углам
if (DATA.door) {
  const d = DATA.door;
  const c = d.corners;
  const nxt = [1, 2, 3, 0];
  for (let i = 0; i < 4; i++) {
    panel(c[i], c[nxt[i]], 0, H, M.door);
  }
  const eg = new THREE.BufferGeometry();
  const verts = [];
  for (let i = 0; i < 4; i++) {
    // рёбра обязаны идти через toScene(), как и панели: иначе контур
    // строится по «сырому» y и уезжает от заливки (артефакт «лишних рёбер»)
    const p = toScene(c[i]), q = toScene(c[nxt[i]]);
    verts.push(p[0], 0, p[1], q[0], 0, q[1]);
    verts.push(p[0], H, p[1], q[0], H, q[1]);
    verts.push(p[0], 0, p[1], p[0], H, p[1]);
  }
  eg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(verts), 3));
  scene.add(new THREE.LineSegments(eg, new THREE.LineBasicMaterial({ color: 0x5d3a1a })));
}

// плинтус
DATA.skirting.forEach(s => {
  panel(s[0], s[1], 0, DATA.skirting_height, M.skirting);
});

// труба
if (DATA.pipe) {
  const p = DATA.pipe;
  const g = new THREE.BoxGeometry(
    Math.abs(p.p2[0] - p.p1[0]) || p.thickness,
    p.height,
    Math.abs(p.p2[1] - p.p1[1]) || p.thickness
  );
  const m = new THREE.Mesh(g, M.pipe);
  const mx = (p.p1[0] + p.p2[0]) / 2;
  const my = (p.p1[1] + p.p2[1]) / 2;
  m.position.set(mx, p.height / 2, zc(my));
  scene.add(m);
}

// отверстия под трубу
DATA.holes.forEach(h => panel(h.p1, h.p2, 0, h.height, M.hole));

// блок розеток
if (DATA.socket) {
  const s = DATA.socket;
  panel(s.p1, s.p2, s.z0, s.z1, M.socket);
}

// декор
DATA.decor.forEach(d => panel(d.p1, d.p2, 0, H, M.decor));

// короба/мебель
DATA.boxes.forEach(b => {
  box(b.x, b.y, 0, b.length, b.width, b.height, mat(b.color, 0.4));
});

// ---- панель параметров ----
const spec = document.getElementById('spec');
DATA.spec.forEach(([k, v]) => {
  const dt = document.createElement('dt'); dt.textContent = k;
  const dd = document.createElement('dd'); dd.textContent = v;
  spec.append(dt, dd);
});

const legend = document.getElementById('legend');
DATA.legend.forEach(([color, label]) => {
  const row = document.createElement('div'); row.className = 'li';
  const sw = document.createElement('span'); sw.className = 'sw';
  sw.style.background = color;
  const tx = document.createElement('span'); tx.textContent = label;
  row.append(sw, tx); legend.appendChild(row);
});

const notes = document.getElementById('notes');
DATA.notes.forEach(n => {
  const li = document.createElement('li'); li.textContent = n; notes.appendChild(li);
});
if (DATA.warning) {
  const w = document.createElement('div');
  w.className = 'warn'; w.textContent = DATA.warning;
  notes.parentElement.appendChild(w);
}

function resize() {
  const w = view.clientWidth, h = view.clientHeight;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
}
window.addEventListener('resize', resize);

(function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
})();
</script>
</body>
</html>
"""


def _fmt(v: float) -> str:
    return f"{v:g}".replace(".", ",")


def build_data(room: Room) -> dict:
    t = room.wall_thickness

    # стены: сегменты вдоль стены (в координатах помещения x,y)
    walls = []
    for wall in ("front", "back", "left", "right"):
        f = geom.frame(room, wall)
        segs = [(0.0, f.s_max)]
        if room.door and room.door.get("wall") == wall:
            a, b = room.door_opening
            segs = [(0.0, a), (b, f.s_max)]
        walls.append({
            "wall": wall,
            "segments": [[list(f.pt(s1, 0)), list(f.pt(s2, 0))]
                         for s1, s2 in segs if s2 - s1 >= 1],
        })

    door_data = None
    if room.door:
        f = geom.frame(room, room.door.get("wall", "front"))
        a, _b = room.door_opening
        sw = door.swing(room)
        if sw is not None:
            pts = [list(f.pt(s, dd)) for s, dd in sw.corners(a, 90.0)]
            door_data = {
                "leaf": [pts[0], pts[1]],
                "corners": pts,
                "hinge": list(f.pt(a, sw.hinge_offset)),
            }

    skirting = []
    sk = room.skirting
    if sk:
        for wall in ("front", "back", "left", "right"):
            f = geom.frame(room, wall)
            segs = [(0.0, f.s_max)]
            if room.door and room.door.get("wall") == wall:
                a, b = room.door_opening
                segs = [(0.0, a), (b, f.s_max)]
            for s1, s2 in segs:
                if s2 - s1 >= 1:
                    skirting.append([list(f.pt(s1, 0)), list(f.pt(s2, 0))])

    pipe = None
    p = room.pipe
    if p:
        f = geom.frame(room, p["wall"])
        # обе точки лежат на одной глубине (внутренняя грань + толщина трубы),
        # поэтому в JS из них однозначно получаются длина вдоль стены и сечение
        pipe = {
            "p1": list(f.pt(0, -p["width"])),
            "p2": list(f.pt(f.s_max, -p["width"])),
            "height": p["height"],
            "thickness": p["width"],
        }

    holes = []
    for h in room.feature("pipe_hole"):
        f = geom.frame(room, h["wall"])
        s1, s2 = f.hole_span(h["width"])
        holes.append({
            "p1": list(f.pt(s1, 0)),
            "p2": list(f.pt(s2, 0)),
            "height": h["height"],
        })

    socket = None
    sb = room.socket_block
    if sb:
        f = geom.frame(room, sb["wall"])
        s1 = f.s_for_x(sb["offset_from_front"])
        socket = {
            "p1": list(f.pt(s1, 0)),
            "p2": list(f.pt(s1 + sb["length"], 0)),
            "z0": sb["height_from_floor"],
            "z1": sb["height_from_floor"] + sb["height"],
        }

    decor = []
    for wall_name, wd in room.walls.items():
        if wd.get("decor"):
            f = geom.frame(room, wall_name)
            decor.append({
                "p1": list(f.pt(0, 0)),
                "p2": list(f.pt(f.s_max, 0)),
            })

    boxes = []
    for b in room.boxes:
        boxes.append({
            "x": b["x"], "y": b["y"],
            "length": b["length"], "width": b["width"], "height": b["height"],
            "color": "#a8a8a8",
        })

    spec = [
        ["Длина", f"{_fmt(room.length)} мм"],
        ["Ширина", f"{_fmt(room.width)} мм"],
        ["Высота", f"{_fmt(room.height)} мм"],
        ["Площадь", f"{_fmt(round(room.area_m2, 2))} м²"],
        ["Объём", f"{_fmt(round(room.volume_m3, 2))} м³"],
        ["Стены", f"{_fmt(room.wall_thickness)} мм"],
    ]
    if room.door:
        d = room.door
        spec.append(["Проём", f"{_fmt(d['opening'])} мм"])
        if d.get("clear_passage"):
            spec.append(["Проход", f"{_fmt(d['clear_passage'])} мм"])
        spec.append(["Открывание",
                     "наружу" if d.get("swing") == "outward" else "внутрь"])
    if sb:
        spec.append(["Розетки", f"H {_fmt(sb['height_from_floor'])} мм"])
    if p:
        spec.append(["Труба", f"{_fmt(p['height'])}×{_fmt(p['width'])} мм"])
    if room.ceiling.get("actual_min"):
        spec.append(["Потолок факт",
                     f"{_fmt(room.ceiling['actual_min'])}–"
                     f"{_fmt(room.ceiling['actual_max'])} мм"])

    legend = [
        ["#c9d8e8", "Стены"],
        ["#8b5a2b", "Дверь"],
        ["#bdbdbd", "Плинтус"],
        ["#c0392b", "Труба"],
        ["#2c3e50", "Отверстия под трубу"],
        ["#e0b020", "Блок розеток"],
        ["#c8a2c8", "Декор (навеска запрещена)"],
    ]

    warning = None
    sw = door.swing(room)
    if sw is not None and sw.hits_wall:
        warning = (f"Створка бьёт по косяку: радиус дальней кромки "
                   f"{_fmt(round(sw.radius))} мм, до дальнего откоса "
                   f"{_fmt(round(sw.clearance))} мм. Требует сверки с замером.")

    return {
        "id": room.id,
        "length": room.length,
        "width": room.width,
        "height": room.height,
        "walls": walls,
        "door": door_data,
        "skirting": skirting,
        "skirting_height": (sk["height"] if sk else 0),
        "pipe": pipe,
        "holes": holes,
        "socket": socket,
        "decor": decor,
        "boxes": boxes,
        "spec": spec,
        "legend": legend,
        "notes": room.notes,
        "warning": warning,
    }


def render(room: Room, path: str, title: str | None = None,
           subtitle: str | None = None) -> None:
    data = build_data(room)
    html = TEMPLATE % {
        "title": title or f"{room.name} — 3D",
        "subtitle": subtitle or (
            f"{_fmt(room.length)} × {_fmt(room.width)} × {_fmt(room.height)} мм · "
            f"площадь {_fmt(round(room.area_m2, 2))} м²"
        ),
        "data": json.dumps(data, ensure_ascii=False),
    }
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
