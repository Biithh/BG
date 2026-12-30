"""Texturas del papel pintado del Nivel 0 (propuesta 1 aprobada, y la 2 cerca de las piscinas).

Se ejecuta con el Python del sistema (numpy y Pillow), no dentro del editor:
    python Herramientas/texturas_papel.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SALIDA = Path(__file__).resolve().parent.parent / 'Fuente' / 'ue' / 'texturas'
FONDO, DIBUJO, JUNTA = (196, 182, 88), (122, 108, 42), (150, 132, 66)


def papel(lado=512, k=4):
    """Una baldosa de 77 x 68,8 cm: 7 columnas de flechas y 8 alturas, con la junta de la tira."""
    ancho, alto = .77, .688
    sx, sz = lado * k / ancho, lado * k / alto
    b = Image.new('L', (lado * k, lado * k), 0)
    d = ImageDraw.Draw(b)
    for columna in range(7):
        x0 = columna * .11
        for dx in (.012, .024):                                  # dos rayas finas
            d.line([((x0 + dx) * sx, 0), ((x0 + dx) * sx, lado * k)], fill=200, width=int(.0032 * sx))
        cx = x0 + .075
        for i in range(16):                                      # una flecha cada 4,3 cm
            y = (i + .5) * alto / 16
            d.line([((cx - .016) * sx, (y + .011) * sz), (cx * sx, (y - .011) * sz), ((cx + .016) * sx, (y + .011) * sz)],
                   fill=255, width=int(.0058 * sx), joint='curve')
    dibujo = np.asarray(b.resize((lado, lado), Image.LANCZOS), np.float32)[..., None] / 255
    c = np.array(FONDO, np.float32) + (np.array(DIBUJO, np.float32) - FONDO) * dibujo * .95
    x = np.arange(lado) / lado * ancho
    junta = (np.minimum(x, ancho - x) < .003)[None, :, None]
    c = np.where(junta, c + (np.array(JUNTA, np.float32) - c) * .45, c)
    c = c + np.random.default_rng(7).normal(0, 2.2, (lado, lado, 1))       # grano del papel
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(SALIDA / 'T_PapelNivel0_D.png')


def ruido(lado, celdas, semilla):
    """Ruido suave 0..1 que se repite sin costura."""
    g = np.random.default_rng(semilla).random((celdas, celdas))
    t = np.arange(lado) / lado * celdas
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    j = (i + 1) % celdas
    a = g[i][:, i] * (1 - f)[None, :] + g[i][:, j] * f[None, :]
    b = g[j][:, i] * (1 - f)[None, :] + g[j][:, j] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def fractal(lado, celdas, semilla):
    return ruido(lado, celdas, semilla) * .55 + ruido(lado, celdas * 3, semilla + 1) * .3 + ruido(lado, celdas * 9, semilla + 2) * .15


def manchas(lado=1024):
    """Máscaras para 6 x 6 m. R: tono desigual. G: cercos de humedad. B: grano de la mancha."""
    capas = (fractal(lado, 4, 111), fractal(lado, 5, 121), fractal(lado, 30, 125))
    im = np.stack([np.clip(c * 255, 0, 255) for c in capas], axis=2).astype(np.uint8)
    Image.fromarray(im).save(SALIDA / 'T_PapelManchas_X.png')


if __name__ == '__main__':
    papel()
    manchas()
    print('hecho')
