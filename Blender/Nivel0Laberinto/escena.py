"""Monta en Blender el laberinto de plano.json y renderiza las vistas para aprobarlo.

    blender -b --python-exit-code 1 -P Blender/Nivel0Laberinto/escena.py -- [vistas] [muestras] [ancho]
    vistas: nombres separados por comas o "todas"
"""
import bpy, bmesh, json, math, random, sys
from pathlib import Path
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUE = args[0] if args else 'todas'
MUESTRAS = int(args[1]) if len(args) > 1 else 160
ANCHO = int(args[2]) if len(args) > 2 else 1600

D = json.load(open(AQUI / 'plano.json'))
N, C = D['N'], D['C']
P = N * C
salas = D['salas']
pasos = {(i, j, d): t for i, j, d, t in D['pasos']}
rng = random.Random(7)
sala_de = {}
for k, s in enumerate(salas):
    for i, j in s['celdas']:
        sala_de[i, j] = k

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = S.collection


# ------------------------------------------------------------------ materiales
def nuevo(nombre):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, p


def liso(nombre, color, rug=.5, metal=0., emite=None, fuerza=0.):
    m, nt, p = nuevo(nombre)
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rug
    p.inputs['Metallic'].default_value = metal
    if emite:
        p.inputs['Emission Color'].default_value = (*emite, 1)
        p.inputs['Emission Strength'].default_value = fuerza
    return m


def n_(nt, tipo, **entradas):
    n = nt.nodes.new(tipo)
    for k, v in entradas.items():
        n.inputs[k.replace('_', ' ')].default_value = v
    return n


