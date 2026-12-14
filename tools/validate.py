"""Comprueba los mapas: sin agua alcanzable, warps y carteles accesibles."""
import json, os, re, xml.dom.minidom as X
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, "..", "assets", "Benidorm"))
meta = json.load(open(os.path.join(HERE, "maps_meta.json"), encoding="utf8"))
errors = 0
# llegadas desde otros mapas y accion del barco
extra = {"Levante": [(1, 22)], "Poniente": [(70, 28)], "Casco": [(54, 24), (1, 24), (27, 44), (21, 2)], "AvMartinez": [(21, 51)],
         "Puerto": [(23, 6), (23, 30)]}
for n, info in meta.items():
    s = open(n + ".tmx", encoding="utf8").read()
    X.parseString(s.encode())
    L = {a: [[int(v) for v in r.rstrip(",").split(",")] for r in d.strip().split("\n")]
         for a, d in re.findall(r'name="(\w+)" width="\d+" height="\d+"><data encoding="csv">(.*?)</data>', s, re.S)}
    H, W = len(L["Back"]), len(L["Back"][0])
    water = {int(m) + 1 for m in re.findall(r'<tile id="(\d+)"><properties><property name="Water"', s)}
    actions = {int(m) + 1 for m in re.findall(r'<tile id="(\d+)"><properties><property name="Action"', s)}
    free = lambda x, y: 0 <= x < W and 0 <= y < H and not L["Buildings"][y][x]
    start = tuple(info["arrive"])
    seen, todo = set(), [start]
    while todo:
        x, y = todo.pop()
        if (x, y) in seen or not free(x, y):
            continue
        seen.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    near = lambda x, y: any(p in seen for p in ((x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    wet = [p for p in seen if L["Back"][p[1]][p[0]] in water]
    w = re.search(r'name="Warp" value="([^"]*)"', s)
    toks = w.group(1).split() if w else []
    bad_warps = [(int(toks[i]), int(toks[i + 1])) for i in range(0, len(toks), 5)
                 if (int(toks[i]), int(toks[i + 1])) not in seen]
    bad_arr = [p for p in extra.get(n, []) if p not in seen]
    bad_sign = [(a[0], a[1]) for a in info["actions"] if not near(a[0], a[1])]
    boat = [(x, y) for y in range(H) for x in range(W) if L["Buildings"][y][x] in actions and near(x, y)]
    print(f"{n}: alcanzables={len(seen)} agua={len(wet)} warps_malos={bad_warps} llegadas_malas={bad_arr} "
          f"carteles_malos={bad_sign} casillas_barco={len(boat)}")
    # vista de depuracion: casillas transitables en magenta
    from PIL import Image, ImageDraw
    img = Image.open(os.path.join(HERE, "..", "previews", n + ".png")).convert("RGBA")
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(over)
    for x, y in seen:
        dr.rectangle((x * 16 + 3, y * 16 + 3, x * 16 + 12, y * 16 + 12), fill=(255, 0, 255, 120))
    dbg = os.environ.get("BDM_DEBUG")
    if dbg:
        Image.alpha_composite(img, over).convert("RGB").save(os.path.join(dbg, n + "_walk.png"))
    errors += bool(wet or bad_warps or bad_arr or bad_sign or (n == "Puerto" and not boat))
print("ERRORES:", errors)
