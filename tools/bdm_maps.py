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
# edificios: sus filas altas (capa Front) tambien llevan pared para que no se pueda ir por detras
STRUCTURES = ("church", "intempo", "ticket_kiosk", "chiringuito", "kiosk_ice", "lifeguard", "souvenir",
              "av_elpino", "av_market", "av_shoes", "av_movil", "av_optica", "av_souvenir", "av_endhouse")
LAYERS = ["Back", "Back1", "Buildings", "Front", "AlwaysFront"]
WATER_NAMES = ("water0", "water1", "water_deep", "water_port")
ANIM = {"water0": "water1", "water1": "water0", "water_deep": "water_deep_b", "water_port": "water_port_b"}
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
        s.rng = random.Random(sum(map(ord, name)))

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
                if j < front and name in STRUCTURES:
                    s.solid(x + i, y + j)

    def solid(s, x, y):
        """Pared invisible si la casilla aun no bloquea."""
        if not s.L["Buildings"][y][x]:
            s.put("Buildings", x, y, "wall")

    def seal(s, x, y, w, h):
        for j in range(h):
            for i in range(w):
                s.solid(x + i, y + j)

    def sign(s, x, y, key, text):
        """Cartel con nombre: texto en Strings/StringsFromMaps, clave en el tile."""
        s.put("Buildings", x, y, "signpost")
        s.actions.append((x, y, "Buildings", key, text))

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
            lim = min(min(col) if col else limit, limit)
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
        m.solid(x + i, top)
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
        m.solid(x + i, ey - 1)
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
        m.put("Buildings", W - 1, y, "wall")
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
        m.stamp(18, shy + 6, "boat_blue")
        m.stamp(m.w // 2 - 10, shy + 8, "boat_red")
    return f


def sp_intempo(x):
    def f(m, base, sy, shy, reserve):
        # Intempo ocupa 8x18: base en base+0
        m.stamp(x, base - 19, "intempo", front=3)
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
    m.sign(12, base + 1, "Levante", "Playa de Levante")
    m.backdrop(base + 1)
    return m, (1, base + 9)


def make_poniente():
    towers = [(2, 6, 10, "tC"), (9, 6, 12, "tA"), (17, 5, 9, "tB"), (22, 5, 8, "tD"), (37, 7, 9, "tC"),
              (45, 6, 11, "tD"), (52, 6, 9, "tB"), (59, 6, 12, "tA"), (66, 5, 8, "tC")]
    m, base, sy, shy = beach_map("Poniente", 72, 19, ("poni_a", "poni_b"), towers,
                                 [sp_intempo(27), sp_lifeguard(10), sp_chiringuito(48),
                                  sp_ice(30), sp_volley(22), sp_sea(44)])
    # el borde de rocas va al oeste en Poniente
    for y in range(base, shy):
        m.set("Buildings", m.w - 1, y, 0)
        m.put("Buildings", 0, y, "wall")
    for y in list(range(base, base + 8)) + [base + 11]:
        m.put("Buildings", m.w - 1, y, "bollard")
    m.warp_edge([(m.w - 1, base + 8), (m.w - 1, base + 9), (m.w - 1, base + 10)], "Casco", 1, 24)
    m.sign(64, base + 1, "Poniente", "Playa de Poniente")
    m.backdrop(base + 1)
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
    m.sign(18, 35, "Balcon", "Balcón del Mediterráneo")
    m.backdrop(6)
    # nada por detras de las casas ni de la iglesia
    m.seal(0, 0, W, 12)
    # camino trasero que baja a la Av. Martinez Alejos
    for y in range(0, 17):
        for x in range(20, 24):
            m.put("Back", x, y, "stairs" if y < 12 else "plaza")
            for layer in ("Buildings", "Front"):
                m.set(layer, x, y, 0)
    for y in range(0, 12):
        m.put("Buildings", 19, y, "balustrade")
        m.put("Buildings", 24, y, "balustrade") if not m.get("Buildings", 24, y) or y < 7 else None
    m.sign(19, 12, "AvMartinez", "Av. Martínez Alejos")
    m.warp_edge([(x, 0) for x in range(20, 24)], "AvMartinez", 21, 51)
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
    for y in range(22, 33):
        m.put("Buildings", 21, y, "pier_side_l")
        m.put("Buildings", 26, y, "pier_side_r")
    for x in range(22, 26):
        m.put("Buildings", x, 33, "pier_face")
    for x in range(1, 47):
        if not 21 <= x <= 26:
            m.put("Buildings", x, 22, "quay_face")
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
    m.stamp(41, 24, "boat_red")
    # barco del Capitan G y el propio Capitan: clic para volver al Valle
    m.stamp(26, 26, "ferry", front=2)
    m.stamp(25, 28, "captain", front=1)
    # utileria del muelle
    for (x, y, n) in ((3, 16, "crates"), (4, 16, "crates"), (9, 17, "nets"), (17, 17, "crates"),
                      (30, 17, "nets"), (33, 17, "crates"), (41, 18, "anchor"), (42, 18, "crates")):
        m.put("Buildings", x, y, n)
    for x in (5, 11, 17, 30, 38, 43):
        m.put("Buildings", x, 20, "bollard")
    lamp(m, 20, 18)
    lamp(m, 28, 18)
    m.sign(24, 15, "Puerto", "Puerto")
    for y in range(6, 22):
        m.put("Buildings", 0, y, "rock0" if y % 2 else "rock1")
        m.put("Buildings", W - 1, y, "rock0" if y % 2 else "rock1")
    m.warp_edge([(x, 0) for x in range(22, 26)], "Casco", 27, 44)
    m.backdrop(0)
    # nada por detras de las casas del puerto
    m.seal(1, 6, 20, 3)
    m.seal(27, 6, 20, 3)
    m.seal(13, 9, 1, 4)
    return m, (23, 30)


# ------------------------------------------------------------------
# Av. Martinez Alejos: calle peatonal con comercios a ambos lados
# ------------------------------------------------------------------
def make_av():
    W, H = 44, 54
    m = M("AvMartinez", W, H)
    m.fill("Back", 0, 0, W, H, ["av_terra0", "av_terra1"])
    m.fill("Back", 17, 9, 10, H - 9, ["av_cobble0", "av_cobble1"])
    for y in range(9, H):
        m.put("Back", 16, y, "av_curb")
        m.put("Back", 27, y, "av_curb")
    for y in (21, 35, 49):
        m.fill("Back", 17, y, 10, 1, "av_curb")
    # fondo: la casa blanca de tejado rojo, entre arboles
    m.fill("Back", 0, 0, W, 9, "grass")
    m.stamp(16, 2, "av_endhouse", front=2)
    for x in (1, 4, 7, 10, 13, 28, 31, 34, 37, 40):
        for y in (0, 3, 6):
            if not m.occupied(x, y, 3, 3):
                m.stamp(x, y, "tree")
    m.seal(0, 0, W, 9)
    # comercios (izquierda y derecha)
    for gy, left, right in ((19, "av_elpino", "av_movil"), (33, "av_market", "av_optica"),
                            (47, "av_shoes", "av_souvenir")):
        m.stamp(3, gy - 9, left, front=2)
        m.stamp(29, gy - 9, right, front=2)
        # callejones junto a cada edificio cerrados con setos
        for y in range(gy - 9, gy + 1):
            for x in (1, 2):
                m.put("Buildings", x, y, "bush")
            for x in (41, 42):
                m.put("Buildings", x, y, "bush")
    # bordes del mapa
    for y in range(9, H):
        m.put("Buildings", 0, y, "bush")
        m.put("Buildings", W - 1, y, "bush")
    # mobiliario de la calle
    for y in (13, 27, 41):
        for x in (16, 27):
            lamp_y = y + 3
            for j in range(3):
                m.put("Front" if j < 2 else "Buildings", x, lamp_y - 2 + j, "lantern", 0, j)
    for x, y in ((15, 30), (28, 20), (28, 45), (15, 45)):
        m.put("Front", x, y - 1, "trash", 0, 0)
        m.put("Buildings", x, y, "trash", 0, 1)
    for y in (19, 24, 33, 38, 47, 51):
        m.put("Buildings", 16, y, "bollard")
        m.put("Buildings", 27, y, "bollard")
    for y in (22, 36, 50):
        m.put("Back1", 15, y, "drain")
        m.put("Back1", 28, y, "drain")
    # el diente verde de la clinica, bien visible en la acera
    m.stamp(13, 18, "green_tooth", front=2)
    for x in (13, 15):
        m.set("Front", x, 20, gid("green_tooth", x - 13, 2))
        m.set("Buildings", x, 20, 0)
    # ropa colgada en la puerta del minimarket y macetas
    m.stamp(12, 33, "rack", front=1)
    for x, y in ((3, 20), (10, 34), (30, 20), (40, 34), (3, 48), (40, 48)):
        m.put("Buildings", x, y, "pot")
    m.stamp(32, 49, "bench")
    m.stamp(8, 49, "bench")
    # easter egg: el patito verde escondido tras unas hojas, en un rincon
    m.put("Buildings", 1, 35, "duck")
    m.put("Front", 1, 35, "leaves")
    for y in (34, 36):
        m.put("Buildings", 1, y, "bush")
    m.actions.append((1, 35, "Buildings", "Pato", "¡Cuac! Un patito verde escondido... ¿no es igual que el de la gorra del Capitán G?"))
    m.sign(28, 51, "AvMartinez", "Av. Martínez Alejos")
    m.warp_edge([(x, H - 1) for x in range(17, 27)], "Casco", 21, 2)
    return m, (21, 51)


# ------------------------------------------------------------------
# colisiones con el mar e infeccion verde
# ------------------------------------------------------------------
def is_water(m, x, y):
    return m.L["Back"][y][x] in [gid(n) for n in WATER_NAMES]


def add_walls(m):
    """Pared invisible en el agua que toca suelo transitable."""
    walls = []
    for y in range(m.h):
        for x in range(m.w):
            if not is_water(m, x, y) or m.L["Buildings"][y][x]:
                continue
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if (0 <= nx < m.w and 0 <= ny < m.h and not is_water(m, nx, ny)
                            and not m.L["Buildings"][ny][nx] and (x, y) not in walls):
                        walls.append((x, y))
    for x, y in walls:
        m.put("Buildings", x, y, "wall")


def infect(m):
    r = random.Random(sum(map(ord, m.name)))
    wall_like = {gid(n) for n in ("far0", "far1", "rock0", "rock1", "rock_top")}

    def ground_free(x, y):
        return (0 <= x < m.w and 0 <= y < m.h and not is_water(m, x, y) and not m.L["Buildings"][y][x]
                and not m.L["Front"][y][x] and not m.L["Back1"][y][x])

    for y in range(m.h):
        for x in range(m.w):
            edge = x < 5 or x >= m.w - 5 or y < 3
            b = m.L["Buildings"][y][x]
            if ground_free(x, y):
                near = any(0 <= x + i < m.w and 0 <= y + j < m.h and m.L["Buildings"][y + j][x + i] in wall_like
                           for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2))
                p = 0.14 if edge else 0.07 if near else 0.004
                if r.random() < p:
                    m.put("Back1", x, y, f"goo{r.randint(0, 3)}")
                    nx, ny = x + r.choice((-1, 1)), y + r.choice((0, 1))
                    if r.random() < .5 and ground_free(nx, ny):
                        m.put("Back1", nx, ny, f"goo{r.randint(0, 3)}")
            elif b and b != gid("wall") and not m.L["Front"][y][x]:
                p = 0.16 if edge else 0.025 if b in wall_like else 0.0
                if r.random() < p:
                    m.put("Front", x, y, f"vine{r.randint(0, 2)}")


