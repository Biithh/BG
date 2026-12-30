"""Traslada el mapa del proyecto de Unity (BG) a ficheros que Unreal puede importar.

    python Herramientas/convertir.py

Lee BG/Assets sin modificarlo y escribe en Fuente/: mapa.glb, luminaria.glb, texturas y nivel.json.
Unity es (x derecha, y arriba, z delante) en metros; Unreal es (X delante, Y derecha, Z arriba) en cm,
así que un punto de Unity pasa a (z, x, y) * 100. El importador de glTF intercambia Y y Z, por eso en el
glb se escribe (z, y, x) y se invierte el orden de los triángulos.
"""
import json, math, struct
from pathlib import Path
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
BG = RAIZ.parent / 'BG' / 'Assets'
SAL = RAIZ / 'Fuente'
TEX = SAL / 'Texturas'


def glb(ruta, mallas):
    """mallas: lista de (nombre, posiciones Nx3, normales Nx3, uv Nx2, índices)."""
    vistas, accesores, meshes, nodos, trozos, largo = [], [], [], [], [], 0

    def meter(datos, destino, tipo, comp, cuenta, extra=None):
        nonlocal largo
        crudo = datos.tobytes()
        vistas.append({'buffer': 0, 'byteOffset': largo, 'byteLength': len(crudo), 'target': destino})
        relleno = (4 - len(crudo) % 4) % 4
        trozos.append(crudo + b'\0' * relleno)
        largo += len(crudo) + relleno
        a = {'bufferView': len(vistas) - 1, 'componentType': comp, 'count': cuenta, 'type': tipo}
        a.update(extra or {})
        accesores.append(a)
        return len(accesores) - 1

    for nombre, p, n, uv, idx in mallas:
        p, n, uv, idx = p.astype('<f4'), n.astype('<f4'), uv.astype('<f4'), idx.astype('<u4')
        atrib = {
            'POSITION': meter(p, 34962, 'VEC3', 5126, len(p), {'min': p.min(0).tolist(), 'max': p.max(0).tolist()}),
            'NORMAL': meter(n, 34962, 'VEC3', 5126, len(n)),
            'TEXCOORD_0': meter(uv, 34962, 'VEC2', 5126, len(uv)),
        }
        meshes.append({'name': nombre, 'primitives': [{'attributes': atrib, 'indices': meter(idx, 34963, 'SCALAR', 5125, len(idx))}]})
        nodos.append({'name': nombre, 'mesh': len(meshes) - 1})

    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodos)))}], 'nodes': nodos,
           'meshes': meshes, 'accessors': accesores, 'bufferViews': vistas, 'buffers': [{'byteLength': largo}]}
    j = json.dumps(doc, separators=(',', ':')).encode()
    j += b' ' * ((4 - len(j) % 4) % 4)
    with open(ruta, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(j) + 8 + largo))
        f.write(struct.pack('<II', len(j), 0x4E4F534A) + j)
        f.write(struct.pack('<II', largo, 0x004E4942))
        for t in trozos:
            f.write(t)


def a_gltf(v):
    return v[:, [2, 1, 0]]


def ue(x, y, z):
    return [round(z * 100, 2), round(x * 100, 2), round(y * 100, 2)]


# ------------------------------------------------------------------ mapa
def mapa(datos, nivel):
    mats = {m['name']: m for m in datos['materiales']}
    crudo = (BG / 'Mapa' / 'mapa22.bytes').read_bytes()
    mallas, usados = [], {}
    for k, d in enumerate(datos['mallas']):
        if d['tipo'] not in ('E', 'V'):                 # L: luminarias antiguas; P: hojas de puerta antiguas
            continue
        o, nv = d['desde'], d['nv']

        def F(c):
            nonlocal o
            a = np.frombuffer(crudo, '<f4', nv * c, o).reshape(nv, c)
            o += nv * c * 4
            return a

        p, n, uv = F(3), F(3), F(2)
        if d['tipo'] == 'E':
            F(2)
        else:
            F(3), F(3)
        idx = np.frombuffer(crudo, '<i4', d['nt'], o).reshape(-1, 3)[:, ::-1].reshape(-1)
        tile = mats[d['mat']]['tile'] or 1
        uvt = np.stack([uv[:, 0] * tile, 1 - uv[:, 1] * tile], 1)
        nombre = f'M{k:04d}'
        mallas.append((nombre, a_gltf(p), a_gltf(n), uvt, idx))
        usados[nombre] = d['mat']
    glb(SAL / 'mapa.glb', mallas)
    nivel['mallas'] = usados


# ------------------------------------------------------------------ texturas y materiales
def buscar(nombre):
    if nombre.startswith('Mapa22/'):
        return BG / 'Mapa' / 'Texturas' / nombre[7:]
    return BG / 'Mapa' / 'Original' / 'Texturas' / nombre


def relieve_a_normal(origen, destino, fuerza=2.2):
    h = np.asarray(Image.open(origen).convert('L'), np.float32) / 255
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    n = np.stack([-dx, dy, np.ones_like(h)], 2)                    # convención OpenGL, como las demás
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(destino)


ASPERO = {'Moqueta': .96, 'Alfombra': .95, 'TerciopeloOcre': .9, 'Pana': .92, 'Lana': .94, 'Papel': .6, 'Techo': .92,
          'Rayas': .78, 'Revoco': .9, 'Asfalto': .9}
