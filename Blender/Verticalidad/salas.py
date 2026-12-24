"""Propuesta de verticalidad: dos salas del nivel 0 (solo Blender, sin pasar a Unity).

  Las Fosas  36 pozos iguales unidos por puentes; sin un solo objeto que sirva de referencia.
  El Atrio   tres plantas: pasillos abajo, habitaciones amuebladas en la primera y puertas cerradas arriba.

Construye, guarda Salas.blend y saca las vistas (añadir `-- vista1 vista2` para repetir solo algunas):
  blender -b --factory-startup --python-exit-code 1 -P salas.py
Usa la puerta del juego (Assets/PuertasNivel0/Ultra) y el atrezo de Blender/Recursos/PolyHaven.
Para verlas en un Blender abierto, añadir desde Salas.blend la escena BG_Verticalidad.
"""
import math
import struct
import sys
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
TEX = RAIZ / 'Assets' / 'Backrooms15' / 'Texturas'
PUERTAS = RAIZ / 'Assets' / 'PuertasNivel0' / 'Ultra'
ATREZO = RAIZ / 'Blender' / 'Recursos' / 'PolyHaven'
ESCENA = 'BG_Verticalidad'
assert bpy.app.background, 'ejecutar en segundo plano (ver arriba)'

escena = bpy.context.scene
for o in list(escena.collection.all_objects):
    bpy.data.objects.remove(o)
escena.name = ESCENA


# ---------------------------------------------------------------- materiales
def material(nombre, imagen=None, tile=1.0, color=(1, 1, 1), rugoso=.85, emision=0.0, hondo=False,
             metal=0.0, normal=None, ruta=TEX):
    m = bpy.data.materials.new('V_' + nombre)
    m.use_nodes = True
    n, une = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    salida = n.new('ShaderNodeOutputMaterial')
    b = n.new('ShaderNodeBsdfPrincipled')
    une(b.outputs['BSDF'], salida.inputs['Surface'])
    b.inputs['Roughness'].default_value = rugoso
    b.inputs['Metallic'].default_value = metal
    b.inputs['Base Color'].default_value = (*color, 1)
    if emision:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emision
        return m
    uv = n.new('ShaderNodeUVMap')
    escala = n.new('ShaderNodeVectorMath')
    escala.operation = 'SCALE'
    escala.inputs['Scale'].default_value = tile
    une(uv.outputs['UV'], escala.inputs[0])

    def foto(archivo, datos=False):
        tx = n.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(str(ruta / archivo), check_existing=True)
        if datos:
            tx.image.colorspace_settings.name = 'Non-Color'
        une(escala.outputs[0], tx.inputs['Vector'])
        return tx.outputs['Color']

    base = None
    if imagen:
        tinte = n.new('ShaderNodeVectorMath')
        tinte.operation = 'MULTIPLY'
        tinte.inputs[1].default_value = color
        une(foto(imagen), tinte.inputs[0])
        base = tinte.outputs[0]
        une(base, b.inputs['Base Color'])
    if normal:
        relieve = n.new('ShaderNodeNormalMap')
        une(foto(normal, True), relieve.inputs['Color'])
        une(relieve.outputs[0], b.inputs['Normal'])
    if hondo:                                   # los pozos se apagan hacia abajo
        geo, xyz, rango, mult = (n.new(t) for t in (
            'ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeMapRange', 'ShaderNodeVectorMath'))
        mult.operation = 'SCALE'
        rango.inputs['From Min'].default_value, rango.inputs['From Max'].default_value = -9.0, -.2
        une(geo.outputs['Position'], xyz.inputs[0])
        une(xyz.outputs['Z'], rango.inputs['Value'])
        une(base, mult.inputs[0])
        une(rango.outputs[0], mult.inputs['Scale'])
        une(mult.outputs[0], b.inputs['Base Color'])
    return m


PAPEL = material('Papel', 'Papel.png', 2.0, hondo=True)
MOQUETA = material('Moqueta', 'Bucle.png', .926, (.86, .78, .55), .95, hondo=True)
TECHO = material('Techo', 'Techo.png', 2.0)
RODAPIE = material('Rodapie', color=(.11, .085, .025), rugoso=.6)
MARCO = material('Marco', color=(.05, .05, .045), rugoso=.5)
NEGRO = material('Negro', color=(.001, .001, .001), rugoso=1)
TUBO = material('Tubo', color=(1.0, .93, .68), emision=7)
TUBO_FLOJO = material('TuboFlojo', color=(1.0, .9, .6), emision=1.6)
PUERTA = {}
for variante in ('Nogal', 'Moho'):
    PUERTA[variante] = [
        material('Hoja_' + variante, f'Hoja_{variante}_color.png', rugoso=.38, normal=f'Hoja_{variante}_normal.png', ruta=PUERTAS),
        material('Cerco_' + variante, f'Madera_{variante}_color.png', rugoso=.42, normal=f'Madera_{variante}_normal.png', ruta=PUERTAS)]
LATON = material('Laton', 'Laton_color.png', rugoso=.34, metal=1.0, normal='Laton_normal.png', ruta=PUERTAS)


# ---------------------------------------------------------------- geometría
def malla(nombre, caras, mat, sala, grupo=None):
    """caras: listas de puntos. UV en metros según la cara."""
    v, f, uv = [], [], []
    for c in caras:
        p = [Vector(q) for q in c]
        nor = (p[1] - p[0]).cross(p[2] - p[0])
        eje = max(range(3), key=lambda i: abs(nor[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][eje]
        f.append(list(range(len(v), len(v) + len(p))))
        v += p
        uv += [(q[a], q[b]) for q in p]
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v, [], f)
    capa = me.uv_layers.new(name='UVMap')
    capa.data.foreach_set('uv', [c for par in uv for c in par])
    me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me)
    sala.objects.link(o)
    if grupo:
        o['g'] = grupo
    return o


