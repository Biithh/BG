"""Leer y escribir mallas .glb con los ejes de Fuente/ue/escena.glb. Solo necesita numpy.

Las posiciones se manejan aquí en los ejes del juego (x derecha, y arriba, z delante, en metros).
En el fichero van como (z, y, x), que es lo que el importador de Unreal deja en su sitio.
"""
import json
import struct
import numpy as np

TIPOS = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
ANCHO = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


class Leer:
    def __init__(self, ruta):
        with open(ruta, 'rb') as f:
            n = struct.unpack('<5I', f.read(20))[3]
            self.j = json.loads(f.read(n))
        self.b = np.memmap(ruta, dtype=np.uint8, mode='r', offset=28 + n)
        self.mallas = {m['name']: m for m in self.j['meshes']}

    def accesor(self, i):
        a = self.j['accessors'][i]
        v = self.j['bufferViews'][a['bufferView']]
        t, k = np.dtype(TIPOS[a['componentType']]), ANCHO[a['type']]
        o, c, s = v.get('byteOffset', 0) + a.get('byteOffset', 0), a['count'], v.get('byteStride', 0)
        if s and s != t.itemsize * k:
            fila = np.dtype({'names': ['x'], 'formats': [(t, (k,))], 'itemsize': s})
            return np.frombuffer(self.b[o:o + (c - 1) * s + t.itemsize * k].tobytes().ljust(c * s, b'\0'), fila)['x'].copy()
        return np.frombuffer(self.b[o:o + c * k * t.itemsize].tobytes(), t).reshape(c, k).copy()

    def malla(self, n):
        """Lista de partes: atributos en los ejes del juego, triángulos y nombre del hueco de material."""
        partes = []
        for p in self.mallas['G%04d' % n]['primitives']:
            at = {k: self.accesor(i).astype(np.float64) for k, i in p['attributes'].items()}
            for k in ('POSITION', 'NORMAL'):
                if k in at:
                    at[k] = at[k][:, ::-1]
            partes.append(dict(at=at, tri=self.accesor(p['indices']).reshape(-1, 3).astype(np.int64),
                               mat=self.j['materials'][p['material']]['name']))
        return partes


def escribir(ruta, mallas):
    """`mallas`: {nombre: partes}, como las que devuelve Leer.malla."""
    j = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[])
    trozos, largo, mats = [], 0, {}

    def meter(datos, tipo, comp, destino, extra=None):
        nonlocal largo
        b = datos.tobytes()
        j['bufferViews'].append(dict(buffer=0, byteOffset=largo, byteLength=len(b), target=destino))
        j['accessors'].append(dict(bufferView=len(j['bufferViews']) - 1, componentType=comp, count=len(datos), type=tipo, **(extra or {})))
        b += b'\0' * (-len(b) % 4)
        trozos.append(b)
        largo += len(b)
        return len(j['accessors']) - 1

    for nombre, partes in mallas.items():
        prims = []
        for p in partes:
            if not len(p['tri']):
                continue
            at = {}
            for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'TEXCOORD_1', 'TEXCOORD_2'):
                if k not in p['at']:
                    continue
                v = np.asarray(p['at'][k], np.float64)
                if k in ('POSITION', 'NORMAL'):
                    v = v[:, ::-1]
                v = np.ascontiguousarray(v, dtype='<f4')
                extra = dict(min=v.min(0).tolist(), max=v.max(0).tolist()) if k == 'POSITION' else None
                at[k] = meter(v, 'VEC%d' % v.shape[1], 5126, 34962, extra)
            if p['mat'] not in mats:
                mats[p['mat']] = len(mats)
                j['materials'].append(dict(name=p['mat']))
            prims.append(dict(attributes=at, indices=meter(np.ascontiguousarray(p['tri'].reshape(-1, 1), dtype='<u4'), 'SCALAR', 5125, 34963),
                              material=mats[p['mat']]))
        assert prims, ('malla vacía', nombre)
        j['nodes'].append(dict(name=nombre, mesh=len(j['meshes'])))
        j['scenes'][0]['nodes'].append(len(j['nodes']) - 1)
        j['meshes'].append(dict(name=nombre, primitives=prims))
    j['buffers'] = [dict(byteLength=largo)]
    t = json.dumps(j).encode()
    t += b' ' * (-len(t) % 4)
    with open(ruta, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + largo))
        f.write(struct.pack('<II', len(t), 0x4E4F534A) + t)
        f.write(struct.pack('<II', largo, 0x004E4942))
        for b in trozos:
            f.write(b)


