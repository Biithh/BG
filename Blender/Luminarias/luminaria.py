"""Luminaria fluorescente de rejilla 4x4 (1,2 x 1,2 m), versión ultrarrealista, para aprobarla.

Se ejecuta en el Blender abierto (MCP), en su propia escena «BG_Luminaria»; no toca las demás.

    exec(open(ruta).read(), {'__file__': ruta, 'HACER': ['general', 'detalle']})

Mismas medidas que la luminaria del juego: tubos en x = ±.15 y ±.45, boca de 1,16 m, sobresale 11 cm.
El techo está en z = 0 y la luminaria mira hacia -Z.
"""
import bpy, bmesh, math, random
from pathlib import Path
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
VISTAS = AQUI / 'Vistas'
TEX = RAIZ / 'Blender' / 'Revision15' / 'Texturas'
HACER = globals().get('HACER', [])
JUEGO = globals().get('JUEGO', False)       # versión ligera para hornear y llevar a Unity

XT = (-.45, -.15, .15, .45)
BOCA = .58
CALIDO = (1., .87, .66)
rng = random.Random(11)


# ------------------------------------------------------------------ escena propia
def limpiar():
    s = bpy.data.scenes.get('BG_Luminaria')
    if s:
        datos = [o.data for o in s.collection.all_objects if o.data]
        for o in list(s.collection.all_objects):
            bpy.data.objects.remove(o)
        for c in list(s.collection.children):
            bpy.data.collections.remove(c)
        bpy.data.batch_remove([d for d in set(datos) if d.users == 0])
    else:
        s = bpy.data.scenes.new('BG_Luminaria')
    for grupo in (bpy.data.materials, bpy.data.worlds):
        for d in [d for d in grupo if d.name.startswith('LUM_')]:
            grupo.remove(d)
    return s


S = limpiar()
if bpy.context.window:
    bpy.context.window.scene = S


def coleccion(nombre):
    c = bpy.data.collections.new('LUM_' + nombre)
    S.collection.children.link(c)
    return c


NUEVA, ANTES, ENTORNO = coleccion('nueva'), coleccion('antes'), coleccion('entorno')
COL = NUEVA


# ------------------------------------------------------------------ materiales
def nuevo(nombre):
    m = bpy.data.materials.new('LUM_' + nombre)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')


def pon(p, nombre, v):
    if nombre in p.inputs:
        p.inputs[nombre].default_value = v


def liso(nombre, color, rug=.5, metal=0., emite=None, fuerza=0.):
    m, nt, p = nuevo(nombre)
    pon(p, 'Base Color', (*color, 1))
    pon(p, 'Roughness', rug)
    pon(p, 'Metallic', metal)
    if emite:
        pon(p, 'Emission Color', (*emite, 1))
        pon(p, 'Emission Strength', fuerza)
    return m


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
    for k, v in (('From Min', a), ('From Max', b), ('To Min', x), ('To Max', y)):
        n.inputs[k].default_value = v
    return n.outputs['Result']


def mezcla(nt, f, a, b):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    for nombre, v in (('Factor', f), ('A', a), ('B', b)):
        tipo = 'VALUE' if nombre == 'Factor' else 'RGBA'
        sock = next(s for s in n.inputs if s.name == nombre and s.type == tipo)
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = (*v, 1)
        else:
            nt.links.new(v, sock)
    return next(s for s in n.outputs if s.type == 'RGBA')


def coords(nt):
    return nt.nodes.new('ShaderNodeTexCoord').outputs['Object']


def ruido(nt, vector, escala, detalle=5., rug=.6):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = escala
    n.inputs['Detail'].default_value = detalle
    n.inputs['Roughness'].default_value = rug
    nt.links.new(vector, n.inputs['Vector'])
    return n.outputs['Fac']


def relieve(nt, p, altura, fuerza, distancia):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = fuerza
    b.inputs['Distance'].default_value = distancia
    nt.links.new(altura, b.inputs['Height'])
    nt.links.new(b.outputs[0], p.inputs['Normal'])


