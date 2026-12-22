# Descarga los modelos CC0 de Poly Haven (2K, glTF) para el atrezo del Nivel 0.
import json, urllib.request
from pathlib import Path
DEST = Path(__file__).resolve().parents[2] / 'Recursos' / 'PolyHaven'
MOD = ['korean_public_payphone_01', 'metal_trash_can', 'WetFloorSign_01', 'vintage_suitcase', 'cardboard_box_01',
       'drawer_cabinet', 'binder_notebook', 'wheelchair_01', 'power_box_01', 'modular_industrial_pipes_01',
       'korean_fire_extinguisher_01', 'wooden_ladder_02']
def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'asset-fetch'})
    return urllib.request.urlopen(r, timeout=120).read()
for m in MOD:
    f = json.loads(get('https://api.polyhaven.com/files/' + m))['gltf']
    g = (f.get('2k') or list(f.values())[0])['gltf']
    base = (DEST / m).resolve()
    todo = {f'{m}.gltf': g['url'], **{k: v['url'] for k, v in g.get('include', {}).items()}}
    for rel, url in todo.items():
        p = (base / rel).resolve()
        assert base in p.parents
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(get(url))
    print(m, round(sum(p.stat().st_size for p in base.rglob('*') if p.is_file()) / 1e6, 1), 'MB', flush=True)
