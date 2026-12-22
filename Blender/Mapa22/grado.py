"""Tabla de color del mapa: hace que en el juego se vea con la curva de los renders aprobados.

Los renders usan AgX (Medium High Contrast, exposición .8). El juego pasa todo por su propio
postproceso (el de la Sala 0, que no se toca), así que la tabla guarda qué tiene que sacar el
sombreador para que, DESPUÉS de ese postproceso, salga el color de AgX.

  blender -b --python-exit-code 1 -P Blender/Mapa22/grado.py -- carta.png

carta.png la saca Mapa22Montaje.Calibrar (qué hace el postproceso con cada color).
Escribe Assets/Mapa/Grado.bytes: 33x33x33 valores RGB float, entrada en log2 de -10 a 4.
"""
import sys, tempfile
from pathlib import Path

import bpy
import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
N = 33
NIVELES = np.array([0, .002, .005, .01, .02, .035, .06, .095, .15, .23, .34, .5, .72, 1.05, 1.6, 2.8, 6])
CODO, TECHO = .66, .80          # el postproceso no pasa de .81: lo más claro se comprime, no se corta


def leer(ruta):
    im = bpy.data.images.load(str(ruta), check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)[..., :3].astype(np.float64)


# ------------------------------------------------------------------ qué hace AgX con cada color
eje = 2.0 ** (np.arange(N) / (N - 1) * 14 - 10)
eje[0] = 0
b_, g_, r_ = np.meshgrid(eje, eje, eje, indexing='ij')          # r varía más rápido, como pide Texture3D
entrada = np.stack([r_.ravel(), g_.ravel(), b_.ravel()], 1)

img = bpy.data.images.new('rejilla', N * N, N, alpha=True, float_buffer=True)
img.pixels.foreach_set(np.c_[entrada, np.ones(len(entrada))].astype(np.float32).ravel())
S = bpy.context.scene
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = .8
S.render.dither_intensity = 0
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGB'
S.render.image_settings.color_depth = '16'
with tempfile.TemporaryDirectory() as d:
    ruta = Path(d) / 'agx.png'
    img.save_render(str(ruta), scene=S)
    meta = leer(ruta).reshape(-1, 3)

alto = meta.max(1)
comprimido = np.where(alto > CODO, CODO + (TECHO - CODO) * (1 - np.exp(-(alto - CODO) / (TECHO - CODO))), alto)
meta = meta * (comprimido / np.maximum(alto, 1e-9))[:, None]

# ------------------------------------------------------------------ qué hace el postproceso del juego
carta = leer(Path(sys.argv[sys.argv.index('--') + 1]))
assert carta.shape[:2] == (720, 1280)
post_tabla = np.zeros((17 ** 3, 3))
for k in range(17 ** 3):
    x, y = int((k % 80 + .5) * 1280 / 80), int((k // 80 + .5) * 720 / 62)
    post_tabla[k] = carta[y - 2:y + 3, x - 3:x + 4].reshape(-1, 3).mean(0)
post_tabla = post_tabla.reshape(17, 17, 17, 3)
RAICES = np.sqrt(NIVELES)


def post(u):
    """u = raíz de lo que saca el sombreador (lineal). Interpolación trilineal de la carta."""
    i = np.clip(np.searchsorted(RAICES, u, 'right') - 1, 0, 15)
    t = (u - RAICES[i]) / (RAICES[i + 1] - RAICES[i])
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                out = out + w[:, None] * post_tabla[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
    return out


# ------------------------------------------------------------------ invertirlo (Levenberg-Marquardt, todos a la vez)
u = np.sqrt(np.clip(entrada, 0, 1))
amort = np.full(len(u), .1)
err = ((post(u) - meta) ** 2).sum(1)
for vuelta in range(60):
    base = post(u) - meta
    J = np.zeros((len(u), 3, 3))
    for k in range(3):
        h = np.where(u[:, k] < .98, .012, -.012)
        v = u.copy()
        v[:, k] += h
        J[:, :, k] = (post(v) - meta - base) / h[:, None]
    A = np.einsum('nki,nkj->nij', J, J) + amort[:, None, None] * np.eye(3)
    paso = np.linalg.solve(A, np.einsum('nki,nk->ni', J, base)[..., None])[..., 0]
    v = np.clip(u - paso, 0, 1)
    e = ((post(v) - meta) ** 2).sum(1)
    mejor = e < err
    u[mejor], err[mejor] = v[mejor], e[mejor]
    amort = np.clip(np.where(mejor, amort * .5, amort * 4), 1e-6, 1e3)

rms = np.sqrt(err / 3) * 255
print(f'tabla de color: error medio {rms.mean():.2f}/255, p95 {np.percentile(rms, 95):.2f}, máximo {rms.max():.1f}', flush=True)
(u * u).astype(np.float32).tofile(RAIZ / 'Assets' / 'Mapa' / 'Grado.bytes')