def gastado(nombre, limpio, sucio, rug, metal, manchas=3., cuanto=.6, grano=420., hondo=.00025, desconches=None):
    """Pintura o metal con suciedad en nubes, motas, rugosidad desigual y, si se pide, desconchones."""
    m, nt, p = nuevo(nombre)
    L, v = nt.links, coords(nt)
    nube = tramo(nt, ruido(nt, v, manchas, 9, .68), .47, .70, 0, cuanto)
    col = mezcla(nt, nube, limpio, sucio)
    motas = tramo(nt, ruido(nt, v, 190, 2), .66, .74, 0, .7)
    col = mezcla(nt, motas, col, tuple(c * .35 for c in sucio))
    r = mate(nt, 'ADD', rug, mate(nt, 'MULTIPLY', mate(nt, 'SUBTRACT', ruido(nt, v, 11, 6), .5), .35))
    r = mate(nt, 'ADD', r, mate(nt, 'MULTIPLY', nube, .3))
    met = metal
    if desconches:
        salta = tramo(nt, ruido(nt, v, 26, 12, .72), .655, .665)
        col = mezcla(nt, salta, col, desconches)
        met = mate(nt, 'ADD', metal, mate(nt, 'MULTIPLY', salta, .85 - metal))
    L.new(col, p.inputs['Base Color'])
    L.new(r, p.inputs['Roughness'])
    if isinstance(met, float):
        pon(p, 'Metallic', met)
    else:
        L.new(met, p.inputs['Metallic'])
    relieve(nt, p, ruido(nt, v, grano, 2), .5, hondo)
    return m


