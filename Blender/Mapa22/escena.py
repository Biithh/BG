"""Monta en Blender el mapa de la Revisión 22 con nuestra base, nuestras lámparas, los objetos y el
suelo mojado, y renderiza las vistas para aprobarlo.

    blender -b --disable-autoexec --python-exit-code 1 -P Blender/Mapa22/escena.py -- [vistas] [muestras] [ancho]
    vistas: nombres de plano.json separados por comas, "todas", "ninguna" o "exportar" (ver exportar.py)

Lee Blender/Revision20 (del compañero, sin modificarlo) y plano.json (plano.py). Las lámparas, los
cristales, los cables y la luz salen del mismo código que el Nivel 0 (Nivel0Laberinto/escena.py).
"""
import os, bpy, bmesh, json, math, random, re, sys
from pathlib import Path
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
REV = AQUI.parent / 'Revision20'
sys.path[:0] = [str(AQUI), str(REV)]
sys.dont_write_bytecode = True
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUE = args[0] if args else 'todas'
MUESTRAS = int(args[1]) if len(args) > 1 else 128
ANCHO = int(args[2]) if len(args) > 2 else 1280

import plano, mapa

D = json.load(open(AQUI / 'plano.json'))
base_ = D['base']

bpy.ops.wm.open_mainfile(filepath=str(REV / 'Backrooms.blend'), load_ui=False)
S = bpy.context.scene
COL = bpy.data.collections.new('Nuestro')
S.collection.children.link(COL)

# ------------------------------------------------------------------ lo nuestro, tomado del Nivel 0
FUENTE_N0 = (AQUI.parent / 'Nivel0Laberinto' / 'escena.py').read_text(encoding='utf-8')


def del_nivel0(desde, hasta, cambios=()):
    a = FUENTE_N0.index(desde)
    codigo = FUENTE_N0[a:FUENTE_N0.index(hasta, a)]
    for antes, despues in cambios:
        assert antes in codigo, antes
        codigo = codigo.replace(antes, despues)
    exec(compile(codigo, 'Nivel0Laberinto/escena.py', 'exec'), globals())


rng = random.Random(7)
salas = [dict(h=2, alto=0), dict(h=1, alto=0)]       # orientación de los paneles estrechos
del_nivel0('def nuevo(nombre):', 'T15 = RAIZ')
del_nivel0("M_ZOC = liso", '# ------------------------------------------------------------------ piezas')
del_nivel0('def malla(nombre, construir, materiales):', 'def cubo_unidad')

# ------------------------------------------------------------------ fuera sus luminarias
SUYAS = {'Marco', 'Difusor', 'DifusorFrio', 'Apagado', 'Claraboya'}
for o in list(S.collection.objects):
    if o.type == 'CAMERA':
        bpy.data.objects.remove(o)
    elif o.type == 'LIGHT':                                  # se quedan las lámparas de pie y las del agua
        if o.data.type == 'AREA' and not (abs(o.data.size - .4) < .01 and abs(o.data.size_y - .7) < .01):
            bpy.data.objects.remove(o)
    elif o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name in SUYAS:
        bpy.data.objects.remove(o)

# ------------------------------------------------------------------ sitio para la base
ALTAS = os.environ.get('M22_ALTA') == '1'
HABITACIONES = os.environ.get('M22_HABITACIONES') == '1'
VACIO = HABITACIONES or os.environ.get('M22_VACIO') == '1'
ALTAS = ALTAS or VACIO
elevadas = set()
if ALTAS:
    from alturas import elevar
    V = mapa.V
    elevadas = elevar(V, plano, mapa, D)
    if VACIO:
        from vacios import abrir, SALAS
        abrir(V,D,plano,elevadas)
        SALAS = list(SALAS)
        if HABITACIONES:
            import habitaciones
            habitaciones.construir(V,D,elevadas)
            SALAS.append(("Vestibulo",*habitaciones.RECORTE))
    for ob in list(S.collection.objects):
        m = re.match(r'^(Papel|Techo|Moqueta)_(\d{4})_\d+', ob.name)
        if m and int(m[2])-1000 in elevadas:
            bpy.data.objects.remove(ob)
else:
    V = plano.abrir_base(mapa.V)