# ------------------------------------------------------------------
# travesia (escena de carga del viaje)
# ------------------------------------------------------------------
def make_travesia(name, to_benidorm):
    W, H = 44, 28
    m = M(name, W, H)
    r = m.rng
    for y in range(9):
        for x in range(W):
            m.put("Back", x, y, "sky_cloud" if y < 5 and r.random() < .06 else "sky")
    for y in range(9, H):
        for x in range(W):
            m.put("Back", x, y, ("water0", "water1")[r.randint(0, 1)] if y < 12 else "water_deep")
    if to_benidorm:
        x = 24
        while x < W - 2:
            w, h = r.randint(2, 3), r.randint(2, 5)
            st = r.choice(("tA", "tB", "tC", "tD"))
            for i in range(w):
                for j in range(h):
                    part = "roofM" if j == 0 else "bodyM" if j % 2 else "bodyM2"
                    m.put("Back1", x + i, 9 - h + j, f"{st}_{part}")
            x += w + r.randint(0, 1)
        m.stamp(5, 7, "island", layer="Back1")
    else:
        for x in range(W):
            h = 2 + int(1.6 * (1 + __import__("math").sin(x / 4.0)))
            for j in range(h):
                m.put("Back1", x, 8 - j, "rock_top" if j == h - 1 else "grass")
    m.stamp(13, 2, "banner_ida" if to_benidorm else "banner_vuelta", layer="Front")
    # balsa de seguridad: solo se usa si la escena no llegara a reproducirse
    m.fill("Back", 1, H - 4, 3, 3, "planks_h")
    for y in range(H):
        for x in range(W):
            if not (1 <= x <= 3 and H - 4 <= y <= H - 2):
                m.put("Buildings", x, y, "wall")
    if to_benidorm:
        m.warp_edge([(1, H - 3), (1, H - 2)], "Puerto", 23, 30)
    return m, (2, H - 3)


