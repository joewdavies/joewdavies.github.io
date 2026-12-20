"""Draws the pixel-art images of the Journey section. Run: python tools/make-map.py

Needs numpy, pillow, pyproj, rasterio. One pixel is 12.5 km in EPSG:3035.
"""
import io
import json
import re
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from PIL import Image
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin

ROOT = Path(__file__).resolve().parent.parent
X0, Y1, RES, W, H = 2_500_000, 4_400_000, 12_500, 280, 240  # js/journey.js uses the same extent
LAND = "https://gisco-services.ec.europa.eu/distribution/v2/countries/geojson/CNTR_RG_20M_2024_3035.geojson"
TILES = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/4/{}/{}.png"

SEA, WAVE, SHALLOW = "#4a8fe0", "#6aa8ee", "#86c0f6"
COAST, GRASS, TUFT = "#2f6b4f", "#8fd46a", "#78c058"
HILL, ROCK, ROCK_DARK, SNOW = "#5fae4e", "#c79a5b", "#8a6238", "#ffffff"

MOUNTAIN = """
...dd...
..dssd..
..dsrd..
.drrrdd.
.drrrdd.
drrrrddd
drrrrddd
........"""

TRAINER = """
................
.....kkkkkk.....
....kttttttk....
...kttttwwttk...
...kttttttttkk..
...kkkkkkkkkkkk.
...khsksskshk...
...khsksskshk...
....kssssssk....
...kkyyyyyykk...
..kskyyyyyyksk..
..kskyyyyyyksk..
...kkbbbbbbkk...
....kbbkkbbk....
....kbbkkbbk....
....kkk..kkk...."""
TRAINER_COLOURS = {"k": "#222831", "t": "#006e5c", "w": "#ffffff", "h": "#6b4226",
                   "s": "#f5c9a0", "y": "#f2b632", "b": "#3c5a99"}


def rgb(colour):
    return tuple(bytes.fromhex(colour[1:]))


def land_mask():
    shapes = [(f["geometry"], 1) for f in json.load(urlopen(LAND))["features"] if f["geometry"]]
    return rasterize(shapes, (H, W), transform=from_origin(X0, Y1, RES, RES)).astype(bool)


def heights():
    xs, ys = np.meshgrid(X0 + (np.arange(W) + 0.5) * RES, Y1 - (np.arange(H) + 0.5) * RES)
    lon, lat = Transformer.from_crs(3035, 4326, always_xy=True).transform(xs, ys)
    col = ((lon + 180) / 360 * 4096).astype(int)
    row = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * 4096).astype(int)
    out = np.zeros((H, W))
    for tx, ty in {(a, b) for a, b in zip((col // 256).flat, (row // 256).flat)}:
        tile = np.asarray(Image.open(io.BytesIO(urlopen(TILES.format(tx, ty)).read())).convert("RGB"), float)
        here = (col // 256 == tx) & (row // 256 == ty)
        r, g, b = tile[row[here] % 256, col[here] % 256].T
        out[here] = r * 256 + g + b / 256 - 32768
    return out


def near(mask):
    """Pixels of the mask and their four neighbours."""
    p = np.pad(mask, 1, mode="edge")
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def draw_map(land, height):
    y, x = np.mgrid[:H, :W]
    img = np.empty((H, W, 3), np.uint8)
    img[:] = rgb(SEA)
    img[(y % 8 == 3) & ((x + y // 8 * 4) % 16 < 3)] = rgb(WAVE)
    img[near(near(land))] = rgb(SHALLOW)
    img[land] = rgb(GRASS)
    img[land & (y % 4 == 1) & ((x + y // 4 * 3) % 8 == 0)] = rgb(TUFT)

    def blocks(size):
        return height.reshape(H // size, size, W // size, size).mean((1, 3))

    img[land & (blocks(4).repeat(4, 0).repeat(4, 1) > 450)] = rgb(HILL)
    glyph = MOUNTAIN.split()
    for by, bx in np.argwhere(blocks(8) > 850):
        colours = {"d": ROCK_DARK, "r": ROCK, "s": SNOW if blocks(8)[by, bx] > 1300 else ROCK}
        for dy, line in enumerate(glyph):
            for dx, c in enumerate(line):
                if c != "." and land[by * 8 + dy, bx * 8 + dx]:
                    img[by * 8 + dy, bx * 8 + dx] = rgb(colours[c])
    img[land & near(~land)] = rgb(COAST)
    return Image.fromarray(img)


def draw_trainer():
    img = Image.new("RGBA", (16, 16))
    for y, line in enumerate(TRAINER.split()):
        for x, c in enumerate(line):
            if c != ".":
                img.putpixel((x, y), (*rgb(TRAINER_COLOURS[c]), 255))
    return img


if __name__ == "__main__":
    land = land_mask()
    # Self-check: every place on the page must fall on land
    places = re.findall(r'data-x="(\d+)" data-y="(\d+)"', (ROOT / "index.html").read_text(encoding="utf-8"))
    assert places, "no places in index.html"
    for x, y in places:
        assert land[(Y1 - int(y)) // RES, (int(x) - X0) // RES], f"{x}, {y} is in the sea"
    out = ROOT / "images" / "journey"
    out.mkdir(exist_ok=True)
    draw_map(land, heights()).quantize(32).save(out / "map.png", optimize=True)
    draw_trainer().save(out / "trainer.png", optimize=True)