# ---------------------------------------------------------------- cortar
def limpiar(p):
    usados, tri = np.unique(p['tri'], return_inverse=True)
    return dict(at={k: v[usados] for k, v in p['at'].items()}, tri=tri.reshape(-1, 3), mat=p['mat'])


def partir(p, eje, valor):
    """Divide una parte por el plano eje = valor. Devuelve (lado menor, lado mayor)."""
    at, tri = p['at'], p['tri']
    s = at['POSITION'][:, eje] - valor
    s = np.where(np.abs(s) < 1e-5, 0, s)
    t = s[tri]
    menor, mayor = (t <= 0).all(1), (t >= 0).all(1)
    menor &= ~((t == 0).all(1) & mayor)
    cruza = ~(menor | mayor)
    nuevos = {k: [] for k in at}
    n = len(s)
    lados = ([], [])
    for a in tri[cruza]:
        sa = s[a]
        polis = ([], [])
        for i in range(3):
            q, r = a[i], a[(i + 1) % 3]
            sq, sr = sa[i], sa[(i + 1) % 3]
            if sq <= 0:
                polis[0].append(q)
            if sq >= 0:
                polis[1].append(q)
            if sq * sr < 0:
                f = sq / (sq - sr)
                for k in at:
                    nuevos[k].append(at[k][q] + (at[k][r] - at[k][q]) * f)
                polis[0].append(n)
                polis[1].append(n)
                n += 1
        for l in (0, 1):
            for i in range(1, len(polis[l]) - 1):
                lados[l].append((polis[l][0], polis[l][i], polis[l][i + 1]))
    if n > len(s):
        at = {k: np.concatenate([v, np.array(nuevos[k])]) for k, v in at.items()}
    salida = []
    for l, m in ((0, menor), (1, mayor)):
        t = np.concatenate([tri[m], np.array(lados[l], np.int64).reshape(-1, 3)])
        salida.append(dict(at=at, tri=t, mat=p['mat']))
    return salida


def recortar(p, eje, desde=-np.inf, hasta=np.inf):
    if np.isfinite(desde):
        p = partir(p, eje, desde)[1]
    if np.isfinite(hasta):
        p = partir(p, eje, hasta)[0]
    return p


def unir(partes):
    n, at, tri = 0, {k: [] for k in partes[0]['at']}, []
    for p in partes:
        for k in at:
            at[k].append(p['at'][k])
        tri.append(p['tri'] + n)
        n += len(p['at']['POSITION'])
    return dict(at={k: np.concatenate(v) for k, v in at.items()}, tri=np.concatenate(tri), mat=partes[0]['mat'])


def restar(p, minimo, maximo):
    """Quita de la parte lo que hay dentro de una caja (sin tapar el hueco)."""
    fuera = []
    dentro = p
    for eje in range(3):
        a, dentro = partir(dentro, eje, minimo[eje])
        dentro, b = partir(dentro, eje, maximo[eje])
        fuera += [a, b]
    fuera = [f for f in fuera if len(f['tri'])]
    if not fuera:
        return dict(at=p['at'], tri=np.zeros((0, 3), np.int64), mat=p['mat'])
    return limpiar(unir(fuera))


def mover(p, matriz, desplazamiento):
    m, d = np.asarray(matriz, float), np.asarray(desplazamiento, float)
    at = dict(p['at'])
    at['POSITION'] = at['POSITION'] @ m.T + d
    if 'NORMAL' in at:
        at['NORMAL'] = at['NORMAL'] @ np.linalg.inv(m)
        at['NORMAL'] /= np.maximum(1e-9, np.linalg.norm(at['NORMAL'], axis=1, keepdims=True))
    return dict(at=at, tri=p['tri'], mat=p['mat'])
