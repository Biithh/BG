"""Lleva la luminaria aprobada al juego. Se ejecuta por MCP:

    exec(codigo, {'__file__': ruta, 'PASO': 'hornear' | 'colocar' | 'sonido'})

hornear  versión ligera de luminaria.py con la luz de cada tubo en texturas (Assets/Luminarias).
colocar  dónde va cada una de las 1207 del mapa y en qué estado, repitiendo la colocación del Nivel 0.
sonido   el «clac» y los tics de cuando se apaga un tubo (Assets/Resources/ApagadoTubo.wav).

Las texturas guardan luz lineal como raíz: valor = t*t*ESCALA.
"""
import bpy, json, math, random, struct, wave
import bmesh
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
DESTINO = RAIZ / 'Assets' / 'Luminarias'
HORNEADO = Path(globals().get('HORNEADO') or DESTINO / 'Horneado')     # texturas y malla
DESTINO.mkdir(exist_ok=True)
PASO = globals().get('PASO', '')
ESCALA = 8.
LADO = 2048
AMBIENTE = .35
Z_TUBO, APLASTE = -.048, .55                       # el mapa encoge las lámparas en z: los tubos se compensan


# ------------------------------------------------------------------ hornear
def hornear():
    HORNEADO.mkdir(parents=True, exist_ok=True)
    ruta = AQUI / 'luminaria.py'
    m = {'__file__': str(ruta), 'HACER': [], 'JUEGO': True}
    exec(compile(ruta.read_text(encoding='utf-8'), str(ruta), 'exec'), m)
    S = m['S']
    m['luminaria']()
    for col in (m['ANTES'], m['ENTORNO']):
        for o in list(col.objects):
            bpy.data.objects.remove(o)

    # todo a malla, con sus transformaciones aplicadas y una etiqueta: 1-4 tubo, 11-14 casquillo, 5 lama que se vence
    dg = bpy.context.evaluated_depsgraph_get()
    bpy.context.view_layer.update()
    piezas = []
    for o in list(m['NUEVA'].objects):
        base = o.name.split('.')[0]
        if base == 'chasis':                        # queda tapado entero por el reflector
            bpy.data.objects.remove(o)
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        xs = [v.co.x for v in me.vertices]
        cx = (min(xs) + max(xs)) / 2
        i = min(range(4), key=lambda k: abs(m['XT'][k] - cx))
        ident = i + 1 if base == 'tubo' else i + 11 if base == 'casquillo' else 5 if base == 'lama_larga' and abs(cx - .3) < .05 else 6 if base.startswith('reflector') else 0
        n = bpy.data.objects.new('J_' + base, me)
        n['id'] = ident
        m['NUEVA'].objects.link(n)
        bpy.data.objects.remove(o)
        piezas.append(n)

    frio = m['liso']('TuboFrio', (.50, .49, .43), .1)
    huecos = [None] * 4                             # un material propio por tubo, para encenderlos de uno en uno
    for o in piezas:
        if o['id'] == 6:                            # la chapa mira hacia los tubos, o se hornea su cara de atrás
            b = bmesh.new()
            b.from_mesh(o.data)
            b.normal_update()
            bmesh.ops.reverse_faces(b, faces=[f for f in b.faces if f.normal.z > 0 and abs(f.normal.y) < .5])
            b.to_mesh(o.data)
            b.free()
        capa = o.data.attributes.new('etiqueta', 'INT', 'POINT')
        capa.data.foreach_set('value', [o['id']] * len(o.data.vertices))
        if 1 <= o['id'] <= 4:
            mat = frio.copy()
            mat.name = f"LUM_Tubo{o['id']}"
            o.data.materials[0] = huecos[o['id'] - 1] = mat
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='atlas')
    for o in S.collection.all_objects:
        o.select_set(o in piezas)
    bpy.context.view_layer.objects.active = piezas[0]
    bpy.ops.object.join()
    lampara = bpy.context.view_layer.objects.active
    indices = [lampara.data.materials.find(f'LUM_Tubo{k + 1}') for k in range(4)]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0015, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    imagen = bpy.data.images.new('LUM_horneado', LADO, LADO, alpha=True, float_buffer=True)
    mats = set(lampara.data.materials) | {frio, m['M_TUBO']}
    for mat in mats:
        nt = mat.node_tree
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = imagen
        nt.nodes.active = t

    # El metal horneado solo recoge lo que reflejaría visto de frente (casi nada): para hornear se trata
    # como mate, y el reflejo de los tubos, que depende de dónde se mire, lo pone el sombreador.
    for mat in mats:
        p = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if p:
            for enlace in list(p.inputs['Metallic'].links):
                mat.node_tree.links.remove(enlace)
            p.inputs['Metallic'].default_value = 0

    for o in S.collection.all_objects:
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o)
    fondo = next(n for n in S.world.node_tree.nodes if n.type == 'BACKGROUND')
    S.cycles.samples = 192
    S.render.bake.margin = 6
    S.render.bake.use_clear = True

    def una(encendido, ambiente):
        for k, hueco in enumerate(indices):
            lampara.data.materials[hueco] = m['M_TUBO'] if k == encendido else frio
        fondo.inputs['Color'].default_value = (1, 1, 1, 1) if ambiente else (0, 0, 0, 1)
        fondo.inputs['Strength'].default_value = AMBIENTE if ambiente else 1
        bpy.ops.object.bake(type='COMBINED')
        a = np.empty(LADO * LADO * 4, np.float32)
        imagen.pixels.foreach_get(a)
        print('horneado', 'ambiente' if ambiente else f'tubo {encendido}', float(a.max()))
        return a.reshape(LADO, LADO, 4)[..., :3].copy()

    pasadas = [una(k, False) for k in range(4)]
    ambiente = una(-1, True)

    def guardar(nombre, datos, canales):
        im = bpy.data.images.new('LUM_' + nombre, LADO, LADO, alpha=canales == 4)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        px = np.ones((LADO, LADO, 4), np.float32)
        px[..., :canales] = np.sqrt(np.clip(datos / ESCALA, 0, 1))
        im.pixels.foreach_set(px.ravel())
        S.render.image_settings.file_format = 'PNG'
        im.filepath_raw = str(HORNEADO / (nombre + '.png'))
        im.file_format = 'PNG'
        im.save()
        bpy.data.images.remove(im)

    peso = np.array([.2126, .7152, .0722], np.float32)
    guardar('Color', sum(pasadas), 3)
    guardar('Tubos', np.stack([p @ peso for p in pasadas], -1), 4)
    guardar('Ambiente', ambiente, 3)
    bpy.data.images.remove(imagen)
    exportar_malla(lampara)
    rotulo()