ZA, CAJA = base_['zona'], base_['caja']
BLOQUE_B = base_['bloque']
ESTRUCTURA = {'Papel', 'Moqueta', 'Techo', 'Rodapie'}

for o in list(S.collection.objects):
    if o.type != 'MESH' or not o.data.materials or o.data.materials[0].name not in ESTRUCTURA or not re.match(r'^[A-Za-z]+_\d{4}_\d+', o.name):
        continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if VACIO and o.name.startswith('Rodapie_'):
        for _,a,b,c,d,*_ in SALAS:
            if max(p.x for p in pts)<a or min(p.x for p in pts)>c or max(p.y for p in pts)<b or min(p.y for p in pts)>d:
                continue
            bm = bmesh.new()
            bm.from_mesh(o.data)
            for eje, valor in ((0,a),(0,c),(1,b),(1,d)):
                normal = Vector((1,0,0)) if eje==0 else Vector((0,1,0))
                bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=normal*valor,plane_no=normal)
            dentro=[f for f in bm.faces if a<=f.calc_center_median().x<=c and b<=f.calc_center_median().y<=d]
            bmesh.ops.delete(bm,geom=dentro,context='FACES')
            bm.to_mesh(o.data)
            bm.free()
    if max(p.x for p in pts) <= ZA[0] or min(p.x for p in pts) >= ZA[2] or max(p.y for p in pts) <= ZA[1] or min(p.y for p in pts) >= ZA[3]:
        continue
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for eje, cota in ((0, ZA[0]), (0, ZA[2]), (1, ZA[1]), (1, ZA[3])):
        n = Vector((0, 0, 0))
        n[eje] = 1
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * cota, plane_no=n)
    fuera = [f for f in bm.faces if ZA[0] < f.calc_center_median().x < ZA[2] and ZA[1] < f.calc_center_median().y < ZA[3]]
    bmesh.ops.delete(bm, geom=fuera, context='FACES')
    bm.to_mesh(o.data)
    bm.free()


def restar(lo, hi, eje):
    """Quita del rectángulo (lo, hi) lo que cae dentro de la sala."""
    if eje < 2:
        otro = 1 - eje
        if not CAJA[eje] < lo[eje] < CAJA[eje + 2]:
            return [(lo, hi)]
        r = []
        for a, b in ((lo[otro], min(hi[otro], CAJA[otro])), (max(lo[otro], CAJA[otro + 2]), hi[otro])):
            if b - a > 1e-4:
                l, h = list(lo), list(hi)
                l[otro], h[otro] = a, b
                r.append((l, h))
        return r
    r = []
    for x0, y0, x1, y1 in ((lo[0], lo[1], min(hi[0], CAJA[0]), hi[1]), (max(lo[0], CAJA[2]), lo[1], hi[0], hi[1]),
                           (max(lo[0], CAJA[0]), lo[1], min(hi[0], CAJA[2]), min(hi[1], CAJA[1])),
                           (max(lo[0], CAJA[0]), max(lo[1], CAJA[3]), min(hi[0], CAJA[2]), hi[1])):
        if x1 - x0 > 1e-4 and y1 - y0 > 1e-4:
            r.append(([x0, y0, lo[2]], [x1, y1, hi[2]]))
    return r


PARCHE = {}


def anotar(mat, puntos, uvs):
    bm = PARCHE.setdefault(mat, bmesh.new())
    uv = bm.loops.layers.uv.verify()
    f = bm.faces.new([bm.verts.new(p) for p in puntos])
    for lp, q in zip(f.loops, uvs):
        lp[uv].uv = q


def rectangulo(mat, eje, signo, lo, hi):
    u, v = (eje + 1) % 3, (eje + 2) % 3
    pts = []
    for a, b in ((lo[u], lo[v]), (hi[u], lo[v]), (hi[u], hi[v]), (lo[u], hi[v])):
        p = [0, 0, 0]
        p[eje], p[u], p[v] = lo[eje], a, b
        pts.append(p)
    pts = pts[::signo]
    anotar(mat, pts, [(p[0], p[1]) if eje == 2 else (p[0] + p[1], p[2]) for p in pts])