def caja(nombre, x0, y0, z0, x1, y1, z1, mat, sala, tapa=None, grupo=None):
    lados = [
        [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
        [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
        [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
        [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]]
    abajo = [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
    arriba = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    if tapa:
        malla(nombre + '_tapa', [arriba], tapa, sala, grupo)
        return malla(nombre, lados + [abajo], mat, sala, grupo)
    return malla(nombre, lados + [abajo, arriba], mat, sala, grupo)


def pared(nombre, eje, fijo, a, b, z0, z1, huecos, sala, hacia, fondo=.55):
    """Pared de cara interior en eje=fijo, de a a b. hacia = +1/-1: a qué lado queda el grosor.
    huecos: (inicio, ancho, base, alto)."""
    def bloque(u0, u1, w0, w1):
        if u1 - u0 < .001 or w1 - w0 < .001:
            return
        d0, d1 = sorted((fijo, fijo + hacia * fondo))
        if eje == 'x':
            caja(nombre, d0, u0, w0, d1, u1, w1, PAPEL, sala)
        else:
            caja(nombre, u0, d0, w0, u1, d1, w1, PAPEL, sala)

    cortes = sorted({a, b, *(h[0] for h in huecos), *(h[0] + h[1] for h in huecos)})
    for u0, u1 in zip(cortes, cortes[1:]):
        aqui = sorted((h for h in huecos if h[0] <= u0 + 1e-4 and h[0] + h[1] >= u1 - 1e-4), key=lambda h: h[2])
        z = z0
        for h in aqui:
            bloque(u0, u1, z, h[2])
            z = h[2] + h[3]
        bloque(u0, u1, z, z1)


def recinto(nombre, rects, z, alto, sala, bocas=(), grupo=None):
    """Suelo, techo y paredes de la unión de rectángulos (x0, y0, x1, y1). Las bocas son el grosor del muro
    que se atraviesa: llevan suelo pero ni paredes ni techo."""
    todos = list(rects) + list(bocas)
    xs = sorted({round(v, 3) for r in todos for v in (r[0], r[2])})
    ys = sorted({round(v, 3) for r in todos for v in (r[1], r[3])})

    def en(lista, x, y):
        return any(r[0] < x < r[2] and r[1] < y < r[3] for r in lista)
    celdas = {}
    for i, (x0, x1) in enumerate(zip(xs, xs[1:])):
        for j, (y0, y1) in enumerate(zip(ys, ys[1:])):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if en(rects, cx, cy):
                celdas[i, j] = (x0, y0, x1, y1, True)
            elif en(bocas, cx, cy):
                celdas[i, j] = (x0, y0, x1, y1, False)
    suelo, techo_, muros = [], [], []
    for (i, j), (x0, y0, x1, y1, dentro) in celdas.items():
        suelo.append([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
        if not dentro:
            continue
        techo_.append([(x0, y0, z + alto), (x0, y1, z + alto), (x1, y1, z + alto), (x1, y0, z + alto)])
        for di, dj, p, q in ((1, 0, (x1, y0), (x1, y1)), (-1, 0, (x0, y1), (x0, y0)),
                             (0, 1, (x1, y1), (x0, y1)), (0, -1, (x0, y0), (x1, y0))):
            if (i + di, j + dj) not in celdas:
                muros.append([(*p, z + alto), (*q, z + alto), (*q, z), (*p, z)])
    malla(nombre + '_suelo', suelo, MOQUETA, sala, grupo)
    malla(nombre + '_techo', techo_, TECHO, sala, 'techo' if grupo is None else grupo + '_techo')
    malla(nombre + '_muros', muros, PAPEL, sala, grupo)


def lampara(x, y, z, sala, mat=TUBO, lado=.62, fuerza=1.0, grupo='panel'):
    h = lado / 2
    caja('marco', x - h - .04, y - h - .04, z - .035, x + h + .04, y + h + .04, z - .001, MARCO, sala, grupo=grupo)
    for i in (-1, 0, 1):
        cx = x + i * lado * .31
        malla('tubo', [[(cx - .06, y - h, z - .037), (cx - .06, y + h, z - .037),
                        (cx + .06, y + h, z - .037), (cx + .06, y - h, z - .037)]], mat, sala, grupo)
    luz = bpy.data.lights.new('luz_panel', 'AREA')              # la luz que de verdad alumbra
    luz.shape, luz.size, luz.color = 'SQUARE', lado, (1.0, .9, .6)
    luz.energy = (58 if lado >= .9 else 34 if lado >= .6 else 16) * (1 if mat == TUBO else .2) * fuerza
    o = bpy.data.objects.new('luz_panel', luz)
    o.location = (x, y, z - .05)
    o.visible_camera = False
    sala.objects.link(o)


def techo(x0, y0, x1, y1, z, sala):
    return malla('techo', [[(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)]], TECHO, sala, 'techo')


def sala_nueva(nombre):
    c = bpy.data.collections.new(nombre)
    escena.collection.children.link(c)
    return c


# ---------------------------------------------------------------- la puerta del juego
def lee_puerta():
    b = (PUERTAS / 'mallas.bytes').read_bytes()
    p, partes = 0, []
    for _ in range(3):                                          # hoja, manilla, marco
        n = struct.unpack_from('<i', b, p)[0]
        p += 4
        pos = np.frombuffer(b, np.float32, n * 3, p).reshape(n, 3)
        uv = np.frombuffer(b, np.float32, n * 2, p + n * 24).reshape(n, 2)
        p += n * 32
        subs = []
        for _k in range(3):                                     # hoja, madera, latón
            m = struct.unpack_from('<i', b, p)[0]
            subs.append(np.frombuffer(b, np.int32, m, p + 4).reshape(-1, 3)[:, [0, 2, 1]])
            p += 4 + 4 * m
        partes.append((np.stack((-pos[:, 0], -pos[:, 2], pos[:, 1]), 1), uv, subs))
    return partes


PARTES = lee_puerta()
MALLAS_PUERTA = {}
PUERTAS_PUESTAS = []


def malla_puerta(parte, variante, lejos):
    clave = parte, variante, lejos
    if clave not in MALLAS_PUERTA:
        pos, uv, subs = PARTES[parte]
        mats = PUERTA[variante] + [LATON]
        usar = [k for k in range(3) if len(subs[k]) and not (lejos and k == 2)]     # las lejanas, sin herrajes
        tris = np.concatenate([subs[k] for k in usar])
        me = bpy.data.meshes.new(f'puerta_{parte}_{variante}')
        me.from_pydata(pos.tolist(), [], tris.tolist())
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[tris.ravel()].ravel())
        for k in usar:
            me.materials.append(mats[k])
        me.polygons.foreach_set('material_index', np.concatenate(
            [np.full(len(subs[k]), i, np.int32) for i, k in enumerate(usar)]))
        me.polygons.foreach_set('use_smooth', np.ones(len(tris), bool))
        me.set_sharp_from_angle(angle=math.radians(35))
        MALLAS_PUERTA[clave] = me
    return MALLAS_PUERTA[clave]


def puerta(cx, cy, z, giro, sala, variante='Nogal', abierta=0.0, lejos=False):
    """(cx, cy): punto de la cara del muro donde va el centro. La cara buena de la puerta mira a -Y local,
    así que giro 0 = muro norte, 90 = oeste, -90 = este, 180 = sur."""
    base = Matrix.Translation((cx, cy, z)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Translation((0, .131, 0))
    hoja = base @ Matrix.Translation((.64, 0, 0)) @ Matrix.Rotation(math.radians(-abierta), 4, 'Z')
    piezas = [(2, base), (0, hoja)]
    puestos = []
    if not lejos:
        piezas.append((1, hoja @ Matrix.Translation((-1.169, 0, 1.052))))
    for parte, m in piezas:
        o = bpy.data.objects.new('puerta', malla_puerta(parte, variante, lejos))
        o.matrix_world = m
        sala.objects.link(o)
        puestos.append(o)
    PUERTAS_PUESTAS.append(dict(cx=cx, cy=cy, z=z, giro=giro, variante=variante, lejos=lejos, objetos=puestos))


# ---------------------------------------------------------------- atrezo
PROTOS = {}
MUEBLES = AQUI / 'Muebles.blend'                # los hechos a medida (muebles.py)
CARAS = {'old_bed_frame': 16000, 'alarm_clock_01': 3000, 'desk_lamp_arm_01': 6000}   # el resto, 9000


def adelgaza(me, razon):
    o = bpy.data.objects.new('tmp', me)
    escena.collection.objects.link(o)
    o.modifiers.new('menos', 'DECIMATE').ratio = razon
    nueva = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    return nueva


def proto(nombre):
    if nombre not in PROTOS and nombre.startswith('mio_'):
        with bpy.data.libraries.load(str(MUEBLES)) as (origen, destino):
            destino.collections = [nombre]
        piezas = [(o.data, o.matrix_basis.copy()) for o in destino.collections[0].objects]
        PROTOS[nombre] = piezas, 0.0            # ya vienen apoyados en z = 0
    if nombre not in PROTOS:
        carpeta = ATREZO / nombre
        antes = set(bpy.data.objects)
        blend = sorted(carpeta.glob('*.blend'))
        if blend:
            with bpy.data.libraries.load(str(blend[0])) as (origen, destino):
                destino.objects = origen.objects
            for o in destino.objects:
                escena.collection.objects.link(o)
        else:
            bpy.ops.import_scene.gltf(filepath=str(sorted(carpeta.glob('*.gltf'))[0]))
        bpy.context.view_layer.update()
        nuevos = set(bpy.data.objects) - antes
        piezas = [(o.data, o.matrix_world.copy()) for o in nuevos if o.type == 'MESH' and 'glass' not in o.name]
        for me, _m in piezas:                                   # el cristal de los marcos taparía la lámina
            cristal = {i for i, m in enumerate(me.materials) if m and 'glass' in m.name}
            if cristal:
                bm = bmesh.new()
                bm.from_mesh(me)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in cristal], context='FACES')
                bm.to_mesh(me)
                bm.free()
        zmin = min((m @ v.co).z for me, m in piezas for v in me.vertices)
        caras = sum(len(me.polygons) for me, _m in piezas)
        tope = CARAS.get(nombre, 9000)
        if caras > tope:                                        # son mucho más densos de lo que se ve
            piezas = [(adelgaza(me, tope / caras), m) for me, m in piezas]
        for o in nuevos:
            bpy.data.objects.remove(o)
        PROTOS[nombre] = piezas, zmin
    return PROTOS[nombre]


def pon(nombre, x, y, z, giro, sala, escala=1.0, por_centro=False, sin_caja=False):
    """Apoyado en z (o con su origen ahí). El frente del mueble mira a -Y con giro 0."""
    piezas, zmin = proto(nombre)
    base = z if por_centro else z - zmin * escala
    m = Matrix.Translation((x, y, base)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Scale(escala, 4)
    for me, propia in piezas:
        o = bpy.data.objects.new(nombre, me)
        o.matrix_world = m @ propia
        o['g'] = 'hab_atrezo'
        o['sin_caja'] = sin_caja
        sala.objects.link(o)


def mueble(nombre, x0, y0, z0, x1, y1, z1, mat, sala):
    return caja(nombre, x0, y0, z0, x1, y1, z1, mat, sala, grupo='hab_atrezo')


def nicho(cx, boca, fondo, sala, ancho=1.6, alto=2.4, grosor=0.0):
    """Oscuridad detrás de un hueco: suelo para no caer y negro alrededor."""
    a, b = cx - ancho / 2, cx + ancho / 2
    y0, y1 = sorted((boca, fondo))
    malla('nicho_suelo', [[(a, y0, 0), (b, y0, 0), (b, y1, 0), (a, y1, 0)]], MOQUETA, sala)
    # dentro del grosor del muro ya están sus jambas: el negro empieza detrás, para que no se pisen
    y0, y1 = sorted((boca + math.copysign(grosor, fondo - boca), fondo))
    malla('negro', [[(a, fondo, 0), (b, fondo, 0), (b, fondo, alto), (a, fondo, alto)],
                    [(a, y0, 0), (a, y1, 0), (a, y1, alto), (a, y0, alto)],
                    [(b, y0, 0), (b, y1, 0), (b, y1, alto), (b, y0, alto)],
                    [(a, y0, alto), (b, y0, alto), (b, y1, alto), (a, y1, alto)]], NEGRO, sala)


# ---------------------------------------------------------------- 1. Las Fosas
FOSO, PUENTE_F, COLUMNAS, FILAS = 4.0, .9, 6, 6
ANCHO_F = COLUMNAS * FOSO + (COLUMNAS + 1) * PUENTE_F          # 30,3 m
LARGO_F = FILAS * FOSO + (FILAS + 1) * PUENTE_F + 6.0          # 36,3 m
PASO_F = FOSO + PUENTE_F


def fosas():
    s = sala_nueva('1_Las_Fosas')
    H, HONDO = 4.2, -70.0
    CAPAS = [0, -1, -2, -3.5, -5.5, -8, -12, -18, -26, -40, HONDO]      # tramos de pared, de arriba abajo
    xs, ys = [0.0], [0.0, 3.0]
    for i in range(COLUMNAS):
        xs += [xs[-1] + PUENTE_F, xs[-1] + PASO_F]
    xs.append(ANCHO_F)
    for j in range(FILAS):
        ys += [ys[-1] + PUENTE_F, ys[-1] + PASO_F]
    ys += [ys[-1] + PUENTE_F, LARGO_F]
    pozo_i = {i for i in range(len(xs) - 1) if abs(xs[i + 1] - xs[i] - FOSO) < .01}
    pozo_j = {j for j in range(len(ys) - 1) if abs(ys[j + 1] - ys[j] - FOSO) < .01}
    celdas = {(i, j): i in pozo_i and j in pozo_j for i in range(len(xs) - 1) for j in range(len(ys) - 1)}
    suelo, pozo, fondo = [], [], []
    for (i, j), es in celdas.items():
        x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
        if es:
            fondo.append([(x0, y0, HONDO), (x1, y0, HONDO), (x1, y1, HONDO), (x0, y1, HONDO)])
            continue
        suelo.append([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])
        for di, dj, a, b in ((1, 0, (x1, y0), (x1, y1)), (-1, 0, (x0, y1), (x0, y0)),
                             (0, 1, (x1, y1), (x0, y1)), (0, -1, (x0, y0), (x1, y0))):
            if celdas.get((i + di, j + dj)):
                pozo += [[(*a, z0), (*b, z0), (*b, z1), (*a, z1)] for z1, z0 in zip(CAPAS, CAPAS[1:])]
    malla('moqueta', suelo, MOQUETA, s)
    malla('pozos', pozo, PAPEL, s)
    malla('fondo', fondo, NEGRO, s)

    # una entrada y una salida idénticas, una frente a otra
    vano = [(ANCHO_F / 2 - .8, 1.6, 0, 2.4)]
    pared('sur', 'y', 0, 0, ANCHO_F, 0, H, vano, s, -1)
    pared('norte', 'y', LARGO_F, 0, ANCHO_F, 0, H, vano, s, 1)
    pared('oeste', 'x', 0, 0, LARGO_F, 0, H, [], s, -1)
    pared('este', 'x', ANCHO_F, 0, LARGO_F, 0, H, [], s, 1)
    for x0, x1 in ((0, .015), (ANCHO_F - .015, ANCHO_F)):
        caja('rodapie', x0, 0, 0, x1, LARGO_F, .11, RODAPIE, s)
    techo(0, 0, ANCHO_F, LARGO_F, H, s)
    nicho(ANCHO_F / 2, 0.0, -.75, s, grosor=.55)
    nicho(ANCHO_F / 2, LARGO_F, LARGO_F + .75, s, grosor=.55)
    centros_x = [PUENTE_F + FOSO / 2 + i * PASO_F for i in range(COLUMNAS)]
    centros_y = [1.5] + [3 + PUENTE_F + FOSO / 2 + j * PASO_F for j in range(FILAS)] + [LARGO_F - 1.5]
    for x in centros_x:
        for y in centros_y:
            lampara(x, y, H, s)
    return s


# ---------------------------------------------------------------- 2. El Atrio
L, H, PISO, G = 14.0, 10.2, 3.4, 2.0
PUENTE = (8.6, 10.0)
VANO_P, ALTO_P = 1.44, 2.19                                    # hueco de la puerta del juego


def atrio():
    s = sala_nueva('2_El_Atrio')
    techo(0, 0, L, L, H, s)
    malla('suelo', [[(0, 0, 0), (L, 0, 0), (L, L, 0), (0, L, 0)]], MOQUETA, s)

    # huecos: pasillos abajo, puertas en las plantas 1 y 2
    def vano(c, planta):
        return (c - VANO_P / 2, VANO_P, planta * PISO, ALTO_P)

    ABAJO = {'oeste': ((5.0, 1.8),), 'este': ((8.9, 1.8),), 'norte': ((4.9, 1.8), (10.1, 1.8)), 'sur': ((7.0, 1.6),)}
    PLANTA1 = {'oeste': (3.6, 12.2), 'este': (6.0,), 'norte': (3.0, 7.2, 11.4), 'sur': ()}
    PLANTA2 = {'oeste': (2.8, 7.0, 11.6), 'este': (4.2, 10.4), 'norte': (5.0, 9.2), 'sur': (3.6,)}
    for lado, eje, fijo, hacia in (('oeste', 'x', 0, -1), ('este', 'x', L, 1), ('norte', 'y', L, 1), ('sur', 'y', 0, -1)):
        huecos = [(c - a / 2, a, 0, 2.6) for c, a in ABAJO[lado]] + [vano(c, 1) for c in PLANTA1[lado]] + \
                 [vano(c, 2) for c in PLANTA2[lado]]
        pared(lado, eje, fijo, 0, L, 0, H, huecos, s, hacia)

    def peto(nombre, x0, y0, x1, y1, z):
        caja(nombre, x0, y0, z, x1, y1, z + 1.02, PAPEL, s)
        caja(nombre + '_pasamanos', x0 - .025, y0 - .025, z + 1.02, x1 + .025, y1 + .025, z + 1.07, RODAPIE, s)

    for k in (1, 2):
        z = k * PISO
        for n, a in (('oeste', (0, 0, G, L)), ('este', (L - G, 0, L, L)), ('norte', (G, L - G, L - G, L))):
            caja(f'galeria{k}_{n}', a[0], a[1], z - .25, a[2], a[3], z, PAPEL, s, tapa=MOQUETA)
        for x0, x1 in ((G - .12, G), (L - G, L - G + .12)):
            y = 0.0
            for a, b in ([PUENTE] if k == 1 else []):
                peto('peto', x0, y, x1, a, z)
                y = b
            peto('peto', x0, y, x1, L - G + .12, z)
        peto('peto', G, L - G, L - G, L - G + .12, z)
        for y in (2.0, 6.0, 12.9):                              # luces bajo cada galería
            for x in (1.0, 13.0):
                if (k, x, y) != (2, 1.0, 6.0):
                    lampara(x, y, z - .25, s, TUBO_FLOJO if (k, x, y) == (2, 13.0, 2.0) else TUBO, .5)
        lampara(7.0, 13.0, z - .25, s, TUBO, .5)

    # puente en la primera planta
    caja('puente', G, PUENTE[0], PISO - .25, L - G, PUENTE[1], PISO, PAPEL, s, tapa=MOQUETA)
    peto('peto_puente_n', G, PUENTE[1] - .1, L - G, PUENTE[1], PISO)
    peto('peto_puente_s', 3.6, PUENTE[0], L - G, PUENTE[0] + .1, PISO)

    # escalera: 20 peldaños de 17 x 33 cm que desembocan en el puente
    y0, y1 = PUENTE[0] - 20 * .33, PUENTE[0]
    for i in range(20):
        caja(f'peldano{i}', G + .02, y0 + i * .33, 0, 3.6, y0 + (i + 1) * .33, (i + 1) * .17, PAPEL, s, tapa=MOQUETA)

    def inclinado(nombre, x0, x1, abajo0, abajo1, arriba0, arriba1, mat):
        a0, a1 = (x0, y0, abajo0), (x0, y1, abajo1)
        b0, b1 = (x0, y0, arriba0), (x0, y1, arriba1)
        c0, c1 = (x1, y0, abajo0), (x1, y1, abajo1)
        d0, d1 = (x1, y0, arriba0), (x1, y1, arriba1)
        malla(nombre, [[c0, c1, d1, d0], [a1, a0, b0, b1], [b0, d0, d1, b1],
                       [a0, a1, c1, c0], [a0, c0, d0, b0], [c1, a1, b1, d1]], mat, s)
    inclinado('peto_escalera', 3.6, 3.72, 0, 0, 1.0, PISO + 1.0, PAPEL)
    inclinado('pasamanos', 3.575, 3.745, 1.0, PISO + 1.0, 1.05, PISO + 1.05, RODAPIE)

    caja('pilar', 9.2, 4.6, 0, 10.2, 5.6, H, PAPEL, s)
    for i, x in enumerate((3.6, 7.0, 10.4)):
        for j, y in enumerate((2.6, 7.0, 11.0)):
            if (i, j) not in {(0, 2), (2, 0)}:
                lampara(x, y, H, s, TUBO, .9)

    # puertas. La cara buena mira al atrio
    CARA = {'oeste': lambda c: (0, c, 90), 'este': lambda c: (L, c, -90),
            'norte': lambda c: (c, L, 0), 'sur': lambda c: (c, 0, 180)}
    ABIERTA = {('oeste', 3.6): 80, ('oeste', 12.2): 65, ('este', 6.0): 85,
               ('norte', 3.0): 75, ('norte', 7.2): 88, ('norte', 11.4): 60}
    MOHOSA = {('oeste', 12.2), ('norte', 11.4)}
    for lado, sitios in PLANTA1.items():
        for c in sitios:
            x, y, giro = CARA[lado](c)
            puerta(x, y, PISO, giro, s, 'Moho' if (lado, c) in MOHOSA else 'Nogal', ABIERTA[lado, c])
    for lado, sitios in PLANTA2.items():                        # arriba, cerradas... menos una
        for i, c in enumerate(sitios):
            x, y, giro = CARA[lado](c)
            puerta(x, y, 2 * PISO, giro, s, 'Nogal' if i % 2 == 0 else 'Moho',
                   24 if (lado, c) == ('norte', 9.2) else 0, lejos=True)
    recinto('rendija', [(8.0, 14.55, 10.4, 16.2)], 2 * PISO, 2.4, s, bocas=[(9.2 - .72, 14.0, 9.2 + .72, 14.55)])
    calida = bpy.data.lights.new('luz_rendija', 'POINT')
    calida.color, calida.energy, calida.shadow_soft_size = (1.0, .68, .3), 45, .15
    o = bpy.data.objects.new('luz_rendija', calida)
    o.location = (9.6, 15.5, 2 * PISO + 2.0)
    s.objects.link(o)

    pasillos(s)
    habitaciones(s)
    return s


def pasillos(s):
    """Planta baja: cada hueco es un pasillo que se pierde."""
    A = 2.7

    def hasta_negro(eje, fijo, a, b):                           # el final: oscuridad
        if eje == 'x':
            malla('negro', [[(fijo, a, 0), (fijo, b, 0), (fijo, b, A), (fijo, a, A)]], NEGRO, s)
        else:
            malla('negro', [[(a, fijo, 0), (b, fijo, 0), (b, fijo, A), (a, fijo, A)]], NEGRO, s)

    # oeste: dos quiebros
    recinto('p_oeste', [(-7.5, 4.1, -.55, 5.9), (-7.5, 4.1, -5.7, 13.0), (-12.5, 11.2, -5.7, 13.0)], 0, A, s,
            bocas=[(-.55, 4.1, 0, 5.9)])
    hasta_negro('x', -12.48, 11.2, 13.0)
    # este: un cruce en T
    recinto('p_este', [(14.55, 8.0, 23.5, 9.8), (21.7, 2.0, 23.5, 16.0)], 0, A, s, bocas=[(14.0, 8.0, 14.55, 9.8)])
    hasta_negro('y', 2.02, 21.7, 23.5)
    hasta_negro('y', 15.98, 21.7, 23.5)
    # norte 1: recto y largo, con una puerta del juego al final
    recinto('p_norte', [(4.0, 14.55, 5.8, 27.7)], 0, A, s,
            bocas=[(4.0, 14.0, 5.8, 14.55), (4.9 - VANO_P / 2, 27.7, 4.9 + VANO_P / 2, 28.0)])
    pared('fin_norte', 'y', 27.7, 4.0, 5.8, 0, A, [(4.9 - VANO_P / 2, VANO_P, 0, ALTO_P)], s, 1, fondo=.3)
    nicho(4.9, 28.0, 28.75, s, VANO_P, ALTO_P)
    puerta(4.9, 27.7, 0, 0, s, 'Nogal')
    # norte 2: en zigzag
    recinto('p_zigzag', [(9.2, 14.55, 11.0, 19.5), (9.2, 17.7, 17.5, 19.5), (15.7, 17.7, 17.5, 26.0)], 0, A, s,
            bocas=[(9.2, 14.0, 11.0, 14.55)])
    hasta_negro('y', 25.98, 15.7, 17.5)
    # sur: por donde se entra
    recinto('p_sur', [(6.2, -7.0, 7.8, -.55)], 0, A, s, bocas=[(6.2, -.55, 7.8, 0)])
    hasta_negro('y', -6.98, 6.2, 7.8)
    for x, y, m in ((-2.6, 5.0, TUBO), (-6.6, 8.0, TUBO_FLOJO), (-6.6, 12.1, TUBO), (-10.5, 12.1, TUBO_FLOJO),
                    (17.0, 8.9, TUBO), (22.6, 8.9, TUBO), (22.6, 4.0, TUBO_FLOJO),
                    (4.9, 17.0, TUBO), (4.9, 21.5, TUBO_FLOJO), (4.9, 26.2, TUBO),
                    (10.1, 16.4, TUBO), (13.6, 18.6, TUBO_FLOJO), (16.6, 21.0, TUBO), (7.0, -3.0, TUBO)):
        lampara(x, y, A, s, m, .5)


def habitaciones(s):
    """Primera planta: una habitación distinta detrás de cada puerta."""
    z, A = PISO, 2.7

    def cuarto(nombre, x0, y0, x1, y1, boca, fuerza=1.5):
        recinto(nombre, [(x0, y0, x1, y1)], z, A, s, bocas=[boca], grupo='hab')
        lampara((x0 + x1) / 2, (y0 + y1) / 2, z + A, s, TUBO, .5, fuerza, grupo='hab_panel')

    def lamina(nombre, x, y, alto, giro, escala=1.0):          # cuadro o reloj colgado, por su centro
        pon(nombre, x, y, z + alto, giro, s, escala, por_centro=True)

    def boca_o(c):
        return (-.55, c - VANO_P / 2, 0, c + VANO_P / 2)

    def boca_n(c):
        return (c - VANO_P / 2, L, c + VANO_P / 2, L + .55)

    # oeste sur: salón
    cuarto('salon', -5.55, .6, -.55, 6.4, boca_o(3.6))
    pon('mio_alfombra_granate', -3.15, 3.4, z, 0, s)
    pon('sofa_03', -5.02, 3.4, z, 90, s)
    pon('mio_mesa_salon', -3.55, 3.4, z, 90, s)
    pon('binder_notebook', -3.55, 3.3, z + .42, 75, s)
    pon('ArmChair_01', -3.0, 1.25, z, 155, s)
    pon('mio_mueble_tv', -3.1, 6.07, z, 0, s)
    pon('Television_01', -3.1, 6.08, z + .46, 0, s)
    lamina('fancy_picture_frame_01', -5.547, 3.4, 1.75, 90, 1.6)
    pon('korean_public_payphone_01', -1.4, .82, z + 1.05, 180, s)
    # oeste norte: trastero
    cuarto('trastero', -5.55, 8.6, -.55, 14.0, boca_o(12.2))
    for y in (9.35, 10.55, 11.75, 12.95):
        pon('steel_frame_shelves_01', -5.22, y, z, 90, s)
    for y, alto, g in ((9.45, .0, 10), (9.45, .35, -15), (10.5, 1.05, 25), (11.8, .53, -8), (12.9, 1.57, 40)):
        pon('cardboard_box_01', -5.18, y, z + alto, g, s)
    for x, y, alto, g in ((-3.3, 9.2, 0, 20), (-2.85, 9.25, 0, -35), (-3.1, 9.2, .35, 5), (-3.3, 9.9, 0, 70)):
        pon('cardboard_box_01', x, y, z + alto, g, s)
    pon('wooden_ladder_02', -1.4, 9.2, z, 160, s)
    pon('vintage_suitcase', -3.6, 13.4, z, 8, s)
    # este: dormitorio
    cuarto('dormitorio', 14.55, 3.0, 19.55, 8.8, (14.0, 6.0 - VANO_P / 2, 14.55, 6.0 + VANO_P / 2))
    pon('mio_alfombra_oliva', 16.6, 5.5, z, 0, s)
    pon('mio_cama', 18.45, 3.83, z, -90, s)
    pon('drawer_cabinet', 17.6, 8.5, z, 0, s)
    pon('ClassicNightstand_01', 19.3, 4.8, z, -90, s)
    pon('alarm_clock_01', 19.28, 4.74, z + .7, -70, s)
    pon('vintage_suitcase', 16.0, 3.35, z, 180, s)
    pon('plastic_monobloc_chair_01', 18.6, 7.1, z, -70, s)
    lamina('hanging_picture_frame_02', 19.547, 3.85, 1.7, -90, 1.15)
    lamina('hanging_picture_frame_03', 19.547, 6.3, 1.55, -90)
    # norte oeste: oficina
    cuarto('oficina', .4, 14.55, 4.95, 19.6, boca_n(3.0))
    pon('metal_office_desk', 2.3, 17.5, z, 180, s)
    pon('desk_lamp_arm_01', 3.12, 17.93, z + .79, 0, s, por_centro=True)
    pon('plastic_monobloc_chair_01', 2.3, 18.35, z, 0, s)
    pon('binder_notebook', 1.95, 17.45, z + .79, -12, s)
    pon('binder_notebook', 2.75, 17.6, z + .79, 100, s)
    pon('drawer_cabinet', 1.15, 19.32, z, 0, s)
    pon('drawer_cabinet', 3.45, 19.32, z, 0, s)
    pon('cardboard_box_01', 4.6, 15.4, z, 15, s)
    lamina('hanging_picture_frame_03', .403, 17.0, 1.65, 90, 1.15)
    # norte centro: sala de espera
    cuarto('espera', 5.15, 14.55, 9.3, 19.6, boca_n(7.2))
    pon('sofa_02', 7.2, 19.05, z, 0, s)
    for y in (16.0, 16.7, 17.4):
        pon('plastic_monobloc_chair_01', 5.55, y, z, 90, s)
        pon('plastic_monobloc_chair_01', 8.9, y, z, -90, s)
    pon('mio_mesa_espera', 7.2, 17.5, z, 0, s)
    pon('WetFloorSign_01', 8.35, 15.3, z, 25, s)
    pon('korean_fire_extinguisher_01', 5.4, 15.2, z, 90, s)
    lamina('hanging_picture_frame_02', 7.2, 19.597, 1.75, 0, 1.45)
    lamina('wall_clock', 5.153, 18.4, 2.05, 90)
    # norte este: enfermería
    cuarto('enfermeria', 9.5, 14.55, 14.6, 19.6, boca_n(11.4))
    for x, ropa in ((13.825, 'mio_ropa_a'), (10.275, 'mio_ropa_b')):
        pon('old_bed_frame', x, 18.55, z, 0, s, sin_caja=True)  # la caja la pone la ropa: se puede pasar por debajo
        pon(ropa, x, 18.55, z, 0, s)
    pon('wheelchair_01', 12.0, 17.6, z, -30, s)
    pon('power_box_01', 12.1, 19.55, z + 1.35, 0, s)
    pon('metal_trash_can', 13.3, 15.0, z, 0, s)
    pon('side_table_01', 11.35, 19.27, z, 0, s)


SALA1 = fosas()
SALA2 = atrio()
X_ATRIO = 110.0
for o in SALA2.objects:
    o.matrix_world = Matrix.Translation((X_ATRIO, 0, 0)) @ o.matrix_basis

mundo = bpy.data.worlds.new('V_negro')
mundo.use_nodes = True
next(n for n in mundo.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (0, 0, 0, 1)
escena.world = mundo


def camara(nombre, ojo, mira, fov=69.0, orto=None, desde=0.0):
    c = bpy.data.cameras.new('cam_' + nombre)
    if orto:
        c.type, c.ortho_scale = 'ORTHO', orto
        c.clip_start = desde or .1
    else:
        c.sensor_fit, c.angle_y = 'VERTICAL', math.radians(fov)
        c.clip_start = .05
    o = bpy.data.objects.new('cam_' + nombre, c)
    o.location = ojo
    o.rotation_euler = (Vector(mira) - Vector(ojo)).to_track_quat('-Z', 'Y').to_euler()
    escena.collection.objects.link(o)
    return o


def A(x, y, z):
    return (X_ATRIO + x, y, z)


CX, Z1 = ANCHO_F / 2, PISO + 1.61
VISTAS = [  # nombre, ojo, mira, fov, escala ortográfica, recorte, qué se oculta a la cámara
    ('fosas_entrada', (CX, .5, 1.61), (CX, 18, -1.0), 69, None, 0, ()),
    ('fosas_puente', (CX, 13.0, 1.61), (CX + 4.0, 19.0, -2.6), 69, None, 0, ()),
    ('fosas_planta', (CX, -20, 52), (CX, 17.5, 0), 40, None, 0, ('techo', 'panel')),
    ('atrio_entrada', A(7.2, .7, 1.61), A(6.6, 10, 4.6), 75, None, 0, ()),
    ('atrio_escalera', A(2.8, .35, 1.61), A(3.6, 8.6, 3.0), 69, None, 0, ()),
    ('atrio_puente', A(4.6, 9.3, 5.01), A(10.5, 13.5, 3.9), 80, None, 0, ()),
    ('atrio_galeria', A(.7, 9.6, Z1), A(7.0, 14.2, 4.4), 75, None, 0, ()),
    ('atrio_seccion', A(7.0, -22, 5.1), A(7.0, 7, 5.1), 30, 20.0, 22.3, ()),
    ('pasillo_norte', A(4.9, 12.8, 1.61), A(4.9, 24, 1.4), 69, None, 0, ()),
    ('pasillo_oeste', A(.9, 5.1, 1.61), A(-6.0, 5.0, 1.4), 69, None, 0, ()),
    ('pasillos_planta', A(5.5, -18, 68), A(5.5, 10.5, 0), 34, None, 0, ('techo', 'panel', 'hab')),
    ('hab_salon', A(-.8, 3.0, Z1), A(-4.6, 4.0, 4.0), 80, None, 0, ()),
    ('hab_trastero', A(-.8, 11.8, Z1), A(-4.6, 10.3, 4.0), 80, None, 0, ()),
    ('hab_dormitorio', A(14.85, 6.45, Z1), A(18.7, 4.6, 3.9), 80, None, 0, ()),
    ('hab_oficina', A(2.6, 14.85, Z1), A(2.4, 18.6, 3.9), 80, None, 0, ()),
    ('hab_espera', A(6.8, 14.85, Z1), A(7.3, 18.8, 3.9), 80, None, 0, ()),
    ('hab_enfermeria', A(10.95, 14.85, Z1), A(12.3, 18.6, 3.9), 80, None, 0, ()),
    ('det_cama', A(16.5, 5.6, 4.35), A(18.7, 3.9, 3.35), 62, None, 0, ()),
    ('det_mesilla', A(17.9, 5.75, 4.05), A(19.35, 4.6, 3.5), 55, None, 0, ()),
    ('det_salon', A(-2.0, 2.0, 4.2), A(-3.9, 4.3, 3.05), 65, None, 0, ()),
    ('det_tele', A(-2.2, 4.5, 4.0), A(-3.15, 6.1, 3.45), 58, None, 0, ()),
    ('det_oficina', A(4.3, 19.2, 4.4), A(2.1, 17.3, 3.35), 66, None, 0, ()),
    ('det_hospital', A(12.2, 16.3, 4.3), A(13.8, 18.4, 3.25), 62, None, 0, ()),
]
CAMARAS = {v[0]: camara(v[0], v[1], v[2], v[3], v[4], v[5]) for v in VISTAS}
escena.camera = CAMARAS['fosas_entrada']


def triangulos(col, filtro=lambda o: True):
    return sum(len(p.vertices) - 2 for o in col.objects if o.type == 'MESH' and filtro(o) for p in o.data.polygons)


print('PUERTAS', triangulos(SALA2, lambda o: o.name.startswith('puerta')),
      'ATREZO', triangulos(SALA2, lambda o: o.get('g') == 'hab_atrezo'))


print('TRIANGULOS', {c.name: triangulos(c) for c in (SALA1, SALA2)})

if 'exportar' in sys.argv:
    exec(compile((AQUI / 'exportar_juego.py').read_text(encoding='utf-8'), 'exportar_juego.py', 'exec'))
    sys.exit(0)

escena.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    escena.cycles.device = 'GPU'
except Exception as e:
    print('sin GPU:', e)
escena.cycles.samples = 128
escena.cycles.use_denoising = True
escena.cycles.max_bounces = 8
escena.render.resolution_x, escena.render.resolution_y = 1280, 720
escena.render.use_persistent_data = True
escena.view_settings.view_transform = 'Standard'
escena.view_settings.exposure = 0.0
solo = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.save_as_mainfile(filepath=str(AQUI / 'Salas.blend'), compress=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile(compress=True)
(AQUI / 'Vistas').mkdir(exist_ok=True)

objetos = list(SALA1.objects) + list(SALA2.objects)
for nombre, _ojo, _mira, _fov, _orto, _corte, ocultos in VISTAS:
    if solo and nombre not in solo:
        continue
    for o in objetos:                                           # las maquetas quitan techos solo para la cámara
        if o.type == 'MESH':
            g = o.get('g', '')
            es_techo = g == 'techo' or g.endswith('_techo')
            fuera = ('techo' in ocultos and es_techo) or g in ocultos or ('hab' in ocultos and g.startswith('hab'))
            o.visible_camera = not fuera
    escena.camera = CAMARAS[nombre]
    escena.view_settings.exposure = 1.1 if ocultos else .9 if nombre.startswith(('hab', 'det')) else 0.0
    escena.render.filepath = str(AQUI / 'Vistas' / f'{nombre}.png')
    bpy.ops.render.render(write_still=True)
    print('VISTA', nombre)
