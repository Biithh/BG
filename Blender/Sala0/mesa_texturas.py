# Pantallas, esferas, etiquetas y serigrafías de la mesa: python mesa_texturas.py  (Pillow + NumPy) -> Mesa/*.png
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from mesa_datos import *
AQUI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(AQUI, "Mesa"); os.makedirs(S, exist_ok=True)
random.seed(4); rng = np.random.default_rng(4)
def F(n, t): return ImageFont.truetype("C:/Windows/Fonts/" + n + ".ttf", int(t))
def guarda(im, n): im.save(os.path.join(S, n + ".png")); print(n, im.size)
def brillo(im, *radios):
    r = im
    for q, k in radios: r = ImageChops.add(r, im.filter(ImageFilter.GaussianBlur(q)).point(lambda v, k=k: int(v * k)))
    return r

# --- Serigrafía: color base pintado + rótulos + suciedad alrededor de los mandos
def panel(n, D, base, tinta, fino):
    W, H = D["w"] * PPM, D["h"] * PPM
    im = Image.new("RGB", (W, H), base); g = ImageDraw.Draw(im)
    P = lambda x, z: (x * PPM, H - z * PPM)
    def txt(x, z, t, mm=2.6, col=tinta, f="arialbd", a="mm"): g.text(P(x, z), t, font=F(f, mm * PPM * 1.42), fill=col, anchor=a)
    def linea(p, q, a=.3, col=fino): g.line([P(*p), P(*q)], fill=col, width=int(a * PPM))
    def dial(x, z, r, textos, a0=-135, a1=135, sep=5.4, mm=2.0):
        k = len(textos)
        for i, t in enumerate(textos):
            a = math.radians(a0 + (a1 - a0) * i / (k - 1)); s, c = math.sin(a), math.cos(a)
            linea((x + s * (r * 1.2 + .7), z + c * (r * 1.2 + .7)), (x + s * (r * 1.2 + 2.0), z + c * (r * 1.2 + 2.0)), .28, tinta)
            if t: txt(x + s * (r * 1.2 + sep - .6), z + c * (r * 1.2 + sep - .6), t, mm, f="arial")
    if n == "osc":
        txt(20, 154, "OSCILOSCOPIO  DOBLE TRAZA", 3.0, a="lm"); txt(158, 154, "20 MHz", 3.0, a="rm")
        for x0, x1, t in ((174, 220, "CANAL 1"), (226, 272, "CANAL 2"), (278, 328, "HORIZONTAL")):
            g.rounded_rectangle([*P(x0, 145), *P(x1, 53)], 18, outline=fino, width=3)
            g.rectangle([*P(x0 + 9, 147), *P(x1 - 9, 143)], fill=base); txt((x0 + x1) / 2, 145, t, 2.7)
        v = ["5", "2", "1", ".5", ".2", ".1", "50", "20", "10"]
        for x, z, r, a, t in D["grandes"][:2]: dial(x, z, r, v)
        x, z, r, a, t = D["grandes"][2]; dial(x, z, r, [".5", ".2", ".1", "50", "20", "10", "5", "2", "1", ".5"])
        for x, z, r, a, t in D["grandes"]: txt(x, z + 27.5, t, 2.2)
        for x, z, r, a, t in D["peq"]:
            dial(x, z, r, [""] * 9, mm=1); txt(x, z + (13.2 if z > 100 else 11.2), t, 1.9)
        for x, z, t in D["toggles"]: txt(x, z + 9.5, "CA", 1.9); txt(x, z - 9, "CC", 1.9)
        for x, z, t in D["bnc"]: txt(x, z + 11.2, t, 2.3); txt(x + 10, z - 7, "1MΩ", 1.6, f="arial")
        txt(28, 27.5, "RED", 2.2)
    if n == "med":
        txt(20, 125, "MEDIDOR DE CAMPO", 3.0, a="lm"); txt(272, 125, "MOD. 7-B", 2.6, a="rm")
        x, z, r, a, t = D["grandes"][0]; dial(x, z, r, ["APAG", "300", "100", "30", "10", "3", "1", ".3"], -140, 140, 7, 2.5); txt(x, z + 36, "ESCALA  µT", 2.5)
        x, z, r, a, t = D["peq"][0]; dial(x, z, r, [str(i) for i in range(0, 11)], mm=1.8); txt(x, z + 21, t, 2.3)
        for x, z, t in D["toggles"]: txt(x, z - 11, t, 2.1)
        for (x, z, c), t in zip(D["bornas"], ("SONDA A", "", "SONDA B", "")):
            if t: txt(x + 13, z + 11.5, t, 2.2); linea((x - 6, z + 11.5), (x + 2, z + 11.5)); linea((x + 24, z + 11.5), (x + 32, z + 11.5))
    if n == "gen":
        txt(20, 73.5, "GENERADOR / FRECUENCÍMETRO", 2.8, a="lm"); txt(172, 73.5, "0,1 Hz – 80 MHz", 2.3, a="rm")
        for (x, z), t in zip(D["funciones"], D["nombres"]): txt(x, z - 8.6, t, 1.9)
        txt(226, 73.5, "ENTRADA DE DATOS", 2.2)
        x, z, r, a, t = D["grandes"][0]; dial(x, z, r, [""] * 21, mm=1); txt(x, 73.5, t, 2.2)
        x, z, r, a, t = D["peq"][0]; dial(x, z, r, [""] * 9); txt(x, 68, t, 1.9)
        for x, z, t in D["bnc"]: txt(x, z + 11, t, 2.1); 
        txt(376, 68, "RED", 1.9); linea((186, 8), (186, 70)); linea((274, 8), (274, 70))
    # desgaste: grasa de dedos, arañazos finos y moteado de la pintura
    a = np.asarray(im).astype(np.float32); suc = Image.new("L", (W // 4, H // 4), 0); gs = ImageDraw.Draw(suc)
    q = PPM / 4
    for m in D["grandes"] + D["peq"]:
        x, z, r = m[:3]; R = r * 1.45 * q; cx, cy = x * q, (D["h"] - z) * q
        gs.ellipse([cx - R, cy - R * .9, cx + R, cy + R * 1.25], fill=48)
    for x0 in range(60): 
        cx, cy = random.random() * W / 4, random.random() * H / 4; R = random.uniform(5, 45); gs.ellipse([cx - R, cy - R, cx + R, cy + R], fill=random.randint(4, 14))
    gs.rectangle([0, 0, W, 8], fill=90); gs.rectangle([0, H / 4 - 12, W, H], fill=85); gs.rectangle([0, 0, 7, H], fill=60); gs.rectangle([W / 4 - 7, 0, W, H], fill=60)
    s = np.asarray(suc.filter(ImageFilter.GaussianBlur(11)).resize((W, H), Image.BICUBIC)).astype(np.float32)[..., None] / 255
    ru = sum(k * np.asarray(Image.fromarray(rng.integers(0, 255, (H // c + 3, W // c + 3), dtype=np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) for c, k in ((330, .45), (120, .27), (37, .17), (9, .11)))[..., None] / 255
    a *= 1 - s * (.45 + .5 * ru); a = a * (1 - s * .12) + np.array([70, 55, 32]) * s * .12
    a += rng.normal(0, 1.6, (H, W, 1))
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); g = ImageDraw.Draw(im, "RGBA")
    for _ in range(70):
        x, y = random.random() * W, random.random() * H; an = random.gauss(0, .5); l = random.uniform(15, 190)
        g.line([x, y, x + l * math.cos(an), y + l * math.sin(an)], fill=(255, 250, 235, random.randint(14, 60)) if random.random() < .6 else (25, 20, 15, random.randint(14, 60)), width=random.choice([1, 1, 2]))
    guarda(im, "panel_" + n)
panel("osc", OSC, (176, 171, 153), (32, 34, 38), (84, 88, 92))
panel("med", MED, (92, 98, 97), (226, 224, 210), (168, 170, 162))
panel("gen", GEN, (62, 61, 59), (222, 217, 200), (140, 136, 126))

# --- Tubo del osciloscopio: retícula grabada y dos trazas con halo de fósforo
W, H = 1380, 1100; luz = Image.new("L", (W, H), 0); g = ImageDraw.Draw(luz); ss = np.linspace(-20, W + 20, 2600)
u = ss / W
y1 = H * .33 - 95 * np.sin(u * 2 * math.pi * 4.2 + .6) * (1 + .35 * np.sin(u * 2 * math.pi * .7)) - 16 * np.sin(u * 2 * math.pi * 31) * np.exp(-((u - .62) / .09) ** 2) * 3.2 + rng.normal(0, 1.4, u.size)
y2 = H * .71 + 9 * np.sin(u * 2 * math.pi * 12) + rng.normal(0, 3.4, u.size); y2 -= 150 * np.exp(-((u - .62) / .012) ** 2) - 70 * np.exp(-((u - .645) / .012) ** 2)
for y, w, c in ((y1, 5, 235), (y2, 5, 200)): g.line(list(zip(ss, y)), fill=c, width=w, joint="curve")
luz = np.asarray(brillo(luz.filter(ImageFilter.GaussianBlur(1.6)), (9, .55), (38, .5))).astype(np.float32) / 255
ret = Image.new("L", (W, H), 0); g = ImageDraw.Draw(ret); mx, my = 60, 46; dx, dy = (W - 2 * mx) / 10, (H - 2 * my) / 8
for i in range(11): g.line([mx + i * dx, my, mx + i * dx, H - my], fill=255 if i in (0, 5, 10) else 170, width=3)
for i in range(9): g.line([mx, my + i * dy, W - mx, my + i * dy], fill=255 if i in (0, 4, 8) else 170, width=3)
for i in range(51): g.line([mx + i * dx / 5, H / 2 - 9, mx + i * dx / 5, H / 2 + 9], fill=230, width=3)
for i in range(41): g.line([W / 2 - 9, my + i * dy / 5, W / 2 + 9, my + i * dy / 5], fill=230, width=3)
ret = np.asarray(ret).astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W]; vin = 1 - .55 * (((xx / W - .5) * 2) ** 2 + ((yy / H - .5) * 2) ** 2) / 2
col = (np.array([.010, .040, .032]) * vin[..., None] + luz[..., None] * np.array([.30, 1.0, .72]) + (luz[..., None] ** 3) * np.array([.5, .3, .4])) * (1 - .62 * ret[..., None]) + ret[..., None] * np.array([.05, .15, .12]) * vin[..., None]
guarda(Image.fromarray((col.clip(0, 1) * 255).astype(np.uint8)), "crt")

# --- Visor fluorescente de siete segmentos (con segmentos apagados visibles y rejilla)
W, H = 1520, 340; enc = Image.new("L", (W, H), 0); fan = Image.new("L", (W, H), 0); ge, gf = ImageDraw.Draw(enc), ImageDraw.Draw(fan)
SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", " ": "", "-": "g"}
def digito(x, y, w, h, ch, punto=False):
    t = 15; k = .1; q = lambda px, py: (x + px + (h - py) * k, y + py)
    def hz(yy): return [q(8, yy), q(8 + t / 2, yy - t / 2), q(w - 8 - t / 2, yy - t / 2), q(w - 8, yy), q(w - 8 - t / 2, yy + t / 2), q(8 + t / 2, yy + t / 2)]
    def ve(xx, y0, y1): return [q(xx, y0), q(xx + t / 2, y0 + t / 2), q(xx + t / 2, y1 - t / 2), q(xx, y1), q(xx - t / 2, y1 - t / 2), q(xx - t / 2, y0 + t / 2)]
    s = dict(a=hz(t / 2), g=hz(h / 2), d=hz(h - t / 2), f=ve(t / 2, 10, h / 2 - 3), b=ve(w - t / 2, 10, h / 2 - 3), e=ve(t / 2, h / 2 + 3, h - 10), c=ve(w - t / 2, h / 2 + 3, h - 10))
    for n, p in s.items():
        gf.polygon(p, fill=255)
        if n in SEG[ch]: ge.polygon(p, fill=255)
    e = [x + w + 6, y + h - 16, x + w + 21, y + h - 1]; gf.ellipse(e, fill=255)
    if punto: ge.ellipse(e, fill=255)
for i, (c, p) in enumerate([(" ", 0), ("6", 0), ("2", 1), ("4", 0), ("1", 0), ("8", 1), ("0", 0), ("7", 0), ("3", 0)]): digito(70 + i * 131, 96, 88, 170, c, p)
for x, t, on in ((80, "EXT", 0), (230, "BARR", 0), (400, "PUERTA", 1), (620, "MEM", 0), (780, "ENGANCHE", 1), (1050, "ERR", 0)):
    gf.text((x, 34), t, font=F("arialbd", 34), fill=255)
    if on: ge.text((x, 34), t, font=F("arialbd", 34), fill=255)
for y, t, on in ((96, "MHz", 1), (156, "kHz", 0), (216, "Hz", 0)):
    gf.text((1290, y), t, font=F("arialbd", 50), fill=255)
    if on: ge.text((1290, y), t, font=F("arialbd", 50), fill=255)
e = np.asarray(brillo(enc.filter(ImageFilter.GaussianBlur(1.2)), (8, .28), (30, .22))).astype(np.float32)[..., None] / 255; f = np.asarray(fan).astype(np.float32)[..., None] / 255
rej = np.ones((H, W, 1), np.float32); rej[::9] *= .72; rej[:, ::9] *= .8
guarda(Image.fromarray(((np.array([.012, .017, .016]) + f * .022 + e * np.array([.28, 1.0, .80]) * rej).clip(0, 1) * 255).astype(np.uint8)), "vfd")

# --- Esferas de los medidores de aguja (pivote en el centro, 8 mm por debajo del borde inferior)
def esfera(n, marcas, unidad, sub, rojo):
    k = 10; W, H = 1120, 760; im = Image.new("RGB", (W, H), (226, 215, 184)); g = ImageDraw.Draw(im); cx, cy = W / 2, H + 40
    pol = lambda a, r: (cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))
    R = 590; g.arc([cx - R, cy - R, cx + R, cy + R], -90 - 45, -90 + 45, fill=(28, 26, 24), width=5)
    g.arc([cx - R - 17, cy - R - 17, cx + R + 17, cy + R + 17], -90 + rojo, -90 + 45, fill=(168, 34, 24), width=15)
    N = (len(marcas) - 1) * 5
    for i in range(N + 1):
        a = -45 + 90 * i / N; g.line([pol(a, R), pol(a, R + (46 if i % 5 == 0 else 26))], fill=(28, 26, 24), width=6 if i % 5 == 0 else 3)
    for i, t in enumerate(marcas):
        a = -45 + 90 * i / (len(marcas) - 1); g.text(pol(a, R + 78), t, font=F("arialbd", 44), fill=(168, 34, 24) if a >= rojo else (28, 26, 24), anchor="mm")
    R2 = 520; g.arc([cx - R2, cy - R2, cx + R2, cy + R2], -135, -45, fill=(120, 40, 30), width=3)
    for i in range(41):
        a = -45 + 90 * i / 40; g.line([pol(a, R2), pol(a, R2 - (24 if i % 10 == 0 else 13))], fill=(120, 40, 30), width=3)
    g.text((cx, H - 250), unidad, font=F("arialbd", 92), fill=(28, 26, 24), anchor="mm"); g.text((cx, H - 165), sub, font=F("arial", 32), fill=(60, 55, 48), anchor="mm")
    g.text((60, H - 60), "CL. 1,5  ⊥", font=F("seguisym", 28), fill=(60, 55, 48), anchor="lm")
    a = np.asarray(im).astype(np.float32); yy, xx = np.mgrid[0:H, 0:W]; b = np.minimum.reduce([xx, W - xx, yy, H - yy]) / 170
    a *= (1 - .22 * np.exp(-b * 2))[..., None] * np.array([1, .985, .94]); a += rng.normal(0, 1.5, (H, W, 1)); guarda(Image.fromarray(a.clip(0, 255).astype(np.uint8)), n)
esfera("esfera_a", ["0", "2", "4", "6", "8", "10"], "µT", "CAMPO MAGNÉTICO", 27); esfera("esfera_b", ["-20", "-10", "-5", "0", "+3"], "dB", "NIVEL DE RUIDO", 22.5)

# --- Pantalla del portátil: programa de registro en modo VGA (640 x 480, píxel visible)
w, h = 640, 480; im = Image.new("RGB", (w, h), (20, 34, 92)); g = ImageDraw.Draw(im); g.fontmode = "1"
f = F("consola", 13); fb = F("consolab", 13); C = (206, 212, 214); A = (232, 208, 96); V = (112, 222, 150)
g.rectangle([0, 0, w, 19], fill=(176, 180, 180)); g.text((8, 3), "Archivo  Canales  Registro  Ayuda", font=f, fill=(16, 16, 20)); g.text((w - 8, 3), "REGISTRO v2.1", font=fb, fill=(16, 16, 20), anchor="ra")
def caja(x0, y0, x1, y1, t):
    g.rectangle([x0, y0, x1, y1], outline=C); g.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], outline=C); g.rectangle([x0 + 14, y0 - 4, x0 + 26 + g.textlength(t, font=fb), y0 + 9], fill=(20, 34, 92)); g.text((x0 + 20, y0 - 6), t, font=fb, fill=A)
caja(10, 36, 412, 262, "SEÑAL CANAL A"); caja(424, 36, 630, 262, "LECTURAS"); caja(10, 282, 630, 446, "DIARIO")
for x in range(30, 400, 37): g.line([x, 48, x, 250], fill=(44, 62, 128))
for y in range(60, 252, 27): g.line([22, y, 400, y], fill=(44, 62, 128))
t = np.linspace(0, 1, 378); y = 150 - 34 * np.sin(t * 29) * (1 + .4 * np.sin(t * 5)) - 78 * np.exp(-((t - .7) / .018) ** 2) + rng.normal(0, 3, t.size); g.line([(22 + i, v) for i, v in enumerate(y)], fill=V)
for i, (a, b) in enumerate([("Frecuencia", "62.418"), ("Campo   uT", "  4.70"), ("Ruido   dB", " -8.20"), ("Temp.    C", " 21.40"), ("Presión hPa", "  1013"), ("Muestras", " 48213")]):
    g.text((438, 58 + i * 23), a, font=f, fill=C); g.text((618, 58 + i * 23), b, font=fb, fill=V if i else A, anchor="ra")
g.rectangle([438, 218, 616, 234], outline=C); g.rectangle([440, 220, 562, 232], fill=V); g.text((438, 238), "Disco 69%", font=f, fill=C)
for i, (a, b) in enumerate([("02:11:40", "Inicio de captura. Canales A y B activos."), ("02:26:03", "Nivel estable. Sin variaciones."), ("02:41:17", "Pico en canal A. Duración 0,4 s."), ("02:41:18", "Pico repetido en canal B. Mismo perfil."), ("02:58:52", "Nivel estable."), ("03:14:09", "Esperando señal...")]):
    g.text((24, 296 + i * 23), a, font=f, fill=A); g.text((104, 296 + i * 23), b, font=f, fill=C)
g.rectangle([240, 413, 248, 426], fill=C)
g.rectangle([0, 460, w, 480], fill=(176, 180, 180)); g.text((8, 463), "F1 Ayuda   F2 Marcar   F5 Pausa   F10 Salir", font=f, fill=(16, 16, 20)); g.text((w - 8, 463), "03:14:22", font=fb, fill=(16, 16, 20), anchor="ra")
im = im.resize((w * 3, h * 3), Image.NEAREST); a = np.asarray(im).astype(np.float32); a[::3] *= .84; a[:, ::3] *= .88
yy, xx = np.mgrid[0:h * 3, 0:w * 3]; a *= (.80 + .2 * np.cos((xx / (w * 3) - .45) * 2.2) - .10 * yy / (h * 3))[..., None]; a = a * .9 + np.array([16, 18, 24])
guarda(Image.fromarray(a.clip(0, 255).astype(np.uint8)), "portatil")

# --- Etiquetas
def etiqueta(n, W, H, fondo, dib):
    im = Image.new("RGB", (W, H), fondo); g = ImageDraw.Draw(im); dib(g); a = np.asarray(im).astype(np.float32)
    ru = np.asarray(Image.fromarray(rng.integers(0, 255, (7, 9), dtype=np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32)[..., None] / 255
    guarda(Image.fromarray((a * (.80 + .2 * ru) + rng.normal(0, 2, (H, W, 1))).clip(0, 255).astype(np.uint8)), n)
def cal(g):
    g.rectangle([0, 0, 600, 92], fill=(38, 92, 62)); g.text((300, 46), "CALIBRADO", font=F("arialbd", 60), fill=(236, 232, 214), anchor="mm")
    for i, (a, b) in enumerate([("FECHA", "14-03-96"), ("PRÓXIMA", "14-03-97"), ("TÉCN.", "R. M.")]):
        g.text((26, 120 + i * 78), a, font=F("arialbd", 34), fill=(38, 60, 50)); g.line([200, 162 + i * 78, 574, 162 + i * 78], fill=(120, 130, 120), width=3); g.text((215, 104 + i * 78), b, font=F("segoesc", 44), fill=(28, 38, 110))
etiqueta("et_cal", 600, 360, (226, 222, 202), cal)
def inv(g):
    g.rectangle([10, 10, 710, 230], outline=(30, 30, 30), width=5); g.text((360, 46), "INVENTARIO", font=F("arialbd", 36), fill=(30, 30, 30), anchor="mm"); x = 50
    while x < 660: q = random.choice([4, 4, 8, 12]); g.rectangle([x, 76, x + q, 166], fill=(25, 25, 25)); x += q + random.choice([5, 5, 9])
    g.text((360, 198), "0 0 4 1 2 - 7", font=F("consolab", 40), fill=(30, 30, 30), anchor="mm")
etiqueta("et_inv", 720, 240, (196, 198, 196), inv)
etiqueta("et_cinta", 900, 130, (30, 30, 34), lambda g: g.text((450, 65), "N O   A P A G A R", font=F("arialbd", 74), fill=(222, 220, 212), anchor="mm"))