# ------------------------------------------------------------------
# salida
# ------------------------------------------------------------------
def tileset_xml():
    n_tiles = COLS * TILES["rows"]
    s = (f'<tileset firstgid="1" name="z_Benidorm_tiles" tilewidth="16" tileheight="16" '
         f'tilecount="{n_tiles}" columns="{COLS}"><image source="z_Benidorm_tiles.png" '
         f'width="{COLS * 16}" height="{TILES["rows"] * 16}"/>')
    for name, a in AS.items():
        if a["props"] or name in ANIM:
            for j in range(a["h"]):
                for i in range(a["w"]):
                    tid = (a["y"] + j) * COLS + a["x"] + i
                    s += f'<tile id="{tid}">'
                    if a["props"]:
                        s += "<properties>"
                        for k, v in a["props"].items():
                            s += f'<property name="{k}" value="{v}"/>'
                        s += "</properties>"
                    if name in ANIM:
                        other = gid(ANIM[name]) - 1
                        s += f'<animation><frame tileid="{tid}" duration="500"/><frame tileid="{other}" duration="500"/></animation>'
                    s += "</tile>"
    return s + "</tileset>"


def write_tmx(m):
    warps = " ".join(f"{x} {y} {d} {tx} {ty}" for x, y, d, tx, ty in m.warps)
    props = [("Outdoors", "T"), ("Music", m.music), ("MusicIgnoreInRain", "T")]
    if warps:
        props.append(("Warp", warps))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<map version="1.10" tiledversion="1.10.2" orientation="orthogonal" renderorder="right-down" '
           f'width="{m.w}" height="{m.h}" tilewidth="16" tileheight="16" infinite="0" nextlayerid="6" nextobjectid="1">',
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
    for fn in (make_levante, make_poniente, make_casco, make_puerto, make_av,
               lambda: make_travesia("Travesia_Ida", True), lambda: make_travesia("Travesia_Vuelta", False)):
        m, arrive = fn()
        if not m.name.startswith("Travesia"):
            add_walls(m)
            infect(m)
        maps[m.name] = (m, arrive)
        write_tmx(m)
        preview(m)
        print(m.name, m.w, m.h, "warps", len(m.warps))
    meta = {n: {"w": m.w, "h": m.h, "arrive": list(a),
                "actions": [list(x) for x in m.actions]} for n, (m, a) in maps.items()}
    json.dump(meta, open(os.path.join(HERE, "maps_meta.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