def martillado(nombre, color):
    """Aluminio «martelé» del reflector: cazoletas pequeñas que rompen el reflejo del tubo."""
    m, nt, p = nuevo(nombre)
    L, v = nt.links, coords(nt)
    nube = tramo(nt, ruido(nt, v, 2.2, 10, .7), .5, .74, 0, .75)
    col = mezcla(nt, nube, color, (.34, .24, .10))
    polvo = tramo(nt, ruido(nt, v, 240, 2), .67, .75, 0, .6)
    col = mezcla(nt, polvo, col, (.10, .08, .05))
    L.new(col, p.inputs['Base Color'])
    pon(p, 'Metallic', .92)
    L.new(mate(nt, 'ADD', .22, mate(nt, 'MULTIPLY', nube, .35)), p.inputs['Roughness'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'SMOOTH_F1'
    vor.inputs['Scale'].default_value = 150
    L.new(v, vor.inputs['Vector'])
    relieve(nt, p, vor.outputs['Distance'], .28, .0011)
    return m


def fosforo_encendido(nombre, fuerza, color, puntas):
    """Emisión desigual: cae hacia los casquillos, anillo de hollín, moteado y borde del cilindro."""
    m, nt, p = nuevo(nombre)
    L = nt.links
    v = coords(nt)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    L.new(v, sep.inputs[0])
    ay = mate(nt, 'ABSOLUTE', sep.outputs['Y'])
    f = tramo(nt, ay, .40, .545, 1, .38)
    d = mate(nt, 'DIVIDE', mate(nt, 'SUBTRACT', ay, .522), .011)
    anillo = mate(nt, 'POWER', 2.718, mate(nt, 'MULTIPLY', mate(nt, 'MULTIPLY', d, d), -1))
    f = mate(nt, 'MULTIPLY', f, mate(nt, 'SUBTRACT', 1, mate(nt, 'MULTIPLY', anillo, .6)))
    f = mate(nt, 'MULTIPLY', f, tramo(nt, ruido(nt, v, 28, 4), .3, .7, .88, 1.08))
    borde = nt.nodes.new('ShaderNodeLayerWeight')
    borde.inputs['Blend'].default_value = .35
    f = mate(nt, 'MULTIPLY', f, tramo(nt, borde.outputs['Facing'], .15, 1, 1, .42))
    col = mezcla(nt, tramo(nt, ay, .42, .545), color, puntas)
    pon(p, 'Base Color', (.8, .78, .72, 1))
    pon(p, 'Roughness', .12)
    L.new(col, p.inputs['Emission Color'])
    L.new(mate(nt, 'MULTIPLY', f, fuerza), p.inputs['Emission Strength'])
    return m


def fosforo_apagado(nombre):
    m, nt, p = nuevo(nombre)
    L, v = nt.links, coords(nt)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    L.new(v, sep.inputs[0])
    ay = mate(nt, 'ABSOLUTE', sep.outputs['Y'])
    hollin = mate(nt, 'ADD', ay, mate(nt, 'MULTIPLY', mate(nt, 'SUBTRACT', ruido(nt, v, 60, 6), .5), .12))
    col = mezcla(nt, tramo(nt, hollin, .43, .535), (.52, .50, .44), (.012, .010, .008))
    col = mezcla(nt, tramo(nt, ruido(nt, v, 9, 7), .55, .75, 0, .35), col, (.28, .25, .19))
    L.new(col, p.inputs['Base Color'])
    pon(p, 'Roughness', .1)
    pon(p, 'Coat Weight', .5)
    return m


ACABADOS = dict(
    marfil=((.40, .36, .26), (.17, .12, .055), .36, .0, (.075, .045, .025)),
    bronce=((.055, .042, .030), (.12, .095, .065), .34, .55, (.30, .28, .25)),
)


def material_marco(acabado):
    limpio, sucio, rug, metal, chip = ACABADOS[acabado]
    return gastado('Marco_' + acabado, limpio, sucio, rug, metal, manchas=4.5, cuanto=.8, desconches=chip)


M_MARCO = {a: material_marco(a) for a in ACABADOS}
M_REFL = martillado('Reflector', (.80, .77, .68))
M_LAMA = gastado('Lama', (.62, .57, .45), (.22, .16, .07), .20, .95, manchas=7, grano=900, hondo=.00008)
M_PORTA = gastado('Portalampara', (.62, .57, .42), (.28, .19, .07), .32, 0., manchas=22, cuanto=.85, grano=700, hondo=.0001)
M_ALU = gastado('Casquillo', (.55, .56, .55), (.18, .15, .10), .28, 1., manchas=40, grano=600, hondo=.00008)
M_LATON = liso('Contacto', (.70, .48, .18), .28, 1.)
M_HUECO = liso('Ranura', (.006, .005, .004), .6)
M_TINTA = liso('Tinta', (.035, .032, .028), .5)
M_TUBO = fosforo_encendido('TuboEncendido', 5.2, (1., .875, .66), (1., .62, .30))
M_TENUE = fosforo_encendido('TuboTenue', .9, (1., .60, .28), (1., .30, .08))
M_MUERTO = fosforo_apagado('TuboApagado')
M_CABLE = gastado('CableNegro', (.006, .006, .006), (.045, .036, .022), .42, 0., manchas=30, grano=1400, hondo=.00012)
M_BICHO = liso('Insecto', (.012, .007, .003), .35)
M_ALA = liso('Ala', (.16, .13, .08), .2)
M_HILO = liso('Telarana', (.55, .52, .44), .6)


# ------------------------------------------------------------------ geometría
def objeto(nombre, me, col=None, matriz=None):
    o = bpy.data.objects.new(nombre, me)
    (col or COL).objects.link(o)
    if matriz:
        o.matrix_world = matriz
    return o


def malla(nombre, construir, mats, col=None, bisel=0., normales=True):
    b = bmesh.new()
    construir(b)
    if normales:
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
    me = bpy.data.meshes.new(nombre)
    b.to_mesh(me)
    b.free()
    for m in mats:
        me.materials.append(m)
    o = objeto(nombre, me, col)
    if bisel:
        mod = o.modifiers.new('bisel', 'BEVEL')
        mod.width, mod.segments, mod.limit_method = bisel, 1 if JUEGO else 3, 'ANGLE'
        mod.harden_normals = False
        for p in me.polygons:
            p.use_smooth = True
    return o


def bloque(b, centro, tam, mat=0, giro=None):
    mtx = Matrix.Translation(centro) @ (giro or Matrix.Identity(4)) @ Matrix.Diagonal((*tam, 1))
    for f in {f for v in bmesh.ops.create_cube(b, size=1, matrix=mtx)['verts'] for f in v.link_faces}:
        f.material_index = mat


def cilindro(b, a, z, radio, mat=0, seg=32, tapas=True, radio2=None):
    if JUEGO:
        seg = max(6, seg // 3)
    a, z = Vector(a), Vector(z)
    v = z - a
    mtx = Matrix.Translation((a + z) / 2) @ v.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    res = bmesh.ops.create_cone(b, cap_ends=tapas, segments=seg, radius1=radio,
                                radius2=radio if radio2 is None else radio2, depth=v.length, matrix=mtx)
    for f in {f for vert in res['verts'] for f in vert.link_faces}:
        f.material_index = mat
        f.smooth = len(f.verts) == 4


def rejilla(b, filas, mat=0, liso_=True):
    """Superficie a partir de filas de puntos."""
    v = [[b.verts.new(p) for p in f] for f in filas]
    for i in range(len(v) - 1):
        for j in range(len(v[i]) - 1):
            f = b.faces.new((v[i][j], v[i][j + 1], v[i + 1][j + 1], v[i + 1][j]))
            f.material_index, f.smooth = mat, liso_
    return v


def curva(puntos, radio, mat, nombre='cable', col=None):
    cu = bpy.data.curves.new(nombre, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = radio, 5, True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(puntos) - 1)
    for bp, co in zip(sp.bezier_points, puntos):
        bp.co = Vector(co)
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.materials.append(mat)
    return objeto(nombre, cu, col)


# ---------- marco de perfil extruido, a inglete
PERFIL = [(0, 0), (0, -.097), (.0015, -.103), (.006, -.108), (.011, -.110), (.021, -.110), (.0225, -.1078),
          (.0265, -.1078), (.028, -.110), (.041, -.110), (.047, -.1075), (.050, -.101), (.050, -.016),
          (.0525, -.012), (.058, -.010), (.058, 0)]


def marco(mat):
    for k in range(4):
        giro = Matrix.Rotation(k * math.pi / 2, 3, 'Z')

        def c(b):
            puntas = []
            for s in (-1, 1):
                puntas.append([b.verts.new(giro @ Vector((s * (BOCA + u - .00035), -(BOCA + u), z))) for u, z in PERFIL])
            n = len(PERFIL)
            for i in range(n):
                b.faces.new((puntas[0][i], puntas[1][i], puntas[1][(i + 1) % n], puntas[0][(i + 1) % n]))
            b.faces.new(puntas[0])
            b.faces.new(puntas[1][::-1])
        malla(f'marco{k}', c, [mat], bisel=.0007)


def tornillo(x, y, z, giro, mat):
    def c(b):
        cilindro(b, (x, y, z), (x, y, z - .0009), .0075, 0, 28)
        cilindro(b, (x, y, z - .0009), (x, y, z - .0028), .0052, 0, 28, radio2=.0034)
        for a in (0, math.pi / 2):
            bloque(b, (x, y, z - .0029), (.0068, .0011, .0007), 1, Matrix.Rotation(a + giro, 4, 'Z'))
    malla('tornillo', c, [mat, M_HUECO])


def herrajes(pintura):
    for x in (-.605, .605):
        for y in (-.605, .605):
            tornillo(x, y, -.11, rng.uniform(0, 1.5), pintura)
    for y in (-.31, .31):                                     # pestillos de la tapa
        malla('pestillo', lambda b: bloque(b, (.612, y, -.1118), (.017, .052, .0034)), [pintura], bisel=.0016)
        tornillo(.612, y, -.1135, rng.uniform(0, 1.5), pintura)
    for y in (-.4, .4):                                       # bisagras
        malla('bisagra', lambda b: cilindro(b, (-.6335, y - .03, -.102), (-.6335, y + .03, -.102), .005), [pintura])


# ---------- reflector parabólico y rejilla
def z_refl(dx):
    u = min(abs(dx) / .15, 1.)
    return -.0065 - .0745 * u ** 2.3 - .0045 * max(0, 1 - (dx / .016) ** 2)


def reflector():
    N = 16 if JUEGO else 44
    for k, x0 in enumerate(XT):
        xs = [min(BOCA, max(-BOCA, x0 - .15 + .3 * i / N)) for i in range(N + 1)]

        def c(b):
            rejilla(b, [[(x, y, z_refl(x - x0)) for x in xs] for y in (-BOCA, BOCA)])
            for y in (-.577, .577):                            # testeros
                rejilla(b, [[(x, y, z_refl(x - x0)) for x in xs], [(x, y, -.09) for x in xs]], liso_=False)
        malla(f'reflector{k}', c, [M_REFL], normales=False)


def lama_perfil(h):
    return .00055 + .0046 * h ** 2.1                           # doble parábola: fina abajo, ancha arriba


def lamas():
    ZB, H, NX = -.1045, 2 if JUEGO else 8, 8 if JUEGO else 24
    for x0 in (-.3, 0, .3):
        def c(b, x0=x0):
            for s in (-1, 1):
                rejilla(b, [[(x0 + s * lama_perfil(h / H), y, ZB + h / H * .0265) for y in (-.578, .578)] for h in range(H + 1)])
            rejilla(b, [[(x0 - lama_perfil(1), y, ZB + .0265), (x0 + lama_perfil(1), y, ZB + .0265)] for y in (-.578, .578)])
            cilindro(b, (x0, -.578, ZB), (x0, .578, ZB), .0012, 0, 16)
        malla('lama_larga', c, [M_LAMA])
    for y0 in (-.3, 0, .3):
        for k, x in enumerate(XT):
            doblada = (k, y0) == (2, -.3)                      # una lama vencida
            a, z = max(-BOCA, x - .147), min(BOCA, x + .147)
            xs = [a + (z - a) * i / NX for i in range(NX + 1)]

            def c(b, xs=xs, x=x, y0=y0, doblada=doblada):
                def punto(xx, h, s):
                    techo = min(-.074, z_refl(xx - x) - .0018)
                    t = (xx - xs[0]) / (xs[-1] - xs[0])
                    comba = math.sin(math.pi * t) if doblada else 0.
                    return (xx, y0 + s * lama_perfil(h) + .006 * comba, ZB + h * (techo - ZB) - .0035 * comba)
                for s in (-1, 1):
                    rejilla(b, [[punto(xx, h / H, s) for xx in xs] for h in range(H + 1)])
                rejilla(b, [[punto(xx, 1, s) for xx in xs] for s in (-1, 1)])
                for i in range(len(xs) - 1):
                    cilindro(b, punto(xs[i], 0, 0), punto(xs[i + 1], 0, 0), .0012, 0, 14, tapas=False)
            malla('lama_cruce', c, [M_LAMA])


# ---------- tubos T8, casquillos y portalámparas
def tubo(x, mat, encendido=True):
    Z = -.048

    def vidrio(b):
        ys = [-.545, -.53, -.51, -.47, -.4, 0, .4, .47, .51, .53, .545]
        n = 14 if JUEGO else 48
        rejilla(b, [[(.013 * math.sin(a / n * math.tau), y, .013 * math.cos(a / n * math.tau)) for a in range(n + 1)] for y in ys])
    o = malla('tubo', vidrio, [mat])
    o.location = (x, 0, Z)
    for s in (-1, 1):
        def casquillo(b, s=s):
            cilindro(b, (x, s * .5445, Z), (x, s * .5475, Z), .0138, 0, 40)
            cilindro(b, (x, s * .5475, Z), (x, s * .5645, Z), .0133, 0, 40)
            cilindro(b, (x, s * .551, Z), (x, s * .5525, Z), .01355, 0, 40)
            for dx in (-.0063, .0063):
                cilindro(b, (x + dx, s * .5645, Z), (x + dx, s * .574, Z), .0012, 1, 12)
        malla('casquillo', casquillo, [M_ALU, M_LATON])
    if not JUEGO:                                           # en el juego va como textura
        rotulo(x, Z)


def rotulo(x, z):
    """La serigrafía del tubo (marca inventada), enrollada sobre el vidrio."""
    cu = bpy.data.curves.new('rotulo', 'FONT')
    cu.body = 'LUMEX   L 36W / 640   COOL WHITE   G13'
    cu.size, cu.align_x, cu.align_y = .0085, 'CENTER', 'CENTER'
    o = objeto('rotulo_txt', cu)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1)
    R, giro, y0 = .01313, rng.uniform(-.35, .35), -.335
    for v in bm.verts:
        a = giro + v.co.y / R
        v.co = (x + R * math.sin(a), y0 + v.co.x, z - R * math.cos(a))
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M_TINTA)
    objeto('rotulo', me)


def portalampara(x, s):
    Z = -.048
    y = s * .5705

    def cuerpo(b):
        bloque(b, (x, y, -.040), (.042, .0125, .050))
        cilindro(b, (x, s * .5645, Z), (x, s * .577, Z), .0185, 0, 36)
        bloque(b, (x, s * .574, -.012), (.052, .007, .018))
    malla('portalampara', cuerpo, [M_PORTA], bisel=.0022)

    def detalle(b):
        bloque(b, (x, s * .5642, -.0632), (.0042, .0012, .0048), 0)        # ranura de entrada
        cilindro(b, (x, s * .5646, Z), (x, s * .5638, Z), .0052, 0, 24)
        for dx in (-.0148, .0148):
            cilindro(b, (x + dx, s * .5645, -.026), (x + dx, s * .5630, -.026), .0031, 1, 20)
            bloque(b, (x + dx, s * .5628, -.026), (.0042, .0005, .0007), 0, Matrix.Rotation(.6, 4, 'Y'))
    malla('portalampara_detalle', detalle, [M_HUECO, M_ALU])


# ---------- suciedad viva: moscas, telaraña y el cable
def mosca(x, y, z, giro, k=1.):
    mtx = Matrix.Translation((x, y, z)) @ Matrix.Rotation(giro, 4, 'Z') @ Matrix.Scale(k, 4)

    def c(b):
        for centro, tam in (((0, 0, 0), (.0052, .0028, .0022)), ((.0036, 0, 0), (.002, .0021, .0018))):
            r = bmesh.ops.create_icosphere(b, subdivisions=1 if JUEGO else 2, radius=1,
                                           matrix=mtx @ Matrix.Translation(centro) @ Matrix.Diagonal((*[t / 2 * 1.6 for t in tam], 1)))
        for s in (-1, 1):
            v = [b.verts.new(mtx @ Vector(p)) for p in ((.001, s * .0012, -.001), (-.002, s * .0058, -.0014),
                                                        (-.0062, s * .0052, -.0012), (-.004, s * .0012, -.001))]
            b.faces.new(v).material_index = 1
            for i in range(0 if JUEGO else 3):
                a = mtx @ Vector((.002 - i * .002, s * .001, -.0006))
                m_ = mtx @ Vector((.0035 - i * .0035, s * .0045, -.0016))
                cilindro(b, a, m_, .00018, 0, 5)
    malla('mosca', c, [M_BICHO, M_ALA])


def suciedad():
    for x0, dx, y in ((-.45, .07, -.49), (-.45, -.055, -.52), (-.15, .045, .51), (.15, -.08, .38), (.45, .03, -.545),
                      (-.15, -.06, -.535), (.45, -.095, .12)):
        mosca(x0 + dx, y, z_refl(dx) - .0022, rng.uniform(0, 6.3), rng.uniform(.8, 1.35))
    if not JUEGO:
        telarana()


def telarana():
    """En la esquina de la boca: radios hasta los dos cantos del marco y vueltas que cuelgan entre ellos."""
    esq = Vector((BOCA - .001, BOCA - .001, -.096))
    radios = []
    for i in range(6):
        an = math.pi + i / 5 * math.pi / 2 + (rng.uniform(-.09, .09) if 0 < i < 5 else 0)
        radios.append(Vector((math.cos(an), math.sin(an), 0)))
        curva([esq, esq + radios[-1] * .045 + Vector((0, 0, -.001)), esq + radios[-1] * rng.uniform(.085, .125)],
              .00009, M_HILO, 'telarana')
    for paso in range(1, 9):
        r = paso * .0095 + rng.uniform(-.002, .002)
        for u, v in zip(radios, radios[1:]):
            if rng.random() < .18:                              # hilos rotos
                continue
            a, z = esq + u * r, esq + v * (r + rng.uniform(-.003, .003))
            m = a.lerp(z, .5).lerp(esq, .09) + Vector((0, 0, -rng.uniform(.001, .004)))
            curva([a, m, z], .00006, M_HILO, 'telarana')


def cable():
    pts = [(-.09, .662, -.012), (-.105, .60, -.135), (-.135, .34, -.21), (-.19, -.02, -.225),
           (-.235, -.38, -.185), (-.27, -.60, -.14), (-.285, -.668, -.012)]
    curva(pts, .0055, M_CABLE)
    for x, y in ((-.09, .662), (-.285, -.668)):                # prensaestopas
        def c(b, x=x, y=y):
            cilindro(b, (x, y, -.004), (x, y, -.011), .014, 0, 6)
            cilindro(b, (x, y, -.011), (x, y, -.024), .0095, 0, 24)
        malla('prensaestopas', c, [M_PORTA], bisel=.0008)


def luminaria(estados=(0, 0, 0, 0), acabado='marfil'):
    """estados por tubo: 0 encendido, 1 tenue, 2 muerto."""
    for o in list(NUEVA.objects):
        bpy.data.objects.remove(o)
    rng.seed(11)
    malla('chasis', lambda b: bloque(b, (0, 0, -.002), (1.2, 1.2, .004)), [M_REFL])
    marco(M_MARCO[acabado])
    herrajes(M_MARCO[acabado])
    reflector()
    lamas()
    for x, e in zip(XT, estados):
        tubo(x, (M_TUBO, M_TENUE, M_MUERTO)[e])
        for s in (-1, 1):
            portalampara(x, s)
    suciedad()
    if not JUEGO:                                           # en el mapa los cables ya están
        cable()


# ------------------------------------------------------------------ la de ahora, para comparar
def la_de_antes():
    marco_ = liso('A_Marco', (.05, .045, .038), .42, .7)
    lama_ = liso('A_Lama', (.16, .14, .11), .3, .85)
    refl_ = liso('A_Reflector', (.83, .80, .72), .24, .75)
    base_ = liso('A_Portalampara', (.62, .60, .54), .5)
    tubo_ = liso('A_Tubo', (.9, .88, .8), .2, emite=CALIDO, fuerza=9)
    cab = liso('A_Cable', (.008, .008, .008), .38)

    def c(b):
        bloque(b, (0, 0, -.004), (1.2, 1.2, .006), 2)
        for x in (-.3, 0, .3):
            for s in (-1, 1):
                v = [b.verts.new((x + s * .055, y, -.006)) for y in (-.57, .57)]
                v += [b.verts.new((x, y, -.078)) for y in (.57, -.57)]
                b.faces.new(v if s > 0 else v[::-1]).material_index = 2
        for s in (-1, 1):
            v = [b.verts.new((s * .52, y, -.006)) for y in (-.57, .57)]
            v += [b.verts.new((s * .585, y, -.09)) for y in (.57, -.57)]
            b.faces.new(v[::-1] if s > 0 else v).material_index = 2
        for x in XT:
            for y in (-.56, .56):
                bloque(b, (x, y, -.042), (.055, .035, .05), 3)
        for t in (-.3, 0, .3):
            bloque(b, (t, 0, -.094), (.005, 1.14, .026), 1)
            bloque(b, (0, t, -.094), (1.14, .005, .026), 1)
        for s in (-1, 1):
            bloque(b, (s * .605, 0, -.055), (.05, 1.26, .11), 0)
            bloque(b, (0, s * .605, -.055), (1.16, .05, .11), 0)
    malla('A_panel', c, [marco_, lama_, refl_, base_], ANTES, normales=False)

    def t(b):
        for x in XT:
            cilindro(b, (x, -.55, -.048), (x, .55, -.048), .019, 0, 14)
    malla('A_tubos', t, [tubo_], ANTES)
    curva([(-.09, .6, -.05), (-.2, 0, -.26), (-.27, -.6, -.11)], .0045, cab, 'A_cable', ANTES)


# ------------------------------------------------------------------ techo, luz y cámaras
def techo():
    m, nt, p = nuevo('Techo')
    L = nt.links
    g = nt.nodes.new('ShaderNodeNewGeometry')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / .6,) * 3
    L.new(g.outputs['Position'], mp.inputs['Vector'])
    for nombre, datos in (('Techo.png', False), ('TechoBump.png', True)):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(str(TEX / nombre), check_existing=True)
        if datos:
            t.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs[0], t.inputs['Vector'])
        if datos:
            relieve(nt, p, t.outputs['Color'], .5, .003)
        else:
            gotera = tramo(nt, ruido(nt, g.outputs['Position'], 1.1, 8), .56, .66, 0, .55)
            L.new(mezcla(nt, gotera, t.outputs['Color'], (.26, .16, .055)), p.inputs['Base Color'])
    pon(p, 'Roughness', .9)
    barra = gastado('Perfil', (.36, .32, .22), (.14, .09, .035), .4, .1, manchas=5)
    for i in range(-3, 3):
        for j in range(-3, 3):
            if -2 < i < 1 and -2 < j < 1:
                continue

            def c(b, i=i, j=j):
                rejilla(b, [[(i * .6, j * .6, 0), ((i + 1) * .6, j * .6, 0)],
                            [(i * .6, (j + 1) * .6, 0), ((i + 1) * .6, (j + 1) * .6, 0)]], liso_=False)
            malla('placa', c, [m], ENTORNO, normales=False)
    for k in range(-3, 4):
        u = k * .6
        for a, z in ((-1.8, -.636), (.636, 1.8)) if abs(u) < .636 else ((-1.8, 1.8),):
            for centro, tam in (((u, (a + z) / 2, -.003), (.024, z - a, .006)), (((a + z) / 2, u, -.0031), (z - a, .024, .006))):
                malla('barra', lambda b, c=centro, t=tam: bloque(b, c, t), [barra], ENTORNO, bisel=.001)


