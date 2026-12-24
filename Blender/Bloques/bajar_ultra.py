# Texturas PBR CC0 de Poly Haven (2k: color, relieve y brillo) para la versión ultrarrealista de la tienda.
# Se puede repetir: no vuelve a bajar lo que ya está.  python bajar_ultra.py
import json, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DEST = Path(__file__).resolve().parents[1] / 'Recursos' / 'PolyHaven' / 'Ultra'
TEXTURAS = ('red_brick_03', 'asphalt_02', 'painted_plaster_wall', 'concrete_floor_02', 'rusty_metal_02')
MAPAS = dict(diff='Diffuse', nor='nor_gl', rough='Rough')


def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'asset-fetch'})
    return urllib.request.urlopen(r, timeout=180).read()


def bajar(t):
    f = json.loads(get('https://api.polyhaven.com/files/' + t))
    for corto, clave in MAPAS.items():
        p = DEST / f'{t}_{corto}.jpg'
        if not p.exists():
            p.write_bytes(get(f[clave]['2k']['jpg']['url']))
    return f'OK {t}'


DEST.mkdir(parents=True, exist_ok=True)
with ThreadPoolExecutor(5) as hilos:
    for linea in hilos.map(bajar, TEXTURAS):
        print(linea, flush=True)