for zona, mat, eje, signo, c, ring in V.caras():
    u, v = (eje + 1) % 3, (eje + 2) % 3
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[eje] = hi[eje] = c
    lo[u], hi[u] = min(p[0] for p in ring), max(p[0] for p in ring)
    lo[v], hi[v] = min(p[1] for p in ring), max(p[1] for p in ring)
    if zona in elevadas:
        for l,h in restar(lo,hi,eje):
            rectangulo(mat, eje, signo, l, h)
        continue
    for k in (0, 1):
        if k != eje:
            lo[k], hi[k] = max(lo[k], ZA[k]), min(hi[k], ZA[k + 2])
    if any(hi[k] - lo[k] < 1e-4 for k in (0, 1, 2) if k != eje) or (eje < 2 and not ZA[eje] < c < ZA[eje + 2]):
        continue
    for l, h in restar(lo, hi, eje):
        rectangulo(mat, eje, signo, l, h)

con_rodapie = [z['n'] for z in V.zonas if z['rodapie']]
for x0, y0, z0, x1, y1, z1 in V.molduras(0, .09, .014, con_rodapie):
    a, b = [max(x0, ZA[0]), max(y0, ZA[1]), z0], [min(x1, ZA[2]), min(y1, ZA[3]), z1]
    if VACIO:
        for _,x,y,X,Y,*_ in SALAS:
            if min(x1,X)>max(x0,x) and min(y1,Y)>max(y0,y):
                a,b=[max(x0,x),max(y0,y),z0],[min(x1,X),min(y1,Y),z1]
                break
    if b[0] - a[0] < .001 or b[1] - a[1] < .001 or plano.dentro((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, CAJA):
        continue
    for eje in range(3):
        for signo, cota in ((-1, a[eje]), (1, b[eje])):
            l, h = list(a), list(b)
            l[eje] = h[eje] = cota
            rectangulo('Rodapie', eje, signo, l, h)

for mat, bm in PARCHE.items():
    me = bpy.data.meshes.new('parche_' + mat)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[mat])
    COL.objects.link(bpy.data.objects.new('parche_' + mat, me))

# ------------------------------------------------------------------ la base, tal como está
AMARILLA = ("AmSuelo", "AmIzq", "AmDer", "AmFondo", "AmFrente", "AmTecho", "Fluor", "LuzAm", "PuertaMarco", "Puerta",
            "MesaAm", "PataAm", "Franja", "CajaAm", "Correa5", "Correa8", "Correa11", "Correa14")
with bpy.data.libraries.load(str(AQUI.parent / 'Sala0' / 'Sala0.blend')) as (src, dst):
    dst.objects = src.objects
SALA = bpy.data.collections.new('Sala0')
S.collection.children.link(SALA)
traer = Matrix.Translation((base_['x'], base_['puerta_y'] - 1.7, 0))
for o in [o for o in dst.objects if o]:
    if o.type == 'CAMERA' or (o.name.startswith(AMARILLA) and not o.name.startswith('AmDintel')):
        bpy.data.objects.remove(o)
        continue
    SALA.objects.link(o)
    if o.name.startswith('AmDintel'):
        for p in o.data.vertices:
            if p.co.z < 3.4:
                p.co.z = 2.55
    if o.parent is None:
        o.matrix_basis = traer @ o.matrix_basis

# ------------------------------------------------------------------ nuestras lámparas
del_nivel0('# ---------- panel fluorescente', '# ------------------------------------------------------------------ atrezo, poco')

# las luces bajo el agua conservan su cuerpo
CUERPO_FOCO = liso('FocoAgua', (.3, .6, .65), .3, emite=(.62, .93, 1.), fuerza=4)
for x, y, z, s, w in mapa.FOCOS:
    poner(malla('foco', lambda b: bmesh.ops.create_cube(b, size=1), [CUERPO_FOCO]), 'foco',
          Matrix.Translation((x + s * .015, y, z)) @ Matrix.Diagonal((.03, .7, .4, 1)))

# ------------------------------------------------------------------ objetos, como en el mapa anterior
del_nivel0("PH = RAIZ / 'Blender'", "for o in D['objetos']:")
FUENTE.update(estanteria='steel_frame_shelves_01', sofa_a='sofa_02', sofa_b='sofa_03', sofa_c='Sofa_01',
              telefono='korean_public_payphone_01', ruedas='wheelchair_01', escalera='wooden_ladder_02')


