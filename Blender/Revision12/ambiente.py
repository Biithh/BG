# Cartógrafo · Revisión 11 · Sonido ambiente sintético de los Backrooms
# python Blender/Revision10/ambiente.py  (NumPy). Genera WAV en bucle sin costuras.
import numpy as np, wave
from pathlib import Path
OUT = Path(__file__).resolve().parent / 'Audio'; OUT.mkdir(exist_ok=True)
SR = 48000; rng = np.random.default_rng(10)

def write(name, x):
    x = x / (np.abs(x).max() + 1e-9) * .8
    st = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as w:
        w.setnchannels(st.shape[1] if st.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

def loopable(x, fade=SR):
    # mezcla el final sobre el principio para un bucle continuo
    a = np.linspace(0, 1, fade)[:, None] if x.ndim > 1 else np.linspace(0, 1, fade)
    y = x[:-fade].copy(); y[:fade] = y[:fade] * a + x[-fade:] * (1 - a); return y

def colored(n, alpha):
    f = np.fft.rfft(rng.standard_normal(n)); k = np.arange(len(f)); k[0] = 1
    return np.fft.irfft(f / k ** alpha, n)

t = np.arange(SR * 20) / SR
# 1. Zumbido de fluorescentes: 100 Hz (red 50 Hz) con armónicos y chisporroteo
hum = sum(a * np.sin(2 * np.pi * 100 * h * t + h) for h, a in [(1, 1), (2, .45), (3, .3), (5, .12), (7, .06)])
hum *= 1 + .08 * np.sin(2 * np.pi * .13 * t)
buzz = colored(len(t), .2) * (1 + np.sign(np.sin(2 * np.pi * 100 * t))) * .04
write('Fluorescente', loopable(hum * .6 + buzz)[:, None].repeat(2, 1))
# 2. Tono de sala: ruido rosado/marrón grave, estéreo descorrelado
room = np.stack([colored(len(t), .9), colored(len(t), .9)], 1)
write('Sala', loopable(room))
# 3. Parpadeo: chasquidos irregulares del cebador sobre el zumbido
fl = hum * .3
for c in rng.uniform(.5, 19, 14):
    i = int(c * SR); L = int(rng.uniform(.03, .25) * SR)
    fl[i:i + L] *= rng.uniform(0, .3)
    fl[i:i + 300] += rng.standard_normal(min(300, len(fl) - i)) * .8
write('Parpadeo', fl[:, None].repeat(2, 1))
# 4. Máquina expendedora: compresor grave con arranques suaves
comp = (np.sin(2 * np.pi * 47 * t) + .4 * np.sin(2 * np.pi * 94 * t) + colored(len(t), 1.2) * .15)
comp *= .75 + .25 * np.sin(2 * np.pi * .05 * t) ** 2
write('Maquina', loopable(comp)[:, None].repeat(2, 1))
# 5. Televisor sin señal: ruido blanco filtrado y pitido de línea a 15,7 kHz
tv = colored(len(t), .1) * .5 + np.sin(2 * np.pi * 15734 * t) * .02
write('Television', loopable(tv)[:, None].repeat(2, 1))
# 6. Descubrimiento: acorde breve y suave al encontrar un lugar emblemático
t6 = np.arange(int(SR * 4.5)) / SR
env = (1 - np.exp(-t6 * 6)) * np.exp(-t6 * .9)
ch = sum(a * np.sin(2 * np.pi * f * t6 + .3 * np.sin(2 * np.pi * .7 * t6)) for f, a in [(220, 1), (277.2, .6), (329.6, .7), (440, .35), (554.4, .2)])
dl = int(.21 * SR); ch2 = ch.copy(); ch2[dl:] += ch[:-dl] * .35
write('Descubrimiento', np.stack([ch * env, ch2 * env], 1))
print('Audio en', OUT)
