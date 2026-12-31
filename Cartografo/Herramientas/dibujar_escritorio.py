"""Dibujos del escritorio del ordenador (iconos de 32×32 a mano, fondo de la empresa y foto de la linterna).

    python Herramientas/dibujar_escritorio.py        (usa Pillow; antes, dibujar_linterna.py con Blender)
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / 'Fuente/ue/texturas_nuevas'
N, B, G, S, O = (0, 0, 0), (255, 255, 255), (192, 192, 192), (128, 128, 128), (64, 64, 64)
AZ, AM, OC, RO, VE, CI = (0, 0, 128), (255, 224, 96), (160, 128, 0), (200, 24, 24), (0, 128, 64), (0, 150, 160)


def icono(nombre, pintar, n=32, escala=2):
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    pintar(ImageDraw.Draw(im), im)
    im.resize((n * escala, n * escala), Image.NEAREST).save(SALIDA / f'T_Esc_{nombre}.png')


def tienda(d, im):
    d.polygon([(4, 11), (16, 6), (28, 11), (16, 16)], (222, 184, 128), N)
    d.polygon([(4, 11), (16, 16), (16, 29), (4, 24)], (176, 132, 78), N)
    d.polygon([(28, 11), (16, 16), (16, 29), (28, 24)], (200, 156, 98), N)
    d.polygon([(9, 9), (12, 8), (24, 13), (24, 17), (21, 18), (21, 14)], (240, 214, 160))
    d.rectangle((19, 21, 23, 23), B)


def correo(d, im):
    d.rectangle((3, 8, 28, 24), B, N)
    d.line((4, 9, 15, 18, 16, 18, 27, 9), N)
    d.line((4, 23, 12, 16), S)
    d.line((27, 23, 19, 16), S)
    d.rectangle((23, 10, 26, 13), RO)
    d.line((4, 25, 29, 25, 29, 9), S)


def carpeta(d, im):
    d.polygon([(3, 9), (5, 7), (12, 7), (14, 9), (27, 9), (27, 25), (3, 25)], AM, N)
    d.line((4, 12, 26, 12), B)
    d.line((4, 24, 26, 24), OC)
    d.line((28, 11, 28, 26, 5, 26), S)


def candado(d, x, y):
    d.arc((x + 2, y - 5, x + 8, y + 4), 180, 360, O, 2)
    d.rectangle((x, y, x + 10, y + 8), (230, 180, 40), N)
    d.rectangle((x + 4, y + 3, x + 6, y + 6), N)


def cerrada(d, im):
    carpeta(d, im)
    candado(d, 18, 20)


def bloc(d, im):
    d.rectangle((6, 5, 25, 28), B, N)
    d.rectangle((6, 5, 25, 9), CI, N)
    for x in range(8, 25, 3):
        d.line((x, 3, x, 7), O)
    for y in range(13, 27, 3):
        d.line((9, y, 22 - (y % 2) * 4, y), S)
    d.line((26, 7, 26, 29, 8, 29), S)


def calculadora(d, im):
    d.rectangle((6, 3, 25, 28), G, N)
    d.line((7, 4, 24, 4), B)
    d.line((7, 4, 7, 27), B)
    d.rectangle((9, 6, 22, 11), (150, 180, 140), N)
    d.line((18, 9, 21, 9), N)
    for j in range(4):
        for i in range(4):
            d.rectangle((9 + i * 4, 14 + j * 3, 10 + i * 4, 15 + j * 3), RO if i == 3 else O)


def camara(d, im):
    d.rectangle((4, 9, 20, 18), G, N)
    d.rectangle((20, 11, 25, 16), S, N)
    d.line((5, 10, 19, 10), B)
    d.rectangle((6, 12, 7, 13), RO)
    d.polygon([(11, 18), (14, 18), (14, 24), (20, 24), (20, 27), (11, 27)], S, N)
    candado(d, 19, 21)


def panel(d, im):
    d.rectangle((4, 6, 27, 26), G, N)
    d.line((5, 7, 26, 7), B)
    for i, h in enumerate((18, 12, 15)):
        x = 9 + i * 7
        d.line((x, 10, x, 23), O)
        d.rectangle((x - 2, h, x + 2, h + 2), (RO, VE, AZ)[i], N)
    candado(d, 20, 21)


def equipo(d, im):
    d.rectangle((5, 3, 26, 19), (222, 214, 190), N)
    d.rectangle((8, 6, 23, 16), (0, 96, 96), N)
    d.line((10, 9, 16, 9), B)
    d.line((10, 12, 20, 12), B)
    d.rectangle((3, 21, 28, 27), (222, 214, 190), N)
    d.rectangle((19, 23, 25, 24), O)
    d.rectangle((6, 23, 7, 24), VE)


def papelera(d, im):
    d.polygon([(8, 9), (24, 9), (22, 28), (10, 28)], G, N)
    d.rectangle((6, 6, 26, 9), G, N)
    d.rectangle((13, 4, 19, 6), G, N)
    for x in (12, 16, 20):
        d.line((x, 12, 16 + int((x - 16) * .8), 25), O)


def texto(d, im):
    d.polygon([(7, 3), (20, 3), (25, 8), (25, 28), (7, 28)], B, N)
    d.polygon([(20, 3), (20, 8), (25, 8)], G, N)
    for y in range(11, 26, 3):
        d.line((10, y, 21 - (y % 2) * 3, y), AZ)


def aviso(d, im):
    d.polygon([(16, 3), (30, 28), (2, 28)], (255, 216, 0), N)
    d.rectangle((15, 11, 17, 20), N)
    d.rectangle((15, 23, 17, 25), N)


def denegado(d, im):
    d.ellipse((3, 3, 28, 28), RO, N)
    d.rectangle((8, 13, 23, 18), B)


def info(d, im):
    d.ellipse((3, 3, 28, 28), B, N)
    d.rectangle((14, 13, 17, 23), AZ)
    d.rectangle((14, 7, 17, 10), AZ)


def pregunta(d, im):
    d.ellipse((3, 3, 28, 28), B, N)
    d.text((16, 16), '?', AZ, ImageFont.truetype('arialbd.ttf', 20), 'mm')


def puntero(d, im):
    d.polygon([(1, 1), (1, 17), (5, 13), (8, 19), (11, 18), (8, 12), (13, 12)], B, N)


def estrella(cx, cy, r0, r1):
    return [(cx + (r0 if i % 2 == 0 else r1) * np.sin(i * np.pi / 5), cy - (r0 if i % 2 == 0 else r1) * np.cos(i * np.pi / 5)) for i in range(10)]


def logo(d, cx, cy, k, c, dentro):
    d.polygon([(cx, cy - k * .60), (cx - k * .62, cy + k * .48), (cx + k * .62, cy + k * .48)], c)
    d.polygon([(cx, cy - k * .42), (cx - k * .465, cy + k * .39), (cx + k * .465, cy + k * .39)], dentro)
    d.polygon(estrella(cx, cy + k * .12, k * .23, k * .095), c)


def fondo():
    w, h = 1024, 768
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    c = np.array([0, 88, 92]) + np.array([4, 34, 34]) * (1 - np.hypot(x - .56, (y - .45) * .8) * 1.5)[..., None]
    # Pocos tonos y trama de puntos, como con una paleta corta.
    t = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16
    t = np.kron(np.tile(t, (h // 8 + 1, w // 8 + 1)), np.ones((2, 2)))[:h, :w, None]
    c = np.clip((np.floor(c / 14 + t) * 14), 0, 255).astype(np.uint8)
    im = Image.fromarray(c)
    d = ImageDraw.Draw(im)
    cx = 590
    claro, medio = (132, 196, 192), (0, 74, 78)
    for dx, dy, col, hueco in ((5, 5, medio, medio), (0, 0, claro, (0, 92, 96))):
        logo(d, cx + dx, 262 + dy, 230, col, hueco)
        d.text((cx + dx, 452 + dy), 'IIEA', col, ImageFont.truetype('arialbd.ttf', 120), 'mm')
        d.text((cx + dx, 540 + dy), 'PROYECTO  UMBRAL', col, ImageFont.truetype('arialbd.ttf', 38), 'mm')
    d.rectangle((cx - 235, 505, cx + 235, 508), claro)
    d.text((cx, 590), 'Equipo de uso interno. Toda actividad queda registrada.', claro, ImageFont.truetype('arial.ttf', 21), 'mm')
    im.save(SALIDA / 'T_Esc_Fondo.png')


def marca(d, im):
    logo(d, 16, 17, 27, AZ, G)


def linterna():
    f = Image.open(RAIZ / 'Fuente/ue/horno/linterna.png').convert('RGBA')
    w, h = 320, 240
    f = f.resize((w, h), Image.LANCZOS)
    p = np.array(f).astype(float)
    y, x = np.mgrid[0:h, 0:w]
    base = np.ones((h, w, 3)) * np.array([226, 232, 232]) * (1 - .22 * (y / h))[..., None]
    som = np.exp(-(((x - 160) / 95.) ** 2 + ((y - 156) / 11.) ** 2) * 1.6)[..., None]
    base *= 1 - .38 * som
    k = p[..., 3:] / 255
    c = p[..., :3] * k + base * (1 - k)
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).quantize(48, dither=Image.FLOYDSTEINBERG).convert('RGB')
    im.save(SALIDA / 'T_Esc_Linterna.png')


if __name__ == '__main__':
    for n, f in dict(Tienda=tienda, Correo=correo, Carpeta=carpeta, Cerrada=cerrada, Bloc=bloc, Calculadora=calculadora, Camara=camara, Panel=panel, Equipo=equipo,
                     Papelera=papelera, Texto=texto, Aviso=aviso, Denegado=denegado, Info=info, Pregunta=pregunta, Puntero=puntero, Marca=marca).items():
        icono(n, f)
    fondo()
    linterna()
    fs = sorted(f for f in SALIDA.glob('T_Esc_*.png') if f.stem not in ('T_Esc_Fondo', 'T_Esc_Linterna'))
    h = Image.new('RGB', (1024, 768 + 240), (128, 128, 128))
    h.paste(Image.open(SALIDA / 'T_Esc_Fondo.png'), (0, 0))
    h.paste(Image.open(SALIDA / 'T_Esc_Linterna.png'), (704, 768))
    for i, f in enumerate(fs):
        q = Image.open(f)
        h.paste(q, (10 + i % 9 * 74, 778 + i // 9 * 74), q)
    h.save(RAIZ / 'Saved/escritorio.png')
