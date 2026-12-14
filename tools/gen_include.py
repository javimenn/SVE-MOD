"""Crea assets/Benidorm/maps.json (Load + Data/Locations + carteles + warps de vuelta)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
meta = json.load(open(os.path.join(HERE, "maps_meta.json"), encoding="utf8"))
NAMES = {"Puerto": "Puerto de Benidorm", "Casco": "Casco Antiguo de Benidorm",
         "Levante": "Playa de Levante", "Poniente": "Playa de Poniente",
         "AvMartinez": "Av. Martínez Alejos", "Travesia_Ida": "Rumbo a Benidorm", "Travesia_Vuelta": "Volviendo al Valle"}
FISH = {
    "Levante": [("Anchoa", "(O)129", .3), ("Sardina", "(O)131", .3), ("Pargo", "(O)150", .2)],
    "Poniente": [("Anchoa", "(O)129", .3), ("Sardina", "(O)131", .3), ("Pargo", "(O)150", .2)],
    "Puerto": [("Sardina", "(O)131", .35), ("Pulpo", "(O)149", .15), ("Anchoa", "(O)129", .25)],
    "Casco": [],
}
ch = []
strings = {}
for n, m in meta.items():
    ch.append({"LogName": f"Mapa {n}", "Action": "Load", "Target": f"Maps/{{{{ModId}}}}_{n}",
               "FromFile": f"assets/Benidorm/{n}.tmx"})
    e = {"DisplayName": NAMES[n], "DefaultArrivalTile": {"X": m["arrive"][0], "Y": m["arrive"][1]},
         "CreateOnLoad": {"MapPath": f"Maps/{{{{ModId}}}}_{n}", "AlwaysActive": False}}
    if FISH.get(n):
        e["Fish"] = [{"Id": i, "ItemId": it, "Chance": c} for i, it, c in FISH.get(n)]
    ch.append({"LogName": f"Localizacion {n}", "Action": "EditData", "Target": "Data/Locations",
               "Entries": {f"{{{{ModId}}}}_{n}": e}})
    if m["actions"]:
        for x, y, layer, key, text in m["actions"]:
            strings["{{ModId}}_Cartel_" + key] = text
        ch.append({"LogName": f"Carteles {n}", "Action": "EditMap", "Target": f"Maps/{{{{ModId}}}}_{n}",
                   "MapTiles": [{"Position": {"X": x, "Y": y}, "Layer": layer,
                                 "SetProperties": {"Action": 'Message "{{ModId}}_Cartel_' + key + '"'}}
                                for x, y, layer, key, text in m["actions"]]})
strings.update(json.load(open(os.path.join(HERE, "muelle_strings.json"), encoding="utf8")))
ch.append({"LogName": "Textos de carteles", "Action": "EditData", "Target": "Strings/StringsFromMaps",
           "Entries": strings})

ch.append({"LogName": "Barco en movimiento", "Action": "Load", "Target": "Characters/{{ModId}}_Barco",
           "FromFile": "assets/Benidorm/barco.png"})
ch.append({"LogName": "Travesia de vuelta - destino en la playa del Valle", "Action": "EditMap",
           "Target": "Maps/{{ModId}}_Travesia_Vuelta",
           "AddWarps": [f"1 {y} Beach {{{{Query: {{{{PierX}}}} + 5}}}} {{{{Query: {{{{PierY}}}} + 6}}}}" for y in (25, 26)]})


def viaje(sentido, otro, pregunta, desde, avance, facing):
    """Escena de viaje: pregunta, barco navegando y salida por el warp del mapa."""
    ident = "{{ModId}}_Zarpar_" + sentido
    si = "{{ModId}}_" + sentido + "_Si"
    loc = "{{ModId}}_Travesia_" + sentido
    ch.append({"LogName": f"Eventos vacios {sentido}", "Action": "Load", "Target": f"Data/Events/{loc}",
               "FromFile": "assets/CaptainG/data/blank.json"})
    ch.append({"LogName": f"Viaje {sentido}", "Action": "EditData", "Target": f"Data/Events/{loc}", "Entries": {
        ident + "/": "/".join([
            "continue", "22 14", "farmer -100 -100 2",
            f"addTemporaryActor {{{{ModId}}}}_Barco 192 96 {desde} 17 {facing} false",
            "pause 400",
            f'question fork0 "{pregunta}#¡Sí, capitán!#Todavía no"',
            f"fork {si}",
            f"eventSeen {ident} false",
            "globalFade", "viewport -1000 -1000",
            f"changeLocation {{{{ModId}}}}_Travesia_{otro}",
            "end warpOut"]),
        si: "/".join([
            "playSound waterSlosh",
            f"move {{{{ModId}}}}_Barco {avance} 0 {facing}",
            "playSound waterSlosh", "pause 600",
            f"eventSeen {ident} false",
            "globalFade", "viewport -1000 -1000",
            "end warpOut"]),
    }})


viaje("Ida", "Vuelta", "¿Zarpamos rumbo a Benidorm?", 12, 18, 1)
viaje("Vuelta", "Ida", "¿Volvemos al Valle?", 31, -18, 3)
ch.append({"LogName": "Permitir repetir el viaje", "Action": "EditData", "Target": "Data/TriggerActions", "Entries": {
    "{{ModId}}_ResetViaje": {"Id": "{{ModId}}_ResetViaje", "Trigger": "LocationChanged",
                             "Actions": ["MarkEventSeen Current {{ModId}}_Zarpar_Ida false",
                                         "MarkEventSeen Current {{ModId}}_Zarpar_Vuelta false"]}}})
json.dump({"Changes": ch}, open(os.path.join(HERE, "..", "assets", "Benidorm", "maps.json"), "w", encoding="utf8"),
          indent=2, ensure_ascii=False)
print("ok", len(ch))
