"""Genera los 4 mapas de Benidorm (TMX) + vista previa + maps.json para Content Patcher.

Uso (desde tools/):  python bdm_art.py ../assets/Benidorm/z_Benidorm_tiles.png tiles.json
                     python bdm_maps.py
"""
import json
import os
import random

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, "..", "assets", "Benidorm")
PREV = os.path.join(HERE, "..", "previews")
TILES = json.load(open(os.path.join(HERE, "tiles.json")))
COLS = TILES["cols"]
AS = TILES["assets"]
LOC = "Benidorm.Isla_"
LAYERS = ["Back", "Buildings", "Front", "AlwaysFront"]
SHEET = Image.open(os.path.join(OUTDIR, "z_Benidorm_tiles.png")).convert("RGBA")


def gid(name, dx=0, dy=0):
    a = AS[name]
    return 1 + (a["y"] + dy) * COLS + a["x"] + dx


class M:
    def __init__(s, name, w, h, music="ocean"):
        s.name, s.w, s.h, s.music = name, w, h, music
        s.L = {n: [[0] * w for _ in range(h)] for n in LAYERS}
        s.warps = []       # (x, y, destino, tx, ty)
        s.actions = []     # (x, y, layer, texto)
        s.rng = random.Random(hash(name) % 100000)

    def set(s, layer, x, y, g):
        if 0 <= x < s.w and 0 <= y < s.h:
            s.L[layer][y][x] = g
        else:
            raise ValueError(f"{s.name}: fuera del mapa {x},{y}")

    def get(s, layer, x, y):
        return s.L[layer][y][x]

    def put(s, layer, x, y, name, dx=0, dy=0):
        s.set(layer, x, y, gid(name, dx, dy))

    def fill(s, layer, x, y, w, h, names):
        if isinstance(names, str):
            names = [names]
        for j in range(h):
            for i in range(w):
                s.put(layer, x + i, y + j, s.rng.choice(names))

    def stamp(s, x, y, name, front=0, layer="Buildings"):
        a = AS[name]
        for j in range(a["h"]):
            for i in range(a["w"]):
                s.put("Front" if j < front else layer, x + i, y + j, name, i, j)

    def sand(s, x, y, w, h):
        for j in range(h):
            for i in range(w):
                r = s.rng.random()
                n = "sand_shell" if r < .02 else "sand_rock" if r < .04 else f"sand{s.rng.randint(0, 3)}"
                s.put("Back", x + i, y + j, n)

    def occupied(s, x, y, w, h):
        return any(s.L["Buildings"][y + j][x + i] or s.L["Front"][y + j][x + i]
                   for j in range(h) for i in range(w))

    def backdrop(s, limit):
        """Rellena con skyline las celdas vacias de Buildings encima de la 1a celda ocupada."""
        for x in range(s.w):
            col = [y for y in range(s.h) if s.L["Buildings"][y][x] or s.L["Front"][y][x]]
            lim = min(min(col) if col else 0, limit)
            for y in range(lim):
                s.put("Buildings", x, y, "far0" if (x + y) % 3 else "far1")

    def warp_edge(s, tiles, dest, tx, ty):
        for (x, y) in tiles:
            s.warps.append((x, y, LOC + dest, tx, ty))


# ------------------------------------------------------------------
# constructores de edificios
# ------------------------------------------------------------------
def tower(m, x, gy, w, floors, style, door=None):
    top = gy - floors - 1
    door = x + w // 2 if door is None else door
    for i in range(w):
        part = "L" if i == 0 else "R" if i == w - 1 else "M"
        m.put("Front", x + i, top, f"{style}_roof{part}")
        for j in range(1, floors + 1):
            b = {"L": "bodyL", "R": "bodyR", "M": "bodyM" if (i + j) % 2 else "bodyM2"}[part]
            m.put("Buildings", x + i, top + j, f"{style}_{b}")
        g = "gndD" if x + i == door else {"L": "gndL", "R": "gndR", "M": "gndM"}[part]
        m.put("Buildings", x + i, gy, f"{style}_{g}")


