# Descarga texturas y modelos CC0 de Poly Haven para la Sala 0.
import json, os, sys, urllib.request
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Fuentes")
TEX = ["concrete_floor_damaged_01", "brick_wall_09", "metal_plate_02", "rusty_metal_02", "painted_concrete", "concrete_wall_006"]
MOD = ["korean_fire_extinguisher_01", "metal_office_desk", "metal_jerrycan", "metal_toolbox", "modular_industrial_pipes_01",
       "modular_electric_cables", "cardboard_box_01", "classic_laptop", "boombox", "medical_box", "modular_fire_escape",
       "hanging_industrial_lamp", "sofa_02", "mid_century_lounge_chair", "coffee_table_round_01", "potted_plant_01", "potted_plant_02",
       "steel_frame_shelves_01", "plastic_crate_02", "modified_thermos", "industrial_wall_lamp", "desk_lamp_arm_01", "industrial_pipe_lamp", "vintage_telephone_wall_clock"]
def get(u):
    r = urllib.request.Request(u, headers={"User-Agent": "Cartografo-asset-fetch"})
    return urllib.request.urlopen(r, timeout=120).read()
def bajar(url, ruta):
    if os.path.exists(ruta): return
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    open(ruta, "wb").write(get(url))
for t in TEX:
    f = json.loads(get("https://api.polyhaven.com/files/" + t))
    for mapa in ["Diffuse", "nor_gl", "Rough", "AO", "Displacement", "arm"]:
        if mapa in f and "2k" in f[mapa]:
            e = f[mapa]["2k"].get("jpg") or f[mapa]["2k"].get("png")
            bajar(e["url"], os.path.join(DEST, "tex", t, os.path.basename(e["url"])))
    print("tex", t, flush=True)
for m in MOD:
    f = json.loads(get("https://api.polyhaven.com/files/" + m))
    g = f["gltf"]["2k"]["gltf"] if "2k" in f["gltf"] else list(f["gltf"].values())[0]["gltf"]
    base = os.path.join(DEST, "mod", m)
    bajar(g["url"], os.path.join(base, os.path.basename(g["url"])))
    for rel, inc in g.get("include", {}).items():
        bajar(inc["url"], os.path.join(base, rel))
    print("mod", m, flush=True)
# Texturas 4K de la mesa de trabajo (mesa.py): se ven de cerca.
for m in ["metal_office_desk", "classic_laptop", "desk_lamp_arm_01"]:
    f = json.loads(get("https://api.polyhaven.com/files/" + m))
    g = f["gltf"]["4k"]["gltf"]
    base = os.path.join(DEST, "mod4k", m)
    bajar(g["url"], os.path.join(base, os.path.basename(g["url"])))
    for rel, inc in g.get("include", {}).items():
        bajar(inc["url"], os.path.join(base, rel))
    print("mod4k", m, flush=True)