def de_su_mapa(prefijo):
    """Un mueble que ya está en su escena, como prototipo para repetirlo."""
    o = next(o for o in S.collection.objects if o.name.startswith(prefijo))
    giro3 = o.matrix_world.to_3x3().to_4x4()
    PROTOS[prefijo] = ([(o.data, giro3)], min((giro3 @ v.co).z for v in o.data.vertices))


de_su_mapa('television_02')
de_su_mapa('old_bed_frame')
FUENTE.update(tele='television_02', cama='old_bed_frame')


def mueble(tipo, x, y, giro, z=0., vuelco=0.):
    mallas, zmin = PROTOS[FUENTE[tipo]] if FUENTE[tipo] in PROTOS else prototipo(tipo)
    m = Matrix.Translation((x, y, z - zmin)) @ Matrix.Rotation(giro, 4, 'Z') @ Matrix.Rotation(vuelco, 4, 'Y')
    for me, propia in mallas:
        poner(me, 'obj_' + tipo, m @ propia)


def pared_cercana(x, y):
    mejor = None
    for k in range(4):
        a = k * math.pi / 2
        for d in (i * .05 for i in range(4, 100)):
            if V.en(x + math.cos(a) * d, y + math.sin(a) * d, 1.3) == 0:
                if mejor is None or d < mejor[0]:
                    mejor = (d, a)
                break
    return mejor


r_ = random.Random(31)
for o in D['objetos']:
    t, x, y, g = o['tipo'], o['x'], o['y'], o['giro']
    girar = lambda dx, dy: (x + dx * math.cos(g) - dy * math.sin(g), y + dx * math.sin(g) + dy * math.cos(g))
    if t == 'sillas':
        for k in range(20):
            a, d = r_.uniform(0, 6.283), r_.random() ** .5 * 1.9
            tumbada = r_.random() < .35
            mueble('silla', x + math.cos(a) * d, y + math.sin(a) * d, r_.uniform(0, 6.283), .26 if tumbada else 0, math.pi / 2 if tumbada else 0)
    elif t == 'sofas':
        for tipo, (dx, dy), da in (('sofa_a', (0, 1.15), 0), ('sofa_b', (-1.35, -.35), math.pi / 2), ('sofa_c', (1.45, -.6), -math.pi / 2 - .35)):
            mueble(tipo, *girar(dx, dy), g + da)
    elif t == 'estanterias':
        for dx in (-.95, .95):
            mueble('estanteria', *girar(dx, 0), g)
        for dx, dy in ((-1.2, -.75), (.5, -.9), (1.35, -.6)):
            mueble('caja', *girar(dx, dy), g + r_.uniform(-.6, .6))
    elif t == 'tele':
        mueble('tele', *girar(0, .5), g)
        mueble('silla', *girar(0, -.9), g + math.pi / 2)
    elif t == 'cajas':
        for dx, dy, dz in ((-.32, 0, 0), (.34, .06, 0), (.02, .02, .34), (.5, -.55, 0)):
            mueble('caja', *girar(dx, dy), g + r_.uniform(-.5, .5), dz)
    elif t == 'telefono':
        p = pared_cercana(x, y)
        if p:
            d, a = p
            mueble('telefono', x + math.cos(a) * (d - .12), y + math.sin(a) * (d - .12), a + math.pi / 2, 1.05)
    else:
        mueble({'silla': 'silla', 'cama': 'cama', 'maleta': 'maleta', 'papelera': 'papelera', 'cartel': 'cartel', 'ruedas': 'ruedas', 'escalera': 'escalera'}[t], x, y, g)

if HABITACIONES:
    mueble("cama",37.9,83.8,.19,5.44)

# ------------------------------------------------------------------ agua
agua_m, nt, p = nuevo('AguaVista')
p.inputs['Base Color'].default_value = (.55, .80, .77, 1)
p.inputs['Roughness'].default_value = .02
p.inputs['IOR'].default_value = 1.33
p.inputs['Transmission Weight'].default_value = .95
bump = n_(nt, 'ShaderNodeBump', Strength=.12, Distance=.02)
nt.links.new(ruido(nt, posicion(nt, 1.), 2.2, 2), bump.inputs['Height'])
nt.links.new(bump.outputs[0], p.inputs['Normal'])
for x0, y0, x1, y1, fondo, nivel_ in mapa.AGUA:
    me = bpy.data.meshes.new('agua')
    me.from_pydata([(x0, y0, nivel_), (x1, y0, nivel_), (x1, y1, nivel_), (x0, y1, nivel_)], [], [(0, 1, 2, 3)])
    me.materials.append(agua_m)
    COL.objects.link(bpy.data.objects.new('agua', me))

