"""Переносит пути ДНР/ЛНР/Херсонской/Запорожской из карты atuin.ru
(viewBox 0 0 1000 600) в систему координат нашей легаси-карты
(viewBox 0 0 1090 620).

Алгоритм:
  1. Парсим atuin.html -> {title: d} по data-title.
  2. По общим южным регионам (Крым, Ростов, Краснодар, Волгоград, Астрахань,
     Калмыкия, Ставрополь, Воронеж, Белгород) считаем центры bbox в обеих картах.
  3. Линейной регрессией находим аффинное преобразование (без поворота):
     x_our = sx*x_at + tx ; y_our = sy*y_at + ty.
  4. Переводим 4 целевых пути в абсолютные координаты, применяем преобразование,
     печатаем готовые d-строки для extraPaths.ts.

Проверено: преобразование тождественное (atuin использует ту же систему координат,
что и легаси-карта) — контуры встают точно. Перезапуск (если нужно обновить):
  curl -sL https://atuin.ru/blog/karta-subektov-rf-v-svg/ -o scripts/atuin.html
  python scripts/transform_atuin_regions.py
"""
import re
import pathlib

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent

atuin = (HERE / "atuin.html").read_text(encoding="utf-8", errors="replace")
ourmap = (ROOT / "frontend/src/widgets/RussiaMap/mapPaths.ts").read_text(encoding="utf-8")

# --- сбор путей atuin по data-title ---
atuin_paths: dict[str, str] = {}
for tag in re.findall(r"<path\b[^>]*>", atuin):
    tm = re.search(r'data-title="([^"]*)"', tag)
    dm = re.search(r'\bd="([^"]*)"', tag)
    if tm and dm:
        atuin_paths[tm.group(1)] = dm.group(1)


# --- парсер SVG-пути в список абсолютных подкоманд ---
# Возвращает список (cmd_abs, [abs_x, abs_y, ...]) сохраняя структуру,
# поддержка M L H V C S Q T Z (abs+rel). Без дуг A.
TOKEN = re.compile(r"([MmLlHhVvCcSsQqTtZz])|(-?\d*\.?\d+(?:e-?\d+)?)")


def parse_abs(d: str):
    toks = []
    for m in TOKEN.finditer(d):
        toks.append(m.group(1) if m.group(1) else float(m.group(2)))
    out = []  # (abs_cmd, coords[])
    i = 0
    x = y = 0.0
    sx = sy = 0.0  # старт подпути
    cmd = None
    while i < len(toks):
        t = toks[i]
        if isinstance(t, str):
            cmd = t
            i += 1
            if cmd in "Zz":
                out.append(("Z", []))
                x, y = sx, sy
            continue
        rel = cmd.islower()
        c = cmd.upper()
        if c == "M":
            nx, ny = toks[i], toks[i + 1]; i += 2
            x = x + nx if rel else nx
            y = y + ny if rel else ny
            sx, sy = x, y
            out.append(("M", [x, y]))
            cmd = "l" if rel else "L"
        elif c == "L":
            nx, ny = toks[i], toks[i + 1]; i += 2
            x = x + nx if rel else nx
            y = y + ny if rel else ny
            out.append(("L", [x, y]))
        elif c == "H":
            nx = toks[i]; i += 1
            x = x + nx if rel else nx
            out.append(("L", [x, y]))
        elif c == "V":
            ny = toks[i]; i += 1
            y = y + ny if rel else ny
            out.append(("L", [x, y]))
        elif c == "C":
            pts = toks[i:i + 6]; i += 6
            coords = []
            cxy = [x, y]
            for k in range(3):
                px = pts[2 * k]; py = pts[2 * k + 1]
                ax = (cxy[0] + px) if rel else px
                ay = (cxy[1] + py) if rel else py
                coords += [ax, ay]
            x, y = coords[4], coords[5]
            out.append(("C", coords))
        elif c in "SQ":
            pts = toks[i:i + 4]; i += 4
            coords = []
            for k in range(2):
                px = pts[2 * k]; py = pts[2 * k + 1]
                ax = (x + px) if rel else px
                ay = (y + py) if rel else py
                coords += [ax, ay]
            x, y = coords[2], coords[3]
            out.append((c, coords))
        elif c == "T":
            nx, ny = toks[i], toks[i + 1]; i += 2
            x = x + nx if rel else nx
            y = y + ny if rel else ny
            out.append(("L", [x, y]))
        else:
            i += 1
    return out


def bbox_center(d: str):
    cmds = parse_abs(d)
    xs, ys = [], []
    for _, co in cmds:
        for k in range(0, len(co), 2):
            xs.append(co[k]); ys.append(co[k + 1])
    if not xs:
        return None
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


# --- наша карта: walker относительных путей -> bbox center ---
def our_center(code: str):
    m = re.search(r'"%s", d: `([^`]*)`' % code, ourmap)
    if not m:
        return None
    return bbox_center(m.group(1))


