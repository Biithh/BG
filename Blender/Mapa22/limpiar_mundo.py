"""Quita el grano de los mapas de luz plano a plano, para que las caras vecinas casen.

Cada rectángulo de la arquitectura tiene su trozo en el mapa de luz. Limpiarlos por separado deja un
escalón en cada junta. Aquí se juntan en una imagen por plano (todo el suelo, cada pared...), se pasa
el filtro de ruido de Blender (OpenImageDenoise) y se devuelve a cada trozo.

exportar.py lo llama al terminar de hornear. Suelto, limpia un horneado ya exportado:
    blender -b --python-exit-code 1 -P Blender/Mapa22/limpiar_mundo.py -- carpeta_origen [carpeta_destino]
"""
import collections, ctypes as C, json, os, sys
from pathlib import Path

import bpy
import numpy as np

MARGEN = 8              # píxeles alrededor de cada plano
UMBRAL = .12            # luz (suma de canales) por debajo de la cual, además, se difumina
RADIO = 6               # píxeles de ese difuminado (tres pasadas)


class Filtro:
    def __init__(self):
        carpeta = os.path.join(os.path.dirname(bpy.app.binary_path), 'blender.shared')
        os.add_dll_directory(carpeta)
        o = C.CDLL(os.path.join(carpeta, 'OpenImageDenoise.dll'))
        o.oidnNewDevice.restype = C.c_void_p
        o.oidnNewDevice.argtypes = [C.c_int]
        o.oidnNewFilter.restype = C.c_void_p
        o.oidnNewFilter.argtypes = [C.c_void_p, C.c_char_p]
        for f in ('oidnCommitDevice', 'oidnCommitFilter', 'oidnExecuteFilter', 'oidnReleaseFilter'):
            getattr(o, f).argtypes = [C.c_void_p]
        o.oidnSetSharedFilterImage.argtypes = [C.c_void_p, C.c_char_p, C.c_void_p, C.c_int] + [C.c_size_t] * 5
        o.oidnSetFilterBool.argtypes = [C.c_void_p, C.c_char_p, C.c_bool]
        o.oidnGetDeviceError.argtypes = [C.c_void_p, C.POINTER(C.c_char_p)]
        self.o = o
        self.d = o.oidnNewDevice(1)                 # procesador: con memoria normal y sin pelear por la gráfica
        o.oidnCommitDevice(self.d)

    def __call__(self, img):
        img = np.ascontiguousarray(img, np.float32)
        out = np.empty_like(img)
        h, w = img.shape[:2]
        f = self.o.oidnNewFilter(self.d, b'RT')
        for nombre, a in ((b'color', img), (b'output', out)):
            self.o.oidnSetSharedFilterImage(f, nombre, a.ctypes.data, 3, w, h, 0, 0, 0)
        self.o.oidnSetFilterBool(f, b'hdr', True)
        self.o.oidnCommitFilter(f)
        self.o.oidnExecuteFilter(f)
        msg = C.c_char_p()
        if self.o.oidnGetDeviceError(self.d, C.byref(msg)):
            raise RuntimeError(f'filtro de ruido: {msg.value}')
        self.o.oidnReleaseFilter(f)
        return np.maximum(out, 0)


def bilineal(img, x, y):
    """Muestra img en coordenadas de texel (x, y), sin salirse."""
    h, w = img.shape[:2]
    x, y = np.clip(x, 0, w - 1), np.clip(y, 0, h - 1)
    i, j = np.minimum(x.astype(int), w - 2), np.minimum(y.astype(int), h - 2)
    fx, fy = (x - i)[..., None], (y - j)[..., None]
    return (img[j, i] * (1 - fx) + img[j, i + 1] * fx) * (1 - fy) + (img[j + 1, i] * (1 - fx) + img[j + 1, i + 1] * fx) * fy