def house(m, x, gy, w, floors, style, door=None):
    door = x + w // 2 if door is None else door
    ey = gy - floors
    for i in range(w):
        part = "L" if i == 0 else "R" if i == w - 1 else "M"
        m.put("Front", x + i, ey - 1, "roofscape")
        m.put("Buildings", x + i, ey, f"eave{part}")
        for j in range(1, floors + 1):
            yy = ey + j
            if part in ("L", "R"):
                n = f"{style}_wall{part}"
            elif yy == gy and x + i == door:
                n = f"{style}_wallD"
            elif yy == gy:
                n = f"{style}_wallW"
            else:
                n = f"{style}_wallB" if (j == 1 and i % 2 == 1) else f"{style}_wallW" if i % 2 else f"{style}_wallM"
            m.put("Buildings", x + i, yy, n)


def umbrella(m, x, y, color, rng):
    m.stamp(x, y, f"umb_{color}", front=2)
    m.put("Buildings", x + 1, y + 2, "umb_pole")
    m.put("Buildings", x, y + 2, "lounger_red")
    m.put("Buildings", x + 2, y + 2, "lounger_blue")
    m.put("Front", x + 1, y + 3, rng.choice(["towel_a", "towel_b"]))


def palm(m, x, y):
    """y = fila de la base (Buildings)."""
    m.stamp(x - 1, y - 3, "palm_crown", front=2)
    m.put("Front", x, y - 1, "palm_trunk", 0, 0)
    m.put("Buildings", x, y, "palm_trunk", 0, 1)


def lamp(m, x, y):
    for j in range(3):
        m.put("Front" if j < 2 else "Buildings", x, y - 2 + j, "lamp", 0, j)


