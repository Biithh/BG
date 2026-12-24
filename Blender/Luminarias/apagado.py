"""Animación de cómo se apagan los tubos de la luminaria, con sonido. Se ejecuta por MCP.

    exec(codigo, {'__file__': ruta, 'PASO': 'pasadas' | 'sonido' | 'fotogramas' | 'video', 'TRAMO': (0, 100)})

La luz es aditiva: se renderiza una vez cada tubo en cada estado (encendido, resplandor del fósforo,
cátodos) y cada fotograma es la suma con su intensidad. Así no hay ruido que baile entre fotogramas.
"""
import bpy, math, random, tempfile, wave
import numpy as np
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
VISTAS = AQUI / 'Vistas'
TMP = Path(tempfile.gettempdir()) / 'bg_apagado'
TMP.mkdir(exist_ok=True)
FPS, DURA = 30, 9.5
ANCHO, ALTO = 1280, 800
PASO = globals().get('PASO', '')

# ------------------------------------------------------------------ línea de tiempo
# Por tubo (índice en XT; en la vista, de izquierda a derecha son 3, 2, 1, 0): (desde, hasta, intensidad)
ARCO = [
    [(0, 3.60, 1.)],
    [(0, 5.30, 1.), (5.36, 5.44, .5), (5.70, 5.73, .8), (5.90, 6.00, .45)],
    [(0, 1.20, 1.), (1.27, 1.33, .8), (1.50, 1.53, .5), (1.70, 1.90, .9), (1.93, 1.97, .4),
     (2.35, 2.38, .7), (2.42, 2.50, .35), (2.80, 2.90, .6)],
    [(0, 4.30, 1.), (4.37, 4.45, .7), (4.52, 4.55, .3)],
]


def luz_de(i, t):
    """(arco, resplandor del fósforo, brillo de los cátodos) del tubo i en el segundo t."""
    tramos = ARCO[i]
    for a, b, v in tramos:
        if a <= t < b:
            temblor = 1 + .05 * math.sin(t * 251 + i) * (len(tramos) > 1 and t > tramos[0][1])
            fallando = len(tramos) > 1 and t > tramos[0][1]
            return v * temblor, 0., .5 if fallando else 0.
    a, b, v = max((x for x in tramos if x[1] <= t), key=lambda x: x[1])
    dt, final = t - b, tramos[-1][1]
    cola = .35 * v * math.exp(-dt / .045)                       # el arco muere en centésimas
    fosforo = .72 * math.exp(-dt / .30) + .28 * math.exp(-dt / 1.7)
    if t < final:                                               # el cebador sigue intentándolo
        catodo = .75 + .25 * math.sin(t * 43 + i * 2) * math.sin(t * 17)
    else:
        catodo = (1. if len(tramos) > 1 else .6) * math.exp(-(t - final) / .8)
    return cola, fosforo * (.45 + .55 * v), catodo