def rellenar(img, hay):
    """Extiende los bordes hacia los huecos, para que el filtro no mezcle negro."""
    hay = hay.copy()
    for _ in range(MARGEN):
        suma = np.zeros_like(img)
        n = np.zeros(hay.shape, np.float32)
        for eje, paso in ((0, 1), (0, -1), (1, 1), (1, -1)):
            vale = np.roll(hay, paso, eje)
            suma += np.roll(img, paso, eje) * vale[..., None]
            n += vale
        nuevos = ~hay & (n > 0)
        if not nuevos.any():
            break
        img[nuevos] = suma[nuevos] / n[nuevos, None]
        hay |= nuevos
    if not hay.all():
        img[~hay] = img[hay].mean(0)
    return img


def caja(t, r, eje):
    ancho = [(r + 1, r) if e == eje else (0, 0) for e in range(t.ndim)]
    s = np.cumsum(np.pad(t, ancho), axis=eje, dtype=np.float64)
    n = t.shape[eje]
    return ((np.take(s, range(2 * r + 1, 2 * r + 1 + n), axis=eje) - np.take(s, range(n), axis=eje))).astype(np.float32)


def penumbra(img, hay):
    """Con muy poca luz queda un moteado que el filtro toma por detalle: ahí se difumina sin salir del plano."""
    if not (img[hay].sum(-1) < UMBRAL * 2).any():
        return img
    suma, n = img * hay[..., None], hay.astype(np.float32)
    for _ in range(3):
        suma = caja(caja(suma, RADIO, 0), RADIO, 1) / (2 * RADIO + 1) ** 2
        n = caja(caja(n, RADIO, 0), RADIO, 1) / (2 * RADIO + 1) ** 2
    borroso = np.where(n[..., None] > 1e-4, suma / np.maximum(n, 1e-4)[..., None], img)
    peso = 1 / (1 + (borroso.sum(-1, keepdims=True) / UMBRAL) ** 3)
    return img + (borroso - img) * peso


