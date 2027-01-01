"""Render calibration previews: pool positions + plants + setup casts on the minimap.

Reads ``.derive/calibration.json``, ``rounds.jsonl.gz`` and ``setup_casts.jsonl.gz``
and draws, per map, the freeze-time player positions (green = defender, red =
attacker), bomb plants (yellow) and setup cast origins (cyan) on the map icon
from valorant-api. Writes ``.derive/mapimg/{map}_calibrated.png`` plus a
contact sheet ``.derive/mapimg/contact_sheet.png`` for quick visual inspection.

The map icons are Riot/valorant-api artwork and stay in the git-ignored
``.derive/`` — only aggregate screenshots may later be committed.
"""
from __future__ import annotations

import gzip
import json
import pathlib
import urllib.request

from PIL import Image, ImageDraw

from . import common, mapcal


def _fetch_icon(url: str, path: pathlib.Path) -> None:
    if path.exists() and path.stat().st_size > 100:
        return
    req = urllib.request.Request(url, headers={"User-Agent": "ghostline-map-calibration/1.0"})
    path.write_bytes(urllib.request.urlopen(req, timeout=60).read())


def render(derive=None, limit_casts_per_map: int = 4000) -> list[pathlib.Path]:
    derive = derive or common.derive_dir()
    calib = mapcal.load_calibration(derive)
    img_dir = derive / "mapimg"
    img_dir.mkdir(parents=True, exist_ok=True)

    with gzip.open(derive / "rounds.jsonl.gz", "rt", encoding="utf-8") as f:
        rounds = [json.loads(line) for line in f]
    casts = []
    cp = derive / "setup_casts.jsonl.gz"
    if cp.exists():
        with gzip.open(cp, "rt", encoding="utf-8") as f:
            casts = [json.loads(line) for line in f]

    rounds_by_map: dict[str, list[dict]] = {}
    for r in rounds:
        rounds_by_map.setdefault(r["map"], []).append(r)
    casts_by_map: dict[str, list[dict]] = {}
    for c in casts:
        casts_by_map.setdefault(c["map"], []).append(c)

    out_paths: list[pathlib.Path] = []
    tiles: list[tuple[str, Image.Image]] = []
    for name in sorted(calib["maps"]):
        cal = calib["maps"][name]
        if cal.get("method") != "api-swapped":
            continue
        icon_path = img_dir / f"{name}.png"
        _fetch_icon(cal["icon_url"], icon_path)
        im = Image.open(icon_path).convert("RGB")
        w, h = im.size
        draw = ImageDraw.Draw(im)

        def px(x, y):
            u, v = mapcal.to_uv(cal, x, y)
            return u * w, v * h

        for r in rounds_by_map.get(name, []):
            for p in r["players"].values():
                if p.get("x") is None or p.get("y") is None:
                    continue
                cx, cy = px(p["x"], p["y"])
                colour = (0, 255, 0) if p.get("side") == "defender" else (255, 60, 60)
                draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], outline=colour, width=1)
            if r.get("plant"):
                cx, cy = px(r["plant"]["x"], r["plant"]["y"])
                draw.rectangle([cx - 5, cy - 5, cx + 5, cy + 5], outline=(255, 255, 0), width=2)
        for c in casts_by_map.get(name, [])[:limit_casts_per_map]:
            cx, cy = px(c["x"], c["y"])
            draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(0, 220, 255))

        out = img_dir / f"{name}_calibrated.png"
        im.save(out)
        out_paths.append(out)
        tiles.append((name, im.copy()))

    # contact sheet (4 columns) for a single look at every map
    if tiles:
        tile = 320
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tile, rows * tile), (12, 12, 16))
        sdraw = ImageDraw.Draw(sheet)
        for i, (name, im) in enumerate(tiles):
            t = im.resize((tile, tile))
            x0, y0 = (i % cols) * tile, (i // cols) * tile
            sheet.paste(t, (x0, y0))
            sdraw.text((x0 + 4, y0 + 4), name, fill=(255, 255, 255))
        sheet_path = img_dir / "contact_sheet.png"
        sheet.save(sheet_path)
        out_paths.append(sheet_path)
    return out_paths


if __name__ == "__main__":
    for p in render():
        print(p)