# ------------------------------------------------------------------ suelo mojado cerca de las piscinas
CERCA = bpy.data.images.load(str(AQUI / 'cerca.png'))
CERCA.colorspace_settings.name = 'Non-Color'


def mojar(m):
    nt = m.node_tree
    L = nt.links
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')

    def fuente(nombre):
        e = p.inputs[nombre]
        if e.is_linked:
            s = e.links[0].from_socket
            L.remove(e.links[0])
            return s
        v = e.default_value
        return v if isinstance(v, float) else tuple(v)[:3]

    col, rug = fuente('Base Color'), fuente('Roughness')
    mundo = posicion(nt, 1.)
    plano_ = nt.nodes.new('ShaderNodeMapping')
    plano_.inputs['Scale'].default_value = (1 / 220, 1 / 200, 1)
    L.new(mundo, plano_.inputs['Vector'])
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image, t.extension = CERCA, 'EXTEND'
    L.new(plano_.outputs[0], t.inputs['Vector'])
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    L.new(t.outputs['Color'], bw.inputs[0])
    cerca_ = bw.outputs[0]
    g = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    L.new(g.outputs['True Normal'], sep.inputs[0])
    piso = mate(nt, 'GREATER_THAN', sep.outputs['Z'], .9)
    campo = mate(nt, 'ADD', ruido(nt, mundo, .23), mate(nt, 'MULTIPLY', mate(nt, 'SUBTRACT', ruido(nt, mundo, 1.3, 7), .5), .75))
    campo = mate(nt, 'ADD', campo, mate(nt, 'MULTIPLY', cerca_, .05))
    humedo = mate(nt, 'MULTIPLY', mate(nt, 'MULTIPLY', tramo(nt, campo, .40, .56), tramo(nt, cerca_, 0, .6)), piso)
    charco = mate(nt, 'MULTIPLY', mate(nt, 'MULTIPLY', tramo(nt, campo, .57, .63), tramo(nt, cerca_, .3, 1)), piso)
    c = mezcla(nt, humedo, col, mezcla(nt, 1., col, (.60, .55, .47), 'MULTIPLY'))
    c = mezcla(nt, mate(nt, 'MULTIPLY', charco, .6), c, (.045, .035, .016))
    L.new(c, p.inputs['Base Color'])
    r = mate(nt, 'MULTIPLY', rug, mate(nt, 'SUBTRACT', 1, mate(nt, 'MULTIPLY', humedo, .7)))
    L.new(mate(nt, 'MULTIPLY', r, mate(nt, 'SUBTRACT', 1, mate(nt, 'MULTIPLY', charco, .94))), p.inputs['Roughness'])
    L.new(mate(nt, 'MULTIPLY', charco, .6), p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value = .015


for nombre in ('Moqueta', 'Suelo', 'Azulejo', 'Gresite', 'Parquet', 'Acera'):
    if nombre in bpy.data.materials:
        mojar(bpy.data.materials[nombre])

# texturas que en su .blend apuntan a archivos que no subió: están en su carpeta de Unity
SUBIDAS = RAIZ / 'Assets' / 'Mapa' / 'Original' / 'Texturas'
for im in bpy.data.images:
    if im.source == 'FILE' and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).exists():
        nombre = Path(im.filepath.replace('\\', '/')).stem
        for c in (nombre + '.jpg', nombre + '.png', nombre.replace('_2k', '') + '.png', nombre.replace('_2k', '') + '.jpg'):
            if (SUBIDAS / c).exists():
                im.filepath = str(SUBIDAS / c)
                im.reload()
                break
        else:
            print('SIN TEXTURA', nombre)
            for m in bpy.data.materials:             # sin ella manda el valor fijo del material
                if m.node_tree:
                    for n in [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image == im]:
                        for l in [l for sal in n.outputs for l in sal.links]:
                            m.node_tree.links.remove(l)

