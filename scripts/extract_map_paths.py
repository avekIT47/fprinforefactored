"""Generate frontend map paths module from the legacy SVG map.

Reads svg-map-Russia-master/index.html (read-only) and writes
frontend/src/widgets/RussiaMap/mapPaths.ts with {code, d} pairs.
The legacy file is never modified.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "svg-map-Russia-master" / "index.html"
OUT = ROOT / "frontend" / "src" / "widgets" / "RussiaMap" / "mapPaths.ts"

PATH_RE = re.compile(r'<path\s+d="([^"]+)"[^>]*?id="(RU-[A-Z]+)"', re.S)
VIEWBOX_RE = re.compile(r'viewBox="([^"]+)"')


def main() -> None:
    html = SRC.read_text(encoding="utf-8")
    viewbox = VIEWBOX_RE.search(html).group(1)
    paths = PATH_RE.findall(html)
    seen: dict[str, str] = {}
    for d, code in paths:
        seen[code] = re.sub(r"\s+", " ", d.strip())

    lines = [
        "// AUTO-GENERATED from svg-map-Russia-master/index.html via scripts/extract_map_paths.py",
        "// Do not edit by hand; regenerate instead.",
        "",
        "export interface RegionPath {",
        "  code: string;",
        "  d: string;",
        "}",
        "",
        f'export const MAP_VIEWBOX = "{viewbox}";',
        "",
        "export const REGION_PATHS: RegionPath[] = [",
    ]
    for code in sorted(seen):
        d = seen[code].replace("\\", "\\\\").replace("`", "\\`")
        lines.append(f'  {{ code: "{code}", d: `{d}` }},')
    lines.append("];")
    lines.append("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"viewBox: {viewbox}; regions: {len(seen)} -> {OUT}")


if __name__ == "__main__":
    main()
