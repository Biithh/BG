"""Quita el moteado de las zonas en penumbra de los mapas de luz.

Con poca luz el ruido del horneado pesa tanto como la señal y se ve como camuflaje. Aquí cada cara se
difumina más cuanto más oscura está; las zonas iluminadas se quedan como salieron. exportar.py ya lo
aplica; suelto, limpia los mapas ya exportados (una sola vez por horneado):
    blender -b -P Blender/Nivel0Laberinto/limpiar.py
"""
import json
import numpy as np
from pathlib import Path

UMBRAL = .09          # luz (suma de canales) a partir de la cual apenas se toca
RADIO = 4             # píxeles; tres pasadas de caja equivalen a una campana de unos 16 cm


def caja(t, r, eje):
    ancho = [(r + 1, r) if e == eje else (0, 0) for e in range(t.ndim)]
    s = np.cumsum(np.pad(t, ancho, mode='edge'), axis=eje, dtype=np.float64)
    n = t.shape[eje]
    return ((np.take(s, range(2 * r + 1, 2 * r + 1 + n), axis=eje) - np.take(s, range(n), axis=eje)) / (2 * r + 1)).astype(np.float32)


def limpiar(px, rects):
    """px: (alto, ancho, 4) del mapa; rects: (x, y, w, h) de cada cara, con 1 px de margen alrededor."""
    for x, y, w, h in rects:
        t = px[y:y + h, x:x + w, :3].copy()
        b = t
        for _ in range(3):
            b = caja(caja(b, RADIO, 0), RADIO, 1)
        luz = b.sum(axis=2, keepdims=True)
        peso = 1 / (1 + (luz / UMBRAL) ** 3)
        t = t + (b - t) * peso
        px[y:y + h, x:x + w, :3] = t
        px[y - 1, x:x + w, :3] = t[0]
        px[y + h, x:x + w, :3] = t[-1]
        px[y - 1:y + h + 1, x - 1, :3] = px[y - 1:y + h + 1, x, :3]
        px[y - 1:y + h + 1, x + w, :3] = px[y - 1:y + h + 1, x + w - 1, :3]
    return px


if __name__ == '__main__':
    import bpy
    base = Path(__file__).resolve().parents[2] / 'Assets' / 'Nivel0'
    J = json.load(open(base / 'nivel0.json'))
    B = (base / 'nivel0.bytes').read_bytes()
    S = bpy.context.scene
    a = S.render.image_settings
    a.file_format = 'OPEN_EXR'; a.color_depth = '16'; a.color_mode = 'RGB'; a.exr_codec = 'ZIP'
    S.view_settings.view_transform = 'Raw'
    for atlas in (0, 1):
        im = bpy.data.images.load(str(base / f'Luz{atlas}.exr'))
        W, H = im.size
        px = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(H, W, 4)
        rects = []
        for m in J['mallas']:                                  # cada 4 vértices seguidos son una cara
            if m['mat'] == 'Lampara' or int(m['mat'].split('|')[1]) != atlas:
                continue
            nv = m['nv']
            uv = np.frombuffer(B, np.float32, nv * 2, m['desde'] + nv * (12 + 12 + 8)).reshape(nv // 4, 4, 2)
            lo = np.rint(uv.min(axis=1) * W - .5).astype(int)
            hi = np.rint(uv.max(axis=1) * W + .5).astype(int)
            rects += [(x0, y0, x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(lo, hi)]
        limpiar(px, rects)
        im.pixels.foreach_set(px.ravel())
        im.save_render(str(base / f'Luz{atlas}.exr'), scene=S)
        print('LIMPIADO', atlas, len(rects), 'caras', flush=True)