la_de_antes()
techo()
luminaria()

mundo = bpy.data.worlds.new('LUM_negro')
S.world = mundo
mundo.use_nodes = True
fondo = next(n for n in mundo.node_tree.nodes if n.type == 'BACKGROUND')
fondo.inputs['Color'].default_value = (.010, .007, .003, 1)

luz = bpy.data.lights.new('LUM_panel', 'AREA')
luz.shape, luz.size, luz.size_y, luz.color, luz.energy = 'RECTANGLE', 1.1, 1.1, CALIDO, 11
lo = objeto('LUM_luz', luz, ENTORNO)
lo.location = (0, 0, -.125)
lo.visible_camera = False
lo.visible_glossy = False
rebote = bpy.data.lights.new('LUM_rebote', 'AREA')       # lo que devuelve la sala hacia el techo
rebote.size, rebote.color, rebote.energy = 3.0, (1., .74, .42), 14
ro = objeto('LUM_rebote', rebote, ENTORNO)
ro.location = (0, 0, -1.9)
ro.rotation_euler = (math.pi, 0, 0)
ro.visible_camera = False
ro.visible_glossy = False


def camara(nombre, ojo, mira, lente):
    c = bpy.data.cameras.new('LUM_' + nombre)
    c.lens, c.clip_start = lente, .02
    o = objeto('LUM_cam_' + nombre, c, ENTORNO)
    o.location = ojo
    # arriba de la imagen = +Y del techo
    f = (Vector(mira) - Vector(ojo)).normalized()
    der = f.cross(Vector((0, 1, 0))).normalized()
    arriba = der.cross(f)
    o.matrix_world = Matrix.Translation(ojo) @ Matrix((der, arriba, -f)).transposed().to_4x4()
    return o