def exportar_malla(o):
    """nv, ni; posiciones, normales, uv, etiqueta; índices. Ejes de Unity (x, z, y)."""
    pos, nor, uvs, ids, idx = [], [], [], [], []
    me = o.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    normales = [Vector(n.vector) for n in me.corner_normals]
    etiqueta = np.empty(len(me.vertices), np.int32)
    me.attributes['etiqueta'].data.foreach_get('value', etiqueta)
    vistos = {}
    for t in me.loop_triangles:
        tri = []
        for lp, v in zip(t.loops, t.vertices):
            n, q, ident = normales[lp], uv[lp].uv, int(etiqueta[v])
            clave = (v, round(n.x, 3), round(n.y, 3), round(n.z, 3), round(q.x, 5), round(q.y, 5))
            if clave not in vistos:
                p = me.vertices[v].co
                redondo = 1 <= ident <= 4 or 11 <= ident <= 14
                z = Z_TUBO + (p.z - Z_TUBO) / APLASTE if redondo else p.z
                vistos[clave] = len(ids)
                pos.append((p.x, z, p.y))
                nor.append((n.x, n.z, n.y))
                uvs.append((q.x, q.y))
                ids.append(ident)
            tri.append(vistos[clave])
        idx.extend(tri[::-1])                        # cambiar de ejes invierte el giro de las caras
    with open(HORNEADO / 'Luminaria.bytes', 'wb') as f:
        f.write(struct.pack('<ii', len(ids), len(idx)))
        for datos in (pos, nor, uvs, ids):
            f.write(np.array(datos, np.float32).tobytes())
        f.write(np.array(idx, np.int32).tobytes())
    print(f'malla: {len(ids)} vértices, {len(idx) // 3} triángulos')