# ------------------------------------------------------------------
# mapa de playa generico (Levante / Poniente)
# ------------------------------------------------------------------
def beach_map(name, W, base, wave, towers, special):
    sand_y0 = base + 12
    shore_y = sand_y0 + 13
    H = shore_y + 12
    m = M(name, W, H)
    # ---- Back ----
    m.fill("Back", 0, 0, W, base, ["far0", "far1"])
    m.fill("Back", 0, base, W, 2, "pave0")
    m.fill("Back", 0, base + 1, W, 1, ["pave0", "pave1"])
    m.fill("Back", 0, base + 2, W, 1, "curb_n")
    m.fill("Back", 0, base + 3, W, 1, "road")
    m.fill("Back", 0, base + 4, W, 1, "road_line")
    m.fill("Back", 0, base + 5, W, 1, "road")
    m.fill("Back", 0, base + 6, W, 1, "curb_s")
    m.fill("Back", 0, base + 7, W, 1, "pave0")
    for x in range(W):
        m.put("Back", x, base + 8, wave[0] if True else "")
        m.put("Back", x, base + 9, wave[1])
        m.put("Back", x, base + 10, wave[0])
    m.fill("Back", 0, base + 11, W, 1, ["pave0", "pave1"])
    m.sand(0, sand_y0, W, shore_y - sand_y0)
    for x in range(W):
        m.put("Back", x, shore_y, "shore0" if (x // 2) % 2 else "shore1")
        for y in range(shore_y + 1, H):
            n = ("water0", "water1")[(x + y) % 2] if y < shore_y + 4 else "water_deep"
            m.put("Back", x, y, n)
    # pasos de cebra
    for zx in (W // 3, 2 * W // 3):
        for j in range(3):
            for i in range(2):
                m.put("Back", zx + i, base + 3 + j, "road_zebra")
    # escaleras a la arena
    for sx in range(6, W - 6, 18):
        for i in range(3):
            m.put("Back", sx + i, base + 11, "beach_steps")
    # ---- rascacielos ----
    for (x, w, fl, st) in towers:
        tower(m, x, base, w, fl, st)
    # ---- calle: farolas, bolardos de borde ----
    for x in range(0, W):
        if x % 6 == 2:
            m.put("Buildings", x, base + 1, "pot") if x % 12 == 2 else None
    # ---- paseo: palmeras / farolas / bancos ----
    for x in range(5, W - 3, 10):
        palm(m, x, base + 9)
    for x in range(10, W - 3, 10):
        lamp(m, x, base + 9)
    for x in range(8, W - 6, 14):
        m.stamp(x, base + 11, "bench")
    # ---- playa ----
    res = []

    def reserve(x, y, w, h):
        res.append((x - 1, y - 1, w + 2, h + 2))

    def free(x, y, w, h):
        return all(x + w <= rx or rx + rw <= x or y + h <= ry or ry + rh <= y for (rx, ry, rw, rh) in res)

    for fn in special:
        fn(m, base, sand_y0, shore_y, reserve)
    colors = ["red", "blue", "yellow", "green"]
    k = 0
    for ry in (sand_y0 + 2, sand_y0 + 8):
        x = 4 + m.rng.randint(0, 3)
        while x + 3 < W - 4:
            if free(x, ry, 3, 4) and ry + 4 < shore_y - 1:
                umbrella(m, x, ry, colors[k % 4], m.rng)
                reserve(x, ry, 3, 4)
                k += 1
            x += 8 + m.rng.randint(0, 3)
    # toallas sueltas
    for _ in range(14):
        x, y = m.rng.randint(3, W - 5), m.rng.randint(sand_y0 + 1, shore_y - 3)
        if free(x, y, 1, 1) and not m.occupied(x, y, 1, 1):
            m.put("Front", x, y, m.rng.choice(["towel_a", "towel_b"]))
    # ---- bordes ----
    for y in range(base, shore_y):
        m.put("Buildings", W - 1, y, "rock0" if y % 2 else "rock1")
    return m, base, sand_y0, shore_y


def sp_lifeguard(x):
    def f(m, base, sy, shy, reserve):
        m.stamp(x, sy + 3, "lifeguard", front=1)
        reserve(x, sy + 3, 3, 3)
    return f


def sp_chiringuito(x):
    def f(m, base, sy, shy, reserve):
        m.stamp(x, sy + 2, "chiringuito", front=1)
        reserve(x, sy + 2, 4, 3)
        m.stamp(x + 4, sy + 4, "shower", front=1)
    return f


def sp_ice(x):
    def f(m, base, sy, shy, reserve):
        m.stamp(x, sy + 2, "kiosk_ice", front=1)
        reserve(x, sy + 2, 2, 2)
    return f


def sp_volley(x):
    def f(m, base, sy, shy, reserve):
        m.stamp(x, sy + 7, "volley")
        reserve(x, sy + 7, 4, 2)
    return f


def sp_sea(m_island_x):
    def f(m, base, sy, shy, reserve):
        m.stamp(m_island_x, shy + 3, "island")
        for j in range(9):
            m.put("Buildings", m.w - 7, shy + j, "jetty0" if j % 2 else "jetty1")
            m.put("Buildings", m.w - 6, shy + j, "jetty1" if j % 2 else "jetty0")
        m.put("Buildings", m.w - 7, shy + 9, "rock_water")
        m.put("Buildings", m.w - 6, shy + 9, "rock_water")
        m.stamp(18, shy + 6, "boat_blue")
        m.stamp(m.w // 2 - 10, shy + 8, "boat_red")
    return f


def sp_intempo(x):
    def f(m, base, sy, shy, reserve):
        # Intempo ocupa 8x18: base en base+0
        m.stamp(x, base - 17, "intempo", front=3)
    return f


def sp_sign(x):
    def f(m, base, sy, shy, reserve):
        m.stamp(x, base + 1, "benidorm_sign")
    return f


def make_levante():
    towers = [(2, 6, 9, "tA"), (9, 5, 7, "tB"), (15, 7, 10, "tC"), (23, 6, 8, "tD"),
              (30, 7, 11, "tA"), (38, 5, 9, "tB"), (44, 7, 7, "tC"), (52, 6, 10, "tD"),
              (59, 7, 8, "tA"), (67, 6, 10, "tB"), (74, 4, 6, "tC")]
    m, base, sy, shy = beach_map("Levante", 80, 14, ("wave_a", "wave_b"), towers,
                                 [sp_lifeguard(60), sp_chiringuito(26), sp_ice(44),
                                  sp_volley(36), sp_sign(3), sp_sea(54)])
    # salida oeste -> Casco
    for x in range(1):
        pass
    for y in list(range(base, base + 8)) + [base + 11]:
        m.put("Buildings", 0, y, "bollard")
    m.warp_edge([(0, base + 8), (0, base + 9), (0, base + 10)], "Casco", 54, 24)
    m.actions.append((12, base + 1, "Buildings", 'Message "Playa de Levante: 2 km de arena dorada. ¡No olvides la crema solar!"'))
    m.put("Buildings", 12, base + 1, "signpost")
    m.backdrop(base)
    return m, (1, base + 9)


def make_poniente():
    towers = [(2, 6, 10, "tC"), (9, 6, 12, "tA"), (17, 5, 9, "tB"), (22, 5, 8, "tD"), (37, 7, 9, "tC"),
              (45, 6, 11, "tD"), (52, 6, 9, "tB"), (59, 6, 12, "tA"), (66, 5, 8, "tC")]
    m, base, sy, shy = beach_map("Poniente", 72, 19, ("poni_a", "poni_b"), towers,
                                 [sp_intempo(28), sp_lifeguard(10), sp_chiringuito(48),
                                  sp_ice(30), sp_volley(22), sp_sea(44)])
    # el borde de rocas va al oeste en Poniente
    for y in range(base, shy):
        m.set("Buildings", m.w - 1, y, 0)
        m.put("Buildings", 0, y, "rock0" if y % 2 else "rock1")
    for y in list(range(base, base + 8)) + [base + 11]:
        m.put("Buildings", m.w - 1, y, "bollard")
    m.warp_edge([(m.w - 1, base + 8), (m.w - 1, base + 9), (m.w - 1, base + 10)], "Casco", 1, 24)
    m.put("Buildings", 8 + 56, base + 1, "signpost")
    m.actions.append((64, base + 1, "Buildings", 'Message "Playa de Poniente: tranquila, con vistas al Intempo y a la Sierra Helada."'))
    m.backdrop(base)
    return m, (m.w - 2, base + 9)


# ------------------------------------------------------------------
# Casco antiguo
# ------------------------------------------------------------------
def make_casco():
    W, H = 56, 46
    m = M("Casco", W, H)
    m.fill("Back", 0, 0, W, H, "cobble")
    m.fill("Back", 14, 17, 29, 11, "plaza")
    m.fill("Back", 8, 32, 40, 9, "plaza")
    # fila 1 de casas
    house(m, 2, 11, 9, 4, "hA")
    house(m, 12, 11, 7, 3, "hB")
    house(m, 36, 11, 8, 4, "hC")
    house(m, 45, 11, 9, 3, "hA")
    # iglesia
    m.stamp(24, 7, "church", front=3)
    # fila 2
    house(m, 2, 19, 11, 3, "hC")
    house(m, 44, 19, 10, 3, "hB")
    # fila 3
    house(m, 2, 31, 8, 3, "hA")
    house(m, 46, 31, 8, 3, "hC")
    # plaza
    m.stamp(26, 21, "fountain")
    for (x, y) in ((16, 24), (38, 24)):
        m.stamp(x, y, "bench")
    for x in (15, 22, 33, 41):
        m.put("Buildings", x, 18, "pot")
    for x in (18, 36):
        lamp(m, x, 22)
    m.stamp(15, 19, "souvenir", front=1)
    m.stamp(37, 19, "kiosk_ice", front=1)
    m.put("Buildings", 14, 26, "bush")
    m.put("Buildings", 41, 26, "bush")
    # balcon del mediterraneo
    m.stamp(24, 33, "benidorm_sign")
    for x in range(8, 48):
        if not (26 <= x <= 29):
            m.put("Buildings", x, 40, "balustrade")
    m.stamp(12, 38, "cannon")
    m.stamp(34, 38, "cannon")
    for x in (14, 20, 38, 44):
        lamp(m, x, 37)
    m.stamp(18, 37, "bench")
    m.stamp(40, 37, "bench")
    m.put("Buildings", 8, 39, "anchor")
    m.put("Buildings", 47, 39, "anchor")
    # mar y acantilado
    m.fill("Back", 0, 41, W, 5, ["water0", "water1"])
    m.fill("Back", 0, 41, 8, 5, "rock0")
    m.fill("Back", 48, 41, 8, 5, "rock0")
    for y in range(41, 46):
        for x in list(range(0, 10)) + list(range(46, W)):
            m.put("Buildings", x, y, "rock0" if (x + y) % 2 else "rock1")
        for x in (24, 25, 30, 31):
            m.put("Buildings", x, y, "rock0" if y % 2 else "rock1")
        for x in range(26, 30):
            m.put("Back", x, y, "stairs")
    m.fill("Back", 0, 32, 8, 9, "rock0")
    m.fill("Back", 48, 32, 8, 9, "rock0")
    for y in range(32, 41):
        for x in list(range(0, 8)) + list(range(48, W)):
            m.put("Buildings", x, y, "rock_top" if y == 32 else ("rock0" if (x + y) % 2 else "rock1"))
    # salidas laterales
    for y in range(20, 30):
        for x in (0, W - 1):
            pass
    for y in range(12, 31):
        for x in (0, W - 1):
            if not (22 <= y <= 24):
                m.put("Buildings", x, y, "bollard")
    m.warp_edge([(W - 1, 22), (W - 1, 23), (W - 1, 24)], "Levante", 1, 22)
    m.warp_edge([(0, 22), (0, 23), (0, 24)], "Poniente", 70, 28)
    m.warp_edge([(x, 45) for x in range(26, 30)], "Puerto", 23, 6)
    m.put("Buildings", 20, 36, "signpost")
    m.actions.append((20, 36, "Buildings", 'Message "Balcón del Mediterráneo. Bajando por la escalera se llega al puerto."'))
    m.backdrop(6)
    return m, (27, 36)


# ------------------------------------------------------------------
# Puerto
# ------------------------------------------------------------------
def make_puerto():
    W, H = 48, 36
    m = M("Puerto", W, H)
    m.fill("Back", 0, 0, W, H, "water_port")
    m.fill("Back", 1, 6, 46, 15, "quay")
    m.fill("Back", 1, 21, 46, 1, "quay_edge")
    m.fill("Back", 0, 0, W, 6, "rock0")
    for x in range(22, 26):
        for y in range(0, 6):
            m.put("Back", x, y, "stairs")
    for y in range(0, 6):
        for x in range(W):
            if not (22 <= x <= 25):
                m.put("Buildings", x, y, "rock_top" if y == 5 else ("rock0" if (x + y) % 2 else "rock1"))
    # muelle de madera
    m.fill("Back", 22, 22, 4, 11, "planks_v")
    for y in range(22, 33):
        for x in (21, 26):
            pass
    for y in (22, 30):
        m.put("Buildings", 21, y, "bollard")
        m.put("Buildings", 26, y, "bollard")
    # edificios
    house(m, 2, 12, 11, 3, "hA", door=7)
    m.stamp(5, 8, "lonja_sign")
    house(m, 14, 12, 7, 3, "hC")
    house(m, 27, 12, 9, 3, "hB")
    m.stamp(37, 8, "ticket_kiosk", front=1)
    m.stamp(44, 14, "lighthouse")
    # barcos
    m.stamp(6, 24, "boat_blue")
    m.stamp(12, 28, "boat_red")
    m.stamp(30, 25, "boat_red")
    m.stamp(36, 29, "boat_blue")
    # utileria del muelle
    for (x, y, n) in ((3, 16, "crates"), (4, 16, "crates"), (9, 17, "nets"), (17, 17, "crates"),
                      (30, 17, "nets"), (33, 17, "crates"), (41, 18, "anchor"), (42, 18, "crates")):
        m.put("Buildings", x, y, n)
    for x in (5, 11, 17, 30, 38, 43):
        m.put("Buildings", x, 20, "bollard")
    lamp(m, 20, 18)
    lamp(m, 28, 18)
    m.put("Buildings", 24, 15, "signpost")
    m.actions.append((24, 15, "Buildings", 'Message "Puerto de Benidorm. Salidas a la Isla cada día. Mira el tablón de la lonja."'))
    for y in range(6, 22):
        m.put("Buildings", 0, y, "rock0" if y % 2 else "rock1")
        m.put("Buildings", W - 1, y, "rock0" if y % 2 else "rock1")
    m.warp_edge([(x, 0) for x in range(22, 26)], "Casco", 27, 44)
    m.backdrop(0)
    return m, (23, 29)


# ------------------------------------------------------------------
# salida
# ------------------------------------------------------------------
def tileset_xml():
    n_tiles = COLS * TILES["rows"]
    s = (f'<tileset firstgid="1" name="z_Benidorm_tiles" tilewidth="16" tileheight="16" '
         f'tilecount="{n_tiles}" columns="{COLS}"><image source="z_Benidorm_tiles.png" '
         f'width="{COLS * 16}" height="{TILES["rows"] * 16}"/>')
    for name, a in AS.items():
        if a["props"]:
            for j in range(a["h"]):
                for i in range(a["w"]):
                    tid = (a["y"] + j) * COLS + a["x"] + i
                    s += f'<tile id="{tid}"><properties>'
                    for k, v in a["props"].items():
                        s += f'<property name="{k}" value="{v}"/>'
                    s += "</properties></tile>"
    return s + "</tileset>"


def write_tmx(m):
    warps = " ".join(f"{x} {y} {d} {tx} {ty}" for x, y, d, tx, ty in m.warps)
    props = [("Outdoors", "T"), ("Music", m.music), ("MusicIgnoreInRain", "T")]
    if warps:
        props.append(("Warp", warps))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<map version="1.10" tiledversion="1.10.2" orientation="orthogonal" renderorder="right-down" '
           f'width="{m.w}" height="{m.h}" tilewidth="16" tileheight="16" infinite="0" nextlayerid="5" nextobjectid="1">',
           "<properties>" + "".join(f'<property name="{k}" value="{v}"/>' for k, v in props) + "</properties>",
           tileset_xml()]
    for i, n in enumerate(LAYERS, 1):
        out.append(f'<layer id="{i}" name="{n}" width="{m.w}" height="{m.h}"><data encoding="csv">')
        out.append(",\n".join(",".join(map(str, r)) for r in m.L[n]))
        out.append("</data></layer>")
    out.append("</map>")
    open(os.path.join(OUTDIR, f"{m.name}.tmx"), "w", encoding="utf8", newline="\n").write("\n".join(out))


def preview(m):
    os.makedirs(PREV, exist_ok=True)
    img = Image.new("RGBA", (m.w * 16, m.h * 16), (0, 0, 0, 255))
    for n in LAYERS:
        for y in range(m.h):
            for x in range(m.w):
                g = m.L[n][y][x]
                if g:
                    t = g - 1
                    sx, sy = (t % COLS) * 16, (t // COLS) * 16
                    img.alpha_composite(SHEET.crop((sx, sy, sx + 16, sy + 16)), (x * 16, y * 16))
    img.convert("RGB").save(os.path.join(PREV, f"{m.name}.png"))


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    maps = {}
    for fn in (make_levante, make_poniente, make_casco, make_puerto):
        m, arrive = fn()
        maps[m.name] = (m, arrive)
        write_tmx(m)
        preview(m)
        print(m.name, m.w, m.h, "warps", len(m.warps))
    meta = {n: {"w": m.w, "h": m.h, "arrive": list(a),
                "actions": [list(x) for x in m.actions]} for n, (m, a) in maps.items()}
    json.dump(meta, open(os.path.join(HERE, "maps_meta.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