# ------------------------------------------------------------------ 1. pasadas de luz
def pasadas():
    ruta = AQUI / 'luminaria.py'
    m = {'__file__': str(ruta), 'HACER': []}
    exec(compile(ruta.read_text(encoding='utf-8'), str(ruta), 'exec'), m)
    S = m['S']
    m['luminaria']()
    m['ANTES'].hide_render = m['ANTES'].hide_viewport = True
    liso, nuevo, pon = m['liso'], m['nuevo'], m['pon']
    mate, tramo, ruido, coords = m['mate'], m['tramo'], m['ruido'], m['coords']

    apagado = liso('TuboFrio', (.50, .49, .43), .1)
    pon(next(n for n in apagado.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), 'Coat Weight', .5)

    def emisor(nombre, color, perfil):
        mat, nt, p = nuevo(nombre)
        v = coords(nt)
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(v, sep.inputs[0])
        ay = mate(nt, 'ABSOLUTE', sep.outputs['Y'])
        pon(p, 'Base Color', (.50, .49, .43, 1))
        pon(p, 'Roughness', .1)
        pon(p, 'Emission Color', (*color, 1))
        nt.links.new(perfil(nt, v, ay), p.inputs['Emission Strength'])
        return mat

    def perfil_fosforo(nt, v, ay):                              # a manchas, y los extremos se van antes
        manchas = tramo(nt, ruido(nt, v, 16, 6, .7), .36, .66, .25, 1.45)
        f = mate(nt, 'MULTIPLY', manchas, tramo(nt, ay, .30, .545, 1, .25))
        borde = nt.nodes.new('ShaderNodeLayerWeight')
        borde.inputs['Blend'].default_value = .35
        f = mate(nt, 'MULTIPLY', f, tramo(nt, borde.outputs['Facing'], .15, 1, 1, .45))
        return mate(nt, 'MULTIPLY', f, .42)

    def perfil_catodo(nt, v, ay):
        f = mate(nt, 'POWER', tramo(nt, ay, .470, .540), 2.)
        f = mate(nt, 'MULTIPLY', f, tramo(nt, ruido(nt, v, 55, 3), .3, .7, .6, 1.4))
        return mate(nt, 'MULTIPLY', f, 2.6)

    mats = dict(arco=m['M_TUBO'], resto=emisor('Fosforo', (.80, 1., .60), perfil_fosforo),
                catodo=emisor('Catodo', (1., .30, .045), perfil_catodo))

    tubos = sorted((o for o in m['NUEVA'].objects if o.name.split('.')[0] == 'tubo'), key=lambda o: o.location.x)
    panel = next(o for o in S.collection.all_objects if o.name.startswith('LUM_luz')).data
    rebote = next(o for o in S.collection.all_objects if o.name.startswith('LUM_rebote')).data
    S.camera = m['CAMARAS']['general']
    S.render.resolution_x, S.render.resolution_y = ANCHO, ALTO
    S.cycles.samples = 160
    S.render.image_settings.file_format = 'OPEN_EXR'
    S.render.image_settings.color_depth = '32'

    def una(nombre, activo=None, mat=None):
        for k, o in enumerate(tubos):
            o.data.materials[0] = mat if k == activo else apagado
        # a oscuras queda la luz de las lámparas vecinas, para que se siga viendo la luminaria
        panel.energy = 11 / 4 if mat == mats['arco'] else 0
        rebote.energy = 1.6 + (14 / 4 if mat == mats['arco'] else 0)
        S.render.filepath = str(TMP / (nombre + '.exr'))
        bpy.ops.render.render(write_still=True, scene=S.name)
        print('pasada', nombre)

    una('base')
    for i in range(4):
        for clave, mat in mats.items():
            una(f'{clave}{i}', i, mat)
    S.render.image_settings.file_format = 'PNG'
    S.render.image_settings.color_depth = '8'