def grupos_cercanos(lista, lo, hi, a1, a2, hueco):
    """Separa las caras de un plano en manchas que se tocan: así no se filtran cientos de metros vacíos."""
    padre = list(range(len(lista)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    orden = sorted(range(len(lista)), key=lambda i: lo[lista[i], a1])
    for n, i in enumerate(orden):
        k = lista[i]
        for j in orden[n + 1:]:
            q = lista[j]
            if lo[q, a1] > hi[k, a1] + hueco:
                break
            if lo[q, a2] <= hi[k, a2] + hueco and hi[q, a2] >= lo[k, a2] - hueco:
                padre[raiz(i)] = raiz(j)
    salida = collections.defaultdict(list)
    for i, k in enumerate(lista):
        salida[raiz(i)].append(k)
    return list(salida.values())


def limpiar_mundo(mapas, caras, lado, aviso=lambda t: None):
    """mapas: un array (alto, ancho, 3) por atlas, con la fila 0 en v = 0; se modifican.
    caras: (esquinas 4x3, atlas, x, y, ancho, alto) en texeles de un atlas de 'lado' x 'lado'; las
    esquinas 0, 1 y 3 dicen hacia dónde crecen x e y en el trozo."""
    segunda = os.environ.get("M22_FILTRAR") == "1"
    filtro = None if segunda else Filtro()
    E = np.array([c[0] for c in caras], np.float64)
    e1, e2 = E[:, 1] - E[:, 0], E[:, 3] - E[:, 0]
    l1, l2 = np.linalg.norm(e1, axis=1), np.linalg.norm(e2, axis=1)
    normal = np.cross(e1, e2)
    ejes = np.abs(normal).argmax(1)
    planos = collections.defaultdict(list)
    for k in range(len(caras)):
        planos[int(ejes[k]), int(np.sign(normal[k, ejes[k]])), int(round(E[k, 0, ejes[k]] * 100))].append(k)
    largos = np.array([c[4] - 1 for c in caras]) / np.maximum(l1, 1e-6)
    ppm = float(np.median(largos[l1 > 1]))
    abajo, arriba = E.min(1), E.max(1)
    manchas = []
    for (eje, _, _), todas in planos.items():
        a1, a2 = [e for e in range(3) if e != eje]
        manchas += [(eje, g) for g in grupos_cercanos(todas, abajo, arriba, a1, a2, MARGEN / ppm)]
    aviso(f'{len(caras)} caras en {len(planos)} planos y {len(manchas)} manchas, a {ppm:.1f} px/m')
    for num, (eje, lista) in enumerate(sorted(manchas, key=lambda kv: -len(kv[1]))):
        a1, a2 = [e for e in range(3) if e != eje]
        lo = E[lista].min((0, 1))
        hi = E[lista].max((0, 1))
        ancho = max(int(np.ceil((hi[a1] - lo[a1]) * ppm)) + 2 * MARGEN, 32)
        alto = max(int(np.ceil((hi[a2] - lo[a2]) * ppm)) + 2 * MARGEN, 32)

        def centros(k):
            """Píxeles del plano que caen en la cara k, y su posición (s, t) dentro de ella."""
            p0, p2 = E[k].min(0), E[k].max(0)
            i0 = int(np.ceil((p0[a1] - lo[a1]) * ppm + MARGEN - .5 - 1e-6))
            i1 = int(np.floor((p2[a1] - lo[a1]) * ppm + MARGEN - .5 + 1e-6))
            j0 = int(np.ceil((p0[a2] - lo[a2]) * ppm + MARGEN - .5 - 1e-6))
            j1 = int(np.floor((p2[a2] - lo[a2]) * ppm + MARGEN - .5 + 1e-6))
            if i1 < i0 or j1 < j0:
                return None
            I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
            d = np.zeros(I.shape + (3,))
            d[..., a1] = (I + .5 - MARGEN) / ppm + lo[a1] - E[k, 0, a1]
            d[..., a2] = (J + .5 - MARGEN) / ppm + lo[a2] - E[k, 0, a2]
            return I, J, np.clip(d @ e1[k] / l1[k] ** 2, 0, 1), np.clip(d @ e2[k] / l2[k] ** 2, 0, 1)

        dentro = [(k, centros(k)) for k in lista]
        for juego in mapas:
            planas = np.zeros((alto, ancho, 3), np.float32)
            hay = np.zeros((alto, ancho), bool)
            for k, c in dentro:
                if c is None:
                    continue
                _, atlas, x, y, w, h = caras[k]
                I, J, s, t = c
                m = juego[atlas]
                f = m.shape[1] / lado
                planas[J, I] = bilineal(m, (x + .5 + s * (w - 1)) * f - .5, (y + .5 + t * (h - 1)) * f - .5)
                hay[J, I] = True
            if not hay.any() or planas.max() <= 0:
                continue
            if segunda:
                # Reconstrucción de irradiancia a 20 texeles/m. No difuminar a través de paredes.
                suma, peso = planas, hay.astype(np.float32)
                for radio in (3, 3, 2):
                    suma = caja(caja(suma, radio, 0), radio, 1)
                    peso = caja(caja(peso, radio, 0), radio, 1)
                limpio = suma / np.maximum(peso[...,None], 1)
            else:
                limpio = penumbra(filtro(rellenar(planas, hay)), hay)
            for k in lista:                                  # devolver cada trozo, con 1 texel de margen
                _, atlas, x, y, w, h = caras[k]
                m = juego[atlas]
                f = m.shape[1] / lado
                tx = np.arange(max(int(np.floor(x * f)) - 1, 0), min(int(np.ceil((x + w) * f)) + 1, m.shape[1]))
                ty = np.arange(max(int(np.floor(y * f)) - 1, 0), min(int(np.ceil((y + h) * f)) + 1, m.shape[0]))
                TX, TY = np.meshgrid(tx, ty)
                s = np.clip(((TX + .5) / f - .5 - x) / max(w - 1, 1), 0, 1)
                t = np.clip(((TY + .5) / f - .5 - y) / max(h - 1, 1), 0, 1)
                p = E[k, 0] + s[..., None] * e1[k] + t[..., None] * e2[k]
                m[TY, TX] = bilineal(limpio, (p[..., a1] - lo[a1]) * ppm + MARGEN - .5, (p[..., a2] - lo[a2]) * ppm + MARGEN - .5)
        if num % 200 == 0:
            aviso(f'mancha {num} de {len(manchas)} ({ancho}x{alto})')


def suavizar_vertices(pos, nor, tri, datos, vueltas=8):
    """Lo mismo en lo que se ilumina por vértices: los oscuros toman la media de sus vecinos."""
    _, igual = np.unique(np.round(np.c_[pos * 1000, nor * 8]).astype(np.int64), axis=0, return_inverse=True)
    igual = igual.ravel()
    n = int(igual.max()) + 1
    par = np.concatenate([igual[tri[:, [a, b]]] for a, b in ((0, 1), (1, 2), (2, 0))])
    par = np.concatenate([par, par[:, ::-1]])
    par = par[par[:, 0] != par[:, 1]]
    cuantos = np.maximum(np.bincount(par[:, 0], minlength=n), 1)
    for d in datos:                                  # (vértices, 3): parpadeo y luz fija
        v = np.zeros((n, 3))
        v[igual] = d
        for _ in range(vueltas):
            media = np.stack([np.bincount(par[:, 0], v[par[:, 1], k], n) for k in range(3)], 1) / cuantos[:, None]
            tiene = np.bincount(par[:, 0], minlength=n) > 0
            peso = 1 / (1 + (media.sum(1) / UMBRAL) ** 3) * tiene
            v += (media - v) * peso[:, None]
        d[:] = v[igual]


def main():
    import OpenImageIO as oiio
    arg = sys.argv[sys.argv.index('--') + 1:]
    origen = Path(arg[0])
    destino = Path(arg[1]) if len(arg) > 1 else origen
    destino.mkdir(parents=True, exist_ok=True)
    nivel = json.loads((origen / 'mapa22.json').read_text(encoding='utf-8'))
    blob = bytearray((origen / 'mapa22.bytes').read_bytes())
    for m in nivel['mallas']:
        if os.environ.get('M22_FILTRAR') == '1': break
        if m['tipo'] not in ('V', 'P'):
            continue
        nv, o = m['nv'], m['desde']

        def vista(desde, forma, tipo=np.float32):
            return np.frombuffer(blob, tipo, int(np.prod(forma)), desde).reshape(forma)

        datos = [vista(o + nv * 32, (nv, 3)), vista(o + nv * 44, (nv, 3))]       # pos, nor, uv, luz, color
        suavizar_vertices(vista(o, (nv, 3)), vista(o + nv * 12, (nv, 3)), vista(o + nv * 56, (m['nt'] // 3, 3), np.uint32).astype(np.int64), datos)
    print('vértices suavizados', flush=True)
    (destino / 'mapa22.bytes').write_bytes(bytes(blob))

    def leer(ruta):
        i = oiio.ImageInput.open(str(ruta))
        a = i.read_image('float')
        i.close()
        return np.ascontiguousarray(a[::-1, :, :3])

    juegos = [[leer(origen / f'{n}{a}.exr') for a in range(4)] for n in ('Color', 'Luz')]
    lado = juegos[0][0].shape[1]
    caras = []
    for m in nivel['mallas']:
        if m['tipo'] != 'E':
            continue
        nv, o = m['nv'], m['desde']
        pos = np.frombuffer(blob, np.float32, nv * 3, o).reshape(-1, 4, 3)
        uv = np.frombuffer(blob, np.float32, nv * 2, o + nv * 32).reshape(-1, 4, 2)
        for p, u in zip(pos, uv):
            x, y = int(round(u[0, 0] * lado - .5)), int(round(u[0, 1] * lado - .5))
            w, h = int(round((u[1, 0] - u[0, 0]) * lado)) + 1, int(round((u[3, 1] - u[0, 1]) * lado)) + 1
            caras.append((p, m['atlas'], x, y, w, h))
    limpiar_mundo(juegos, caras, lado, lambda t: print(t, flush=True))
    for nombre, juego in zip(('Color', 'Luz'), juegos):
        for a, px in enumerate(juego):
            ruta = str(destino / f'{nombre}{a}.exr')
            spec = oiio.ImageSpec(px.shape[1], px.shape[0], 3, 'half')
            spec.attribute('compression', 'zip')
            sal = oiio.ImageOutput.create(ruta)
            sal.open(ruta, spec)
            sal.write_image(np.ascontiguousarray(px[::-1], np.float32))
            sal.close()
    print('LIMPIADO', destino, flush=True)


if __name__ == '__main__':
    main()