def mate(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    for k, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            nt.links.new(v, n.inputs[k])
    return n.outputs[0]


def tramo(nt, val, a, b, x=0., y=1.):
    n = nt.nodes.new('ShaderNodeMapRange')
    n.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(val, n.inputs['Value'])
    n.inputs['From Min'].default_value = a
    n.inputs['From Max'].default_value = b
    n.inputs['To Min'].default_value = x
    n.inputs['To Max'].default_value = y
    return n.outputs['Result']


def mezcla(nt, f, a, b, modo='MIX'):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = modo
    for nombre, v in (('Factor', f), ('A', a), ('B', b)):
        sock = next(s for s in n.inputs if s.name == nombre and (s.type == 'VALUE' if nombre == 'Factor' else s.type == 'RGBA'))
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = (*v, 1)
        else:
            nt.links.new(v, sock)
    return next(s for s in n.outputs if s.type == 'RGBA')


def imagen(ruta, datos=False):
    im = bpy.data.images.load(str(ruta), check_existing=True)
    if datos:
        im.colorspace_settings.name = 'Non-Color'
    return im


def textura(nt, im, vector, caja=False):
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = im
    if caja:
        t.projection = 'BOX'
        t.projection_blend = .02
    nt.links.new(vector, t.inputs['Vector'])
    return t.outputs['Color']


def posicion(nt, escala):
    g = nt.nodes.new('ShaderNodeNewGeometry')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (escala,) * 3
    nt.links.new(g.outputs['Position'], mp.inputs['Vector'])
    return mp.outputs['Vector']


def ruido(nt, vector, escala, detalle=5.):
    n = n_(nt, 'ShaderNodeTexNoise', Scale=escala, Detail=detalle, Roughness=.55)
    nt.links.new(vector, n.inputs['Vector'])
    return n.outputs['Fac']


T15 = RAIZ / 'Assets' / 'Backrooms15' / 'Texturas'
TR = RAIZ / 'Blender' / 'Revision15' / 'Texturas'


def moqueta():
    """Moqueta beige escaneada con zonas empapadas y charcos de un líquido turbio."""
    m, nt, p = nuevo('MoquetaHumeda')
    L = nt.links
    uv, mundo = posicion(nt, 1 / .85), posicion(nt, 1.)
    dif = textura(nt, imagen(T15 / 'dirty_carpet_diff.jpg'), uv)
    ao = textura(nt, imagen(T15 / 'dirty_carpet_ao.jpg', True), uv)
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    L.new(dif, bw.inputs[0])
    lum = tramo(nt, bw.outputs[0], .04, .34)
    beige = mezcla(nt, lum, (.22, .18, .125), (.74, .66, .50))
    beige = mezcla(nt, .6, beige, ao, 'MULTIPLY')
    beige = mezcla(nt, tramo(nt, ruido(nt, mundo, .9, 6), .45, .72, 0, .3), beige, (.29, .23, .14))  # manchas viejas
    beige = mezcla(nt, 1., beige, mezcla(nt, tramo(nt, ruido(nt, mundo, 170, 2), .36, .64), (.55, .55, .55), (1.38, 1.36, 1.30)), 'MULTIPLY')
    grande, medio = ruido(nt, mundo, .23), ruido(nt, mundo, 1.3, 7)
    campo = mate(nt, 'ADD', grande, mate(nt, 'MULTIPLY', mate(nt, 'SUBTRACT', medio, .5), .75))
    for v in D['vistas'].values():                    # charco colocado para el primer plano
        if 'charco' in v:
            d = nt.nodes.new('ShaderNodeVectorMath')
            d.operation = 'DISTANCE'
            L.new(mundo, d.inputs[0])
            d.inputs[1].default_value = (*v['charco'], 0)
            campo = mate(nt, 'ADD', campo, tramo(nt, d.outputs['Value'], .15, 1.3, .14, 0))
    humedo = tramo(nt, campo, .40, .56)
    charco = tramo(nt, campo, .60, .65)
    borde = mate(nt, 'MULTIPLY', tramo(nt, campo, .43, .47), tramo(nt, campo, .47, .52, 1, 0))
    col = mezcla(nt, humedo, beige, mezcla(nt, 1., beige, (.60, .55, .47), 'MULTIPLY'))
    col = mezcla(nt, mate(nt, 'MULTIPLY', borde, .25), col, (.16, .11, .05))   # cerco amarillento
    col = mezcla(nt, mate(nt, 'MULTIPLY', charco, .72), col, (.045, .035, .016))
    L.new(col, p.inputs['Base Color'])
    rug = mate(nt, 'SUBTRACT', .93, mate(nt, 'MULTIPLY', humedo, .66))
    rug = mate(nt, 'MULTIPLY', rug, mate(nt, 'SUBTRACT', 1, mate(nt, 'MULTIPLY', charco, .94)))
    L.new(rug, p.inputs['Roughness'])
    p.inputs['Specular IOR Level'].default_value = .45
    p.inputs['Sheen Weight'].default_value = .08
    nm = nt.nodes.new('ShaderNodeNormalMap')
    L.new(textura(nt, imagen(T15 / 'dirty_carpet_nor.jpg', True), uv), nm.inputs['Color'])
    L.new(mate(nt, 'MULTIPLY', mate(nt, 'SUBTRACT', 1, charco), 1.1), nm.inputs['Strength'])
    bump = n_(nt, 'ShaderNodeBump', Distance=.012)
    L.new(mate(nt, 'MULTIPLY', mate(nt, 'SUBTRACT', 1, charco), .85), bump.inputs['Strength'])
    L.new(ruido(nt, mundo, 130, 2), bump.inputs['Height'])
    L.new(nm.outputs[0], bump.inputs['Normal'])
    L.new(bump.outputs[0], p.inputs['Normal'])
    L.new(mate(nt, 'MULTIPLY', charco, .6), p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value = .015
    if 'Thin Film Thickness' in p.inputs:
        L.new(mate(nt, 'MULTIPLY', charco, mate(nt, 'ADD', 260, mate(nt, 'MULTIPLY', ruido(nt, mundo, 4, 3), 260))),
              p.inputs['Thin Film Thickness'])
        p.inputs['Thin Film IOR'].default_value = 1.38
    return m


def papel():
    m, nt, p = nuevo('Papel')
    L = nt.links
    uv, mundo = posicion(nt, 2.), posicion(nt, 1.)
    col = textura(nt, imagen(TR / 'Papel.png'), uv, True)
    col = mezcla(nt, 1., col, (.95, .92, .80), 'MULTIPLY')
    g = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    L.new(g.outputs['Position'], sep.inputs[0])
    sube = mate(nt, 'ADD', sep.outputs['Z'], mate(nt, 'MULTIPLY', ruido(nt, mundo, 2.2, 8), -.75))
    humedad = tramo(nt, sube, -.33, .10, .85, 0)     # la humedad del suelo trepa por la pared
    col = mezcla(nt, humedad, col, (.17, .11, .045))
    col = mezcla(nt, tramo(nt, ruido(nt, mundo, .55, 6), .5, .72, 0, .4), col, (.34, .26, .12))
    L.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .82
    p.inputs['Specular IOR Level'].default_value = .2
    bump = n_(nt, 'ShaderNodeBump', Strength=.18, Distance=.002)
    L.new(textura(nt, imagen(TR / 'PapelBump.png', True), uv, True), bump.inputs['Height'])
    L.new(bump.outputs[0], p.inputs['Normal'])
    return m


def techo():
    m, nt, p = nuevo('Techo')
    L = nt.links
    uv, mundo = posicion(nt, 1 / .6), posicion(nt, 1.)
    col = textura(nt, imagen(TR / 'Techo.png'), uv)
    col = mezcla(nt, tramo(nt, ruido(nt, mundo, .7, 7), .58, .66, 0, .5), col, (.28, .17, .06))  # goteras
    L.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .9
    bump = n_(nt, 'ShaderNodeBump', Strength=.45, Distance=.003)
    L.new(textura(nt, imagen(TR / 'TechoBump.png', True), uv), bump.inputs['Height'])
    L.new(bump.outputs[0], p.inputs['Normal'])
    return m


M_MOQ, M_PAPEL, M_TECHO = moqueta(), papel(), techo()
M_ZOC = liso('Zocalo', (.075, .045, .022), .35)
M_MARCO = liso('Marco', (.05, .045, .038), .42, .7)
M_LAMA = liso('Lama', (.16, .14, .11), .3, .85)
M_REFL = liso('Reflector', (.83, .80, .72), .24, .75)
M_BASE = liso('Portalampara', (.62, .60, .54), .5)
CALIDO = (1., .87, .66)
M_TUBO = liso('TuboEncendido', (.9, .88, .8), .2, emite=CALIDO, fuerza=9)
M_TENUE = liso('TuboTenue', (.75, .72, .66), .2, emite=(1., .66, .38), fuerza=1.6)
M_MUERTO = liso('TuboApagado', (.52, .50, .45), .12)
M_CABLE = liso('CableNegro', (.008, .008, .008), .38)
M_CABLE2 = liso('CableGris', (.16, .15, .13), .45)
M_CABLE3 = liso('CableRojo', (.20, .015, .01), .4)
M_COBRE = liso('Cobre', (.75, .36, .15), .25, 1.)
M_FOSF = liso('Fosforo', (.62, .63, .60), .09)
M_VIDRIO, nt, p = nuevo('Vidrio')
p.inputs['Base Color'].default_value = (.86, .93, .90, 1)
p.inputs['Roughness'].default_value = .02
p.inputs['IOR'].default_value = 1.5
p.inputs['Transmission Weight'].default_value = .93


# ------------------------------------------------------------------ piezas
def malla(nombre, construir, materiales):
    b = bmesh.new()
    construir(b)
    me = bpy.data.meshes.new(nombre)
    b.to_mesh(me)
    b.free()
    for m in materiales:
        me.materials.append(m)
    return me


LAMPARA = -1          # índice de la lámpara a la que pertenece lo que se va colocando


def poner(me, nombre, matriz):
    o = bpy.data.objects.new(nombre, me)
    o['lamp'] = LAMPARA
    COL.objects.link(o)
    o.matrix_world = matriz
    return o


def bloque(b, centro, tam, mat=0, giro=None):
    mtx = Matrix.Translation(centro) @ (giro or Matrix.Identity(4)) @ Matrix.Diagonal((*tam, 1))
    for f in {f for v in bmesh.ops.create_cube(b, size=1, matrix=mtx)['verts'] for f in v.link_faces}:
        f.material_index = mat


def cilindro(b, a, z, radio, mat=0, seg=14, tapas=True):
    a, z = Vector(a), Vector(z)
    v = z - a
    mtx = Matrix.Translation((a + z) / 2) @ v.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    res = bmesh.ops.create_cone(b, cap_ends=tapas, segments=seg, radius1=radio, radius2=radio, depth=v.length, matrix=mtx)
    for f in {f for vert in res['verts'] for f in vert.link_faces}:
        f.material_index = mat
        f.smooth = len(f.verts) == 4


def cubo_unidad(mat):
    return malla('cubo_' + mat.name, lambda b: bmesh.ops.create_cube(b, size=1), [mat])


CUBO_PAPEL, CUBO_ZOC = cubo_unidad(M_PAPEL), cubo_unidad(M_ZOC)


def caja(x, y, z0, z1, sx, sy, me=CUBO_PAPEL):
    if z1 - z0 < .02:
        return
    poner(me, 'muro', Matrix.Translation((x, y, (z0 + z1) / 2)) @ Matrix.Diagonal((sx, sy, z1 - z0, 1)))


def muro(x, y, sx, sy, alto, z0=0.):
    caja(x, y, z0, alto, sx, sy)
    if z0 == 0:
        caja(x, y, 0, .09, sx + .016, sy + .016, CUBO_ZOC)


def cara(nombre, x0, y0, w, h, z, mat, abajo):
    def c(b):
        v = [b.verts.new((sx * w / 2, sy * h / 2, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        b.faces.new(v[::-1] if abajo else v)
    poner(malla(nombre, c, [mat]), nombre, Matrix.Translation((x0 + w / 2, y0 + h / 2, z)))


for k, s in enumerate(salas):
    if s['tipo'] == 'inicio':
        continue
    cara('suelo', s['x0'] * C, s['y0'] * C, s['w'] * C, s['h'] * C, 0, M_MOQ, False)
    cara('techo', s['x0'] * C, s['y0'] * C, s['w'] * C, s['h'] * C, s['alto'], M_TECHO, True)

E = .16          # grosor de muro
PUERTA = 1.3
for (i, j, d), tipo in pasos.items():
    a = salas[sala_de[i, j]]
    b = salas[sala_de[(i + 1) % N, j] if d == 'E' else sala_de[i, (j + 1) % N]]
    bajo, alto = sorted((a['alto'], b['alto']))
    cx, cy = ((i + 1) * C, (j + .5) * C) if d == 'E' else ((i + .5) * C, (j + 1) * C)
    largo = (E, C + E) if d == 'E' else (C + E, E)
    if tipo == 'muro':
        muro(cx, cy, *largo, alto + .02)
    elif tipo == 'puerta':
        jamba = (C - PUERTA) / 2
        for signo in (-1, 1):
            off = signo * (PUERTA / 2 + jamba / 2)
            if d == 'E':
                muro(cx, cy + off, E, jamba + E * .5, alto + .02)
            else:
                muro(cx + off, cy, jamba + E * .5, E, alto + .02)
        dintel = min(2.2, bajo - .08)
        muro(cx, cy, *((E, PUERTA) if d == 'E' else (PUERTA, E)), alto + .02, dintel)
    elif tipo == 'ventana':
        muro(cx, cy, *largo, .95)
        muro(cx, cy, *largo, alto + .02, 2.05)
    elif tipo == 'entrada':                  # puerta de la Sala 0: 2,3 m centrados en x = entrada
        lado = C - 1.15
        muro(cx + (-1 if cx < D['entrada'][0] else 1) * (1.15 + lado / 2 - C / 2), cy, lado + E * .5, E, alto + .02)
        muro(cx, cy, C + E, E, alto + .02, 2.56)
    elif alto - bajo > .05:
        muro(cx, cy, *largo, alto + .02, bajo)

# grietas: dos paños interiores dejan 0,9 m de paso
PASO = .9
for k, s in enumerate(salas):
    if s['tipo'] != 'grieta':
        continue
    lado = (C - PASO) / 2
    vert = s['h'] > 1
    for i, j in s['celdas']:
        for signo in (-1, 1):
            if vert:
                e = pasos[(i, j, 'E')] if signo > 0 else pasos[((i - 1) % N, j, 'E')]
            else:
                e = pasos[(i, j, 'N')] if signo > 0 else pasos[(i, (j - 1) % N, 'N')]
            trozos = [(0, C)] if e == 'muro' else [(-(C + .9) / 4, (C - .9) / 2), ((C + .9) / 4, (C - .9) / 2)]
            for off, lon in trozos:
                q = signo * (PASO / 2 + lado / 2)
                if vert:
                    muro((i + .5) * C + q, (j + .5) * C + off, lado, lon, s['alto'])
                else:
                    muro((i + .5) * C + off, (j + .5) * C + q, lon, lado, s['alto'])


# ---------- panel fluorescente de rejilla 4x4, como el de la foto
XT = (-.45, -.15, .15, .45)


def cuerpo(roto):
    def c(b):
        bloque(b, (0, 0, -.004), (1.2, 1.2, .006), 2)
        for x in (-.3, 0, .3):                       # caballetes del reflector
            for signo in (-1, 1):
                v = [b.verts.new((x + signo * .055, y, -.006)) for y in (-.57, .57)]
                v += [b.verts.new((x, y, -.078)) for y in (.57, -.57)]
                f = b.faces.new(v if signo > 0 else v[::-1])
                f.material_index = 2
        for signo in (-1, 1):
            v = [b.verts.new((signo * .52, y, -.006)) for y in (-.57, .57)]
            v += [b.verts.new((signo * .585, y, -.09)) for y in (.57, -.57)]
            b.faces.new(v[::-1] if signo > 0 else v).material_index = 2
        for x in XT:
            for y in (-.56, .56):
                bloque(b, (x, y, -.042), (.055, .035, .05), 3)
        for k, t in enumerate((-.3, 0, .3)):          # lamas
            if roto and k == 2:
                bloque(b, (t, -.33, -.094), (.005, .52, .026), 1)
                bloque(b, (.21, .12, -.155), (.005, .6, .026), 1, Matrix.Rotation(.45, 4, 'Z') @ Matrix.Rotation(-.22, 4, 'X'))
            else:
                bloque(b, (t, 0, -.094), (.005, 1.14, .026), 1)
            bloque(b, (0, t, -.094), (1.14, .005, .026), 1)
        for signo in (-1, 1):                         # marco
            bloque(b, (signo * .605, 0, -.055), (.05, 1.26, .11), 0)
            bloque(b, (0, signo * .605, -.055), (1.16, .05, .11), 0)
    return malla('panel_roto' if roto else 'panel', c, [M_MARCO, M_LAMA, M_REFL, M_BASE])


def tubos(estados):
    """estados: por tubo, 0 encendido, 1 tenue, 2 muerto, 3 ausente, 4 partido."""
    def c(b):
        for x, e in zip(XT, estados):
            if e == 3:
                continue
            if e == 4:
                cilindro(b, (x, -.55, -.048), (x, -.29, -.048), .019, 2, tapas=False)
                cilindro(b, (x, .55, -.048), (x, .40, -.062), .019, 2, tapas=False)
                continue
            cilindro(b, (x, -.55, -.048), (x, .55, -.048), .019, e)
    return malla('tubos', c, [M_TUBO, M_TENUE, M_MUERTO])


PANEL, PANEL_ROTO = cuerpo(False), cuerpo(True)
TUBOS = {}


def juego(e):
    return TUBOS.setdefault(e, tubos(e))


def curva(puntos, radio, mat, nombre='cable'):
    cu = bpy.data.curves.new(nombre, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radio
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(puntos) - 1)
    origen = Vector(puntos[0])
    for bp, co in zip(sp.bezier_points, puntos):
        bp.co = Vector(co) - origen
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.materials.append(mat)
    o = bpy.data.objects.new(nombre, cu)
    o['lamp'] = LAMPARA
    COL.objects.link(o)
    o.location = origen
    return o


# ---------- cristales y trozos de tubo
def esquirla(k):
    r = random.Random(100 + k)

    def c(b):
        lados = r.choice([3, 3, 4, 5])
        base = []
        for a in range(lados):
            an = a / lados * 6.283 + r.uniform(-.4, .4)
            ra = r.uniform(.25, 1.)
            base.append((math.cos(an) * ra * .045, math.sin(an) * ra * .022))
        abajo = [b.verts.new((x, y, 0)) for x, y in base]
        arriba = [b.verts.new((x, y, .0018)) for x, y in base]
        b.faces.new(abajo[::-1])
        b.faces.new(arriba)
        for a in range(lados):
            b.faces.new((abajo[a], abajo[(a + 1) % lados], arriba[(a + 1) % lados], arriba[a]))
    return malla('esquirla', c, [M_VIDRIO])


def teja(k):
    """Trozo curvo de tubo roto, blanco de fósforo por dentro y con los bordes en sierra."""
    r = random.Random(200 + k)

    def c(b):
        seg, arco = 10, r.uniform(3.4, 5.6)
        largo = r.uniform(.025, .12)
        aros = []
        for lado in (-1, 1):
            aro = []
            for a in range(seg + 1):
                an = -arco / 2 + arco * a / seg
                aro.append(b.verts.new((lado * largo / 2 + r.uniform(-.016, .016),
                                        math.sin(an) * .019, .019 - math.cos(an) * .019)))
            aros.append(aro)
        for a in range(seg):
            f = b.faces.new((aros[0][a], aros[1][a], aros[1][a + 1], aros[0][a + 1]))
            f.smooth = True
    return malla('teja', c, [M_FOSF])


ESQ = [esquirla(k) for k in range(9)]
TEJAS = [teja(k) for k in range(5)]


def restos(x, y):
    for _ in range(330):
        d, an = abs(rng.gauss(0, .55)), rng.uniform(0, 6.283)
        m = (Matrix.Translation((x + math.cos(an) * d, y + math.sin(an) * d, .012 + rng.uniform(0, .006)))
             @ Matrix.Rotation(rng.uniform(0, 6.283), 4, 'Z') @ Matrix.Rotation(rng.gauss(0, .28), 4, 'X')
             @ Matrix.Scale(rng.choice([.2, .3, .45, .6, .75, 1.1]), 4))
        poner(ESQ[rng.randrange(9)], 'cristal', m)
    for _ in range(8):
        d, an = abs(rng.gauss(0, .5)), rng.uniform(0, 6.283)
        m = (Matrix.Translation((x + math.cos(an) * d, y + math.sin(an) * d, .012))
             @ Matrix.Rotation(rng.uniform(0, 6.283), 4, 'Z') @ Matrix.Rotation(rng.uniform(-.7, .7), 4, 'X'))
        poner(TEJAS[rng.randrange(5)], 'tubo_roto', m)
    for mat, radio in ((M_CABLE, .0075), (M_CABLE2, .006), (M_CABLE3, .0035)):
        px, py = x + rng.uniform(-.5, .5), y + rng.uniform(-.5, .5)
        an = rng.uniform(0, 6.283)
        pts = [(px, py, .016)]
        for _ in range(6):
            an += rng.uniform(-1.3, 1.3)
            px, py = px + math.cos(an) * .22, py + math.sin(an) * .22
            pts.append((px, py, .012 + radio + rng.uniform(0, .01)))
        curva(pts, radio, mat)


# ---------- colocación de lámparas
ENCENDIDAS = []      # (x, y, z, potencia relativa, estrecha)
for n, l in enumerate(D['lamparas']):
    LAMPARA = n
    x, y, z, estado = l['x'], l['y'], l['z'], l['estado']
    giro = Matrix.Rotation(l['giro'] * math.pi / 2, 4, 'Z')
    escala = Matrix.Diagonal((.55 if l['estrecha'] else 1, 1, .55, 1))
    if l['estrecha']:
        sala = salas[l['sala']]
        giro = Matrix.Rotation(0 if sala['h'] > 1 else math.pi / 2, 4, 'Z')
    base = Matrix.Translation((x, y, z)) @ giro
    if estado == 'rota':
        base = base @ Matrix.Translation((-.6, 0, -.02)) @ Matrix.Rotation(rng.uniform(.35, .62), 4, 'Y') @ Matrix.Translation((.6, 0, 0))
        poner(PANEL_ROTO, 'panel', base @ escala)
        poner(juego((1 if l.get('chispa') else 2, 3, 4, 3)), 'tubos', base @ escala)
        if l.get('chispa'):                       # el tubo que queda aún chisporrotea
            ENCENDIDAS.append((x, y, z - .5, .22, False))
        for dx, dy, mat, hasta in ((.45, .2, M_CABLE, 0), (.2, -.35, M_CABLE2, .9), (-.2, .3, M_CABLE3, 1.5), (.5, -.1, M_CABLE, 1.9)):
            arriba = Vector((x + dx * .5, y + dy * .5, z - .01))
            punta = Vector((x + dx + rng.uniform(-.2, .2), y + dy + rng.uniform(-.2, .2), min(hasta, z - .5) + .012))
            medio = arriba.lerp(punta, .55) + Vector((rng.uniform(-.18, .18), rng.uniform(-.18, .18), 0))
            curva([arriba, medio, punta], .006 if mat is not M_CABLE3 else .0035, mat)
            if hasta:
                curva([punta, punta + Vector((.012, .006, -.035))], .0016, M_COBRE)
        restos(x, y)
        continue
    poner(PANEL, 'panel', base @ escala)
    if estado == 'encendida':
        e = (0, 0, 0, 0)
    elif estado == 'parcial':
        muerto = l.get('muerto', rng.randrange(4))
        e = tuple(2 if t == muerto else 0 for t in range(4))
    elif estado == 'parpadea':
        e = tuple(rng.choice([0, 1, 1, 2]) for _ in range(4))
    else:
        e = (2, 2, 2, 2)
    poner(juego(e), 'tubos', base @ escala)
    potencia = sum({0: .25, 1: .05, 2: 0}[t] for t in e)
    if potencia:
        ENCENDIDAS.append((x, y, z, potencia, l['estrecha']))
    if l.get('cable') or rng.random() < .16:          # cable suelto colgando por delante
        a = base @ Vector((rng.uniform(-.55, .55), .6, -.05))
        b_ = base @ Vector((rng.uniform(-.55, .55), -.6, -.11))
        curva([a, a.lerp(b_, .5) + Vector((rng.uniform(-.1, .1), 0, -rng.uniform(.09, .3))), b_], .0045, M_CABLE)


LAMPARA = -1
for s in salas:
    if s['alto'] <= 12:
        continue
    for _ in range(3):
        x = (s['x0'] + rng.uniform(.6, s['w'] - .6)) * C
        y = (s['y0'] + rng.uniform(.6, s['h'] - .6)) * C
        fin = rng.uniform(2.6, 6.5)
        curva([(x, y, s['alto']), (x + rng.uniform(-.3, .3), y + rng.uniform(-.3, .3), (s['alto'] + fin) / 2),
               (x + rng.uniform(-.2, .2), y + rng.uniform(-.2, .2), fin)], .011, M_CABLE)


# ------------------------------------------------------------------ atrezo, poco
PH = RAIZ / 'Blender' / 'Recursos' / 'PolyHaven'
FUENTE = dict(silla='plastic_monobloc_chair_01', caja='cardboard_box_01', cartel='WetFloorSign_01',
              maleta='vintage_suitcase', papelera='metal_trash_can')
PROTOS = {}


def prototipo(tipo):
    if tipo not in PROTOS:
        carpeta = PH / FUENTE[tipo]
        antes = set(bpy.data.objects)
        gltf = sorted(carpeta.glob('*.gltf'))
        if gltf:
            bpy.ops.import_scene.gltf(filepath=str(gltf[0]))
            nuevos = [o for o in bpy.data.objects if o not in antes]
        else:
            with bpy.data.libraries.load(str(next(carpeta.glob('*.blend')))) as (src, dst):
                dst.objects = src.objects
            nuevos = [o for o in dst.objects if o]
            for o in nuevos:
                COL.objects.link(o)
        bpy.context.view_layer.update()
        mallas = [(o.data, o.matrix_world.copy()) for o in nuevos if o.type == 'MESH']
        zmin = min((m @ Vector(c)).z for me, m in mallas for c in (v.co for v in me.vertices))
        for o in nuevos:
            bpy.data.objects.remove(o)
        PROTOS[tipo] = (mallas, zmin)
    return PROTOS[tipo]


for o in D['objetos']:
    mallas, zmin = prototipo(o['tipo'])
    base = Matrix.Translation((o['x'], o['y'], -zmin)) @ Matrix.Rotation(o['giro'], 4, 'Z')
    for me, m in mallas:
        poner(me, 'obj_' + o['tipo'], base @ m)

# ------------------------------------------------------------------ cámara y render
mundo = bpy.data.worlds.new('negro')
S.world = mundo
mundo.use_nodes = True
fondo = next(n for n in mundo.node_tree.nodes if n.type == 'BACKGROUND')
fondo.inputs['Color'].default_value = (.010, .007, .003, 1)

bpy.context.view_layer.update()
ORIGEN = {o: o.matrix_world.copy() for o in COL.objects}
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
S.render.resolution_x, S.render.resolution_y = ANCHO, ANCHO * 9 // 16
S.view_settings.view_transform = 'AgX'
try:
    S.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
S.render.image_settings.file_format = 'PNG'

luces = []


def cerca(v, ref):
    return v - P * round((v - ref) / P)


def iluminar(ojo, mira):
    for o in luces:
        bpy.data.objects.remove(o)
    luces.clear()
    centro = Vector(ojo).lerp(Vector(mira), .7)
    for x, y, z, pot, estrecha in ENCENDIDAS:
        x, y = cerca(x, centro.x), cerca(y, centro.y)
        if (x - centro.x) ** 2 + (y - centro.y) ** 2 > 42 ** 2:
            continue
        a = bpy.data.lights.new('panel', 'AREA')
        a.shape = 'RECTANGLE'
        a.size, a.size_y = (.55 if estrecha else 1.1), 1.1
        a.color = CALIDO
        a.energy = 112 * pot * (z / 2.7) ** 1.1
        o = bpy.data.objects.new('luz', a)
        COL.objects.link(o)
        o.location = (x, y, z - .122)
        o.visible_camera = False
        o.visible_glossy = False
        luces.append(o)


if QUE == 'exportar':
    exec(compile(open(AQUI / 'exportar.py', encoding='utf-8').read(), 'exportar.py', 'exec'))
    sys.exit(0)

nombres = list(D['vistas']) if QUE == 'todas' else QUE.split(',')
for nombre in nombres:
    v = D['vistas'][nombre]
    ojo, mira = Vector(v['ojo']), Vector(v['mira'])
    for o, m in ORIGEN.items():                     # el mapa se repite: traer cada pieza a la copia más cercana
        t = m.translation
        n = m.copy()
        n.translation = (cerca(t.x, mira.x), cerca(t.y, mira.y), t.z)
        o.matrix_world = n
    iluminar(ojo, mira)
    camara.location = ojo
    camara.rotation_euler = (mira - ojo).to_track_quat('-Z', 'Y').to_euler()
    cam.angle_y = math.radians(dict(v).get('fov', 69))
    S.view_settings.exposure = v.get('exposicion', .15)
    S.render.filepath = str(AQUI / 'Vistas' / f'{nombre}.png')
    bpy.ops.render.render(write_still=True)
    print('VISTA', nombre, 'luces', len(luces), flush=True)

if QUE == 'todas':
    for o, m in ORIGEN.items():
        o.matrix_world = m
    bpy.ops.wm.save_as_mainfile(filepath=str(AQUI / 'Laberinto.blend'), compress=True)
print('FIN objetos', len(COL.objects))