TINTE = {'Moqueta': (.80, .81, .88), 'Papel': (1.02, .99, 1.09)}    # los mismos retoques que hace el sombreador de Unity


def materiales(datos, nivel):
    salida = {}
    usados = set(nivel['mallas'].values())
    for m in datos['materiales']:
        nom = m['name']
        if nom not in usados:
            continue
        clave = nom.replace('.', '_')
        t = TINTE.get(nom, (1, 1, 1))
        e = {'clave': clave, 'color': [round(c * k, 4) for c, k in zip(m['color'], t)], 'rugoso': ASPERO.get(nom, m['rough']),
             'metal': m['metal'], 'emision': m.get('emission') or [0, 0, 0], 'recorte': bool(m.get('cutout')),
             'transparente': m.get('transparent') or 0, 'base': None, 'normal': None, 'ao': None}
        base = m.get('cutout') or m.get('base')
        if base:
            origen = buscar(base)
            e['base'] = f'T_{clave}_D{origen.suffix}'
            (TEX / e['base']).write_bytes(origen.read_bytes())
        if m.get('normal'):
            origen = buscar(m['normal'])
            e['normal'] = f'T_{clave}_N{origen.suffix}'
            (TEX / e['normal']).write_bytes(origen.read_bytes())
        elif m.get('height'):
            e['normal'] = f'T_{clave}_N.png'
            relieve_a_normal(buscar(m['height']), TEX / e['normal'])
        if m.get('ao'):
            origen = buscar(m['ao'])
            e['ao'] = f'T_{clave}_AO{origen.suffix}'
            (TEX / e['ao']).write_bytes(origen.read_bytes())
        salida[nom] = e
    nivel['materiales'] = salida


# ------------------------------------------------------------------ luminarias
def luminaria():
    with open(BG / 'Luminarias' / 'Horneado' / 'Luminaria.bytes', 'rb') as f:
        nv, ni = struct.unpack('<ii', f.read(8))
        pos = np.frombuffer(f.read(nv * 12), '<f4').reshape(nv, 3)
        nor = np.frombuffer(f.read(nv * 12), '<f4').reshape(nv, 3)
        uv = np.frombuffer(f.read(nv * 8), '<f4').reshape(nv, 2)
        ident = np.frombuffer(f.read(nv * 4), '<f4').astype(int)
        tri = np.frombuffer(f.read(ni * 4), '<i4').reshape(-1, 3)

    def parte(nombre, ids, mover=0.0):
        t = tri[np.isin(ident[tri[:, 0]], ids)]
        quedan, idx = np.unique(t, return_inverse=True)
        p = pos[quedan].copy()
        p[:, 0] -= mover
        return (nombre, a_gltf(p), a_gltf(nor[quedan]), uv[quedan] * [1, -1] + [0, 1], idx.reshape(-1, 3)[:, ::-1].reshape(-1))

    glb(SAL / 'luminaria.glb', [parte('SM_LumCaja', [0, 5, 11, 12, 13, 14]), parte('SM_LumReflector', [6]),
                                parte('SM_LumTubo', [1], mover=-.45)])


def lamparas(datos, nivel):
    ox, oz = datos['origen']
    zonas = np.fromfile(BG / 'Resources' / 'Ambiente22.bytes', np.uint8).reshape(800, 880, 4) / 255
    lista = []
    for l in json.loads((BG / 'Luminarias' / 'colocacion.json').read_text())['lamparas']:
        x, y, z = l['p']
        u, v = (x - ox) / 220, (z - oz) / 200
        zona = 1.0
        if 0 <= u < 1 and 0 <= v < 1:
            canal = 1 if y > 4.8 else 2 if y < -.6 else 0
            zona = max(.045, float(zonas[int(v * 800), int(u * 880), canal]))
        _, qy, _, qw = l['r']
        lista.append({'p': ue(x, y, z), 'yaw': round(math.degrees(2 * math.atan2(qy, qw)), 2),
                      'e': l['e'], 'zona': round(zona, 3), 'grupo': l['g']})
    nivel['lamparas'] = lista


def main():
    TEX.mkdir(parents=True, exist_ok=True)
    datos = json.loads((BG / 'Mapa' / 'mapa22.json').read_text(encoding='utf-8'))
    nivel = {}
    mapa(datos, nivel)
    materiales(datos, nivel)
    luminaria()
    lamparas(datos, nivel)
    nivel['aguas'] = [{'centro': ue((a['x0'] + a['x1']) / 2, a['nivel'], (a['z0'] + a['z1']) / 2),
                       'lado': [round(abs(a['z1'] - a['z0']) * 100), round(abs(a['x1'] - a['x0']) * 100)]} for a in datos['aguas']]
    nivel['vistas'] = [{'n': v['n'], 'ojo': ue(*v['ojo']), 'mira': ue(*v['mira'])} for v in datos['vistas']]
    (SAL / 'nivel.json').write_text(json.dumps(nivel), encoding='utf-8')
    print('mallas', len(nivel['mallas']), 'materiales', len(nivel['materiales']), 'lamparas', len(nivel['lamparas']),
          'aguas', len(nivel['aguas']))


main()
