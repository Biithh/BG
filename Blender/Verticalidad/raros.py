"""Cosas mal puestas, como en las Backrooms: muebles atravesando el suelo, la pared, el techo o unos a otros;
un ventanal interior que da a un pasillo al que no se entra y una puerta de lamas.

En el Blender abierto monta la escena BG_Raros. Sin ventana, además guarda las vistas en Vistas/raro_*.png:
    blender -b --factory-startup --python-exit-code 1 -P raros.py [-- raro_sofa raro_ventanal]

Cada colección raro_* es una composición en su propio origen (suelo en z = 0; si va contra una pared, la pared
es el plano y = 0 y la habitación queda hacia -Y). Raros.blend las guarda así para llevarlas al juego.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
ATREZO = RAIZ / 'Blender' / 'Recursos' / 'PolyHaven'
TEX = RAIZ / 'Assets' / 'Backrooms15' / 'Texturas'
ALTO = 2.7                                       # techo de la sala de muestra

# las herramientas de modelado son las de muebles.py, en otra escena y con otros materiales
cabeza = (AQUI / 'muebles.py').read_text(encoding='utf-8').split('# ------------------------------------------------------------ ropa de cama')[0]
exec(compile(cabeza.replace('BG_Muebles', 'BG_Raros').replace('V_Mio_', 'V_Raro_'), 'muebles.py', 'exec'))

PAPEL = material('Papel', 'Papel.png', 2.0, ruta=TEX, rugoso=.85)
MOQUETA = material('Moqueta', 'Bucle.png', .926, (.86, .78, .55), .95, ruta=TEX)
PLACAS = material('Techo', 'Techo.png', 2.0, ruta=TEX, rugoso=.85)
PINTURA = material('PinturaCrema', color=(.55, .5, .3), rugoso=.45)
CHAPA = material('ChapaPintada', color=(.34, .32, .19), rugoso=.4)
NEGRO_R = material('Negro', color=(.001, .001, .001), rugoso=1)


def luz_de(nombre, color, fuerza):
    m = material(nombre, color=color)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Emission Color'].default_value = (*color, 1)
    b.inputs['Emission Strength'].default_value = fuerza
    return m


TUBO_R = luz_de('Tubo', (1.0, .93, .68), 17.0)
TUBO_LEJOS = luz_de('TuboLejos', (1.0, .93, .68), 9.0)


# ------------------------------------------------------------ modelos de Poly Haven
MODELOS = {}


def modelo(nombre):
    if nombre not in MODELOS:
        carpeta = ATREZO / nombre
        antes = set(bpy.data.objects)
        blend = sorted(carpeta.glob('*.blend'))
        if blend:
            with bpy.data.libraries.load(str(blend[0])) as (origen, destino):
                destino.objects = origen.objects
            for o in destino.objects:
                escena.collection.objects.link(o)
        else:
            bpy.context.window_manager                     # el importador usa la escena activa
            bpy.ops.import_scene.gltf(filepath=str(sorted(carpeta.glob('*.gltf'))[0]))
        dep = bpy.context.evaluated_depsgraph_get()
        dep.update()
        nuevos = set(bpy.data.objects) - antes
        piezas = [(o.data, o.matrix_world.copy()) for o in nuevos if o.type == 'MESH']
        caras = sum(len(me.polygons) for me, _m in piezas)
        tope = 1500 if nombre == 'cardboard_box_01' else 9000
        if caras > tope:
            menos = []
            for me, m in piezas:
                o = bpy.data.objects.new('tmp', me)
                escena.collection.objects.link(o)
                o.modifiers.new('menos', 'DECIMATE').ratio = tope / caras
                menos.append((bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())), m))
                bpy.data.objects.remove(o)
            piezas = menos
        for o in nuevos:
            bpy.data.objects.remove(o)
        pts = [m @ v.co for me, m in piezas for v in me.vertices]
        lo = Vector(min(p[i] for p in pts) for i in range(3))
        hi = Vector(max(p[i] for p in pts) for i in range(3))
        MODELOS[nombre] = piezas, (lo + hi) / 2, hi - lo
    return MODELOS[nombre]


def mete(col, nombre, x, y, z=None, giro=(0, 0, 0), hundido=0.0, tinte=None):
    """Coloca el centro del modelo en (x, y, z); sin z, apoyado y luego hundido esos metros en el suelo."""
    piezas, centro, medida = modelo(nombre)
    r = Euler([math.radians(a) for a in giro]).to_matrix().to_4x4()
    if z is None:                                  # altura que queda tras girar
        alto = max((r @ (m @ Vector(v.co) - centro)).z - (r @ Vector()).z for me, m in piezas for v in me.vertices)
        bajo = min((r @ (m @ Vector(v.co) - centro)).z for me, m in piezas for v in me.vertices)
        z = -bajo - hundido
    m = Matrix.Translation((x, y, z)) @ r @ Matrix.Translation(-centro)
    for me, propia in piezas:
        o = bpy.data.objects.new(nombre, me)
        o.matrix_world = m @ propia
        if tinte:
            o.data = me.copy()
            o.data.materials[0] = tinte
        col.objects.link(o)
    return m                                       # para colocar igual otras cosas que van con él


def tintado(nombre_modelo, color, nombre):
    """El mismo material del modelo con la tela teñida."""
    piezas = modelo(nombre_modelo)[0]
    m = piezas[0][0].materials[0].copy()
    m.name = 'V_Raro_' + nombre
    n, une = m.node_tree.nodes, m.node_tree.links.new
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    origen = b.inputs['Base Color'].links[0].from_socket
    por = n.new('ShaderNodeVectorMath')
    por.operation = 'MULTIPLY'
    por.inputs[1].default_value = color
    une(origen, por.inputs[0])
    une(por.outputs[0], b.inputs['Base Color'])
    return m


# ------------------------------------------------------------ las composiciones
def raro_sofa():
    col = coleccion('raro_sofa')
    mete(col, 'sofa_03', 0, 0, giro=(-5, 14, -16), hundido=.44, tinte=tintado('sofa_03', (.85, .16, .09), 'SofaGranate'))


def raro_silla_pared():
    col = coleccion('raro_silla_pared')
    mete(col, 'plastic_monobloc_chair_01', 0, -.12, 1.25, giro=(-90, 18, 0))


def raro_sillas():
    col = coleccion('raro_sillas')
    mete(col, 'plastic_monobloc_chair_01', 0, 0)
    mete(col, 'plastic_monobloc_chair_01', .17, .07, giro=(0, 0, 48))
    mete(col, 'plastic_monobloc_chair_01', -.14, .12, giro=(9, -26, -64), hundido=.1)
    mete(col, 'plastic_monobloc_chair_01', .05, -.3, giro=(63, 4, 160), hundido=.2)


def raro_escritorio():
    col = coleccion('raro_escritorio')
    mete(col, 'metal_office_desk', 0, 0, giro=(4, -15, 8), hundido=.42)


def raro_cama():
    col = coleccion('raro_cama')
    m = mete(col, 'old_bed_frame', 0, -.5, giro=(9, 7, 0), hundido=.14)
    with bpy.data.libraries.load(str(AQUI / 'Muebles.blend')) as (origen, destino):
        destino.collections = ['mio_ropa_a']                  # con su colchón, para que se vea
    for ropa in destino.collections[0].objects:
        o = bpy.data.objects.new('cama_ropa', ropa.data)
        o.matrix_world = m @ ropa.matrix_basis
        col.objects.link(o)


def raro_estante():
    col = coleccion('raro_estante')
    mete(col, 'steel_frame_shelves_01', 0, -.1, giro=(0, 9, 38))
    mete(col, 'cardboard_box_01', -.12, -.3, 1.08, giro=(14, 22, 30))
    mete(col, 'cardboard_box_01', .62, -.55, giro=(21, -17, 12), hundido=.16)
    mete(col, 'cardboard_box_01', .8, -.46, giro=(-8, 11, 58), hundido=.03)
    mete(col, 'cardboard_box_01', -.66, -.02, 1.55, giro=(0, -12, -20))


def raro_tele():
    col = coleccion('raro_tele')
    mete(col, 'Television_01', 0, 0, giro=(-16, 24, 14), hundido=.17)
    mete(col, 'Television_01', .34, .12, giro=(8, -31, -38), hundido=.22)


def raro_techo():
    col = coleccion('raro_techo')
    mete(col, 'plastic_monobloc_chair_01', 0, 0, ALTO - .22, giro=(180, 11, 20))
    mete(col, 'plastic_monobloc_chair_01', .42, .12, ALTO - .06, giro=(152, -14, -75))


# ---- ventanal interior: tres paños de cuarterones y, detrás, un pasillo al que no se llega
HUECO_V = (-1.4, .85, 1.4, 2.35)


def raro_ventanal():
    col = coleccion('raro_ventanal')
    marco, fondo = Grupo(), Grupo()
    x0, z0, x1, z1 = HUECO_V
    tabla(marco, x0 - .07, -.03, z0 - .07, x1 + .07, .1, z0, PINTURA, veta=0)
    tabla(marco, x0 - .1, -.07, z0 - .1, x1 + .1, .0, z0 - .062, PINTURA, veta=0)          # repisa
    tabla(marco, x0 - .07, -.03, z1, x1 + .07, .1, z1 + .07, PINTURA, veta=0)
    for x in (x0 - .07, x1):
        tabla(marco, x, -.03, z0, x + .07, .1, z1, PINTURA, veta=2)
    panos = ((x0, -.74, 2), (-.68, .68, 3), (.74, x1, 2))
    for x in (-.74, .68):
        tabla(marco, x, -.02, z0, x + .06, .08, z1, PINTURA, veta=2)
    for a, b, columnas in panos:
        for x in (a, b - .028):
            tabla(marco, x, .0, z0, x + .028, .055, z1, PINTURA, r=.003, veta=2)
        for z in (z0, z1 - .028):
            tabla(marco, a, .0, z, b, .055, z + .028, PINTURA, r=.003, veta=0)
        for k in range(1, columnas):
            x = a + (b - a) * k / columnas
            tabla(marco, x - .009, .012, z0, x + .009, .042, z1, PINTURA, r=.003, veta=2)
        for k in range(1, 4):
            z = z0 + (z1 - z0) * k / 4
            tabla(marco, a, .012, z - .009, b, .042, z + .009, PINTURA, r=.003, veta=0)
    marco.objeto('raro_ventanal_marco', col)
    # el pasillo de detrás
    L, A = 9.0, 2.0
    tabla(fondo, -A, .1, -.04, A, L, 0, MOQUETA, r=.001, pasos=1)
    tabla(fondo, -A, .1, ALTO, A, L, ALTO + .04, PLACAS, r=.001, pasos=1)
    for x in (-A - .04, A):
        tabla(fondo, x, .1, 0, x + .04, L, ALTO, PAPEL, r=.001, pasos=1, veta=2)
    tabla(fondo, -A, L, 0, A, L + .04, ALTO, NEGRO_R, r=.001, pasos=1)
    for x, y in ((-1.25, 2.6), (1.0, 3.9), (-.9, 6.1), (1.35, 6.6)):
        tabla(fondo, x - .19, y - .19, 0, x + .19, y + .19, ALTO, PAPEL, r=.006, veta=2)
    tabla(fondo, -A, 7.4, 0, -.55, 7.55, ALTO, PAPEL, r=.004, veta=2)
    tabla(fondo, .55, 7.4, 0, A, 7.55, ALTO, PAPEL, r=.004, veta=2)
    tabla(fondo, -.55, 7.4, 2.1, .55, 7.55, ALTO, PAPEL, r=.004, veta=0)
    tabla(fondo, -.14, 5.0, 0, .34, 5.45, .52, PINTURA, r=.02)
    for y in (1.6, 4.6, 8.4):
        tabla(fondo, -.34, y, ALTO - .012, .34, y + .14, ALTO - .002, TUBO_LEJOS, r=.001, pasos=1)
    fondo.objeto('raro_ventanal_pasillo', col)


# ---- puerta de lamas: dos columnas de rendijas de largos distintos
HUECO_P = (-.45, 2.05)


def raro_puerta_lamas():
    col = coleccion('raro_puerta_lamas')
    marco, hoja, dentro = Grupo(), Grupo(), Grupo()
    a, alto = .45, 2.05
    for x in (-a - .07, a):
        tabla(marco, x, -.025, 0, x + .07, .09, alto + .07, PINTURA, veta=2)
    tabla(marco, -a, -.025, alto, a, .09, alto + .07, PINTURA, veta=0)
    y0, y1 = .0, .042
    z_abajo, z_arriba, paso, ranura = .62, 1.88, .045, .017
    n = int((z_arriba - z_abajo) / paso)
    tabla(hoja, -a + .004, y0, .006, a - .004, y1, z_abajo, CHAPA, r=.006, veta=2)
    tabla(hoja, -a + .004, y0, z_abajo + n * paso, a - .004, y1, alto - .004, CHAPA, r=.006, veta=2)
    for k in range(n):
        z = z_abajo + k * paso
        tabla(hoja, -a + .004, y0, z, a - .004, y1, z + paso - ranura, CHAPA, r=.006, veta=0)
        izq = .2 + .09 * math.sin(k * 2.4) ** 2
        der = .24 + .1 * math.cos(k * 1.7) ** 2
        for x0, x1 in ((-a + .004, -.05 - izq), (-.05, .03), (.03 + der, a - .004)):
            if x1 - x0 > .004:
                tabla(hoja, x0, y0 + .001, z + paso - ranura - .004, x1, y1 - .001, z + paso + .002, CHAPA, r=.007,
                      veta=0)
    for z in (.3, 1.75):
        torno(marco, -a + .012, -.012, [(.011, z), (.011, z + .11)], LATON, lados=10)
    tubo(hoja, [(a - .1, -.004, .98), (a - .1, -.05, .98), (a - .1, -.055, 1.0), (a - .1, -.055, 1.12),
                (a - .1, -.05, 1.14), (a - .1, -.004, 1.14)], .011, LATON, lados=10)
    for x0, y_0, z0, x1, y_1, z1 in ((-a, .5, 0, a, .52, alto), (-a - .02, .06, 0, -a, .5, alto),
                                     (a, .06, 0, a + .02, .5, alto), (-a, .06, alto, a, .5, alto + .02),
                                     (-a, .0, -.02, a, .5, 0)):
        tabla(dentro, x0, y_0, z0, x1, y_1, z1, NEGRO_R, r=.001, pasos=1)
    marco.objeto('raro_puerta_lamas_marco', col)
    hoja.objeto('raro_puerta_lamas_hoja', col)
    dentro.objeto('raro_puerta_lamas_dentro', col)


def raro_ventanal_ligero():                      # el marco es liso: con malla gruesa sobra
    global ARISTA
    antes, ARISTA = ARISTA, .3
    raro_ventanal()
    ARISTA = antes


TODOS = (raro_sofa, raro_silla_pared, raro_sillas, raro_escritorio, raro_cama, raro_estante, raro_tele, raro_techo,
         raro_ventanal_ligero, raro_puerta_lamas)
for f in TODOS:
    f()
bpy.data.libraries.write(str(AQUI / 'Raros.blend'), {escena}, compress=True)

# ------------------------------------------------------------ sala de muestra
SITIO = {  # colección: (x, y) en la sala, cámara: (dx, dy, z) desde ese punto y altura a la que mira
    'raro_silla_pared': ((-7.0, 0), (1.1, -2.2, 1.6), 1.15),
    'raro_cama': ((-5.0, 0), (1.5, -2.7, 1.6), .45),
    'raro_estante': ((-2.6, 0), (1.0, -2.9, 1.6), .75),
    'raro_ventanal': ((.6, 0), (.25, -3.3, 1.6), 1.5),
    'raro_puerta_lamas': ((3.6, 0), (.7, -2.6, 1.55), 1.1),
    'raro_sofa': ((-6.0, -3.6), (1.5, -2.6, 1.6), .25),
    'raro_sillas': ((-2.8, -3.4), (.9, -1.9, 1.5), .3),
    'raro_escritorio': ((.6, -3.6), (1.4, -2.5, 1.6), .2),
    'raro_tele': ((3.6, -3.4), (.7, -1.7, 1.3), .15),
    'raro_techo': ((5.8, -2.4), (-1.1, -2.2, 1.45), 2.35),
}
for col in escena.collection.children:
    x, y = SITIO[col.name][0]
    for o in col.objects:
        o.matrix_world = Matrix.Translation((x, y, 0)) @ o.matrix_basis

sala = coleccion('muestra')
g = Grupo()
x0, x1, y0 = -8.6, 7.4, -7.6
tabla(g, x0, y0, -.05, x1, 0, 0, MOQUETA, r=.001, pasos=1)
tabla(g, x0, y0, ALTO, x1, .1, ALTO + .05, PLACAS, r=.001, pasos=1)
tabla(g, x0 - .1, y0, 0, x0, .1, ALTO, PAPEL, r=.001, pasos=1, veta=2)
tabla(g, x1, y0, 0, x1 + .1, .1, ALTO, PAPEL, r=.001, pasos=1, veta=2)
tabla(g, x0, y0 - .1, 0, x1, y0, ALTO, PAPEL, r=.001, pasos=1, veta=2)
v, p = SITIO['raro_ventanal'][0][0], SITIO['raro_puerta_lamas'][0][0]
huecos = [(v + HUECO_V[0] - .07, HUECO_V[1] - .07, v + HUECO_V[2] + .07, HUECO_V[3] + .07),
          (p - .52, 0, p + .52, HUECO_P[1] + .07)]
antes = x0
for a, z_a, b, z_b in huecos:
    tabla(g, antes, 0, 0, a, .1, ALTO, PAPEL, r=.001, pasos=1, veta=2)
    if z_a > 0:
        tabla(g, a, 0, 0, b, .1, z_a, PAPEL, r=.001, pasos=1, veta=2)
    tabla(g, a, 0, z_b, b, .1, ALTO, PAPEL, r=.001, pasos=1, veta=2)
    antes = b
tabla(g, antes, 0, 0, x1, .1, ALTO, PAPEL, r=.001, pasos=1, veta=2)
for x in (-6.4, -3.2, 0.0, 3.2, 6.0):
    for y in (-1.5, -4.6):
        tabla(g, x - .34, y - .09, ALTO - .014, x + .34, y + .09, ALTO - .002, TUBO_R, r=.001, pasos=1)
g.objeto('muestra_sala', sala)
print('RAROS listos', {c.name: sum(len(p.vertices) - 2 for o in c.objects for p in o.data.polygons)
                       for c in escena.collection.children})

if 'exportar' in sys.argv:
    exec(compile((AQUI / 'exportar_raros.py').read_text(encoding='utf-8'), 'exportar_raros.py', 'exec'))
    sys.exit(0)

if bpy.app.background:
    for nombre, ((x, y), (dx, dy, z), mira) in SITIO.items():
        c = bpy.data.cameras.new(nombre)
        c.sensor_fit, c.angle_y = 'VERTICAL', math.radians(55)
        o = bpy.data.objects.new(nombre, c)
        o.location = (x + dx, y + dy, z)
        o.rotation_euler = (Vector((x, y, mira)) - o.location).to_track_quat('-Z', 'Y').to_euler()
        sala.objects.link(o)
    escena.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    escena.cycles.device = 'GPU'
    escena.cycles.samples = 96
    escena.cycles.use_denoising = True
    escena.render.resolution_x, escena.render.resolution_y = 1280, 720
    escena.render.use_persistent_data = True
    escena.view_settings.view_transform = 'Standard'
    escena.view_settings.exposure = .8
    solo = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(SITIO)
    for nombre in solo:
        escena.camera = sala.objects[nombre]
        escena.render.filepath = str(AQUI / 'Vistas' / f'{nombre}.png')
        bpy.ops.render.render(write_still=True)
        print('VISTA', nombre, flush=True)