CAMARAS = dict(
    general=camara('general', (.50, -1.20, -1.55), (.0, -.02, -.05), 37),
    detalle=camara('detalle', (.02, -.17, -.43), (-.19, -.50, -.05), 42),
    esquina=camara('esquina', (.30, .14, -.45), (.51, .50, -.07), 45),
)
S.camera = CAMARAS['general']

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
S.cycles.samples = 192
S.cycles.use_denoising = True
S.cycles.max_bounces = 8
S.cycles.sample_clamp_indirect = 8
S.view_settings.view_transform = 'AgX'
try:
    S.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
S.view_settings.exposure = -.15
S.render.image_settings.file_format = 'PNG'


def render(nombre, cam='general', estados=(0, 0, 0, 0), acabado='marfil', antes=False, ancho=1600, alto=1000):
    VISTAS.mkdir(exist_ok=True)
    if not antes:
        luminaria(estados, acabado)
    ANTES.hide_render = ANTES.hide_viewport = not antes
    NUEVA.hide_render = NUEVA.hide_viewport = antes
    S.camera = CAMARAS[cam]
    S.render.resolution_x, S.render.resolution_y = ancho, alto
    S.render.filepath = str(VISTAS / (nombre + '.png'))
    bpy.ops.render.render(write_still=True, scene=S.name)
    print('render', S.render.filepath)


ANTES.hide_render = ANTES.hide_viewport = True
for orden in HACER:
    render(**orden)
if globals().get('GUARDAR'):
    bpy.data.libraries.write(str(AQUI / 'Luminaria.blend'), {S}, path_remap='RELATIVE_ALL', fake_user=True)
    print('guardado', AQUI / 'Luminaria.blend')
print('luminaria lista:', len(NUEVA.objects), 'objetos')
