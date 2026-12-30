"""Fabrica las pisadas de Fuente/Pasos a partir de los sonidos CC0 de Kenney (Fuente/Pasos/origen).

Se ejecuta con el Python de Blender, que trae numpy y lee OGG:
    blender -b --factory-startup --python Herramientas/hacer_pisadas.py
Todas salen con la misma sonoridad (para que ninguna sobresalga) y sin graves que retumben ni agudos
que piquen; lo fuerte que suena cada movimiento se decide en SonidoNivel0.cpp.
"""
import wave
from pathlib import Path
import aud
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'Fuente' / 'Pasos'
ORIGEN = SALIDA / 'origen'
HZ = 44100


def leer(nombre):
    s = aud.Sound(str(ORIGEN / f'{nombre}.ogg'))
    m, hz = s.data().mean(axis=1).astype(np.float64), s.specs[0]
    if hz != HZ:
        m = np.interp(np.arange(int(len(m) * HZ / hz)) / HZ, np.arange(len(m)) / hz, m)
    return m / np.abs(m).max()


def tono(x, k):
    """k > 1 suena más agudo y corto; k < 1, más grave y largo."""
    return np.interp(np.arange(int(len(x) / k)) * k, np.arange(len(x)), x)


def filtrar(x, grave, agudo):
    n = len(x) + HZ // 4
    f = np.fft.rfftfreq(n, 1 / HZ)
    g = (f / grave) ** 2 / np.sqrt(1 + (f / grave) ** 4) / np.sqrt(1 + (f / agudo) ** 6)
    return np.fft.irfft(np.fft.rfft(x, n) * g, n)[:len(x)]


def mezclar(*capas):
    """Cada capa: (sonido, volumen, retraso en segundos)."""
    largo = max(int(r * HZ) + len(s) for s, _, r in capas)
    y = np.zeros(largo)
    for s, v, r in capas:
        i = int(r * HZ)
        y[i:i + len(s)] += s * v
    return y


def trozo(x, desde, dura, ataque=.012):
    """Un pedazo de un roce de ropa, con entrada y salida suaves."""
    y = x[int(desde * HZ):int((desde + dura) * HZ)].copy()
    a = int(ataque * HZ)
    y[:a] *= np.linspace(0, 1, a)
    y *= np.linspace(1, 0, len(y)) ** .6
    return y / np.abs(y).max()


def sonoridad(x):
    n = int(HZ * .1)
    x = np.pad(x, (0, max(0, n - len(x))))
    return max(np.sqrt(np.mean(x[i:i + n] ** 2)) for i in range(0, len(x) - n + 1, n // 8))


def acabar(x, grave, agudo):
    x = filtrar(x, grave, agudo)
    a, b = int(.002 * HZ), int(.025 * HZ)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b)
    for _ in range(3):                      # misma sonoridad, redondeando los picos sin recortarlos en seco
        x *= 10 ** (-14 / 20) / sonoridad(x)
        x = np.where(np.abs(x) > .5, np.sign(x) * (.5 + .28 * np.tanh((np.abs(x) - .5) / .28)), x)
    return x


def guardar(ruta, x, canales=1):
    with wave.open(str(ruta), 'wb') as w:
        w.setparams((canales, 2, HZ, len(x), 'NONE', ''))
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def hacer():
    moqueta = [leer(f'carpet{i}') for i in range(5)]
    pie = [leer(f'footstep0{i}') for i in (4, 5, 9)]          # los tres más redondos: dan cuerpo
    ropa = [leer(f'cloth{i}') for i in (1, 2, 3)]
    juegos = {}
    # Andar: talón y, enseguida, la punta más floja.
    juegos['Andar'] = [acabar(mezclar((moqueta[i], 1, 0), (moqueta[(i + 2) % 5], .38, .065 + .006 * i),
                                      (pie[i % 3], .16, 0)), 70, 5500) for i in range(5)]
    # Correr: un solo golpe, más lleno.
    juegos['Correr'] = [acabar(mezclar((tono(moqueta[i], .9), 1, 0), (pie[(i + 1) % 3], .42, 0),
                                       (trozo(ropa[i % 3], .05, .14), .10, .02)), 65, 5000) for i in range(5)]
    # Agachado: pisar despacio, apagado, con la ropa.
    juegos['Sigilo'] = [acabar(mezclar((tono(moqueta[i], .94), 1, 0), (trozo(ropa[i % 3], .04, .22, .04), .28, .02)), 80, 3000)
                        for i in range(5)]
    # Tumbado: solo el roce al arrastrarse.
    juegos['Roce'] = [acabar(trozo(ropa[i % 3], .02 + .09 * i, .28, .06), 120, 3500) for i in range(4)]
    # Impulso: la ropa y el empujón de los pies.
    juegos['Salto'] = [acabar(mezclar((trozo(ropa[i], 0, .2, .03), .55, 0), (tono(moqueta[i + 1], 1.06), 1, .015)), 90, 4500)
                       for i in range(3)]
    # Aterrizaje: los dos pies casi a la vez, con peso.
    juegos['Caida'] = [acabar(mezclar((tono(moqueta[i], .8), 1, 0), (tono(moqueta[i + 2], .86), .8, .032 + .008 * i),
                                      (tono(pie[i], .82), .6, 0), (trozo(ropa[i], .08, .24, .03), .16, .05)), 55, 4000)
                       for i in range(3)]
    for nombre, lista in juegos.items():
        for i, x in enumerate(lista):
            guardar(SALIDA / f'Pisada_{nombre}{i}.wav', x)
        print('PISADAS', nombre, len(lista), 'pico %.2f' % max(np.abs(x).max() for x in lista))
    return juegos


if __name__ == '__main__':
    hacer()