def rotulo():
    """La serigrafía del tubo, como máscara de 0,2 x 0,0125 m."""
    R = bpy.data.scenes.new('LUM_rotulo')
    cu = bpy.data.curves.new('LUM_r', 'FONT')
    cu.body = 'LUMEX   L 36W / 640   COOL WHITE   G13'
    cu.size, cu.align_x, cu.align_y = .0085, 'CENTER', 'CENTER'
    mat = bpy.data.materials.new('LUM_blanco')
    mat.use_nodes = True
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (0, 0, 0, 1)
    p.inputs['Emission Color'].default_value = (1, 1, 1, 1)
    p.inputs['Emission Strength'].default_value = 1
    cu.materials.append(mat)
    texto = bpy.data.objects.new('LUM_rt', cu)
    R.collection.objects.link(texto)
    cam = bpy.data.cameras.new('LUM_rc')
    cam.type, cam.ortho_scale = 'ORTHO', .2
    c = bpy.data.objects.new('LUM_rc', cam)
    c.location = (0, 0, 1)
    R.collection.objects.link(c)
    mundo = bpy.data.worlds.new('LUM_rm')
    mundo.use_nodes = True
    next(n for n in mundo.node_tree.nodes if n.type == 'BACKGROUND').inputs['Color'].default_value = (0, 0, 0, 1)
    R.world, R.camera = mundo, c
    R.render.engine = 'CYCLES'
    R.cycles.samples = 16
    R.render.resolution_x, R.render.resolution_y = 1024, 64
    R.view_settings.view_transform = 'Standard'
    R.render.image_settings.file_format = 'PNG'
    R.render.filepath = str(HORNEADO / 'Rotulo.png')
    bpy.ops.render.render(write_still=True, scene=R.name)
    bpy.data.scenes.remove(R)
    for o in (texto, c):
        bpy.data.objects.remove(o)


