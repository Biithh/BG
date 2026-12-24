# Modelos y texturas CC0 de Poly Haven para la tienda. Se puede repetir: no vuelve a bajar lo que ya está.
# Ejecutar con el Python de Blender: blender -b --factory-startup -P bajar_tienda.py
import json, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DEST = Path(__file__).resolve().parents[1] / 'Recursos' / 'PolyHaven'
MODELOS = '''covered_car CashRegister_01 television_02 vintage_microwave vintage_electric_kettle vintage_radio_transceiver
boombox cassette_player ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 ceramic_vase_04 brass_vase_01 brass_pot_01
pot_enamel_01 jug_01 tea_set_01 book_encyclopedia_set_01 decorative_book_set_01 rubber_duck_toy football chess_set
garden_gnome horse_statue_01 marble_bust_01 wicker_basket_01 wooden_bucket_01 wooden_crate_01 wooden_crate_02
plastic_crate_01 plastic_crate_02 wine_bottles_01 spray_paint_bottles bleach_bottle all_purpose_cleaner metal_toolbox
hand_truck Shelf_01 steel_frame_shelves_02 steel_frame_shelves_03 wooden_display_shelves_01 wooden_bookshelf_worn
mid_century_lounge_chair modern_arm_chair_01 painted_wooden_cabinet vintage_cabinet_01 GothicCabinet_01 CoffeeTable_01
modern_coffee_table_01 dining_chair_02 WoodenChair_01 WoodenTable_02 GothicBed_01 vintage_day_bed Ottoman_01
Chandelier_01 standing_picture_frame_01 ornate_mirror_01 vintage_grandfather_clock_01 mantel_clock_01 Lantern_01
Camera_01 Ukulele_01 ceiling_fan security_camera_01 throw_pillows_01 vintage_oil_lamp wooden_stool_02'''.split()
LADRILLOS = ('yellow_brick_02', 'brick_wall_006', 'brick_wall_02', 'red_brick_03', 'large_sandstone_blocks')


def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'asset-fetch'})
    return urllib.request.urlopen(r, timeout=120).read()


def guardar(base, rel, url):
    p = (base / rel).resolve()
    assert base in p.parents, rel
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(get(url))


def bajar(m):
    try:
        f = json.loads(get('https://api.polyhaven.com/files/' + m))['gltf']
        g = (f.get('1k') or list(f.values())[0])['gltf']
        base = (DEST / m).resolve()
        todo = {f'{m}.gltf': g['url'], **{k: v['url'] for k, v in g.get('include', {}).items()}}
        for rel, url in todo.items():
            guardar(base, rel, url)
        return f'OK {m} {sum(p.stat().st_size for p in base.rglob("*") if p.is_file()) / 1e6:.1f} MB'
    except Exception as e:
        return f'FALLO {m} {e}'


def ladrillo(t):
    try:
        f = json.loads(get('https://api.polyhaven.com/files/' + t))
        base = (DEST / 'Texturas').resolve()
        guardar(base, f'{t}_diff.jpg', f['Diffuse']['1k']['jpg']['url'])
        return f'OK textura {t}'
    except Exception as e:
        return f'FALLO textura {t} {e}'


with ThreadPoolExecutor(8) as hilos:
    for linea in hilos.map(bajar, MODELOS):
        print(linea, flush=True)
    for linea in hilos.map(ladrillo, LADRILLOS):
        print(linea, flush=True)
