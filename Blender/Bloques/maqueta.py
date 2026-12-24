"""Monta y fotografía el bloque de cuatro salas de tipos.py. No toca el mapa ni el juego.

    blender -b --factory-startup --python-exit-code 1 -P maqueta.py [-- salon galeria nichos plaza conjunto plano]
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
TEX = RAIZ / 'Assets' / 'Backrooms15' / 'Texturas'
ATREZO = RAIZ / 'Blender' / 'Recursos' / 'PolyHaven'
sys.path += [str(AQUI), str(RAIZ / 'Blender' / 'Revision20')]
import tipos
from volumen import Volumen

QUE = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['salon', 'galeria', 'nichos', 'plaza', 'conjunto', 'plano']

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene


def coleccion(nombre):
    c = bpy.data.collections.new(nombre)
    S.collection.children.link(c)
    return c


SALAS, TECHOS, COSAS, LUCES = (coleccion(n) for n in ('salas', 'techos', 'cosas', 'luces'))


def material(nombre, color=(1, 1, 1), imagen=None, tile=1.0, rugoso=.85, metal=0.0, emision=0.0):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    n, une = m.node_tree.nodes, m.node_tree.links.new
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rugoso
    b.inputs['Metallic'].default_value = metal
    if emision:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emision
    if imagen:
        uv, escala, tx, tinte = (n.new(t) for t in ('ShaderNodeUVMap', 'ShaderNodeVectorMath', 'ShaderNodeTexImage', 'ShaderNodeVectorMath'))
        escala.operation, tinte.operation = 'SCALE', 'MULTIPLY'
        escala.inputs['Scale'].default_value = tile
        tinte.inputs[1].default_value = color
        tx.image = bpy.data.images.load(str(TEX / imagen), check_existing=True)
        une(uv.outputs['UV'], escala.inputs[0])
        une(escala.outputs[0], tx.inputs['Vector'])
        une(tx.outputs['Color'], tinte.inputs[0])
        une(tinte.outputs[0], b.inputs['Base Color'])
    return m


MATS = dict(
    Papel=material('Papel', imagen='Papel.png', tile=2.0),
    Moqueta=material('Moqueta', (.86, .78, .55), 'Bucle.png', .926, .95),
    Techo=material('Techo', imagen='Techo.png', tile=2.0),
    Friso=material('Friso', (.34, .28, .11), rugoso=.6),
    Metal=material('Metal', (.012, .011, .01), rugoso=.4, metal=.6),
    Perfil=material('Perfil', (.3, .28, .2), rugoso=.45),
    Tubo=material('Tubo', (1, .93, .68), emision=9),
    Apagado=material('Apagado', (.09, .085, .06), rugoso=.3),
    Neon=material('Neon', (1, .16, .03), emision=11),
    NeonClaro=material('NeonClaro', (1, .72, .3), emision=6),
    Panel=material('Panel', (.018, .006, .004), rugoso=.35),
    Madera=material('Madera', (.05, .018, .006), rugoso=.45),
    Cuero=material('Cuero', (.012, .011, .01), rugoso=.5),
)


def objeto(nombre, verts, caras, mat, col, uvs=None, suave=False, bisel=0.0):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    me.materials.append(MATS[mat])
    if uvs:
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', [c for f in uvs for p in f for c in p])
    if suave:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new(nombre, me)
    col.objects.link(o)
    if bisel:
        m = o.modifiers.new('bisel', 'BEVEL')
        m.width, m.segments, m.limit_method = bisel, 2, 'ANGLE'
    return o


def caja(x0, y0, z0, x1, y1, z1, mat, col=None, bisel=.008):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    uv = []
    for cara in f:
        p = [v[i] for i in cara]
        eje = next(k for k in range(3) if len({q[k] for q in p}) == 1)
        a, b = ((1, 2), (0, 2), (0, 1))[eje]
        uv.append([(q[a], q[b]) for q in p])
    return objeto('caja', v, f, mat, col or COSAS, uv, bisel=bisel)


def tubo(p0, p1, r, mat, lados=14):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    g = d.to_track_quat('Z', 'Y')
    aro = [g @ Vector((r * math.cos(a), r * math.sin(a), 0)) for a in (2 * math.pi * i / lados for i in range(lados))]
    v = [p0 + q for q in aro] + [p1 + q for q in aro]
    f = [(i, (i + 1) % lados, lados + (i + 1) % lados, lados + i) for i in range(lados)]
    f += [tuple(range(lados))[::-1], tuple(range(lados, 2 * lados))]
    return objeto('tubo', v, f, mat, COSAS, suave=False)


# ---------------------------------------------------------------- la arquitectura
V, E = Volumen(), tipos.Extras()
tipos.bloque(V, E)
V.construir()
grupos = {}
for zona, mat, eje, signo, cota, anillo in V.caras():
    u, w = (eje + 1) % 3, (eje + 2) % 3
    pts = []
    for a, b in anillo:
        p = [0.0, 0.0, 0.0]
        p[eje], p[u], p[w] = cota, a, b
        pts.append(Vector(p))
    normal = sum((pts[i].cross(pts[(i + 1) % len(pts)]) for i in range(len(pts))), Vector())
    if normal[eje] * signo < 0:
        pts.reverse()
    techo = eje == 2 and signo < 0
    g = grupos.setdefault((mat, techo), ([], [], []))
    i0 = len(g[0])
    g[0].extend(pts)
    g[1].append(tuple(range(i0, i0 + len(pts))))
    g[2].append([(p.x, p.y) if eje == 2 else (p.y, p.z) if eje == 0 else (p.x, p.z) for p in pts])
for (mat, techo), (v, f, uv) in grupos.items():
    objeto(mat, v, f, mat, TECHOS if techo else SALAS, uv)
for x0, y0, z0, x1, y1, z1 in V.molduras(0, .09, .013, {z['n'] for z in V.zonas}):
    caja(x0, y0, z0, x1, y1, z1, 'Friso', bisel=.003)

for x0, y0, z0, x1, y1, z1, mat in E.molduras:
    caja(x0, y0, z0, x1, y1, z1, mat)

# arcos: la enjuta que convierte el hueco recto en un arco de medio punto
for x, y0, y1, arranque, arriba in E.arcos:
    r, c, n = (y1 - y0) / 2, (y0 + y1) / 2, 24
    alto = min(arriba - arranque, r)
    curva = [(c - r * math.cos(math.pi * i / n), arranque + alto * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for k, lado in enumerate((curva[:n // 2 + 1], curva[n // 2:])):
        pts = lado + ([(c, arriba), (y0, arriba)] if k == 0 else [(y1, arriba), (c, arriba)])
        area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
        if area > 0:                                                 # la cara mira hacia la sala (-x)
            pts.reverse()
        objeto('enjuta', [(x - .004, y, z) for y, z in pts], [tuple(range(len(pts)))], 'Papel', SALAS, [pts])
    for i in range(n):                                               # el canto del arco
        (ya, za), (yb, zb) = curva[i], curva[i + 1]
        tubo((x - .012, ya, za), (x - .012, yb, zb), .022, 'Friso', 8)

for (x0, y0), (x1, y1), z in E.barandillas:
    n = max(1, round(math.dist((x0, y0), (x1, y1)) / 1.3))
    for i in range(n + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        tubo((x, y, z), (x, y, z + .98), .024, 'Metal')
        caja(x - .06, y - .06, z, x + .06, y + .06, z + .012, 'Metal', bisel=.004)
    for h, r in ((.98, .032), (.55, .018)):
        tubo((x0, y0, z + h), (x1, y1, z + h), r, 'Metal')

for x, y, z, giro in E.sillas:                                       # silla de oficina
    antes = set(COSAS.objects)
    for k in range(5):
        a = 2 * math.pi * k / 5
        p = (.31 * math.cos(a), .31 * math.sin(a), .075)
        tubo((0, 0, .12), p, .022, 'Metal', 8)
        tubo((p[0], p[1] - .022, .035), (p[0], p[1] + .022, .035), .033, 'Cuero', 10)
    tubo((0, 0, .1), (0, 0, .45), .028, 'Metal')
    caja(-.25, -.24, .45, .25, .24, .54, 'Cuero', bisel=.035)
    caja(-.03, .2, .46, .03, .27, .66, 'Metal', bisel=.01)
    caja(-.23, .24, .62, .23, .31, 1.14, 'Cuero', bisel=.04)
    for lado in (-.3, .3):
        caja(lado - .03, -.14, .66, lado + .03, .18, .70, 'Cuero', bisel=.015)
        tubo((lado, .08, .48), (lado, .08, .67), .016, 'Metal', 8)
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, 'Z')
    for o in set(COSAS.objects) - antes:
        o.matrix_world = m @ o.matrix_world

for x, y, z in E.percheros:
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        tubo((x, y, z + .28), (x + .28 * math.cos(a), y + .28 * math.sin(a), z + .01), .017, 'Madera', 8)
        tubo((x, y, z + 1.62), (x + .17 * math.cos(a), y + .17 * math.sin(a), z + 1.76), .013, 'Madera', 8)
    tubo((x, y, z + .05), (x, y, z + 1.82), .026, 'Madera')

for x, y, z, titulo, sub in E.rotulos:
    caja(x - 3.0, y - .03, z - .62, x + 3.0, y + .1, z + .62, 'Panel', bisel=.03)
    for texto, alto, tamano, mat in ((titulo, .14, .56, 'Neon'), (sub, -.34, .27, 'NeonClaro')):
        c = bpy.data.curves.new(texto, 'FONT')
        c.body, c.size, c.align_x, c.align_y, c.extrude, c.bevel_depth = texto, tamano, 'CENTER', 'CENTER', .012, .008
        c.materials.append(MATS[mat])
        o = bpy.data.objects.new(texto, c)
        o.location, o.rotation_euler = (x, y - .06, z + alto), (math.pi / 2, 0, 0)
        COSAS.objects.link(o)
    for dz in (-.55, .55):
        tubo((x - 2.9, y - .06, z + dz), (x + 2.9, y - .06, z + dz), .022, 'NeonClaro', 8)

# ---------------------------------------------------------------- muebles de Poly Haven
PROTOS = {}


def proto(nombre):
    if nombre not in PROTOS:
        antes = set(bpy.data.objects)
        carpeta = ATREZO / nombre
        blend = sorted(carpeta.glob('*.blend'))
        if blend:
            with bpy.data.libraries.load(str(blend[0])) as (origen, destino):
                destino.objects = origen.objects
            for o in destino.objects:
                S.collection.objects.link(o)
        else:
            bpy.ops.import_scene.gltf(filepath=str(sorted(carpeta.glob('*.gltf'))[0]))
        bpy.context.view_layer.update()
        nuevos = set(bpy.data.objects) - antes
        piezas = [(o.data, o.matrix_world.copy()) for o in nuevos if o.type == 'MESH']
        v = [m @ p.co for me, m in piezas for p in me.vertices]
        lo, hi = (Vector([f(p[k] for p in v) for k in range(3)]) for f in (min, max))
        for o in nuevos:
            bpy.data.objects.remove(o)
        centro = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
        PROTOS[nombre] = [(me, centro @ m) for me, m in piezas]
        print('MUEBLE', nombre, [round(d, 2) for d in hi - lo], flush=True)
    return PROTOS[nombre]


for nombre, x, y, z, giro, escala, vuelco in E.muebles:
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Scale(escala, 4)
    for me, propia in proto(nombre):
        o = bpy.data.objects.new(nombre, me)
        o.matrix_world = m @ propia
        COSAS.objects.link(o)

# ---------------------------------------------------------------- luz
for x, y, z, on, lado in E.lamparas:
    a = lado / 2
    for dx0, dy0, dx1, dy1 in ((-a - .03, -a - .03, a + .03, -a), (-a - .03, a, a + .03, a + .03), (-a - .03, -a, -a, a), (a, -a, a + .03, a)):
        caja(x + dx0, y + dy0, z - .022, x + dx1, y + dy1, z - .001, 'Perfil', LUCES, .004)
    caja(x - a, y - a, z - .012, x + a, y + a, z - .006, 'Tubo' if on else 'Apagado', LUCES, 0)
    if on:
        l = bpy.data.lights.new('luz', 'AREA')
        l.shape, l.size, l.energy, l.color = 'SQUARE', lado, 30 * (lado / .64) * max(1.0, z / 3.2), (1, .87, .56)
        o = bpy.data.objects.new('luz', l)
        o.location = (x, y, z - .04)
        o.visible_camera = False
        LUCES.objects.link(o)

mundo = bpy.data.worlds.new('w')
S.world = mundo
mundo.use_nodes = True
next(n for n in mundo.node_tree.nodes if n.type == 'BACKGROUND').inputs['Color'].default_value = (.004, .003, .001, 1)

# ---------------------------------------------------------------- las vistas
S.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
S.cycles.device = 'GPU'
S.cycles.samples = 96
S.cycles.use_denoising = True
S.cycles.sample_clamp_indirect = 8
S.render.resolution_x, S.render.resolution_y = 1280, 720
S.render.use_persistent_data = True
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = 1.1

VISTAS = dict(salon=((2.0, 1.2, 1.62), (8.2, 10.5, .5)), galeria=((17.0, .9, 1.05), (20.6, 9.4, 1.0)),
              nichos=((14.4, 13.4, 1.62), (24.5, 22.0, 1.2)), plaza=((7.6, 13.6, 1.62), (5.9, 23.6, 2.3)))
(AQUI / 'Vistas').mkdir(exist_ok=True)


def foto(nombre, pos, mira, fov=69, orto=None):
    c = bpy.data.cameras.new(nombre)
    c.sensor_fit, c.angle_y = 'VERTICAL', math.radians(fov)
    if orto:
        c.type, c.ortho_scale = 'ORTHO', orto
    o = bpy.data.objects.new(nombre, c)
    o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    S.collection.objects.link(o)
    S.camera = o
    S.render.filepath = str(AQUI / 'Vistas' / f'{nombre}.png')
    bpy.ops.render.render(write_still=True)
    print('VISTA', nombre, flush=True)


for nombre, (pos, mira) in VISTAS.items():
    if nombre in QUE:
        foto(nombre, pos, mira)
if 'conjunto' in QUE:                                                # sin techos ni lámparas, en isométrica
    TECHOS.hide_render = True
    for o in LUCES.objects:
        if o.type == 'MESH':
            o.hide_render = True
    S.view_settings.exposure = .9
    foto('conjunto', (13.5 - 28, 13.5 - 34, 46), (13.5, 13.5, 0), orto=37)

# ---------------------------------------------------------------- dónde irían, sobre el plano del mapa
# esquina suroeste de cada bloque en metros del mapa; el primero, nada más salir de tu base
SITIOS = [(81, 73), (47, 82), (12, 92), (112, 80), (150, 4), (182, 80), (30, 122), (88, 112),
          (122, 132), (163, 108), (55, 158), (126, 163), (110, 28), (40, 16), (188, 8), (0, 18)]
if 'plano' in QUE:
    im = bpy.data.images.load(str(RAIZ / 'Blender' / 'Mapa22' / 'plano.png'))
    W, H = im.size
    a = np.empty(W * H * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(H, W, 4)                                           # filas de abajo arriba, como el mapa
    k = W / 220
    for x, y in SITIOS:
        x0, x1, y0, y1 = int(x * k), min(W, int((x + 27) * k)), int(y * k), min(H, int((y + 27) * k))
        a[y0:y1, x0:x1, :3] = a[y0:y1, x0:x1, :3] * .35 + np.array((.95, .2, .7)) * .65
        for yy, xx in ((slice(y0, y0 + 3), slice(x0, x1)), (slice(y1 - 3, y1), slice(x0, x1)),
                       (slice(y0, y1), slice(x0, x0 + 3)), (slice(y0, y1), slice(x1 - 3, x1))):
            a[yy, xx, :3] = 1
        mx, my = (x0 + x1) // 2, (y0 + y1) // 2                      # la cruz de las cuatro salas
        a[y0:y1, mx - 1:mx + 1, :3] = 1
        a[my - 1:my + 1, x0:x1, :3] = 1
    out = bpy.data.images.new('p', W, H, alpha=True)
    out.pixels.foreach_set(a.ravel())
    out.filepath_raw, out.file_format = str(AQUI / 'Vistas' / 'plano_bloques.png'), 'PNG'
    out.save()
    print('PLANO', len(SITIOS), 'bloques')
