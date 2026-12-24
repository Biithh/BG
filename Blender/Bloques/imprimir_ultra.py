# Los impresos de Almacenes Lucero (cartelones, pegatinas, pancartas), con tinta irregular, pliegues y suciedad.
# Se puede repetir.  python imprimir_ultra.py
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DEST = Path(__file__).resolve().parent / 'Impresos'
DEST.mkdir(exist_ok=True)
F = Path('C:/Windows/Fonts')
ROJO, TINTA, PAPEL, AMARILLO = (168, 22, 20), (28, 22, 20), (236, 231, 216), (240, 190, 30)
azar = np.random.default_rng(7)


def fuente(nombre, px):
    return ImageFont.truetype(str(F / nombre), px)


def ajustado(d, cadena, nombre, cx, cy, ancho, alto, color):
    """Texto centrado que llena como mucho ancho x alto."""
    px = alto
    while px > 8:
        f = fuente(nombre, px)
        x0, y0, x1, y1 = d.textbbox((0, 0), cadena, font=f)
        if x1 - x0 <= ancho and y1 - y0 <= alto:
            break
        px -= 4
    d.text((cx - (x0 + x1) / 2, cy - (y0 + y1) / 2), cadena, font=f, fill=color)


def ruido(w, h, escala):
    a = azar.random((max(2, h // escala), max(2, w // escala))).astype(np.float32)
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255


def envejecer(im, pliegues=2, borde=True):
    """Grano, tinta gastada, pliegues y mugre en los bordes."""
    alfa = im.getchannel('A') if im.mode == 'RGBA' else None
    a = np.asarray(im.convert('RGB'), np.float32)
    h, w = a.shape[:2]
    a *= (.93 + .09 * ruido(w, h, 90) + .05 * ruido(w, h, 3) - .025)[..., None]
    gasto = np.clip((ruido(w, h, 6) * ruido(w, h, 40) - .52) * 6, 0, 1)[..., None]    # calvas en la tinta
    a = a * (1 - gasto * .5) + np.array(PAPEL, np.float32) * gasto * .5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for _ in range(pliegues):
        x0, ang = azar.uniform(.2, .8) * w, azar.uniform(-.5, .5)
        d = (xx - x0) * np.cos(ang) + (yy - h / 2) * np.sin(ang)
        a += (np.exp(-(d / 2.5) ** 2) * 22 - np.exp(-((d - 7) / 6) ** 2) * 14)[..., None]
    if borde:
        margen = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        mugre = np.exp(-margen / (min(w, h) * .05)) * (.3 + .7 * ruido(w, h, 25))
        a = a * (1 - .35 * mugre[..., None]) + np.array((90, 66, 40), np.float32) * .35 * mugre[..., None]
    chorreo = np.clip(ruido(w // 14 + 2, 2, 1) - .72, 0, 1)                            # regueros que bajan
    chorreo = np.asarray(Image.fromarray((chorreo[:1] * 255).astype(np.uint8)).resize((w, 1), Image.BICUBIC), np.float32) / 255
    a *= (1 - (chorreo * (1 - yy / h))[..., None] * .5)
    sale = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if alfa:
        sale.putalpha(alfa)
    return sale


def cartel(nombre, w, h, lineas, pie):
    im = Image.new('RGB', (w, h), PAPEL)
    d = ImageDraw.Draw(im)
    d.rectangle((34, 34, w - 34, h - 34), outline=ROJO, width=18)
    d.rectangle((66, 66, w - 66, h - 66), outline=ROJO, width=5)
    y = 90
    for cadena, fnt, alto, color, fondo in lineas:
        if fondo:
            d.rectangle((66, y - 4, w - 66, y + alto + 30), fill=fondo)
        ajustado(d, cadena, fnt, w / 2, y + alto / 2 + 13, w - 190, alto, color)
        y += alto + 52
    ajustado(d, pie, 'arialbd.ttf', w / 2, h - 122, w - 220, 46, TINTA)
    envejecer(im).save(DEST / f'{nombre}.png')


cartel('oferta', 1400, 1160, [('OFERTA', 'impact.ttf', 330, ROJO, None), ('MUEBLES', 'impact.ttf', 260, PAPEL, ROJO),
                               ('DESDE 9,99', 'ariblk.ttf', 170, TINTA, None)], 'Hasta fin de existencias. No se admiten devoluciones.')
cartel('liquidacion', 1600, 1000, [('¡LIQUIDACIÓN!', 'impact.ttf', 230, PAPEL, ROJO), ('TODO DEBE', 'impact.ttf', 230, ROJO, None),
                                    ('IRSE HOY', 'impact.ttf', 230, ROJO, None)], 'ALMACENES LUCERO  ·  todo para el hogar')


def pegatina(nombre, cadena, fondo, color):
    n = 768
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6, 6, n - 7, n - 7), fill=PAPEL + (255,))
    d.ellipse((24, 24, n - 25, n - 25), fill=fondo + (255,))
    d.ellipse((58, 58, n - 59, n - 59), outline=color + (255,), width=7)
    ajustado(d, cadena, 'impact.ttf', n / 2, n / 2, n - 200, 290, color + (255,))
    ajustado(d, 'ÚLTIMOS DÍAS', 'arialbd.ttf', n / 2, n * .77, n * .5, 44, color + (255,))
    envejecer(im, 1, False).save(DEST / f'{nombre}.png')


pegatina('peg_50', '-50%', ROJO, PAPEL)
pegatina('peg_70', '-70%', AMARILLO, ROJO)
pegatina('peg_2x1', '2x1', AMARILLO, ROJO)
pegatina('peg_30', '-30%', AMARILLO, ROJO)
pegatina('peg_hoy', 'HOY', ROJO, PAPEL)


def banda(nombre, cadena, w, h, fondo, color):
    im = Image.new('RGB', (w, h), fondo)
    d = ImageDraw.Draw(im)
    d.rectangle((24, 24, w - 24, h - 24), outline=color, width=8)
    ajustado(d, cadena, 'impact.ttf', w / 2, h / 2, w - 150, int(h * .62), color)
    envejecer(im, 3).save(DEST / f'{nombre}.png')


banda('hogar', 'HOGAR  Y  MENAJE', 1800, 360, ROJO, PAPEL)
banda('muebles', 'MUEBLES', 1400, 360, ROJO, PAPEL)
banda('electronica', 'ELECTRÓNICA', 1700, 360, ROJO, PAPEL)
banda('almacen', 'ALMACÉN', 1300, 360, ROJO, PAPEL)
banda('ofertas', 'OFERTAS  -50 %', 1700, 360, ROJO, PAPEL)
banda('ultimos', '¡ÚLTIMOS DÍAS!', 2000, 500, PAPEL, ROJO)
banda('todo50', 'TODO AL 50 %', 2000, 500, PAPEL, ROJO)
banda('asiento', 'LUCERO', 700, 280, ROJO, PAPEL)
print('OK', len(list(DEST.glob('*.png'))))
