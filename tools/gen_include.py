"""Crea assets/Benidorm/maps.json (Load + Data/Locations + carteles + warps de vuelta)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
meta = json.load(open(os.path.join(HERE, "maps_meta.json"), encoding="utf8"))
NAMES = {"Puerto": "Puerto de Benidorm", "Casco": "Casco Antiguo de Benidorm",
         "Levante": "Playa de Levante", "Poniente": "Playa de Poniente"}
FISH = {
    "Levante": [("Anchoa", "(O)129", .3), ("Sardina", "(O)131", .3), ("Pargo", "(O)150", .2)],
    "Poniente": [("Anchoa", "(O)129", .3), ("Sardina", "(O)131", .3), ("Pargo", "(O)150", .2)],
    "Puerto": [("Sardina", "(O)131", .35), ("Pulpo", "(O)149", .15), ("Anchoa", "(O)129", .25)],
    "Casco": [],
}
ch = []
for n, m in meta.items():
    ch.append({"LogName": f"Mapa {n}", "Action": "Load", "Target": f"Maps/{{{{ModId}}}}_{n}",
               "FromFile": f"assets/Benidorm/{n}.tmx"})
    e = {"DisplayName": NAMES[n], "DefaultArrivalTile": {"X": m["arrive"][0], "Y": m["arrive"][1]},
         "CreateOnLoad": {"MapPath": f"Maps/{{{{ModId}}}}_{n}", "AlwaysActive": False}}
    if FISH[n]:
        e["Fish"] = [{"Id": i, "ItemId": it, "Chance": c} for i, it, c in FISH[n]]
    ch.append({"LogName": f"Localizacion {n}", "Action": "EditData", "Target": "Data/Locations",
               "Entries": {f"{{{{ModId}}}}_{n}": e}})
    if m["actions"]:
        ch.append({"LogName": f"Carteles {n}", "Action": "EditMap", "Target": f"Maps/{{{{ModId}}}}_{n}",
                   "MapTiles": [{"Position": {"X": x, "Y": y}, "Layer": l, "SetProperties": {"Action": t}}
                                for x, y, l, t in m["actions"]]})
ch.append({"LogName": "Puerto - vuelta a la playa del Valle", "Action": "EditMap",
           "Target": "Maps/{{ModId}}_Puerto",
           "AddWarps": [f"{x} 32 Beach {{{{Query: {{{{PierX}}}} + 4}}}} {{{{Query: {{{{PierY}}}} + 6}}}}" for x in range(22, 26)]})
json.dump({"Changes": ch}, open(os.path.join(HERE, "..", "assets", "Benidorm", "maps.json"), "w", encoding="utf8"),
          indent=2, ensure_ascii=False)
print("ok", len(ch))