# ------------------------------------------------------------------ 2. fotogramas
def leer(nombre):
    im = bpy.data.images.load(str(TMP / (nombre + '.exr')))
    a = np.empty(ANCHO * ALTO * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a


def fotogramas(desde, hasta):
    S = bpy.data.scenes['BG_Luminaria']
    base = leer('base')
    capas = [[np.maximum(leer(f'{c}{i}') - base, 0) for c in ('arco', 'resto', 'catodo')] for i in range(4)]
    for c in (c for tubo in capas for c in tubo):
        c[3::4] = 0
    S.render.image_settings.file_format = 'PNG'
    S.render.image_settings.color_mode = 'RGB'
    lienzo = bpy.data.images.new('LUM_lienzo', ANCHO, ALTO, alpha=True, float_buffer=True)
    for f in range(desde, min(hasta, int(DURA * FPS))):
        suma = base.copy()
        for i in range(4):
            for capa, v in zip(capas[i], luz_de(i, f / FPS)):
                if v > .002:
                    suma += capa * np.float32(v)
        suma[3::4] = 1
        lienzo.pixels.foreach_set(suma)
        lienzo.save_render(str(TMP / f'f{f:04d}.png'), scene=S)
    bpy.data.images.remove(lienzo)
    print('fotogramas', desde, min(hasta, int(DURA * FPS)))


# ------------------------------------------------------------------ 3. sonido
HZ = 44100


def cargar(ruta):
    with wave.open(str(ruta), 'rb') as w:
        assert w.getsampwidth() == 2
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        a = a.reshape(-1, w.getnchannels()).mean(1)
        n = int(len(a) * HZ / w.getframerate())
        return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def sonido():
    rng = np.random.default_rng(5)
    n = int(DURA * HZ)
    t = np.arange(n) / HZ
    mezcla = np.zeros(n, np.float32)

    def meter(trozo, cuando, pico):
        a = int(cuando * HZ)
        if a >= n:
            return
        trozo = trozo[:n - a] * (pico / max(1e-6, np.abs(trozo).max()))
        mezcla[a:a + len(trozo)] += trozo

    # zumbido de la reactancia: baja según se van apagando tubos
    zum = cargar(RAIZ / 'Assets' / 'Resources' / 'Reactancia20.wav')
    zum = np.tile(zum, n // len(zum) + 1)[:n]
    zum *= .024 / max(1e-6, np.sqrt(np.mean(zum ** 2)))
    env = np.array([sum(min(1., luz_de(i, x)[0]) for i in range(4)) / 4 for x in t[::441]])
    env = np.interp(t, t[::441], env)
    mezcla += zum * (env ** .7).astype(np.float32)

    cebador = cargar(RAIZ / 'Assets' / 'Resources' / 'Cebador20.wav')
    grave = np.interp(np.arange(0, len(cebador), .62), np.arange(len(cebador)), cebador).astype(np.float32)
    for i, tramos in enumerate(ARCO):
        for k, (a, b, v) in enumerate(tramos):
            if k:                                               # cada reencendido: chasquido y chisporroteo
                meter(cebador, a, .16 * (.5 + .5 * v))
                largo = int((b - a) * HZ)
                chispa = np.diff(rng.standard_normal(largo + 1)).astype(np.float32)
                chispa *= (rng.random(largo) < .08) * (.6 + .4 * np.sin(2 * math.pi * 100 * np.arange(largo) / HZ))
                meter(chispa.astype(np.float32), a, .075 * v)
        fin = tramos[-1][1]
        meter(grave, fin, .20)                                  # el «clac» del apagado
        for _ in range(9):                                      # tics del vidrio y la chapa al enfriarse
            cuando = fin + .15 + rng.gamma(1.6, .75)
            largo = int(.035 * HZ)
            x = np.arange(largo) / HZ
            f0 = rng.uniform(1900, 4300)
            tic = (np.sin(2 * math.pi * f0 * x) + .5 * np.sin(2 * math.pi * f0 * 1.53 * x)) * np.exp(-x / .0045)
            meter(tic.astype(np.float32), cuando, rng.uniform(.018, .06) * math.exp(-(cuando - fin) / 3))

    # un poco de sala: eco corto y apagado
    sala = mezcla.copy()
    for retardo, g in ((.021, .28), (.047, .2), (.083, .13), (.131, .08)):
        d = int(retardo * HZ)
        sala[d:] += mezcla[:-d] * g
    sala *= min(1., .28 / max(1e-6, np.abs(sala).max()))        # techo a -11 dBFS
    VISTAS.mkdir(exist_ok=True)
    with wave.open(str(VISTAS / 'apagado.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(HZ)
        w.writeframes((sala * 32767).astype(np.int16).tobytes())
    db = lambda x: 20 * math.log10(max(1e-9, x))
    print(f'sonido: pico {db(np.abs(sala).max()):.1f} dBFS, zumbido inicial {db(np.sqrt(np.mean(sala[:HZ] ** 2))):.1f} dBFS RMS')


# ------------------------------------------------------------------ 4. vídeo con sonido
def video():
    n = int(DURA * FPS)
    faltan = [f for f in range(n) if not (TMP / f'f{f:04d}.png').is_file()]
    assert not faltan, f'faltan fotogramas: {faltan[:5]}'
    V = bpy.data.scenes.new('BG_video')
    try:
        se = V.sequence_editor_create()
        tiras = se.strips if hasattr(se, 'strips') else se.sequences
        tira = tiras.new_image('img', str(TMP / 'f0000.png'), 1, 1)
        for f in range(1, n):
            tira.elements.append(f'f{f:04d}.png')
        tiras.new_sound('son', str(VISTAS / 'apagado.wav'), 2, 1)
        r = V.render
        r.resolution_x, r.resolution_y, r.fps = ANCHO, ALTO, FPS
        V.frame_start, V.frame_end = 1, n
        V.view_settings.view_transform = 'Standard'
        if hasattr(r.image_settings, 'media_type'):
            r.image_settings.media_type = 'VIDEO'
        r.image_settings.file_format = 'FFMPEG'
        r.ffmpeg.format = 'MPEG4'
        r.ffmpeg.codec = 'H264'
        r.ffmpeg.constant_rate_factor = 'HIGH'
        r.ffmpeg.audio_codec = 'AAC'
        r.ffmpeg.audio_bitrate = 192
        r.filepath = str(VISTAS / '7_apagado.mp4')
        bpy.ops.render.render(animation=True, scene=V.name)
        print('video', r.filepath, Path(r.filepath).stat().st_size, 'bytes')
    finally:
        bpy.data.scenes.remove(V)


if PASO == 'pasadas':
    pasadas()
elif PASO == 'sonido':
    sonido()
elif PASO == 'fotogramas':
    fotogramas(*globals()['TRAMO'])
elif PASO == 'video':
    video()
