"""Hoja de tiles 16x16 de Benidorm (estilo Stardew). Genera z_Benidorm_tiles.png + registro JSON.

Uso: python bdm_art.py <salida.png> <salida.json>
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

T = 16
COLS = 32


def C(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def sh(c, f):
    """Aclara (f>1) u oscurece (f<1) un color."""
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (c[3] if len(c) > 3 else 255,)


OUT = C("3b2a1e")
SAND = C("f0d696")
WATER = C("4a8ccc")
WHITE = C("ffffff")
RED = C("e2483c")
BLUE = C("3c78d8")
YELLOW = C("f2c230")
GREEN = C("3fae5a")
TERRA = C("c8643c")

ASSETS = []          # (nombre, w, h, imagen, props)


def asset(name, w=1, h=1, props=None):
    def deco(fn):
        im = Image.new("RGBA", (w * T, h * T))
        fn(im, ImageDraw.Draw(im))
        ASSETS.append((name, w, h, im, props or {}))
        return fn
    return deco


def add(name, im, props=None):
    ASSETS.append((name, im.width // T, im.height // T, im, props or {}))


def speckle(im, rect, cols, n, seed):
    r = random.Random(seed)
    p = im.load()
    x0, y0, x1, y1 = rect
    for _ in range(n):
        x, y = r.randint(x0, x1 - 1), r.randint(y0, y1 - 1)
        p[x, y] = r.choice(cols)


def solid(col):
    im = Image.new("RGBA", (T, T), col)
    return im, ImageDraw.Draw(im)


# =====================================================================
# SUELOS (capa Back, opacos)
# =====================================================================
SAND_P = {"Type": "Dirt", "Diggable": "T"}
STONE_P = {"Type": "Stone"}
WOOD_P = {"Type": "Wood"}
WATER_P = {"Water": "T"}

for v in range(4):
    im, d = solid(SAND)
    speckle(im, (0, 0, 16, 16), [sh(SAND, .9), sh(SAND, 1.05), sh(SAND, .94)], 14 + v * 3, 10 + v)
    add(f"sand{v}", im, SAND_P)

im, d = solid(SAND)
speckle(im, (0, 0, 16, 16), [sh(SAND, .9)], 10, 77)
d.pieslice((5, 6, 11, 12), 180, 360, fill=C("f4b8b0"), outline=C("b9776e"))
d.line((6, 9, 10, 9), fill=C("b9776e"))
add("sand_shell", im, SAND_P)

im, d = solid(SAND)
speckle(im, (0, 0, 16, 16), [sh(SAND, .9)], 10, 78)
d.ellipse((4, 8, 9, 11), fill=C("b8b0a0"), outline=C("80786a"))
d.ellipse((9, 4, 12, 6), fill=C("c8c0b0"))
add("sand_rock", im, SAND_P)


def shore_tile(seed):
    im, d = solid(WATER)
    p = im.load()
    for x in range(16):
        b = 8 + 1.6 * math.sin((x + seed) * 2 * math.pi / 16)
        for y in range(16):
            if y < b - 2:
                p[x, y] = SAND
            elif y < b:
                p[x, y] = sh(SAND, .86)
            elif y < b + 2:
                p[x, y] = WHITE
            elif y < b + 4:
                p[x, y] = C("9fd2f0")
    speckle(im, (0, 0, 16, 4), [sh(SAND, .9)], 5, seed)
    return im


add("shore0", shore_tile(0), SAND_P)
add("shore1", shore_tile(8), SAND_P)


def water_tile(base, seed, n=5):
    im, d = solid(base)
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randint(0, 12), r.randint(0, 15)
        d.line((x, y, x + r.randint(2, 4), y), fill=sh(base, 1.25))
    return im


add("water0", water_tile(WATER, 1), WATER_P)
add("water1", water_tile(WATER, 2), WATER_P)
add("water_deep", water_tile(sh(WATER, .82), 3, 3), WATER_P)
add("water_port", water_tile(C("3f86a8"), 4), WATER_P)


add("water_deep_b", water_tile(sh(WATER, .82), 9, 3), WATER_P)
add("water_port_b", water_tile(C("3f86a8"), 11), WATER_P)

SKY = C("a8dcf4")
im, d = solid(SKY)
add("sky", im)
im2 = im.copy()
d2 = ImageDraw.Draw(im2)
d2.ellipse((1, 7, 9, 13), fill=WHITE)
d2.ellipse((5, 4, 13, 13), fill=WHITE)
d2.ellipse((9, 8, 15, 13), fill=WHITE)
add("sky_cloud", im2)

PAVE = C("e2dccb")
for v in range(2):
    im, d = solid(PAVE)
    speckle(im, (0, 0, 16, 16), [sh(PAVE, .95), sh(PAVE, 1.03)], 12, 20 + v)
    d.line((0, 7 + v, 15, 7 + v), fill=sh(PAVE, .86))
    d.line((0, 15, 15, 15), fill=sh(PAVE, .86))
    d.line((7, 0, 7, 7), fill=sh(PAVE, .86))
    d.line((15, 8, 15, 15), fill=sh(PAVE, .86))
    add(f"pave{v}", im, STONE_P)

im, d = solid(C("8f8678"))
r = random.Random(5)
for y0 in range(0, 16, 5):
    off = (y0 // 5) % 2 * 3
    for x0 in range(-3 + off, 16, 6):
        c = sh(C("c2b8a4"), r.uniform(.9, 1.08))
        d.rounded_rectangle((x0, y0, x0 + 4, y0 + 3), 1, fill=c)
add("cobble", im, STONE_P)

im, d = solid(C("c06a46"))
for x in (0, 8):
    for y in (0, 8):
        d.rectangle((x, y, x + 6, y + 6), fill=C("cf7a52") if (x + y) % 16 == 0 else C("c87048"))
add("plaza", im, STONE_P)

ROAD = C("5c5c66")
im, d = solid(ROAD)
speckle(im, (0, 0, 16, 16), [sh(ROAD, .9), sh(ROAD, 1.12)], 18, 30)
add("road", im, STONE_P)
im2 = im.copy()
ImageDraw.Draw(im2).rectangle((3, 7, 12, 8), fill=C("f4f0e0"))
add("road_line", im2, STONE_P)
im3 = im.copy()
d3 = ImageDraw.Draw(im3)
for x in (1, 6, 11):
    d3.rectangle((x, 1, x + 3, 14), fill=C("f4f0e0"))
add("road_zebra", im3, STONE_P)

im, d = solid(PAVE)
d.rectangle((0, 10, 15, 11), fill=C("b8b4a8"))
d.rectangle((0, 12, 15, 15), fill=ROAD)
add("curb_n", im, STONE_P)
im, d = solid(PAVE)
d.rectangle((0, 0, 15, 3), fill=ROAD)
d.rectangle((0, 4, 15, 5), fill=C("b8b4a8"))
add("curb_s", im, STONE_P)

GRASS = C("6aaa48")
im, d = solid(GRASS)
speckle(im, (0, 0, 16, 16), [sh(GRASS, .85), sh(GRASS, 1.12)], 20, 40)
add("grass", im, {"Type": "Grass"})
im2 = im.copy()
d2 = ImageDraw.Draw(im2)
for (x, y, c) in ((3, 4, RED), (10, 3, YELLOW), (6, 11, C("f080c0")), (12, 10, WHITE)):
    d2.rectangle((x, y, x + 1, y + 1), fill=c)
add("grass_flowers", im2, {"Type": "Grass"})


def wave(dark_below, light, dark):
    im = Image.new("RGBA", (T, T))
    p = im.load()
    for x in range(16):
        b = 8 + 3.2 * math.sin(2 * math.pi * x / 16)
        for y in range(16):
            col = dark if ((y > b) == dark_below) else light
            if abs(y - b) < 0.9:
                col = C("8a8aa0")
            p[x, y] = col
    return im


add("wave_a", wave(True, C("efe6c8"), C("2c2c3a")), STONE_P)
add("wave_b", wave(False, C("efe6c8"), C("2c2c3a")), STONE_P)


def poniente(phase):
    im = Image.new("RGBA", (T, T), C("f2e8d0"))
    p = im.load()
    for x in range(16):
        for y in range(16):
            s = math.sin(2 * math.pi * (x / 16) + phase)
            v = (y + 4 * s) % 16
            if v < 3:
                p[x, y] = C("d4503c")
            elif 5 <= v < 7:
                p[x, y] = C("f0a030")
            elif 9 <= v < 12:
                p[x, y] = C("3a7ac8")
    return im


add("poni_a", poniente(0), STONE_P)
add("poni_b", poniente(math.pi), STONE_P)

QUAY = C("c4c2ba")
im, d = solid(QUAY)
speckle(im, (0, 0, 16, 16), [sh(QUAY, .94), sh(QUAY, 1.04)], 14, 50)
d.line((0, 15, 15, 15), fill=sh(QUAY, .85))
d.line((15, 0, 15, 15), fill=sh(QUAY, .85))
add("quay", im, STONE_P)
im2 = im.copy()
d2 = ImageDraw.Draw(im2)
d2.rectangle((0, 11, 15, 12), fill=C("e8e6e0"))
d2.rectangle((0, 13, 15, 15), fill=C("6e6c66"))
add("quay_edge", im2, STONE_P)

WOOD = C("a87444")
im, d = solid(WOOD)
for x in range(0, 16, 4):
    d.line((x, 0, x, 15), fill=sh(WOOD, .62))
    d.point((x + 2, 3), fill=sh(WOOD, .5))
    d.point((x + 2, 12), fill=sh(WOOD, .5))
speckle(im, (0, 0, 16, 16), [sh(WOOD, 1.1)], 10, 60)
add("planks_v", im, WOOD_P)
im, d = solid(WOOD)
for y in range(0, 16, 4):
    d.line((0, y, 15, y), fill=sh(WOOD, .62))
speckle(im, (0, 0, 16, 16), [sh(WOOD, 1.1)], 10, 61)
add("planks_h", im, WOOD_P)

im, d = solid(C("d8d0bc"))
for y in range(0, 16, 4):
    d.rectangle((0, y, 15, y), fill=C("f2ecdc"))
    d.rectangle((0, y + 3, 15, y + 3), fill=C("a89c84"))
add("stairs", im, STONE_P)

im, d = solid(SAND)
for y in range(0, 16, 5):
    d.rectangle((0, y, 15, y + 1), fill=C("e2dccb"))
    d.rectangle((0, y + 2, 15, y + 2), fill=C("b8ad94"))
add("beach_steps", im, STONE_P)

# =====================================================================
# ROCA / ACANTILADO / ESCOLLERA (capa Buildings, bloquean)
# =====================================================================
ROCK = C("9c8a72")


def rock_tile(seed, top=False, water=False):
    im, d = solid(WATER if water else ROCK)
    r = random.Random(seed)
    if water:
        d.rectangle((0, 0, 15, 9), fill=ROCK)
        d.line((0, 10, 15, 10), fill=WHITE)
        d.line((0, 11, 15, 11), fill=C("9fd2f0"))
    for _ in range(4):
        x, y = r.randint(0, 11), r.randint(0, 8 if water else 12)
        d.rounded_rectangle((x, y, x + r.randint(3, 6), y + r.randint(2, 4)), 1,
                            fill=sh(ROCK, r.uniform(1.05, 1.2)), outline=sh(ROCK, .72))
    if top:
        d.rectangle((0, 0, 15, 3), fill=C("7aa64e"))
        d.line((0, 4, 15, 4), fill=sh(ROCK, .7))
    return im


add("rock0", rock_tile(1))
add("rock1", rock_tile(2))
add("rock_top", rock_tile(3, top=True))
add("rock_water", rock_tile(4, water=True))


def jetty(seed):
    im, d = solid(WATER)
    r = random.Random(seed)
    for _ in range(5):
        x, y = r.randint(-2, 10), r.randint(-2, 9)
        s = r.randint(6, 9)
        d.ellipse((x, y, x + s, y + s - 1), fill=sh(C("a8a49c"), r.uniform(.85, 1.1)), outline=C("5e5a54"))
    return im


add("jetty0", jetty(1))
add("jetty1", jetty(2))

# =====================================================================
# MUROS, BARANDILLAS (Buildings)
# =====================================================================
im, d = solid(PAVE)
d.rectangle((0, 5, 15, 7), fill=C("f6f2e6"))
d.rectangle((0, 8, 15, 15), fill=C("d8ceb4"))
d.line((0, 8, 15, 8), fill=C("a89c84"))
d.line((7, 9, 7, 15), fill=C("c0b69c"))
add("ledge", im)


@asset("balustrade")
def _(im, d):
    d.rectangle((0, 3, 15, 5), fill=WHITE, outline=C("a8a8a8"))
    for x in (1, 5, 9, 13):
        d.rectangle((x, 6, x + 2, 13), fill=WHITE, outline=C("a8a8a8"))
    d.rectangle((0, 13, 15, 15), fill=C("ece8de"), outline=C("a8a8a8"))


@asset("bollard")
def _(im, d):
    d.ellipse((4, 11, 12, 15), fill=(0, 0, 0, 60))
    d.rectangle((5, 5, 10, 13), fill=C("3a3a42"), outline=C("1e1e24"))
    d.ellipse((4, 3, 11, 7), fill=C("4c4c56"), outline=C("1e1e24"))

# =====================================================================
# EDIFICIOS MODULARES
# =====================================================================


def far_fill(seed, base=C("9aa6b8")):
    im, d = solid(base)
    r = random.Random(seed)
    for y in range(2, 16, 4):
        for x in range(1, 16, 4):
            if r.random() < .8:
                d.rectangle((x, y, x + 1, y + 1), fill=sh(base, .8))
    return im


add("far0", far_fill(1))
add("far1", far_fill(2, C("a8b2c0")))


def roofscape(seed):
    im, d = solid(TERRA)
    for y in range(0, 16, 3):
        for x in range((y // 3) % 2 * 2, 16, 4):
            d.arc((x, y, x + 4, y + 4), 0, 180, fill=sh(TERRA, .75))
    return im


add("roofscape", roofscape(1))


def tower_module(style, wall, trim, glass, bal, awn):
    """Rascacielos: roof L/M/R, body L/M/R/M2, gnd L/M/door/R."""
    for part in ("roofL", "roofM", "roofR"):
        im = far_fill(7)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 8, 15, 15), fill=trim)
        d.rectangle((0, 7, 15, 8), fill=sh(trim, 1.15))
        if part == "roofL":
            d.rectangle((0, 7, 1, 15), fill=sh(trim, .8))
        if part == "roofR":
            d.rectangle((14, 7, 15, 15), fill=sh(trim, .8))
        if part == "roofM":
            d.rectangle((5, 2, 10, 7), fill=C("d8d8d8"), outline=C("7a7a7a"))  # deposito
            d.line((12, 0, 12, 7), fill=C("6a6a6a"))
        add(f"{style}_{part}", im)
    for part in ("bodyL", "bodyM", "bodyR", "bodyM2"):
        im, d = solid(wall)
        if part == "bodyM2":
            d.rectangle((2, 2, 13, 11), fill=glass, outline=sh(glass, .7))
            d.line((8, 2, 8, 11), fill=sh(glass, .7))
            d.rectangle((1, 10, 14, 13), fill=bal, outline=sh(bal, .7))
        else:
            d.rectangle((3, 2, 12, 10), fill=glass, outline=sh(glass, .7))
            d.line((4, 3, 6, 3), fill=sh(glass, 1.3))
            d.rectangle((2, 10, 13, 13), fill=bal, outline=sh(bal, .7))
            for x in range(3, 13, 3):
                d.line((x, 11, x, 12), fill=sh(bal, .7))
        if part == "bodyL":
            d.rectangle((0, 0, 1, 15), fill=sh(wall, .82))
        if part == "bodyR":
            d.rectangle((14, 0, 15, 15), fill=sh(wall, .82))
        d.line((0, 15, 15, 15), fill=sh(wall, .9))
        add(f"{style}_{part}", im)
    for part in ("gndL", "gndM", "gndD", "gndR"):
        im, d = solid(sh(wall, .95))
        for x in range(0, 16, 4):
            d.rectangle((x, 0, x + 1, 4), fill=awn)
            d.rectangle((x + 2, 0, x + 3, 4), fill=WHITE)
        d.line((0, 5, 15, 5), fill=sh(awn, .6))
        if part == "gndD":
            d.rectangle((4, 6, 11, 15), fill=C("8fc0d8"), outline=C("40505a"))
            d.line((8, 6, 8, 15), fill=C("40505a"))
        else:
            d.rectangle((1, 7, 14, 13), fill=C("a8d4e8"), outline=C("40505a"))
            d.line((2, 8, 5, 8), fill=WHITE)
            d.rectangle((0, 14, 15, 15), fill=sh(wall, .7))
        if part == "gndL":
            d.rectangle((0, 0, 1, 15), fill=sh(wall, .75))
        if part == "gndR":
            d.rectangle((14, 0, 15, 15), fill=sh(wall, .75))
        add(f"{style}_{part}", im)


tower_module("tA", C("f4f2ec"), C("d8d4ca"), C("5a8ed0"), C("ffffff"), BLUE)          # blanco/azul (Bali)
tower_module("tB", C("f2b49a"), C("d89078"), C("6a9cc8"), C("fff4ea"), RED)           # salmon
tower_module("tC", C("f0e0a8"), C("d0bc80"), C("5aa8a0"), C("ffffff"), GREEN)         # amarillo
tower_module("tD", C("a8d0e0"), C("80a8c0"), C("3a6a9a"), C("dceef6"), YELLOW)        # cristal azul


def house_module(style, wall, shutter, door):
    for part in ("wallL", "wallM", "wallW", "wallB", "wallD", "wallR"):
        im, d = solid(wall)
        speckle(im, (0, 0, 16, 16), [sh(wall, .96)], 8, hash(style + part) % 999)
        if part in ("wallW", "wallB"):
            d.rectangle((5, 3, 10, 10), fill=C("3c3c4c"), outline=sh(wall, .7))
            d.rectangle((2, 3, 4, 10), fill=shutter, outline=sh(shutter, .6))
            d.rectangle((11, 3, 13, 10), fill=shutter, outline=sh(shutter, .6))
            if part == "wallB":
                d.rectangle((2, 10, 13, 13), fill=C("2c2c2c"))
                for x in range(3, 13, 2):
                    d.rectangle((x, 9, x + 1, 10), fill=RED if x % 4 == 1 else C("f080b0"))
                    d.point((x, 11), fill=GREEN)
        if part == "wallD":
            d.rounded_rectangle((4, 3, 11, 15), 3, fill=door, outline=sh(door, .6))
            d.line((8, 4, 8, 15), fill=sh(door, .7))
            d.point((10, 10), fill=YELLOW)
        if part == "wallL":
            d.line((0, 0, 0, 15), fill=sh(wall, .82))
        if part == "wallR":
            d.line((15, 0, 15, 15), fill=sh(wall, .82))
        d.line((0, 15, 15, 15), fill=sh(wall, .8))
        add(f"{style}_{part}", im)


house_module("hA", C("f8f6ee"), C("3c78d8"), C("8a5a2a"))
house_module("hB", C("f2e4bc"), C("3f9a5a"), C("6a3f1d"))
house_module("hC", C("f4d8c0"), C("2f5fa8"), C("3c78d8"))

for part in ("L", "M", "R"):
    im = roofscape(3)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 12, 15, 15), fill=sh(TERRA, .6))
    d.line((0, 12, 15, 12), fill=sh(TERRA, 1.2))
    if part == "L":
        d.rectangle((0, 0, 1, 15), fill=sh(TERRA, .7))
    if part == "R":
        d.rectangle((14, 0, 15, 15), fill=sh(TERRA, .7))
    add(f"eave{part}", im)

# =====================================================================
# EDIFICIOS UNICOS
# =====================================================================


@asset("church", 9, 11)
def _(im, d):
    W = C("f8f6ee")
    DOME = C("2f6fc8")
    # cuerpo
    d.rectangle((4, 70, 140, 175), fill=W, outline=OUT)
    d.polygon([(4, 70), (72, 52), (140, 70)], fill=TERRA, outline=OUT)
    # cupula azul
    d.rectangle((44, 40, 100, 70), fill=W, outline=OUT)
    d.pieslice((40, 6, 104, 74), 180, 360, fill=DOME, outline=OUT)
    for a in range(200, 360, 20):
        x = 72 + 32 * math.cos(math.radians(a))
        y = 40 + 34 * math.sin(math.radians(a))
        d.line((72, 8, x, y), fill=C("8fb8f0"))
    d.rectangle((66, 0, 78, 10), fill=W, outline=OUT)
    d.pieslice((64, -4, 80, 6), 180, 360, fill=DOME)
    # campanario
    d.rectangle((104, 20, 136, 70), fill=W, outline=OUT)
    d.rectangle((112, 30, 128, 46), fill=C("3c3c4c"), outline=OUT)
    d.ellipse((116, 34, 124, 44), fill=YELLOW)
    d.pieslice((102, 2, 138, 36), 180, 360, fill=DOME, outline=OUT)
    # puerta y ventanas
    d.rounded_rectangle((60, 120, 84, 175), 10, fill=C("7a4a24"), outline=OUT)
    d.line((72, 122, 72, 175), fill=C("5a3418"))
    for x in (22, 112):
        d.rounded_rectangle((x, 96, x + 12, 124), 6, fill=C("5a8ed0"), outline=OUT)
    d.ellipse((64, 84, 80, 100), fill=C("f2c230"), outline=OUT)
    d.rectangle((0, 172, 143, 175), fill=C("d8d0bc"))


@asset("intempo", 10, 20)
def _(im, d):
    CREAM_ = C("efe0b0")
    GOLD = C("c9a454")
    GLASS = C("274a66")
    DARK_ = C("5a4020")
    for x0 in (0, 102):
        d.rectangle((x0, 20, x0 + 57, 306), fill=GOLD, outline=OUT)
        d.rectangle((x0 + 1, 21, x0 + 3, 305), fill=CREAM_)
        d.rectangle((x0 + 54, 21, x0 + 56, 305), fill=CREAM_)
        d.rectangle((x0, 20, x0 + 57, 24), fill=CREAM_, outline=OUT)
        for y in range(28, 300, 8):
            for x in range(x0 + 6, x0 + 52, 8):
                d.rectangle((x, y, x + 5, y + 4), fill=GLASS)
                d.line((x, y, x + 2, y), fill=C("6a9cc0"))
            d.line((x0 + 4, y + 6, x0 + 53, y + 6), fill=sh(GOLD, .88))
    # postes superiores
    for x in (44, 109):
        d.rectangle((x, 6, x + 7, 22), fill=CREAM_, outline=OUT)
    # V central
    d.polygon([(30, 14), (130, 14), (80, 114)], fill=DARK_, outline=OUT)
    # balcones curvos apilados, cada vez mas estrechos
    for i in range(8):
        cy, half = 20 + i * 11, 42 - i * 5
        d.ellipse((80 - half, cy - 4, 80 + half, cy + 7), fill=GLASS, outline=OUT)
        d.arc((80 - half, cy - 4, 80 + half, cy + 7), 0, 180, fill=CREAM_, width=3)
        for x in range(80 - half + 4, 80 + half - 3, 6):
            d.line((x, cy - 1, x, cy + 3), fill=C("6a9cc0"))
    d.line((30, 14, 80, 114), fill=CREAM_, width=5)
    d.line((130, 14, 80, 114), fill=CREAM_, width=5)
    # corona
    d.ellipse((34, 0, 126, 22), fill=GOLD, outline=OUT)
    d.ellipse((40, 3, 120, 17), fill=GLASS, outline=CREAM_)
    for x in range(46, 118, 7):
        d.line((x, 6, x, 14), fill=CREAM_)
    # union inferior: mensulas y punta dorada
    for x in (58, 92):
        d.rectangle((x, 108, x + 10, 124), fill=DARK_, outline=OUT)
    d.polygon([(68, 108), (92, 108), (80, 132)], fill=C("e0b040"), outline=OUT)
    # base: plaza, piscina y entradas
    d.rectangle((0, 306, 159, 319), fill=C("d8ccb0"), outline=OUT)
    d.rectangle((66, 282, 94, 305), fill=C("d8ccb0"), outline=OUT)
    d.rectangle((70, 285, 90, 300), fill=C("3ac0c8"), outline=CREAM_)
    for x in (18, 120):
        d.rectangle((x, 292, x + 22, 306), fill=C("8fc0d8"), outline=OUT)
        d.line((x + 11, 293, x + 11, 305), fill=C("40505a"))


@asset("lighthouse", 2, 5)
def _(im, d):
    d.rectangle((6, 22, 25, 79), fill=WHITE, outline=OUT)
    for y in (32, 52):
        d.rectangle((6, y, 25, y + 8), fill=RED)
    d.rectangle((8, 8, 23, 22), fill=C("f8e890"), outline=OUT)
    d.polygon([(4, 9), (16, 0), (28, 9)], fill=RED, outline=OUT)
    d.rectangle((2, 20, 29, 23), fill=C("3a3a42"))


@asset("benidorm_sign", 8, 2)
def _(im, d):
    cols = [RED, YELLOW, BLUE, GREEN, C("f080b0"), C("f0a030"), C("3aa0c0"), RED]
    for i, ch in enumerate("BENIDORM"):
        x = i * 16
        d.rounded_rectangle((x + 1, 4, x + 14, 28), 3, fill=cols[i], outline=OUT)
        d.text((x + 4, 9), ch, fill=WHITE)
    d.rectangle((0, 28, 127, 31), fill=(0, 0, 0, 50))

# =====================================================================
# MOBILIARIO / OBJETOS
# =====================================================================


@asset("lamp", 1, 3)
def _(im, d):
    d.rectangle((7, 6, 8, 46), fill=C("f4f4f4"), outline=C("8a8a8a"))
    d.line((8, 6, 13, 3), fill=C("8a8a8a"), width=2)
    d.ellipse((10, 2, 15, 7), fill=C("fff4b0"), outline=C("8a8a8a"))
    d.rectangle((5, 44, 10, 47), fill=C("8a8a8a"))


@asset("bench", 2, 1)
def _(im, d):
    d.rectangle((2, 3, 29, 6), fill=WOOD, outline=OUT)
    d.rectangle((2, 8, 29, 11), fill=WOOD, outline=OUT)
    for x in (4, 26):
        d.rectangle((x, 11, x + 1, 15), fill=C("3a3a42"))


@asset("bin")
def _(im, d):
    d.rectangle((4, 4, 11, 15), fill=C("3a8a4a"), outline=OUT)
    d.rectangle((3, 3, 12, 5), fill=C("2a6a3a"), outline=OUT)


@asset("pot")
def _(im, d):
    d.polygon([(3, 9), (12, 9), (11, 15), (4, 15)], fill=TERRA, outline=OUT)
    d.ellipse((2, 1, 13, 11), fill=C("3f8a3a"), outline=C("23501f"))
    for (x, y) in ((5, 4), (9, 3), (7, 7), (10, 7)):
        d.rectangle((x, y, x + 1, y + 1), fill=RED)


@asset("bush")
def _(im, d):
    d.ellipse((1, 3, 14, 15), fill=C("3f8a3a"), outline=C("23501f"))
    d.ellipse((4, 5, 8, 8), fill=C("5aaa4a"))


@asset("fountain", 3, 3)
def _(im, d):
    d.ellipse((2, 18, 45, 46), fill=C("d8d0bc"), outline=OUT)
    d.ellipse((6, 22, 41, 42), fill=WATER)
    d.rectangle((20, 8, 27, 32), fill=C("d8d0bc"), outline=OUT)
    d.ellipse((14, 6, 33, 14), fill=C("d8d0bc"), outline=OUT)
    for x in (16, 23, 30):
        d.line((23, 4, x, 14), fill=C("bfe4f8"))
    d.ellipse((20, 0, 27, 6), fill=C("bfe4f8"))


@asset("cannon", 2, 1)
def _(im, d):
    d.rectangle((2, 8, 20, 13), fill=C("6a4423"), outline=OUT)
    d.ellipse((2, 10, 8, 15), fill=C("3a3a42"), outline=OUT)
    d.ellipse((14, 10, 20, 15), fill=C("3a3a42"), outline=OUT)
    d.polygon([(6, 4), (30, 6), (30, 10), (6, 11)], fill=C("2c2c34"), outline=OUT)


@asset("kiosk_ice", 2, 2)
def _(im, d):
    for x in range(0, 32, 6):
        d.rectangle((x, 0, x + 2, 7), fill=C("f080b0"))
        d.rectangle((x + 3, 0, x + 5, 7), fill=WHITE)
    d.rectangle((2, 8, 29, 29), fill=C("fdf0d8"), outline=OUT)
    d.rectangle((5, 11, 26, 18), fill=C("a8d4e8"), outline=OUT)
    for x, c in ((7, C("f4b8c8")), (13, C("fff0b0")), (19, C("b8e0a0"))):
        d.ellipse((x, 13, x + 4, 17), fill=c)
    d.polygon([(22, 20), (26, 20), (24, 27)], fill=C("e0b070"), outline=OUT)
    d.ellipse((21, 17, 27, 22), fill=C("f4b8c8"))


@asset("souvenir", 3, 2)
def _(im, d):
    d.rectangle((0, 0, 47, 6), fill=BLUE, outline=OUT)
    d.rectangle((3, 7, 44, 28), fill=C("e8d0a0"), outline=OUT)
    for i, c in enumerate((RED, YELLOW, GREEN, C("f080b0"), WHITE, BLUE)):
        d.ellipse((5 + i * 7, 10, 10 + i * 7, 14), fill=c, outline=OUT)   # gorros
    d.rectangle((6, 18, 41, 22), fill=C("f4f0e0"), outline=OUT)            # postales
    for x in range(8, 40, 6):
        d.rectangle((x, 19, x + 3, 21), fill=C("5a8ed0"))


@asset("shower", 1, 2)
def _(im, d):
    d.rectangle((6, 4, 9, 30), fill=C("d8d8d8"), outline=C("7a7a7a"))
    d.rectangle((6, 2, 14, 5), fill=C("d8d8d8"), outline=C("7a7a7a"))
    for x in (10, 12):
        d.line((x, 6, x, 12), fill=C("9fd2f0"))
    d.rectangle((2, 28, 13, 31), fill=WOOD, outline=OUT)


@asset("volley", 4, 2)
def _(im, d):
    d.rectangle((4, 2, 5, 30), fill=C("8a8a8a"))
    d.rectangle((58, 2, 59, 30), fill=C("8a8a8a"))
    d.rectangle((5, 4, 58, 5), fill=WHITE)
    for x in range(6, 58, 3):
        d.line((x, 6, x, 14), fill=C("e0e0e0"))
    for y in range(6, 15, 3):
        d.line((6, y, 57, y), fill=C("e0e0e0"))
    d.ellipse((28, 22, 35, 29), fill=WHITE, outline=YELLOW)


@asset("crates", 1, 1)
def _(im, d):
    d.rectangle((1, 6, 9, 15), fill=WOOD, outline=OUT)
    d.rectangle((7, 2, 15, 11), fill=sh(WOOD, 1.1), outline=OUT)
    d.line((1, 10, 9, 10), fill=sh(WOOD, .6))
    d.line((7, 6, 15, 6), fill=sh(WOOD, .6))


@asset("nets", 1, 1)
def _(im, d):
    d.ellipse((1, 5, 15, 15), fill=C("4a7a5a"), outline=C("2a4a3a"))
    for x in range(3, 14, 3):
        d.line((x, 6, x + 2, 14), fill=C("2a4a3a"))
    d.ellipse((5, 4, 9, 8), fill=C("f0a030"), outline=OUT)


@asset("anchor", 1, 1)
def _(im, d):
    d.line((8, 3, 8, 13), fill=C("4a4a52"), width=2)
    d.ellipse((6, 1, 10, 5), outline=C("4a4a52"))
    d.line((4, 6, 12, 6), fill=C("4a4a52"), width=2)
    d.arc((2, 7, 14, 15), 0, 180, fill=C("4a4a52"), width=2)


def fishing_boat(hull, stripe):
    im = Image.new("RGBA", (48, 32))
    d = ImageDraw.Draw(im)
    d.ellipse((2, 22, 46, 31), fill=(20, 40, 80, 70))
    d.polygon([(2, 12), (46, 12), (40, 26), (8, 26)], fill=hull, outline=OUT)
    d.rectangle((6, 16, 42, 18), fill=stripe)
    d.rectangle((16, 4, 30, 12), fill=WHITE, outline=OUT)
    d.rectangle((19, 6, 27, 9), fill=C("8fd0f0"))
    d.line((34, 0, 34, 12), fill=C("6a4423"), width=2)
    return im


add("boat_blue", fishing_boat(WHITE, BLUE))
add("boat_red", fishing_boat(C("f4ecd8"), RED))


@asset("ticket_kiosk", 3, 3)
def _(im, d):
    d.rectangle((4, 18, 43, 46), fill=C("f4f2ec"), outline=OUT)
    d.rectangle((10, 24, 37, 36), fill=C("a8d4e8"), outline=OUT)
    d.rectangle((0, 8, 47, 18), fill=BLUE, outline=OUT)
    d.text((6, 9), "ISLA", fill=WHITE)
    d.rectangle((30, 10, 44, 16), fill=YELLOW)
    d.polygon([(0, 8), (24, 0), (47, 8)], fill=WHITE, outline=OUT)
    d.rectangle((8, 38, 39, 41), fill=WOOD)


@asset("lonja_sign", 3, 1)
def _(im, d):
    d.rectangle((1, 2, 46, 13), fill=C("2f5fa8"), outline=OUT)
    d.text((10, 3), "LONJA", fill=WHITE)


@asset("signpost")
def _(im, d):
    d.rectangle((7, 8, 8, 15), fill=C("6a4423"))
    d.rectangle((1, 2, 14, 9), fill=C("c89a5a"), outline=OUT)
    d.line((3, 5, 12, 5), fill=C("6a4423"))


# ----- objetos de playa (ya existentes en la v anterior, redibujados) -----
@asset("palm_crown", 3, 2)
def _(im, d):
    G1, G2, G3 = C("2f7a2a"), C("4aa23a"), C("7fcf5a")
    cx, cy = 24, 24

    def fr(pts, col):
        d.polygon(pts, fill=col, outline=C("1f4f1c"))
    fr([(cx, cy), (4, 14), (0, 22), (8, 24), (cx, cy + 2)], G1)
    fr([(cx, cy), (44, 14), (48, 22), (40, 24), (cx, cy + 2)], G1)
    fr([(cx, cy), (6, 6), (14, 2), (20, 12)], G2)
    fr([(cx, cy), (42, 6), (34, 2), (28, 12)], G2)
    fr([(cx, cy), (16, 0), (32, 0), (cx, 14)], G3)
    fr([(cx, cy), (13, 28), (6, 31), (3, 26), (cx - 2, cy)], G2)
    fr([(cx, cy), (35, 28), (42, 31), (45, 26), (cx + 2, cy)], G2)
    d.ellipse((20, 22, 24, 27), fill=C("6b3f1d"), outline=OUT)
    d.ellipse((24, 23, 28, 28), fill=C("6b3f1d"), outline=OUT)


@asset("palm_trunk", 1, 2)
def _(im, d):
    for y in range(32):
        sway = int(2 * math.sin(y / 9.0))
        x0 = 5 + sway + (1 if y > 24 else 0)
        wid = 6 if y < 26 else 8
        d.rectangle((x0, y, x0 + wid - 1, y), fill=C("a9753c"))
        d.point((x0, y), fill=C("6b4423"))
        d.point((x0 + wid - 1, y), fill=C("6b4423"))
        if y % 5 == 0:
            d.line((x0, y, x0 + wid - 1, y), fill=C("7d5428"))
    d.ellipse((1, 27, 14, 32), fill=(0, 0, 0, 50))


def umbrella(c1, c2):
    u = Image.new("RGBA", (48, 32))
    d = ImageDraw.Draw(u)
    d.rectangle((22, 18, 25, 31), fill=C("e8e8e8"))
    d.pieslice((1, 3, 46, 41), 180, 360, fill=c1, outline=OUT)
    for i, a in enumerate(range(180, 360, 30)):
        if i % 2:
            d.pieslice((1, 3, 46, 41), a, a + 30, fill=c2)
    d.arc((1, 3, 46, 41), 180, 360, fill=OUT)
    for x in range(3, 45, 8):
        d.pieslice((x, 18, x + 8, 26), 0, 180, fill=c1 if (x // 8) % 2 == 0 else c2, outline=OUT)
    d.rectangle((23, 1, 24, 4), fill=C("a8a8b0"))
    return u


for n, c in (("red", RED), ("blue", BLUE), ("yellow", YELLOW), ("green", GREEN)):
    add(f"umb_{n}", umbrella(c, WHITE))


@asset("umb_pole")
def _(im, d):
    d.ellipse((3, 11, 12, 15), fill=(0, 0, 0, 50))
    d.rectangle((7, 0, 8, 13), fill=C("e8e8e8"))
    d.rectangle((6, 12, 9, 13), fill=C("7a5a3a"))


def lounger(main):
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    d.ellipse((1, 11, 15, 16), fill=(0, 0, 0, 45))
    d.rectangle((1, 5, 14, 11), fill=main, outline=OUT)
    for x in range(3, 14, 4):
        d.rectangle((x, 6, x + 1, 10), fill=WHITE)
    d.rectangle((1, 3, 5, 7), fill=WHITE, outline=OUT)
    d.line((2, 12, 2, 14), fill=OUT)
    d.line((13, 12, 13, 14), fill=OUT)
    return im


add("lounger_red", lounger(RED))
add("lounger_blue", lounger(BLUE))


def towel(c1, c2):
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    d.rectangle((2, 3, 13, 13), fill=c1, outline=sh(c1, .6))
    for y in range(5, 12, 3):
        d.line((2, y, 13, y), fill=c2)
    return im


add("towel_a", towel(C("f2c230"), RED))
add("towel_b", towel(C("3aa0c0"), WHITE))


@asset("lifeguard", 3, 3)
def _(im, d):
    d.rectangle((8, 34, 11, 47), fill=C("8a5a2a"), outline=OUT)
    d.rectangle((36, 34, 39, 47), fill=C("8a5a2a"), outline=OUT)
    d.line((11, 36, 36, 46), fill=C("6b4423"))
    d.line((36, 36, 11, 46), fill=C("6b4423"))
    d.rectangle((4, 30, 43, 34), fill=C("c89a5a"), outline=OUT)
    d.rectangle((8, 14, 39, 30), fill=C("f4ecd8"), outline=OUT)
    d.rectangle((8, 22, 39, 25), fill=RED)
    d.rectangle((12, 16, 22, 21), fill=C("8fd0f0"), outline=OUT)
    d.rectangle((26, 16, 35, 21), fill=C("8fd0f0"), outline=OUT)
    d.polygon([(2, 14), (24, 4), (46, 14)], fill=RED, outline=OUT)
    d.line((24, 4, 24, 0), fill=C("6b4423"))
    d.polygon([(24, 0), (33, 2), (24, 4)], fill=YELLOW, outline=OUT)
    d.line((43, 34, 43, 47), fill=OUT)
    for y in range(36, 47, 3):
        d.line((41, y, 45, y), fill=OUT)


@asset("chiringuito", 4, 3)
def _(im, d):
    d.rectangle((6, 24, 57, 44), fill=C("b5763e"), outline=OUT)
    for x in range(10, 57, 6):
        d.line((x, 25, x, 43), fill=C("8a5a2a"))
    d.rectangle((14, 28, 49, 38), fill=C("2a1c14"), outline=OUT)
    d.rectangle((10, 36, 53, 40), fill=C("d9a45a"), outline=OUT)
    for x, col in ((18, RED), (30, YELLOW), (42, BLUE)):
        d.ellipse((x, 30, x + 5, 35), fill=col)
    d.polygon([(0, 22), (8, 3), (56, 3), (63, 22)], fill=C("d9b24a"), outline=OUT)
    for y in range(5, 21, 3):
        for x in range(4 + (y % 2) * 3, 60, 6):
            d.line((x, y, x + 2, y + 2), fill=C("a07a22"))
    for i, x in enumerate(range(2, 62, 6)):
        d.rectangle((x, 21, x + 5, 27), fill=RED if i % 2 == 0 else WHITE, outline=OUT)
    d.rectangle((26, 8, 37, 14), fill=BLUE, outline=OUT)
    d.rectangle((28, 10, 35, 12), fill=WHITE)
    d.rectangle((1, 44, 4, 47), fill=C("6b3f1d"))
    d.ellipse((0, 42, 6, 45), fill=RED, outline=OUT)
    d.ellipse((58, 42, 63, 45), fill=RED, outline=OUT)
    d.rectangle((60, 45, 61, 47), fill=C("6b3f1d"))


@asset("island", 8, 3)
def _(im, d):
    d.ellipse((2, 36, 126, 47), fill=(255, 255, 255, 160))
    pts = [(4, 42), (18, 30), (34, 22), (52, 10), (66, 4), (80, 10), (98, 22), (114, 32), (124, 42)]
    d.polygon(pts, fill=C("8a7f6a"), outline=OUT)
    d.polygon([(34, 22), (52, 10), (66, 4), (72, 12), (56, 20), (40, 26)], fill=C("a89a80"))
    d.polygon([(48, 13), (66, 4), (76, 9), (64, 14), (54, 17)], fill=C("4aa23a"))
    d.polygon([(82, 13), (98, 22), (106, 27), (90, 23)], fill=C("4aa23a"))
    d.line((70, 12, 80, 38), fill=C("6b6252"))
    d.line((30, 28, 40, 40), fill=C("6b6252"))
    d.rectangle((62, 0, 63, 5), fill=WHITE)  # torreta


# =====================================================================
# PAREDES INVISIBLES, ALTURA DE MUELLES, INFECCION, VIAJE
# =====================================================================
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")


@asset("wall")
def _(im, d):
    pass  # transparente: en Buildings actua como pared invisible


def pier_side(left):
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    x = 11 if left else 0
    d.rectangle((x, 0, x + 4, 15), fill=C("6b4423"), outline=OUT)          # viga lateral
    d.line((x + 1, 0, x + 1, 15), fill=C("a87444"))
    d.rectangle((x + 1, 9, x + 3, 15), fill=C("3f2a18"))                   # poste
    d.rectangle((x - 3 if left else x + 5, 2, x - 1 if left else x + 7, 15), fill=(10, 30, 60, 90))
    return im


add("pier_side_l", pier_side(True))
add("pier_side_r", pier_side(False))


@asset("pier_face")
def _(im, d):
    d.rectangle((0, 0, 15, 5), fill=C("7a4f2a"), outline=OUT)
    d.line((0, 1, 15, 1), fill=C("b98552"))
    for x in (1, 11):
        d.rectangle((x, 6, x + 3, 13), fill=C("4a3018"), outline=OUT)
        d.line((x - 1, 14, x + 4, 14), fill=C("bfe4f8"))
    d.rectangle((0, 6, 15, 9), fill=(10, 30, 60, 90))


@asset("quay_face")
def _(im, d):
    d.rectangle((0, 0, 15, 9), fill=C("8d8a82"))
    for y in (0, 5):
        d.line((0, y, 15, y), fill=C("5e5b55"))
    for x, y0 in ((3, 0), (11, 0), (7, 5), (15, 5)):
        d.line((x, y0, x, y0 + 4), fill=C("5e5b55"))
    d.line((0, 10, 15, 10), fill=C("3f6a48"))
    d.line((0, 11, 15, 11), fill=C("bfe4f8"))
    d.rectangle((0, 12, 15, 15), fill=(10, 30, 60, 80))


# ---- infeccion verde (discreta) ----
SL1, SL2, SL3 = C("5fd13a", 190), C("2f8f2a", 210), C("c8ff70", 230)


def goo(seed):
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    r = random.Random(seed)
    cx, cy = r.randint(5, 10), r.randint(6, 10)
    d.ellipse((cx - 4, cy - 2, cx + 4, cy + 2), fill=SL2)
    d.ellipse((cx - 2, cy - 1, cx + 2, cy + 1), fill=SL1)
    for _ in range(3):   # venas
        x, y = cx, cy
        for _ in range(r.randint(3, 6)):
            x += r.choice((-1, 1))
            y += r.choice((-1, 0, 1))
            if 0 <= x < 16 and 0 <= y < 16:
                d.point((x, y), fill=SL2)
    for _ in range(3):
        d.point((r.randint(1, 14), r.randint(1, 14)), fill=SL3)
    d.point((cx - 1, cy - 1), fill=SL3)
    return im


for i in range(4):
    add(f"goo{i}", goo(100 + i))


def vine(seed):
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    r = random.Random(seed)
    for _ in range(3):
        x = r.randint(2, 13)
        for y in range(0, r.randint(7, 15)):
            x = max(1, min(14, x + r.choice((-1, 0, 0, 1))))
            d.point((x, y), fill=C("2f7a2a"))
            if y % 3 == 0:
                d.point((x + r.choice((-1, 1)), y), fill=C("4fae34"))
        d.rectangle((x, y, x + 1, y + 1), fill=SL3)
    return im


for i in range(3):
    add(f"vine{i}", vine(200 + i))


# ---- barco del Capitan G (arte original del mod) y el propio Capitan ----
def muelle_boat():
    a = Image.open(os.path.join(ASSET_DIR, "z_Benidorm_muelle.png")).convert("RGBA")
    return a.crop((0, 32, 192, 128))


add("ferry", muelle_boat(), {"Action": "Warp 2 25 Benidorm.Isla_Travesia_Vuelta"})


def captain_frame():
    a = Image.open(os.path.join(ASSET_DIR, "CaptainG", "sprites.png")).convert("RGBA")
    return a.crop((0, 0, 16, 32))


add("captain", captain_frame(), {"Action": "Warp 2 25 Benidorm.Isla_Travesia_Vuelta"})


def banner(name, text, w):
    small = Image.new("RGBA", (w * 8, 16))
    d = ImageDraw.Draw(small)
    d.rounded_rectangle((0, 1, w * 8 - 1, 14), 4, fill=C("2f5fa8"), outline=C("ffffff"))
    tw = d.textlength(text)
    d.text(((w * 8 - tw) / 2, 2), text, fill=C("fff4b0"))
    add(name, small.resize((w * 16, 32), Image.NEAREST))


banner("banner_ida", "RUMBO A BENIDORM...", 18)
banner("banner_vuelta", "VOLVIENDO AL VALLE...", 18)


# =====================================================================
# AV. MARTINEZ ALEJOS
# =====================================================================
def stones(base, mortar, seed):
    im = Image.new("RGBA", (T, T), mortar)
    d = ImageDraw.Draw(im)
    r = random.Random(seed)
    for y0 in range(0, 16, 4):
        off = (y0 // 4) % 2 * 3
        for x0 in range(-6 + off, 16, 6):
            d.rounded_rectangle((x0, y0, x0 + 4, y0 + 2), 1, fill=sh(base, r.uniform(.9, 1.12)))
    return im


add("av_cobble0", stones(C("8e7286"), C("5c465c"), 1), STONE_P)
add("av_cobble1", stones(C("866c84"), C("5c465c"), 2), STONE_P)


def terracotta(seed):
    im = Image.new("RGBA", (T, T), C("9a5a44"))
    d = ImageDraw.Draw(im)
    r = random.Random(seed)
    for y0 in range(0, 16, 8):
        off = (y0 // 8) * 4
        for x0 in range(-8 + off, 16, 8):
            d.rectangle((x0, y0, x0 + 6, y0 + 6), fill=sh(C("c98466"), r.uniform(.93, 1.08)))
    return im


add("av_terra0", terracotta(3), STONE_P)
add("av_terra1", terracotta(4), STONE_P)
im, d = solid(C("9a5a44"))
for y in (0, 8):
    d.rectangle((3, y, 12, y + 6), fill=C("e0b088"))
add("av_curb", im, STONE_P)


@asset("drain")
def _(im, d):
    d.rectangle((1, 5, 14, 11), fill=C("3a3440"), outline=C("1e1a22"))
    for x in range(3, 13, 3):
        d.line((x, 6, x, 10), fill=C("77707e"))


@asset("lantern", 1, 3)
def _(im, d):
    d.ellipse((3, 43, 12, 47), fill=(0, 0, 0, 60))
    d.rectangle((7, 14, 8, 45), fill=C("2c2c38"))
    d.rectangle((5, 40, 10, 46), fill=C("2c2c38"), outline=C("14141c"))
    d.polygon([(3, 4), (12, 4), (10, 15), (5, 15)], fill=C("ffd870"), outline=C("14141c"))
    d.line((8, 4, 8, 15), fill=C("14141c"))
    d.polygon([(2, 4), (7, 0), (13, 4)], fill=C("2c2c38"), outline=C("14141c"))


@asset("trash", 1, 2)
def _(im, d):
    d.ellipse((1, 27, 14, 31), fill=(0, 0, 0, 60))
    d.rectangle((2, 8, 13, 29), fill=C("34303c"), outline=C("14141c"))
    d.rectangle((1, 6, 14, 10), fill=C("48445a"), outline=C("14141c"))
    d.rectangle((4, 13, 11, 17), fill=C("14141c"))


@asset("tree", 3, 3)
def _(im, d):
    d.ellipse((8, 40, 40, 47), fill=(0, 0, 0, 55))
    d.rectangle((21, 28, 27, 45), fill=C("7a4f2a"), outline=OUT)
    for box, c in (((2, 8, 30, 34), "3f8a3a"), ((18, 8, 46, 34), "3f8a3a"), ((8, 0, 40, 26), "4aa23a")):
        d.ellipse(box, fill=C(c), outline=C("23501f"))
    d.ellipse((14, 5, 26, 15), fill=C("6cc050"))


def tooth_shape(d, x, y, s):
    """Diente verde: corona redondeada y dos raices."""
    pts = [(x + 2 * s, y + 1 * s), (x + 5 * s, y + 2 * s), (x + 8 * s, y + 1 * s), (x + 10 * s, y + 3 * s),
           (x + 9 * s, y + 7 * s), (x + 8 * s, y + 11 * s), (x + 6 * s, y + 11 * s), (x + 5 * s, y + 7 * s),
           (x + 4 * s, y + 11 * s), (x + 2 * s, y + 11 * s), (x + 1 * s, y + 7 * s), (x, y + 3 * s)]
    d.polygon(pts, fill=C("5fe03a"), outline=C("14501a"))
    d.line((x + 2 * s, y + 3 * s, x + 2 * s, y + 6 * s), fill=C("d8ffb8"), width=max(1, s // 2))


@asset("green_tooth", 3, 3)
def _(im, d):
    d.rectangle((22, 36, 25, 47), fill=C("2c2c38"))
    d.ellipse((18, 44, 29, 47), fill=(0, 0, 0, 60))
    d.ellipse((2, 0, 45, 42), fill=(120, 255, 90, 70))                      # brillo
    d.rounded_rectangle((6, 3, 41, 39), 6, fill=C("f4fff0"), outline=C("14501a"), width=2)
    tooth_shape(d, 9, 5, 3)


def facade(wall, sign_bg, sign_fg, sign, kind, brick=False, sub=None, tooth=False):
    """Edificio de 12x10 tiles visto de frente: cornisa, 3 plantas con balcones y local."""
    W_, H_ = 192, 160
    im = Image.new("RGBA", (W_, H_), wall)
    d = ImageDraw.Draw(im)
    d.font = ImageFont.truetype("C:/Windows/Fonts/tahomabd.ttf", 11)   # tiene Ñ y tildes
    d.fontmode = "1"                                                  # sin suavizado (pixel)
    if brick:
        for y in range(16, 96, 4):
            d.line((0, y, W_, y), fill=sh(wall, .86))
            for x in range((y // 4) % 2 * 4, W_, 9):
                d.line((x, y, x, y + 3), fill=sh(wall, .86))
    # tejado
    d.rectangle((0, 0, W_ - 1, 13), fill=TERRA, outline=OUT)
    for y in range(2, 12, 4):
        for x in range((y // 4) % 2 * 3, W_, 6):
            d.arc((x, y, x + 6, y + 6), 0, 180, fill=sh(TERRA, .72))
    d.rectangle((0, 14, W_ - 1, 17), fill=sh(wall, 1.18), outline=OUT)
    # plantas
    for f in range(3):
        y = 20 + f * 26
        for i in range(4):
            x = 9 + i * 46
            d.rectangle((x, y, x + 29, y + 20), fill=C("7a4a24"), outline=OUT)
            d.rectangle((x + 3, y + 3, x + 13, y + 20), fill=C("6a98c8"))
            d.rectangle((x + 16, y + 3, x + 26, y + 20), fill=C("5a86b4"))
            d.line((x + 4, y + 5, x + 9, y + 5), fill=C("cfe8ff"))
            d.rectangle((x - 3, y + 14, x + 32, y + 16), fill=WHITE, outline=C("a89c90"))
            for bx in range(x - 2, x + 32, 4):
                d.line((bx, y + 16, bx, y + 22), fill=WHITE)
            d.rectangle((x - 3, y + 22, x + 32, y + 24), fill=sh(wall, .7))
    # rotulo
    d.rectangle((2, 98, W_ - 3, 118), fill=sign_bg, outline=OUT, width=2)
    tw = d.textlength(sign)
    d.text(((W_ - tw) / 2 + (9 if tooth else 0), 102), sign, fill=sign_fg)
    if tooth:
        d.rounded_rectangle((int((W_ - tw) / 2) - 18, 99, int((W_ - tw) / 2) - 1, 117), 3, fill=WHITE)
        tooth_shape(d, int((W_ - tw) / 2) - 15, 102, 1)
    if sub:
        d.rectangle((20, 119, W_ - 21, 129), fill=C("e2483c"), outline=OUT)
        d.text(((W_ - d.textlength(sub)) / 2, 118), sub, fill=WHITE)
    top = 131 if sub else 121
    d.rectangle((0, top - 2, W_ - 1, 159), fill=sh(wall, .72))
    if kind == "shutter":
        d.rectangle((14, top, W_ - 15, 159), fill=C("6a6470"), outline=OUT)
        for y in range(top + 3, 159, 4):
            d.line((15, y, W_ - 16, y), fill=C("46424e"))
    else:
        # escaparate + puerta
        d.rectangle((10, top, 116, 156), fill=C("fff0c0"), outline=OUT, width=2)
        cols = (RED, YELLOW, BLUE, GREEN, C("f080b0"), C("c8884a"))
        r = random.Random(sum(map(ord, sign)))
        for y in range(top + 6, 152, 9):
            d.line((13, y + 6, 113, y + 6), fill=C("8a5a2a"))
            for x in range(15, 110, 8):
                c = r.choice(cols)
                if kind == "market":
                    d.rectangle((x, y, x + 4, y + 5), fill=c, outline=sh(c, .6))
                elif kind == "tooth":
                    continue
                else:
                    d.ellipse((x, y + 1, x + 6, y + 5), fill=r.choice((C("c8884a"), C("e0b070"), C("8a5a2a"))))
        if kind == "tooth":
            d.rectangle((14, top + 4, 112, 152), fill=C("a8e0f0"))
            tooth_shape(d, 52, top + 7, 2)
            d.text((20, top + 8), "DENTAL", fill=C("14501a"))
        d.rectangle((130, top, 176, 159), fill=C("3c3c4c"), outline=OUT, width=2)
        d.line((153, top, 153, 159), fill=C("8fb8d8"))
        d.ellipse((149, top + 18, 152, top + 21), fill=YELLOW)
    return im


add("av_elpino", facade(C("d8a860"), C("2f9a3a"), WHITE, "EL PIÑO", "tooth", tooth=True))
add("av_market", facade(C("8a5638"), C("c8302c"), WHITE, "MINIMARKET", "market", sub="SUPER MARKET"))
add("av_shoes", facade(C("e8c890"), C("3c5aa0"), WHITE, "CALZADOS BENIDORM", "shoes"))
add("av_movil", facade(C("c8744a"), C("f2c230"), C("2c2c2c"), "DON MÓVIL", "shutter", brick=True))
add("av_optica", facade(C("d8965c"), C("241e22"), C("f4e4b0"), "Óptica Vive", "shutter", brick=True))
add("av_souvenir", facade(C("f0d8a8"), C("e2483c"), WHITE, "SOUVENIRS · BAZAR", "market"))


@asset("av_endhouse", 12, 7)
def _(im, d):
    W_ = C("f4ead0")
    d.rectangle((6, 34, 185, 111), fill=W_, outline=OUT)
    d.polygon([(0, 36), (26, 4), (166, 4), (191, 36)], fill=TERRA, outline=OUT)
    for y in range(8, 34, 5):
        for x in range(30 - y // 2, 160 + y // 2, 7):
            d.arc((x, y, x + 7, y + 6), 0, 180, fill=sh(TERRA, .72))
    for x in (30, 66, 114, 150):
        d.rectangle((x, 44, x + 14, 66), fill=C("5a4030"), outline=OUT)
        d.line((x + 7, 45, x + 7, 65), fill=C("cfe8ff"))
        d.rectangle((x - 2, 66, x + 16, 68), fill=C("b8a890"))
    d.rectangle((42, 76, 150, 111), fill=C("2c2830"), outline=OUT, width=2)
    for x in range(60, 150, 18):
        d.line((x, 78, x, 110), fill=C("55505c"))
    d.rectangle((40, 72, 152, 77), fill=C("d8ceb4"), outline=OUT)


@asset("rack", 2, 2)
def _(im, d):
    d.ellipse((1, 27, 30, 31), fill=(0, 0, 0, 55))
    d.rectangle((2, 5, 3, 29), fill=C("8a8a90"))
    d.rectangle((28, 5, 29, 29), fill=C("8a8a90"))
    d.line((2, 6, 29, 6), fill=C("8a8a90"))
    for i, c in enumerate((RED, C("f0a030"), YELLOW, GREEN, BLUE, C("9060c0"), C("f080b0"), WHITE)):
        x = 4 + i * 3
        d.polygon([(x, 8), (x + 2, 8), (x + 3, 24), (x - 1, 24)], fill=c)


@asset("duck")
def _(im, d):
    d.ellipse((2, 12, 14, 15), fill=(0, 0, 0, 60))
    d.ellipse((3, 7, 13, 14), fill=C("4fb81c"), outline=C("1e4a0e"))
    d.ellipse((6, 2, 12, 9), fill=C("5fd028"), outline=C("1e4a0e"))
    d.point((10, 4), fill=C("141414"))
    d.polygon([(12, 5), (15, 6), (12, 7)], fill=C("f29a20"))
    d.line((4, 10, 8, 11), fill=C("2f7a14"))


@asset("leaves")
def _(im, d):
    for x, y in ((0, 11), (3, 13), (6, 12), (1, 14), (9, 14)):
        d.ellipse((x, y - 2, x + 4, y + 2), fill=C("3f8a3a"), outline=C("23501f"))


# =====================================================================
# EMPAQUETADO
# =====================================================================
def build(out_png, out_json):
    placed = {}
    x = y = shelf = 0
    for name, w, h, im, props in ASSETS:
        if x + w > COLS:
            x, y, shelf = 0, y + shelf, 0
        placed[name] = {"x": x, "y": y, "w": w, "h": h, "props": props}
        x += w
        shelf = max(shelf, h)
    rows = y + shelf
    sheet = Image.new("RGBA", (COLS * T, rows * T))
    for name, w, h, im, props in ASSETS:
        p = placed[name]
        sheet.paste(im, (p["x"] * T, p["y"] * T))
    sheet.save(out_png)
    json.dump({"cols": COLS, "rows": rows, "assets": placed}, open(out_json, "w"), indent=1)
    print("tiles:", out_png, sheet.size, len(ASSETS), "assets")


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