# ------------------------------------------------------------------ cámara y render
mundo_ = bpy.data.worlds.new('negro')
S.world = mundo_
mundo_.use_nodes = True
fondo = next(n for n in mundo_.node_tree.nodes if n.type == 'BACKGROUND')
fondo.inputs['Color'].default_value = (.010, .007, .003, 1)
cam = bpy.data.cameras.new('cam')
cam.sensor_fit = 'VERTICAL'
cam.clip_start = .03
camara = bpy.data.objects.new('camara', cam)
COL.objects.link(camara)
S.camera = camara
S.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for tipo in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = tipo
    except TypeError:
        continue
    prefs.get_devices()
    if any(d.type == tipo for d in prefs.devices):
        for dev in prefs.devices:
            dev.use = dev.type == tipo
        S.cycles.device = 'GPU'
        break
S.cycles.samples = MUESTRAS
S.cycles.use_adaptive_sampling = True
S.cycles.use_denoising = True
S.cycles.max_bounces = 8
S.cycles.sample_clamp_indirect = 8
S.render.use_compositing = False
S.render.resolution_x, S.render.resolution_y = ANCHO, ANCHO * 9 // 16
S.render.resolution_percentage = 100
S.view_settings.view_transform = 'AgX'
try:
    S.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
S.view_settings.exposure = .8          # sus papeles son más oscuros que los nuestros
S.render.image_settings.file_format = 'PNG'

P = 1e9                                  # este mapa no se repite


def altura(x, y, z):
    """Alto de la sala bajo una lámpara: aquí hay suelos hundidos y la cota del techo no basta."""
    return min(max(z - plano.suelo_bajo(x, y, z - .2), 2.0), 6.0)


from fotometria import panel
import os

luces = []
def iluminar(ojo, mira):
    if luces:
        return
    for l in D['lamparas']:
        estado = l['estado']
        potencia = dict(encendida=1., parcial=.75, parpadea=.6, apagada=0., rota=.22 if l.get('chispa') else 0.)[estado]
        if not potencia:
            continue
        x,y,z = l['x'],l['y'],l['z']
        a = bpy.data.lights.new('Fluorescente', 'AREA')
        panel(a, x, y, altura(x,y,z), potencia, l['estrecha'], l['sala'] == 1)
        o = bpy.data.objects.new('Panel ' + estado, a)
        COL.objects.link(o)
        o.location = (x,y,z - (.5 if estado == 'rota' else .122))
        o.visible_camera = o.visible_glossy = False
        luces.append(o)

if QUE == 'exportar':
    exec(compile((AQUI / 'exportar.py').read_text(encoding='utf-8'), 'exportar.py', 'exec'))
    sys.exit(0)

dest = Path(os.environ.get('M22_VISTAS') or AQUI / 'Vistas')
dest.mkdir(parents=True, exist_ok=True)
S.cycles.diffuse_bounces = 6
if ALTAS:
    S.render.use_simplify = True
    if '1024' in S.cycles.bl_rna.properties['texture_limit_render'].enum_items.keys():
        S.cycles.texture_limit_render = '1024'
nombres = list(D['vistas']) if QUE == 'todas' else [] if QUE == 'ninguna' else QUE.split(',')
for nombre in nombres:
    v = D['vistas'][nombre]
    ojo, mira = Vector(v['ojo']), Vector(v['mira'])
    iluminar(ojo, mira)
    camara.location = ojo
    camara.rotation_euler = (mira - ojo).to_track_quat('-Z', 'Y').to_euler()
    cam.angle_y = math.radians(69)
    S.render.filepath = str(dest / f'{nombre}.png')
    if nombre == nombres[0] and os.environ.get('M22_VISTAS'):
        bpy.ops.wm.save_as_mainfile(filepath=str(AQUI / ('Habitaciones22.blend' if HABITACIONES else 'Vacios22.blend' if VACIO else 'Alturas22.blend' if ALTAS else 'Iluminacion22.blend')), copy=True, compress=True)
    bpy.ops.render.render(write_still=True)
    print('VISTA', nombre, 'luces', len(luces), flush=True)
print('FIN objetos', len(S.collection.all_objects), 'lámparas encendidas', len(ENCENDIDAS))