# --- общие регионы для подгонки (по уникальной подстроке названия) ---
REFS = [
    ("RU-CR", "Крым"),
    ("RU-ROS", "Ростов"),
    ("RU-KDA", "Краснодар"),
    ("RU-VGG", "Волгоград"),
    ("RU-AST", "Астрахан"),
    ("RU-KL", "Калмык"),
    ("RU-STA", "Ставропол"),
    ("RU-VOR", "Воронеж"),
    ("RU-BEL", "Белгород"),
    ("RU-MOW", "Москва"),
    ("RU-SPE", "Петербург"),
    ("RU-SVE", "Свердлов"),
]


def find_atuin(sub: str):
    hits = [d for t, d in atuin_paths.items() if sub in t]
    return hits[0] if len(hits) == 1 else (hits[0] if hits else None)


pairs = []  # (atuin_center, our_center)
for code, title in REFS:
    oc = our_center(code)
    ad = find_atuin(title)
    if oc and ad:
        ac = bbox_center(ad)
        if ac:
            pairs.append((ac, oc, code))

print(f"совпавших опорных регионов: {len(pairs)}")
for ac, oc, code in pairs:
    print(f"  {code}: atuin({ac[0]:.1f},{ac[1]:.1f}) -> our({oc[0]:.1f},{oc[1]:.1f})")


def linfit(a, b):
    """least squares b = s*a + t."""
    n = len(a)
    sa = sum(a); sb = sum(b)
    saa = sum(v * v for v in a); sab = sum(a[i] * b[i] for i in range(n))
    denom = n * saa - sa * sa
    s = (n * sab - sa * sb) / denom
    t = (sb - s * sa) / n
    return s, t


axs = [p[0][0] for p in pairs]; oxs = [p[1][0] for p in pairs]
ays = [p[0][1] for p in pairs]; oys = [p[1][1] for p in pairs]
sx, tx = linfit(axs, oxs)
sy, ty = linfit(ays, oys)
print(f"transform: x*{sx:.4f}+{tx:.2f} ; y*{sy:.4f}+{ty:.2f}")

# проверка ошибки подгонки
err = []
for (ac, oc, code) in pairs:
    px = sx * ac[0] + tx; py = sy * ac[1] + ty
    err.append(((px - oc[0]) ** 2 + (py - oc[1]) ** 2) ** 0.5)
print(f"средняя ошибка опорных: {sum(err) / len(err):.2f}, макс: {max(err):.2f}")


# --- применяем к 4 целевым ---
TARGETS = [
    ("RU-KHE", "Херсонская область"),
    ("RU-ZAP", "Запорожская область"),
    ("RU-DNR", "Донецкая Народная Республика"),
    ("RU-LNR", "Луганская Народная Республика"),
]


def emit(cmds):
    parts = []
    for cmd, co in cmds:
        if cmd == "Z":
            parts.append("Z")
            continue
        nums = []
        for k in range(0, len(co), 2):
            X = sx * co[k] + tx
            Y = sy * co[k + 1] + ty
            nums.append(f"{X:.2f},{Y:.2f}")
        parts.append(cmd + " " + " ".join(nums))
    return " ".join(parts)


print("\n=== transformed paths (наша система координат) ===")
result = {}
for code, title in TARGETS:
    d = atuin_paths.get(title)
    if not d:
        print(code, "NOT FOUND")
        continue
    cmds = parse_abs(d)
    nd = emit(cmds)
    result[code] = nd
    # bbox after transform
    bc = bbox_center(d)
    print(f"\n// {code} ({title}) len={len(nd)}")
    print(nd)

# сохранить готовый extraPaths.ts
out = ROOT / "frontend/src/widgets/RussiaMap/extraPaths.ts"
lines = [
    "// Регионы, отсутствующие в легаси-карте svg-map-Russia-master.",
    "// Контуры взяты с карты субъектов РФ atuin.ru (viewBox 0 0 1000 600) и",
    "// аффинно перенесены в систему координат нашей карты (viewBox 0 0 1090 620)",
    "// по общим южным регионам — см. scripts/transform_atuin_regions.py.",
    "// Исходный SVG svg-map-Russia-master не изменяется.",
    "",
    "import type { RegionPath } from './mapPaths';",
    "",
    "export const EXTRA_REGION_PATHS: RegionPath[] = [",
]
titles_ru = {t[0]: t[1] for t in TARGETS}
for code in ("RU-KHE", "RU-ZAP", "RU-DNR", "RU-LNR"):
    if code in result:
        lines.append(f"  // {titles_ru[code]}")
        lines.append(f"  {{ code: '{code}', d: '{result[code]}' }},")
lines.append("];")
lines.append("")
out.write_text("\n".join(lines), encoding="utf-8")
print("\nsaved ->", out)
