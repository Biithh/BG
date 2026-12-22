"""Exporta el laberinto a Unity con la luz horneada. Se ejecuta dentro de escena.py:

    blender -b --python-exit-code 1 -P Blender/Nivel0Laberinto/escena.py -- exportar [muestras] [lado_atlas]

Sale en Assets/Nivel0: nivel0.bytes (mallas), nivel0.json (índice, colisiones, lámparas),
Luz0.exr / Luz1.exr (mapas de luz: R fija, G parpadeo A, B parpadeo B) y Texturas/Humedad.png, Ruido.png.
Las paredes se funden en un único volumen para que no haya caras solapadas.
"""
import numpy as np
import time
T0 = time.time()


def marca(t):
    print(f"T {time.time() - T0:6.1f} s  {t}", flush=True)

from bisect import bisect_left

DESTINO = RAIZ / 'Assets' / 'Nivel0'
(DESTINO / 'Texturas').mkdir(parents=True, exist_ok=True)
LADO = ANCHO if ANCHO >= 1024 else 4096
CH = 15.0                                   # trozos de 15 m: Unity los reubica uno a uno
NCH = int(round(P / CH))
bpy.context.view_layer.update()


def sala_en(x, y):
    return salas[sala_de[int((x % P) // C) % N, int((y % P) // C) % N]]


def pared_de(s):
    return s.get('pared', 'Papel') if s['tipo'] == 'pieza' else 'Papel'


def suelo_de(s):
    return s.get('suelo', 'Moqueta') if s['tipo'] == 'pieza' else 'Moqueta'


# ------------------------------------------------------------ volumen de las paredes
def envolver(a, b):
    """Parte un intervalo que se sale de [0, P)."""
    a, b = round(a, 4), round(b, 4)
    if a < 0:
        return envolver(a + P, P) + [(0., b)]
    if b > P:
        return [(a, P)] + envolver(0., b - P)
    return [(a, b)]


def cajas(prefijo):
    r = []
    for o in COL.objects:
        if o.type == 'MESH' and o.data == prefijo:
            t, (sx, sy, sz) = o.matrix_world.translation, o.matrix_world.to_scale()
            for x0, x1 in envolver(t.x - sx / 2, t.x + sx / 2):
                for y0, y1 in envolver(t.y - sy / 2, t.y + sy / 2):
                    r.append((x0, x1, y0, y1, round(t.z - sz / 2, 4), round(t.z + sz / 2, 4)))
    return r


MUROS, ZOCALOS = cajas(CUBO_PAPEL), cajas(CUBO_ZOC)


def restar(a, b):
    """Partes de los intervalos a que no cubren los b."""
    r = []
    for z0, z1 in a:
        tramos = [(z0, z1)]
        for w0, w1 in b:
            tramos = [t for u0, u1 in tramos for t in ((u0, min(u1, w0)), (max(u0, w1), u1)) if t[1] - t[0] > 1e-4]
        r += tramos
    return r


def unir_intervalos(v):
    v = sorted(v)
    r = []
    for a, b in v:
        if r and a <= r[-1][1] + 1e-4:
            r[-1] = (r[-1][0], max(r[-1][1], b))
        else:
            r.append((a, b))
    return r


CARAS = []      # (trozo, material, esquinas[4], normal, uv0[4], alto_techo)


def cara_q(mat, esquinas, normal, uv0, alto=0.):
    cx = sum(p[0] for p in esquinas) / 4 - normal[0] * 1e-3
    cy = sum(p[1] for p in esquinas) / 4 - normal[1] * 1e-3
    trozo = (min(NCH - 1, max(0, int(cx // CH))), min(NCH - 1, max(0, int(cy // CH))))
    CARAS.append((trozo, mat, esquinas, normal, uv0, alto))


def uv_pared(mat, a, z):
    escala = {'Papel': 2., 'Zocalo': 1., 'Azulejo': 1., 'Rayas': 1., 'Lunares': 1.}[mat]
    return (a * escala, z * escala)


def volumen(boxes, es_zocalo):
    xs = sorted({v for b in boxes for v in b[:2]} | {k * CH for k in range(NCH + 1)} | {0., P})
    ys = sorted({v for b in boxes for v in b[2:4]} | {k * CH for k in range(NCH + 1)} | {0., P})
    nx, ny = len(xs) - 1, len(ys) - 1
    celda = {}
    for x0, x1, y0, y1, z0, z1 in boxes:
        for i in range(bisect_left(xs, x0), bisect_left(xs, x1)):
            for j in range(bisect_left(ys, y0), bisect_left(ys, y1)):
                celda.setdefault((i, j), []).append((z0, z1))
    celda = {k: unir_intervalos(v) for k, v in celda.items()}
    # caras verticales: lo que una celda tiene de macizo y la vecina no
    for eje in (0, 1):
        us, vs = (xs, ys) if eje == 0 else (ys, xs)
        nu, nv = (nx, ny) if eje == 0 else (ny, nx)
        planos = {}
        for u in range(nu):
            plano = us[u]
            for v in range(nv):
                ka = ((u - 1) % nu, v) if eje == 0 else (v, (u - 1) % nu)
                kb = (u, v) if eje == 0 else (v, u)
                a, b = celda.get(ka, []), celda.get(kb, [])
                if a == b:
                    continue
                medio = (vs[v] + vs[v + 1]) / 2
                for signo, lleno, vacio in ((1, a, b), (-1, b, a)):
                    for z0, z1 in restar(lleno, vacio):
                        fuera = plano + signo * .01
                        s = sala_en(fuera, medio) if eje == 0 else sala_en(medio, fuera)
                        if s['tipo'] == 'inicio':
                            continue
                        z1 = min(z1, s['alto'])                 # por encima del techo no se ve
                        if es_zocalo:
                            z1 = min(z1, .09)
                        if z1 - z0 < .005:
                            continue
                        mat = 'Zocalo' if es_zocalo else pared_de(s)
                        trozo_v = int(medio // CH)
                        planos.setdefault((u, signo, round(z0, 4), round(z1, 4), mat, trozo_v, s['alto']), []).append(v)
        for (u, signo, z0, z1, mat, _, alto), lista in planos.items():
            lista.sort()
            ini = lista[0]
            for k, v in enumerate(lista):
                if k + 1 < len(lista) and lista[k + 1] == v + 1:
                    continue
                a, b, w = vs[ini], vs[v + 1], us[u]
                if k + 1 < len(lista):
                    ini = lista[k + 1]
                if eje == 0:
                    e = [(w, a, z0), (w, b, z0), (w, b, z1), (w, a, z1)]
                    n = (signo, 0, 0)
                else:
                    e = [(b, w, z0), (a, w, z0), (a, w, z1), (b, w, z1)]
                    n = (0, signo, 0)
                if signo < 0:
                    e = [e[1], e[0], e[3], e[2]]
                uv = [uv_pared(mat, (q[1] if eje == 0 else -q[0]) * signo, q[2]) for q in e]
                cara_q(mat, e, n, uv, alto)
    if es_zocalo:
        return
    # cara inferior de los dinteles
    bajos = {}
    for (i, j), v in celda.items():
        for z0, z1 in v:
            x, y = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            s = sala_en(x, y)
            if z0 > .01 and z0 < s['alto'] - .01 and s['tipo'] != 'inicio':
                bajos.setdefault((j, round(z0, 4), pared_de(s), int(x // CH), s['alto']), []).append(i)
    for (j, z, mat, _, alto), lista in bajos.items():
        lista.sort()
        ini = lista[0]
        for k, i in enumerate(lista):
            if k + 1 < len(lista) and lista[k + 1] == i + 1:
                continue
            x0, x1, y0, y1 = xs[ini], xs[i + 1], ys[j], ys[j + 1]
            if k + 1 < len(lista):
                ini = lista[k + 1]
            e = [(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)]
            cara_q(mat, e, (0, 0, -1), [uv_pared(mat, q[0], q[1]) for q in e], alto)


volumen(MUROS, False)
volumen(ZOCALOS, True)

# suelos y techos, cortados por trozo
for s in salas:
    if s['tipo'] == 'inicio':
        continue
    sx0, sy0 = s['x0'] * C, s['y0'] * C
    sx1, sy1 = sx0 + s['w'] * C, sy0 + s['h'] * C
    for i in range(int(sx0 // CH), int((sx1 - .001) // CH) + 1):
        for j in range(int(sy0 // CH), int((sy1 - .001) // CH) + 1):
            x0, x1 = max(sx0, i * CH), min(sx1, (i + 1) * CH)
            y0, y1 = max(sy0, j * CH), min(sy1, (j + 1) * CH)
            suelo = suelo_de(s)
            esc = {'Moqueta': 1 / .85, 'Parquet': .5, 'Suelo': 1.}[suelo]
            e = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
            cara_q(suelo, e, (0, 0, 1), [(q[0] * esc, q[1] * esc) for q in e], s['alto'])
            e = [(x0, y1, s['alto']), (x1, y1, s['alto']), (x1, y0, s['alto']), (x0, y0, s['alto'])]
            cara_q('Techo', e, (0, 0, -1), [(q[0] / .6, q[1] / .6) for q in e], s['alto'])


# ------------------------------------------------------------ reparto en los mapas de luz
def lados(e):
    return (Vector(e[1]) - Vector(e[0])).length, (Vector(e[3]) - Vector(e[0])).length


def empaquetar(densidad):
    tam = [(max(2, int(a * densidad) + 1), max(2, int(b * densidad) + 1)) for a, b in (lados(c[2]) for c in CARAS)]
    orden = sorted(range(len(CARAS)), key=lambda k: (-tam[k][1], -tam[k][0]))
    sitio = [None] * len(CARAS)
    atlas, x, y, fila = 0, 0, 0, 0
    for k in orden:
        w, h = tam[k][0] + 2, tam[k][1] + 2
        if x + w > LADO:
            x, y, fila = 0, y + fila, 0
        if y + h > LADO:
            atlas, x, y, fila = atlas + 1, 0, 0, 0
        sitio[k] = (atlas, x + 1, y + 1, tam[k][0], tam[k][1])
        x, fila = x + w, max(fila, h)
    return atlas + 1, sitio


NATLAS = 2
area = sum(a * b for a, b in (lados(c[2]) for c in CARAS))
dens = (NATLAS * LADO * LADO * .9 / area) ** .5
while True:
    n, SITIO = empaquetar(dens)
    if n <= NATLAS:
        break
    dens *= .96
print('caras', len(CARAS), 'superficie', round(area), 'm2', 'densidad', round(dens, 1), 'px/m', flush=True)


def uv_luz(k):
    _, x, y, w, h = SITIO[k]
    return [((x + .5) / LADO, (y + .5) / LADO), ((x + w - .5) / LADO, (y + .5) / LADO),
            ((x + w - .5) / LADO, (y + h - .5) / LADO), ((x + .5) / LADO, (y + h - .5) / LADO)]


# ------------------------------------------------------------ mallas de lámparas (antes de borrar)
rng2 = random.Random(31)
LAMP = []      # (x, y, z, potencia, grupo)
for l in D['lamparas']:
    pot = dict(encendida=1., parcial=.75, parpadea=.6, apagada=0., rota=.22 if l.get('chispa') else 0.)[l['estado']]
    grupo = rng2.choice([1, 2]) if l['estado'] == 'parpadea' else 2 if l.get('chispa') else 0
    LAMP.append((l['x'], l['y'], l['z'], pot, grupo))

COLOR = {}


def color_de(m):
    if m not in COLOR:
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        e = p.inputs['Emission Strength'].default_value
        if e > 0:
            COLOR[m] = (tuple(p.inputs['Emission Color'].default_value)[:3], e)
        else:
            COLOR[m] = (tuple(p.inputs['Base Color'].default_value)[:3], 0.)
    return COLOR[m]


dg = bpy.context.evaluated_depsgraph_get()
partes = {}      # trozo -> listas
for o in list(COL.objects):
    nombre = o.name.split('.')[0]
    if nombre not in ('panel', 'tubos', 'cristal', 'tubo_roto', 'cable'):
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    M = o.matrix_world
    R = M.to_3x3().inverted_safe().transposed()
    n_lamp = o.get('lamp', -1)
    origen = LAMP[n_lamp][:2] if n_lamp >= 0 else (M.translation.x, M.translation.y)
    trozo = (int((origen[0] % P) // CH), int((origen[1] % P) // CH))
    base = (CH * int(origen[0] // CH), CH * int(origen[1] // CH))
    mover = (base[0] - CH * int((origen[0] % P) // CH), base[1] - CH * int((origen[1] % P) // CH))
    dest = partes.setdefault(trozo, dict(pos=[], nor=[], col=[], uv=[], idx=[]))
    mats = me.materials
    vidrio = nombre == 'cristal'
    indice = {}
    normales = [Vector(n.vector) for n in me.corner_normals]
    for t in me.loop_triangles:
        m = mats[t.material_index]
        col, emis = color_de(m)
        for loop, v in zip(t.loops, t.vertices):
            nrm = (R @ normales[loop]).normalized()
            clave = (v, t.material_index, round(nrm.x, 2), round(nrm.y, 2), round(nrm.z, 2))
            if clave not in indice:
                p = M @ me.vertices[v].co
                indice[clave] = len(dest['pos'])
                dest['pos'].append((p.x - mover[0], p.y - mover[1], p.z))
                dest['nor'].append(tuple(nrm))
                if n_lamp >= 0 and nombre in ('panel', 'tubos'):
                    pot, grupo = LAMP[n_lamp][3], LAMP[n_lamp][4]
                else:
                    pot, grupo = .45, 0              # restos y cables: luz de las lámparas vecinas
                a = .55 if vidrio else 1.
                dest['col'].append((*col, a))
                reflejo = m.name == 'Reflector'
                dest['uv'].append((emis, grupo, pot * (1.5 if reflejo else .45), 1. if vidrio else 0.))
            dest['idx'].append(indice[clave])
    ev.to_mesh_clear()

# ------------------------------------------------------------ escena de horneado
bpy.data.batch_remove([o for o in COL.objects if not o.name.startswith('obj_')])

ALBEDO = dict(Moqueta=.30, Parquet=.18, Suelo=.35, Papel=.48, Azulejo=.55, Rayas=.42, Lunares=.35, Techo=.62, Zocalo=.05)
IMG = [bpy.data.images.new(f'Luz{a}', LADO, LADO, alpha=False, float_buffer=True) for a in range(NATLAS)]
MATS = {}


def mat_horno(nombre, a):
    if (nombre, a) not in MATS:
        m, nt, p = nuevo(f'h_{nombre}_{a}')
        v = ALBEDO[nombre]
        p.inputs['Base Color'].default_value = (v, v, v, 1)
        p.inputs['Roughness'].default_value = 1
        p.inputs['Specular IOR Level'].default_value = 0
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = IMG[a]
        nt.nodes.active = t
        MATS[nombre, a] = m
    return MATS[nombre, a]


HORNO = []
for a in range(NATLAS):
    verts, caras_, uvs, mats_, idx_mat, nombres_m = [], [], [], [], [], {}
    for k, (_, mat, e, _, _, _) in enumerate(CARAS):
        if SITIO[k][0] != a:
            continue
        n0 = len(verts)
        verts += e
        caras_.append((n0, n0 + 1, n0 + 2, n0 + 3))
        uvs += uv_luz(k)
        if mat not in nombres_m:
            nombres_m[mat] = len(mats_)
            mats_.append(mat_horno(mat, a))
        idx_mat.append(nombres_m[mat])
    me = bpy.data.meshes.new(f'horno{a}')
    me.from_pydata(verts, [], caras_)
    me.uv_layers.new(name='luz').data.foreach_set('uv', np.array(uvs, np.float32).ravel())
    for m in mats_:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', np.array(idx_mat, np.int32))
    me.update()
    o = bpy.data.objects.new(f'horno{a}', me)
    COL.objects.link(o)
    HORNO.append(o)

# el mapa se repite: copias de alrededor para que la luz y las sombras crucen los bordes
for o in list(COL.objects):
    for dx in (-P, 0, P):
        for dy in (-P, 0, P):
            if (dx, dy) == (0, 0):
                continue
            c = o.copy()
            c.matrix_world = Matrix.Translation((dx, dy, 0)) @ o.matrix_world
            COL.objects.link(c)

CANAL = {0: (1, 0, 0), 1: (0, 1, 0), 2: (0, 0, 1)}
luces_n = 0
for n, (x, y, z, pot, grupo) in enumerate(LAMP):
    if pot <= 0:
        continue
    l = D['lamparas'][n]
    estrecha = l['estrecha']
    potencia = dict(encendida=1., parcial=.75, parpadea=.6, rota=.22)[l['estado']]
    for dx in (-P, 0, P):
        for dy in (-P, 0, P):
            px, py = x + dx, y + dy
            if not (-14 < px < P + 14 and -14 < py < P + 14):
                continue
            a = bpy.data.lights.new('p', 'AREA')
            a.shape = 'RECTANGLE'
            a.size, a.size_y = (.55 if estrecha else 1.1), 1.1
            a.color = CANAL[grupo]
            a.energy = 112 * potencia * (z / 2.7) ** 1.1
            o = bpy.data.objects.new('luz', a)
            COL.objects.link(o)
            o.location = (px, py, (z - .5) if l['estado'] == 'rota' else z - .122)
            o.visible_camera = False
            luces_n += 1

fondo.inputs['Color'].default_value = (0, 0, 0, 1)
S.cycles.samples = MUESTRAS
S.cycles.use_adaptive_sampling = False
S.cycles.use_denoising = False
S.cycles.max_bounces = 5
S.cycles.diffuse_bounces = 4
S.cycles.sample_clamp_indirect = 6
S.cycles.sample_clamp_direct = 0
marca("escena lista")
print('horneando', NATLAS, 'mapas de', LADO, 'con', luces_n, 'luces', flush=True)
for a, o in enumerate(HORNO):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=2, use_clear=True)
    marca(f"mapa {a} horneado")


def suavizar(img, atlas):
    """Quita el grano dentro de cada rectángulo (los bordes no se mezclan entre caras)."""
    px = np.empty(LADO * LADO * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(LADO, LADO, 4)
    nucleo = np.array([1, 4, 6, 4, 1], np.float32) / 16
    for s in SITIO:
        if s[0] != atlas:
            continue
        _, x, y, w, h = s
        t = px[y:y + h, x:x + w, :3].copy()
        for eje in (0, 1):
            ancho = [(2, 2) if e == eje else (0, 0) for e in range(3)]
            relleno = np.pad(t, ancho, mode='edge')
            t = sum(k * np.take(relleno, range(i, i + t.shape[eje]), axis=eje) for i, k in enumerate(nucleo))
        px[y:y + h, x:x + w, :3] = t
        px[y - 1, x:x + w, :3] = t[0]
        px[y + h, x:x + w, :3] = t[-1]
        px[y - 1:y + h + 1, x - 1, :3] = px[y - 1:y + h + 1, x, :3]
        px[y - 1:y + h + 1, x + w, :3] = px[y - 1:y + h + 1, x + w - 1, :3]
    img.pixels.foreach_set(px.ravel())
    return px


ajuste = S.render.image_settings
ajuste.file_format = 'OPEN_EXR'
ajuste.color_depth = '16'
ajuste.color_mode = 'RGB'
ajuste.exr_codec = 'ZIP'
S.view_settings.view_transform = 'Raw'
sys.path.insert(0, str(AQUI))
from limpiar import limpiar

for a, img in enumerate(IMG):
    px = limpiar(suavizar(img, a), [s[1:] for s in SITIO if s[0] == a])
    img.pixels.foreach_set(px.ravel())
    print('mapa', a, 'media', px[..., :3][px[..., :3].sum(axis=2) > 0].mean(axis=0), 'max', px[..., :3].max(), flush=True)
    img.save_render(str(DESTINO / f'Luz{a}.exr'), scene=S)      # EXR lineal de 16 bits


# ------------------------------------------------------------ moqueta mojada: máscaras que se repiten cada 150 m
def ruido_p(lado, ciclos, semilla):
    r = np.random.default_rng(semilla).random((ciclos, ciclos)).astype(np.float32)
    u = np.arange(lado, dtype=np.float32) * ciclos / lado
    i = u.astype(int)
    f = u - i
    f = f * f * (3 - 2 * f)
    i0, i1 = i % ciclos, (i + 1) % ciclos
    a = r[i0][:, i0] * (1 - f) + r[i0][:, i1] * f
    b = r[i1][:, i0] * (1 - f) + r[i1][:, i1] * f
    return a * (1 - f[:, None]) + b * f[:, None]


def fbm(lado, ciclos, octavas, semilla):
    s, amp, tot = 0, 1., 0.
    for k in range(octavas):
        s = s + amp * ruido_p(lado, ciclos * 2 ** k, semilla + k)
        tot += amp
        amp *= .55
    return s / tot


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def guardar_png(ruta, canales):
    lado = canales[0].shape[0]
    im = bpy.data.images.new(ruta.stem, lado, lado, alpha=True, float_buffer=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack(canales).astype(np.float32).ravel())
    im.filepath_raw = str(ruta)
    im.file_format = 'PNG'
    im.save()


M = 2048
grande = (fbm(M, 34, 4, 11) - .5) * 1.45 + .5
medio = (fbm(M, 190, 5, 23) - .5) * 1.5 + .5
campo = grande + (medio - .5) * .75
charco_foto = next(v['charco'] for v in D['vistas'].values() if 'charco' in v)
ejes = np.arange(M, dtype=np.float32) * P / M
dist = np.hypot(ejes[None, :] - charco_foto[0], ejes[:, None] - charco_foto[1])
campo = campo + .14 * (1 - suave(.15, 1.3, dist))
humedo = suave(.40, .56, campo)
charco = suave(.64, .70, campo)
borde = suave(.43, .47, campo) * (1 - suave(.47, .52, campo))
manchas = suave(.45, .72, (fbm(M, 135, 6, 41) - .5) * 1.5 + .5)
guardar_png(DESTINO / 'Texturas' / 'Humedad.png', [humedo, charco, borde, manchas])
guardar_png(DESTINO / 'Texturas' / 'Ruido.png', [fbm(512, 8, 6, 51), fbm(512, 32, 4, 61), ruido_p(512, 256, 71), fbm(512, 4, 5, 81)])
print('humedad: mojado', round(float(humedo.mean()), 3), 'charco', round(float(charco.mean()), 3), flush=True)

# ------------------------------------------------------------ escritura (coordenadas de Unity: x, alto, y)
blob = bytearray()
indice_mallas = []


def escribir(nombre, trozo, mat, pos, nor, uv0, uv1, extra, idx):
    ox, oy = trozo[0] * CH + CH / 2, trozo[1] * CH + CH / 2
    pos = np.array(pos, np.float32)[:, [0, 2, 1]] - np.array([ox, 0, oy], np.float32)
    nor = np.array(nor, np.float32)[:, [0, 2, 1]]
    tri = np.array(idx, np.uint32).reshape(-1, 3)[:, [0, 2, 1]]         # al cambiar de mano se invierte el giro
    d = dict(nombre=nombre, cx=trozo[0], cy=trozo[1], mat=mat, nv=len(pos), nt=len(tri) * 3, desde=len(blob))
    for arr in (pos, nor, np.array(uv0, np.float32), np.array(uv1, np.float32), np.array(extra, np.float32)):
        blob.extend(arr.astype(np.float32).tobytes())
    blob.extend(tri.astype(np.uint32).tobytes())
    indice_mallas.append(d)


grupos = {}
for k, c in enumerate(CARAS):
    grupos.setdefault((c[0], c[1], SITIO[k][0]), []).append(k)
for (trozo, mat, a), lista in sorted(grupos.items()):
    pos, nor, uv0, uv1, ex, idx = [], [], [], [], [], []
    for k in lista:
        _, _, e, nrm, uv, alto = CARAS[k]
        n0 = len(pos)
        pos += e
        nor += [nrm] * 4
        uv0 += uv
        uv1 += uv_luz(k)
        ex += [(alto, 0, 0, 0)] * 4
        idx += [n0, n0 + 1, n0 + 2, n0, n0 + 2, n0 + 3]
    escribir(f'{mat}_{trozo[0]}_{trozo[1]}_{a}', trozo, f'{mat}|{a}', pos, nor, uv0, uv1, ex, idx)
for trozo, d in sorted(partes.items()):
    u = np.array(d['uv'], np.float32)
    escribir(f'Lamparas_{trozo[0]}_{trozo[1]}', trozo, 'Lampara', d['pos'], d['nor'], u[:, :2], u[:, 2:], d['col'], d['idx'])

colisiones = []
for x0, x1, y0, y1, z0, z1 in MUROS:
    for i in range(int(x0 // CH), int((x1 - .001) // CH) + 1):
        for j in range(int(y0 // CH), int((y1 - .001) // CH) + 1):
            a, b = max(x0, i * CH), min(x1, (i + 1) * CH)
            c, d_ = max(y0, j * CH), min(y1, (j + 1) * CH)
            if b - a > .005 and d_ - c > .005 and i < NCH and j < NCH:
                colisiones.append(dict(cx=i, cy=j, x=(a + b) / 2, y=(z0 + z1) / 2, z=(c + d_) / 2, w=b - a, h=z1 - z0, d=d_ - c))

(DESTINO / 'nivel0.bytes').write_bytes(bytes(blob))
muros = [0] * (75 * 75)              # por celda: 1 = muro al este, 2 = muro al norte
for i, j, d, t in D['pasos']:
    if t != 'abierto':
        muros[j * 75 + i] |= 1 if d == 'E' else 2
json.dump(dict(periodo=P, trozo=CH, n=NCH, muros=muros, mallas=indice_mallas, colisiones=colisiones,
               lamparas=[dict(x=x, y=z, z=y, p=p, g=g, e=D['lamparas'][k]['estado']) for k, (x, y, z, p, g) in enumerate(LAMP)],
               objetos=D['objetos'], piezas=[dict(nombre=k, **v) for k, v in D['piezas'].items()],
               puertas=[dict(i=i, j=j, d=d) for i, j, d in D['puertas']],
               enchufe=D['enchufe'], origen=D['origen'], entrada=D['entrada']),
          open(DESTINO / 'nivel0.json', 'w'))
print('EXPORTADO', len(indice_mallas), 'mallas', len(blob) // 1024 // 1024, 'MB', len(colisiones), 'colisiones', flush=True)