# ------------------------------------------------------------------ colocar
def colocar():
    carpeta = RAIZ / 'Blender' / 'Mapa22'
    plano = json.load(open(carpeta / 'plano.json'))
    mapa = json.load(open(RAIZ / 'Assets' / 'Mapa' / 'mapa22.json'))
    if len(plano['lamparas']) != len(mapa['lamparas']):
        plano = json.loads((carpeta / 'paneles.json').read_text(encoding='utf-8'))
    # Las posiciones definitivas incluyen los saltos de altura y los paneles desplazados.
    assert len(plano['lamparas']) == len(mapa['lamparas'])
    ox, oy = plano['base']['x'] - 36, plano['base']['puerta_y'] + 24
    for original, final in zip(plano['lamparas'], mapa['lamparas']):
        original.update(x=final['x'] + ox, y=final['z'] + oy, z=final['y'])
    fuente = (RAIZ / 'Blender' / 'Nivel0Laberinto' / 'escena.py').read_text(encoding='utf-8')
    a = fuente.index('def restos(x, y):')
    codigo = fuente[a:fuente.index('LAMPARA = -1\nfor s in salas', a)]

    puestas = {}                                    # n -> [matriz, estados, rota]

    def poner(me, nombre, matriz):
        if nombre == 'panel':
            puestas[g['LAMPARA']] = [matriz.copy(), None, me == 'ROTO']
        elif nombre == 'tubos':
            puestas[g['LAMPARA']][1] = me

    g = dict(math=math, random=random, Matrix=Matrix, Vector=Vector, D=plano, rng=random.Random(7),
             salas=[dict(h=2, alto=0), dict(h=1, alto=0)], poner=poner, curva=lambda *a, **k: None, juego=lambda e: e,
             PANEL='PANEL', PANEL_ROTO='ROTO', ESQ=list(range(9)), TEJAS=list(range(5)),
             M_CABLE=1, M_CABLE2=2, M_CABLE3=3, M_COBRE=4)
    exec(compile(codigo, 'Nivel0Laberinto/escena.py', 'exec'), g)

    # grupo de parpadeo y potencia, como en Mapa22/exportar.py
    r2 = random.Random(31)
    base = plano['base']
    OX, OY = base['x'] - 36.0, base['puerta_y'] + 24.0
    cambio = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    lista, peor = [], 0.
    for n, l in enumerate(plano['lamparas']):
        pot = dict(encendida=1., parcial=.75, parpadea=.6, apagada=0., rota=.22 if l.get('chispa') else 0.)[l['estado']]
        grupo = r2.choice([1, 2]) if l['estado'] == 'parpadea' else 2 if l.get('chispa') else 0
        suya = mapa['lamparas'][n]
        assert suya['g'] == grupo and abs(suya['p'] - pot) < 1e-4, (n, suya, grupo, pot)
        matriz, estados, rota = puestas[n]
        M = Matrix.Translation((-OX, 0, -OY)) @ cambio @ matriz @ cambio
        peor = max(peor, (Vector((l['x'] - OX, l['z'], l['y'] - OY)) - Vector((suya['x'], suya['y'], suya['z']))).length)
        t, q, s = M.decompose()
        lista.append(dict(p=[round(v, 5) for v in t], r=[round(v, 6) for v in (q.x, q.y, q.z, q.w)],
                          s=[round(v, 4) for v in s], e=[int(v) for v in estados], g=grupo, rota=int(rota)))
    assert peor < 1e-3, peor
    json.dump(dict(lamparas=lista), open(DESTINO / 'colocacion.json', 'w'))
    import collections
    print(len(lista), 'lámparas; desvío máximo', peor, '; rotas', sum(x['rota'] for x in lista),
          '; combinaciones', len(collections.Counter((tuple(x['e']), x['g'], x['rota']) for x in lista)))


# ------------------------------------------------------------------ sonido
def sonido():
    HZ = 44100
    rng = np.random.default_rng(5)
    with wave.open(str(RAIZ / 'Assets' / 'Resources' / 'Cebador20.wav'), 'rb') as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        a = a.reshape(-1, w.getnchannels()).mean(1)
        a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * HZ / w.getframerate())), np.arange(len(a)), a)
    grave = np.interp(np.arange(0, len(a), .62), np.arange(len(a)), a).astype(np.float32)
    s = np.zeros(int(3.6 * HZ), np.float32)

    def meter(trozo, cuando, pico):
        i = int(cuando * HZ)
        trozo = trozo[:len(s) - i]
        s[i:i + len(trozo)] += trozo * (pico / max(1e-6, np.abs(trozo).max()))

    meter(grave, 0, .8)                              # el «clac»; el volumen lo pone el juego
    for _ in range(11):
        cuando = min(3.4, .15 + rng.gamma(1.6, .7))
        x = np.arange(int(.035 * HZ)) / HZ
        f0 = rng.uniform(1900, 4300)
        tic = (np.sin(2 * math.pi * f0 * x) + .5 * np.sin(2 * math.pi * f0 * 1.53 * x)) * np.exp(-x / .0045)
        meter(tic.astype(np.float32), cuando, rng.uniform(.10, .30) * math.exp(-cuando / 3))
    with wave.open(str(RAIZ / 'Assets' / 'Resources' / 'ApagadoTubo.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(HZ)
        w.writeframes((np.clip(s, -1, 1) * 32767).astype(np.int16).tobytes())
    print('sonido escrito')


if PASO == 'hornear':
    hornear()
elif PASO == 'colocar':
    colocar()
elif PASO == 'sonido':
    sonido()
