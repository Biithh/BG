"""Sintetiza los sonidos de la máquina de entrega en Fuente/Maquina. Solo necesita numpy:  python Herramientas/hacer_maquina.py"""
import wave
from pathlib import Path
import numpy as np

SALIDA = Path(__file__).resolve().parents[1] / 'Fuente/Maquina'
HZ = 44100
r = np.random.default_rng(4)


def banda(n, lo, hi):
    f = np.fft.rfftfreq(n, 1 / HZ)
    e = np.fft.rfft(r.normal(size=n)) * (f / lo) ** 2 / (1 + (f / lo) ** 2) / (1 + (f / hi) ** 4)
    x = np.fft.irfft(e, n)
    return x / np.abs(x).max()


def golpe(dura, tonos, cae, ruido=.6, lo=400, hi=5000):
    """Chapa: unos modos que no guardan armonía y un chasquido."""
    t = np.arange(int(dura * HZ)) / HZ
    x = sum(v * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * cae * (1 + f / 2500)) for f, v in tonos)
    return x + ruido * banda(len(t), lo, hi) * np.exp(-t * cae * 3)


def poner(y, x, en, v):
    i = int(en * HZ)
    k = min(len(x), len(y) - i)
    if k > 0:
        y[i:i + k] += x[:k] * v


def motor(n, giro):
    """Zumbido de motor pequeño con reductora; `giro` 0..1 a lo largo del tiempo."""
    fase = np.cumsum(giro) / HZ * 2 * np.pi
    x = sum(v * np.sin(fase * f + k) for k, (f, v) in enumerate(((50, .5), (100, 1), (150, .35), (212, .45), (437, .18), (890, .10))))
    return (x + .35 * banda(n, 300, 2600)) * giro


def guardar(nombre, x, pico=.7):
    n = int(.01 * HZ)
    x[-n * 4:] *= np.linspace(1, 0, n * 4)
    x[:n // 4] *= np.linspace(0, 1, n // 4)
    x = np.tanh(x / np.abs(x).max() * 1.4)
    x = x / np.abs(x).max() * pico
    SALIDA.mkdir(parents=True, exist_ok=True)
    with wave.open(str(SALIDA / (nombre + '.wav')), 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(HZ)
        w.writeframes((x * 32767).astype('<i2').tobytes())


# La persiana: motor, una lama que entra en la guía cada poco y el tope al final.
n = int(2.1 * HZ)
t = np.arange(n) / HZ
giro = np.clip(t / .18, 0, 1) * np.clip((1.75 - t) / .15, 0, 1)
y = motor(n, giro) * .30 + banda(n, 900, 5200) * giro * .10
avance = np.clip(t / 1.7, 0, 1)
avance = avance * avance * (3 - 2 * avance)
for i in range(1, 34):
    cuando = t[np.searchsorted(avance, i / 34)]
    poner(y, golpe(.16, [(f * r.uniform(.96, 1.04), v) for f, v in ((620, .5), (1130, .4), (1870, .3), (3050, .18))], 38), cuando + r.uniform(0, .008), r.uniform(.22, .42))
poner(y, golpe(.4, ((92, 1), (188, .6), (410, .35), (930, .2)), 13), 1.68, .8)
guardar('MaquinaPersiana', y)
# El paquete sobre los rodillos.
n = int(1.6 * HZ)
t = np.arange(n) / HZ
v = np.sin(np.pi * np.clip(t / 1.35, 0, 1)) ** .7
y = motor(n, v * .8 + 1e-4) * .16 + banda(n, 180, 1500) * v * .5
for c in np.linspace(.12, 1.2, 9):
    poner(y, golpe(.12, ((240, .7), (530, .4), (1250, .15)), 45, .5, 150, 2200), c + r.uniform(-.02, .02), r.uniform(.3, .5))
poner(y, golpe(.25, ((110, 1), (190, .5)), 24, .7, 80, 900), 1.27, .8)
guardar('MaquinaPaquete', y, .6)
# Aviso de pedido listo: dos pitidos de zumbador.
n = int(.62 * HZ)
t = np.arange(n) / HZ
y = np.zeros(n)
for a in (.02, .30):
    k = np.clip((t - a) / .008, 0, 1) * np.clip((a + .19 - t) / .012, 0, 1)
    y += k * (np.sin(2 * np.pi * 1040 * t) + .33 * np.sin(2 * np.pi * 3120 * t) + .12 * np.sin(2 * np.pi * 5200 * t))
guardar('MaquinaAviso', y, .45)
y = np.zeros(int(.7 * HZ))
poner(y, golpe(.6, ((74, 1), (131, .7), (322, .4), (705, .28), (1480, .15)), 10), 0, 1)
poner(y, golpe(.2, ((980, .5), (2100, .4)), 30), .09, .35)
guardar('MaquinaTope', y, .6)
