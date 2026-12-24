# Modelos CC0 de Poly Haven (glTF) para las habitaciones de El Atrio. Se puede repetir: no vuelve a bajar lo que ya está.
import json, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DEST = Path(__file__).resolve().parents[1] / 'Recursos' / 'PolyHaven'
MODELOS = {'old_bed_frame': '2k', 'ClassicNightstand_01': '2k', 
           'metal_office_desk': '2k', 'side_table_01': '1k', 'Television_01': '2k',
           'fancy_picture_frame_01': '2k', 'hanging_picture_frame_02': '1k',
           'hanging_picture_frame_03': '1k', 'alarm_clock_01': '1k', 'desk_lamp_arm_01': '1k', 'wall_clock': '1k'}


def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'asset-fetch'})
    return urllib.request.urlopen(r, timeout=120).read()


def bajar(par):
    m, res = par
    f = json.loads(get('https://api.polyhaven.com/files/' + m))['gltf']
    g = (f.get(res) or list(f.values())[0])['gltf']
    base = (DEST / m).resolve()
    todo = {f'{m}.gltf': g['url'], **{k: v['url'] for k, v in g.get('include', {}).items()}}
    for rel, url in todo.items():
        p = (base / rel).resolve()
        assert base in p.parents, rel
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(get(url))
    return f'{m} {sum(p.stat().st_size for p in base.rglob("*") if p.is_file()) / 1e6:.1f} MB'


with ThreadPoolExecutor(6) as hilos:
    for linea in hilos.map(bajar, MODELOS.items()):
        print(linea, flush=True)
