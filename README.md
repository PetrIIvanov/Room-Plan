# Кладовые — чертежи

Генератор чертежей помещений: план, развёртки стен, 3D-виды, интерактивная
three.js-модель и печатный PDF (A4 landscape, 1:20).

Все размеры задаются в **миллиметрах** в JSON-описании помещения; конверсия
в единицы листа происходит только на рендере.

## Сборка

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt     # matplotlib 3.7.5 + numpy<1.25

.venv/bin/python build.py                     # все помещения из rooms/
.venv/bin/python build.py kladovaya-2          # только одно
.venv/bin/python build.py --check-only         # только проверить цепочки
.venv/bin/python build.py --out /tmp/drawings  # другой каталог вывода
```

Результат — в `out/<id>/`:

| файл | что это |
|---|---|
| `plan.png` | план с размерами |
| `wall_{front,left,right,back}.png` | развёртки стен |
| `3d_1.png`, `3d_2.png` | аксонометрия: общий вид и вид от входа |
| `index.html` | интерактивная 3D-модель (three.js с CDN) |
| `<id>.pdf` | 8 листов A4 landscape, масштаб 1:20 |

Плюс `out/index.html` — сводная страница со ссылками.

## Описание помещения

`rooms/<id>.json`:

```jsonc
{
  "id": "kladovaya-2",
  "name": "Кладовая №2",
  "units": "mm",
  "size": { "length": 2830, "width": 1140, "height": 2460 },
  "ceiling": { "design": 2460, "actual_min": 2466, "actual_max": 2470 },
  "wall_thickness": 140,
  "door": {
    "wall": "front",              // front | back | left | right
    "offset_from_start": 50,
    "opening": 722,
    "leaf": 800,                  // габарит/радиус открывания
    "clear_passage": 620,
    "frame_element": 30,          // элемент коробки у левого откоса
    "frame_depth": 100,
    "swing": "outward",           // outward | inward
    "hinge": "start"
  },
  "walls": { "left": { "decor": true } },
  "features": [
    { "type": "socket_block", "wall": "right", "offset_from_front": 192,
      "length": 154, "height": 74, "height_from_floor": 1762,
      "gap_to_ceiling": 624 },
    { "type": "pipe", "wall": "back", "height": 140, "width": 70 },
    { "type": "pipe_hole", "wall": "left", "width": 100, "height": 275,
      "depth": 140, "at": "back" },
    { "type": "skirting", "thickness": 12, "height": 90 }
  ],
  "boxes": [
    { "label": "Полки", "x": 70, "y": 1130, "length": 2400, "width": 400,
      "height": 1800, "color": "wheat", "edge": "sienna" }
  ],
  "checks": [
    { "label": "Ширина: 50 + 722 + 368 = 1140",
      "parts": [50, 722, 368], "total": 1140 }
  ],
  "notes": ["..."]
}
```

Координаты плана: `x = 0` — фронтальная стена (вход), `x = length` — дальняя;
`y = 0` — правая стена, `y = width` — левая; `z = 0` — пол.

Стороны названы по взгляду человека, стоящего в проёме и смотрящего внутрь:
слева у него `y = width`, справа — `y = 0`. Это же соглашение используется
в заголовках развёрток и в примечаниях.

### Контрольные цепочки

`checks` проверяются при каждой сборке: сумма `parts` должна равняться `total`.
Расхождение — ошибка сборки (`build.py --check-only` вернёт код 2).
Отдельные эвристики (`planlib/checks.py`) выдают предупреждения — они попадают
на лист «Требует сверки» в PDF и в блок предупреждений на сводной странице.

## Ориентация плана

* экран (`plan.png`, интерактив) — «стоишь у входа»: вход снизу, левая стена
  (та, что слева у входящего, `y = width`) слева;
* печать (`<id>.pdf`) — тот же вид, повёрнутый на 90°: вход слева, длина по
  горизонтали. Зеркалирования нет — при вертикальной раскладке 1:20 не влезает
  на A4.

Развёртки строятся «изнутри»: смотрят на стену со стороны комнаты, `s = 0`
всегда у левого края стены. Благодаря этому положение объектов
(`offset_from_front`, отверстия у дальнего угла) переводится в `s` через
координату, а не через номер конца оси — см. `geom.WallFrame.s_for_x` /
`span_x` / `hole_span`.

## Структура

```
build.py              CLI сборки
planlib/model.py      загрузка JSON, производные величины
planlib/geom.py       система координат стены (origin, t, n), пересчёт s ↔ x/y
planlib/checks.py     контрольные цепочки и предупреждения
planlib/common.py     стили, размерные линии
planlib/draw2d.py     план
planlib/draw_walls.py развёртки стен
planlib/draw3d.py     3D-виды для PDF/PNG
planlib/html3d.py     интерактивная three.js-страница
planlib/pdf.py        вёрстка A4 1:20
rooms/*.json          описания помещений
```

Старые скрипты (`kolskaya-storage.py`, `debug_html.py`, `room_test_html.py`)
и каталог `room_plan/` — архив первых версий, генератором не используются.
