"""Muebles hechos a medida para las habitaciones de El Atrio. Crea la escena BG_Muebles y guarda Muebles.blend.

En el Blender abierto se ejecuta tal cual (no toca las otras escenas); sin ventana:
    blender -b --factory-startup --python-exit-code 1 -P muebles.py

Cada colección es un mueble en su propio origen: apoyado en z = 0, con el frente hacia -Y (las camas tienen la
cabecera en +Y). salas.py las carga y las coloca.
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

AQUI = Path(__file__).resolve().parent
FOTOS = AQUI.parent / 'Recursos' / 'PolyHaven' / 'Texturas'
PROPIAS = AQUI / 'Texturas'
ARISTA = .11                                    # la luz del juego va en los vértices: nada más largo que esto
azar = random.Random(7)

# ------------------------------------------------------------ escena propia
escena = bpy.data.scenes.get('BG_Muebles') or bpy.data.scenes.new('BG_Muebles')
if bpy.context.window:
    bpy.context.window.scene = escena
for o in list(escena.collection.all_objects):
    bpy.data.objects.remove(o)
for c in list(escena.collection.children):
    bpy.data.collections.remove(c)
for bloque in (bpy.data.meshes, bpy.data.materials):
    for d in list(bloque):
        if d.users == 0 or d.name.startswith('V_Mio_'):
            bloque.remove(d)


# ------------------------------------------------------------ materiales (la misma forma que lee el exportador)
def material(nombre, imagen=None, escala=1.0, color=(1, 1, 1), rugoso=.6, ruta=FOTOS, relieve=None, metal=0.0):
    m = bpy.data.materials.new('V_Mio_' + nombre)
    m.use_nodes = True
    n, une = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    salida = n.new('ShaderNodeOutputMaterial')
    b = n.new('ShaderNodeBsdfPrincipled')
    une(b.outputs['BSDF'], salida.inputs['Surface'])
    b.inputs['Roughness'].default_value = rugoso
    b.inputs['Metallic'].default_value = metal
    b.inputs['Base Color'].default_value = (*color, 1)
    if imagen:
        uv = n.new('ShaderNodeUVMap')
        por = n.new('ShaderNodeVectorMath')
        por.operation = 'SCALE'
        por.inputs['Scale'].default_value = escala
        une(uv.outputs['UV'], por.inputs[0])

        def foto(archivo, datos=False):
            tx = n.new('ShaderNodeTexImage')
            tx.image = bpy.data.images.load(str(ruta / archivo), check_existing=True)
            if datos:
                tx.image.colorspace_settings.name = 'Non-Color'
            une(por.outputs[0], tx.inputs['Vector'])
            return tx.outputs['Color']

        tinte = n.new('ShaderNodeVectorMath')
        tinte.operation = 'MULTIPLY'
        tinte.inputs[1].default_value = color
        une(foto(imagen), tinte.inputs[0])
        une(tinte.outputs[0], b.inputs['Base Color'])
        if relieve:
            nm = n.new('ShaderNodeNormalMap')
            nm.inputs['Strength'].default_value = .6
            une(foto(relieve, True), nm.inputs['Color'])
            une(nm.outputs[0], b.inputs['Normal'])
    return m


NOGAL = material('Nogal', 'fine_grained_wood_diff.jpg', 1.1, (1.05, .82, .68), .38, relieve='fine_grained_wood_nor.jpg')
ROBLE = material('Roble', 'oak_veneer_01_diff.jpg', 1.0, (.62, .46, .32), .4, relieve='oak_veneer_01_nor.jpg')
LINO = material('Lino', 'poly_wool_herringbone_diff.jpg', 3.2, (2.0, 1.86, 1.62), .9,
                relieve='poly_wool_herringbone_nor.jpg')
FUNDA = material('Funda', 'ribbed_corduroy_diff.jpg', 2.5, (1.35, 1.22, .95), .9, relieve='ribbed_corduroy_nor.jpg')
MANTA_ROJA = material('MantaRoja', 'poly_wool_herringbone_diff.jpg', 1.7, (.82, .17, .1), .95,
                      relieve='poly_wool_herringbone_nor.jpg')
MANTA_GRIS = material('MantaGris', 'poly_wool_herringbone_diff.jpg', 2.0, (.52, .6, .44), .95,
                      relieve='poly_wool_herringbone_nor.jpg')
LATON = material('LatonViejo', color=(.3, .19, .06), rugoso=.32, metal=1.0)
SOMBRA = material('Hueco', color=(.012, .007, .004), rugoso=.9)
FLECO = material('Fleco', color=(.42, .34, .22), rugoso=.95)


# ------------------------------------------------------------ piezas
class Grupo:
    """Acumula trozos y al final hace un solo objeto (una sola caja de colisión en el juego)."""

    def __init__(self):
        self.v, self.f, self.uv, self.m, self.mats = [], [], [], [], []

    def pon(self, verts, caras, uvs, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        k, base = self.mats.index(mat), len(self.v)
        self.v += [tuple(p) for p in verts]
        for cara, uv in zip(caras, uvs):
            self.f.append([base + i for i in cara])
            self.uv += [tuple(q) for q in uv]
            self.m.append(k)

    def une(self, otro, matriz):
        i = 0
        for cara, k in zip(otro.f, otro.m):
            self.pon([matriz @ Vector(otro.v[v]) for v in cara], [list(range(len(cara)))],
                     [otro.uv[i:i + len(cara)]], otro.mats[k])
            i += len(cara)

    def objeto(self, nombre, col, angulo=42):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.m)
        capa = me.uv_layers.new(name='UVMap')
        capa.data.foreach_set('uv', [c for q in self.uv for c in q])
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(angulo))
        o = bpy.data.objects.new(nombre, me)
        col.objects.link(o)
        return o


def uv_caja(p, n, veta):
    """Proyección por la cara dominante, en metros. La veta (eje 0-2) va en V, como en las fotos de madera."""
    fuera = max(range(3), key=lambda i: abs(n[i]))
    a, b = [i for i in range(3) if i != fuera]
    if veta == a:
        a, b = b, a
    return (p[a], p[b])


def de_bmesh(g, bm, mat, veta=None):
    bm.normal_update()
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    caras = [[v.index for v in f.verts] for f in bm.faces]
    uvs = [[uv_caja(v.co, f.normal, veta) for v in f.verts] for f in bm.faces]
    g.pon(verts, caras, uvs, mat)


def parte_largas(bm, arista=None):
    arista = arista or ARISTA
    for _ in range(8):
        largas = [e for e in bm.edges if e.calc_length() > arista]
        if not largas:
            break
        bmesh.ops.subdivide_edges(bm, edges=largas, cuts=1, use_grid_fill=True)


def tabla(g, x0, y0, z0, x1, y1, z1, mat, r=.006, pasos=2, veta=None, giro=0.0, deforma=None):
    """Caja de cantos redondeados, con malla suficiente para la luz."""
    d = (x1 - x0, y1 - y0, z1 - z0)
    if veta is None:
        veta = max(range(3), key=lambda i: d[i])
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=d, verts=bm.verts)
    r = min(r, min(d) * .45)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=pasos, profile=.5, affect='EDGES',
                    clamp_overlap=True)
    parte_largas(bm)
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    giro_m = Matrix.Rotation(giro, 3, 'Z')
    for v in bm.verts:
        p = giro_m @ v.co + c
        v.co = deforma(p) if deforma else p
    de_bmesh(g, bm, mat, veta)
    bm.free()


def torno(g, cx, cy, perfil, mat, lados=20):
    """Pieza torneada: perfil = [(radio, z), ...] de abajo arriba."""
    verts, caras, uvs = [], [], []
    for r, z in perfil:
        for i in range(lados):
            a = math.tau * i / lados
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    for j in range(len(perfil) - 1):
        for i in range(lados):
            k = (i + 1) % lados
            caras.append([j * lados + i, j * lados + k, (j + 1) * lados + k, (j + 1) * lados + i])
            u0, u1 = i / lados * .3, (i + 1) / lados * .3
            uvs.append([(u0, perfil[j][1]), (u1, perfil[j][1]), (u1, perfil[j + 1][1]), (u0, perfil[j + 1][1])])
    for j, orden in ((0, range(lados - 1, -1, -1)), (len(perfil) - 1, range(lados))):
        if perfil[j][0] > 1e-4:
            cara = [j * lados + i for i in orden]
            caras.append(cara)
            uvs.append([(verts[i][0], verts[i][1]) for i in cara])
    g.pon(verts, caras, uvs, mat)


def tubo(g, puntos, radio, mat, lados=8, cerrado=False, tapas=True):
    pts = [Vector(p) for p in puntos]
    n = len(pts)
    verts, caras, uvs, largo = [], [], [], [0.0]
    normal = None
    for i, p in enumerate(pts):
        antes = pts[i - 1] if (i or cerrado) else p
        luego = pts[(i + 1) % n] if (i < n - 1 or cerrado) else p
        t = (luego - antes).normalized()
        if normal is None:
            normal = t.orthogonal().normalized()
        normal = (normal - t * normal.dot(t)).normalized()
        otro = t.cross(normal)
        for k in range(lados):
            a = math.tau * k / lados
            verts.append(p + (normal * math.cos(a) + otro * math.sin(a)) * radio)
        if i:
            largo.append(largo[-1] + (p - pts[i - 1]).length)
    for i in range(n if cerrado else n - 1):
        j = (i + 1) % n
        for k in range(lados):
            m = (k + 1) % lados
            caras.append([i * lados + k, i * lados + m, j * lados + m, j * lados + k])
            v0, v1 = largo[i], largo[j] if j else largo[i] + (pts[0] - pts[i]).length
            uvs.append([(k / lados * .05, v0), ((k + 1) / lados * .05, v0),
                        ((k + 1) / lados * .05, v1), (k / lados * .05, v1)])
    if tapas and not cerrado:
        for cara in ([k for k in range(lados - 1, -1, -1)], [(n - 1) * lados + k for k in range(lados)]):
            caras.append(cara)
            uvs.append([(0, 0)] * lados)
    g.pon(verts, caras, uvs, mat)


def rectangulo(x0, y0, x1, y1, r, z, paso=.06):
    """Contorno redondeado, para vivos y ribetes."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(6):
            a = math.radians(a0 + i * 18)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    fino = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        n = max(1, int(math.dist(p, q) / paso))
        fino += [tuple(a + (b - a) * k / n for a, b in zip(p, q)) for k in range(n)]
    return fino


def coleccion(nombre):
    c = bpy.data.collections.new(nombre)
    escena.collection.children.link(c)
    return c


# ------------------------------------------------------------ ropa de cama
def colchon(g, x0, y0, x1, y1, z0, z1, mat, vivo, hundido=.025):
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2

    def pesa(p):
        arriba = max(0.0, (p.z - z0) / (z1 - z0))
        centro = max(0.0, 1 - ((p.x - cx) / rx) ** 2) * max(0.0, 1 - ((p.y - cy) / ry) ** 2)
        return Vector((p.x, p.y, p.z - hundido * arriba * centro + noise.noise(p * 7) * .004 * arriba))

    tabla(g, x0, y0, z0, x1, y1, z1, mat, r=.05, pasos=4, deforma=pesa)
    for z in (z0 + .028, z1 - .028):
        tubo(g, rectangulo(x0, y0, x1, y1, .05, z), .0065, vivo, lados=6, cerrado=True)


def almohada(g, cx, cy, z, ancho, largo, alto, mat, giro=0.0, semilla=0.0):
    nu, nv = 36, 24
    verts, indice, caras, uvs = [], {}, [], []
    gira = Matrix.Rotation(giro, 3, 'Z')

    def punto(i, j, lado):
        u, v = i / nu * 2 - 1, j / nv * 2 - 1
        borde = i in (0, nu) or j in (0, nv)
        clave = (i, j, 0 if borde else lado)
        if clave not in indice:
            x = u * ancho / 2 * (1 - .07 * (1 - v * v))     # los lados se meten y quedan las puntas
            y = v * largo / 2 * (1 - .1 * (1 - u * u))
            gordo = max(0, 1 - abs(u) ** 2.6) ** .55 * max(0, 1 - abs(v) ** 2.6) ** .55
            arruga = noise.noise(Vector((u * 2.3 + semilla, v * 2.9, lado * 3))) * .016
            arruga += noise.noise(Vector((u * 6 + semilla, v * 7, lado * 5))) * .006
            hondo = .022 * math.exp(-((u * 1.6) ** 2 + (v * 1.8) ** 2))       # donde se apoyó la cabeza
            h = gordo * (alto * (.66 if lado > 0 else .34)) + (arruga - hondo * (lado > 0)) * min(1, gordo * 2)
            p = gira @ Vector((x, y, 0))
            indice[clave] = len(verts)
            verts.append(Vector((cx + p.x, cy + p.y, z + alto * .34 + h * lado)))
        return indice[clave]

    for lado in (1, -1):
        for j in range(nv):
            for i in range(nu):
                cara = [punto(i, j, lado), punto(i + 1, j, lado), punto(i + 1, j + 1, lado), punto(i, j + 1, lado)]
                if lado < 0:
                    cara.reverse()
                caras.append(cara)
                uvs.append([(verts[k].x, verts[k].y) for k in cara])
    g.pon(verts, caras, uvs, mat)
    costura = [verts[punto(i, 0, 1)] for i in range(nu)] + [verts[punto(nu, j, 1)] for j in range(nv)]
    costura += [verts[punto(i, nv, 1)] for i in range(nu, 0, -1)] + [verts[punto(0, j, 1)] for j in range(nv, 0, -1)]
    tubo(g, costura, .0045, mat, lados=5, cerrado=True)


def caer_tela(x0, x1, y0, y1, z, obstaculos, fotogramas=55):
    """Deja caer una tela de verdad sobre los obstáculos (grupos) y devuelve la rejilla de puntos."""
    nx, ny = 56, 60
    pts = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny,
            z + noise.noise(Vector((i * .23, j * .19, 1.0))) * .025) for j in range(ny + 1) for i in range(nx + 1)]
    caras = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i]
             for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new('tela')
    me.from_pydata(pts, [], caras)
    tela = bpy.data.objects.new('tela', me)
    escena.collection.objects.link(tela)
    topes = []
    for k, g in enumerate(obstaculos):
        o = g.objeto(f'tope{k}', escena.collection)
        o.modifiers.new('choque', 'COLLISION')
        o.collision.thickness_outer = .006
        o.collision.cloth_friction = 25
        topes.append(o)
    mod = tela.modifiers.new('tela', 'CLOTH')
    a = mod.settings
    a.quality, a.mass, a.air_damping = 9, .35, 2.0
    a.tension_stiffness = a.compression_stiffness = 18
    a.shear_stiffness, a.bending_stiffness = 6, .25
    mod.collision_settings.distance_min = .007
    mod.collision_settings.collision_quality = 4
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, fotogramas
    for f in range(1, fotogramas + 1):
        escena.frame_set(f)
    dep = bpy.context.evaluated_depsgraph_get()
    fin = tela.evaluated_get(dep).to_mesh()
    malla = [[fin.vertices[j * (nx + 1) + i].co.copy() for i in range(nx + 1)] for j in range(ny + 1)]
    for o in [tela] + topes:
        bpy.data.objects.remove(o)
    escena.frame_set(1)
    return malla


def lamina(g, malla, mat, grosor=.016):
    """Convierte una rejilla de puntos en una tela con grosor y cantos."""
    ny, nx = len(malla) - 1, len(malla[0]) - 1
    normales = []
    for j in range(ny + 1):
        fila = []
        for i in range(nx + 1):
            a = malla[j][min(i + 1, nx)] - malla[j][max(i - 1, 0)]
            b = malla[min(j + 1, ny)][i] - malla[max(j - 1, 0)][i]
            fila.append(a.cross(b).normalized())
        normales.append(fila)
    paso = nx + 1
    total = paso * (ny + 1)
    verts = [malla[j][i] + normales[j][i] * grosor for j in range(ny + 1) for i in range(nx + 1)]
    verts += [malla[j][i].copy() for j in range(ny + 1) for i in range(nx + 1)]
    plano = [(i / nx * 1.4, j / ny * 1.5) for j in range(ny + 1) for i in range(nx + 1)]
    caras, uvs = [], []

    def cara(idx):
        caras.append(idx)
        uvs.append([plano[k % total] for k in idx])

    for j in range(ny):
        for i in range(nx):
            a, b, c, d = j * paso + i, j * paso + i + 1, (j + 1) * paso + i + 1, (j + 1) * paso + i
            cara([a, b, c, d])
            cara([d + total, c + total, b + total, a + total])
    canto = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)]
    canto += [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    for k, (i, j) in enumerate(canto):
        ii, jj = canto[(k + 1) % len(canto)]
        a, b = j * paso + i, jj * paso + ii
        cara([b, a, a + total, b + total])
    g.pon(verts, caras, uvs, mat)


# ------------------------------------------------------------ 1. cama de dormitorio
def cama_dormitorio():
    col = coleccion('mio_cama')
    cabecera, pie, cuerpo = Grupo(), Grupo(), Grupo()

    def poste(g, x, y, alto):
        torno(g, x, y, [(.022, 0), (.03, .012), (.024, .03), (.036, .11), (.03, .14), (.038, .155)], NOGAL)
        tabla(g, x - .038, y - .038, .15, x + .038, y + .038, alto, NOGAL, r=.007, veta=2)
        torno(g, x, y, [(.034, alto - .002), (.042, alto + .012), (.042, alto + .024), (.022, alto + .034),
                        (.018, alto + .048), (.031, alto + .066), (.033, alto + .082), (.024, alto + .1),
                        (.01, alto + .11), (0, alto + .113)], NOGAL)

    def frente(g, y, alto, arco, paneles):
        for x in (-.537, .537):
            poste(g, x, y, alto)
        tabla(g, -.5, y - .018, .25, .5, y + .018, .37, NOGAL, veta=0)        # travesaño bajo
        z_alto = alto - .16
        tabla(g, -.5, y - .018, z_alto, .5, y + .018, z_alto + .09, NOGAL, veta=0)
        ancho = 1.0 / paneles
        for k in range(paneles + 1):                                          # montantes
            x = -.5 + k * ancho
            tabla(g, max(-.5, x - .032), y - .017, .365, min(.5, x + .032), y + .017, z_alto + .004, NOGAL, veta=2)
        for k in range(paneles):
            a, b = -.5 + k * ancho + .032, -.5 + (k + 1) * ancho - .032
            tabla(g, a - .006, y - .006, .365, b + .006, y + .006, z_alto + .004, ROBLE, r=.002, veta=2)
            tabla(g, a + .028, y - .014, .4, b - .028, y + .014, z_alto - .035, NOGAL, r=.011, veta=2)
        # remate en arco: una tabla alta por tramos y un junquillo torneado encima
        n = 30

        def cima(x):
            return z_alto + .09 + arco * max(0.0, 1 - (x / .5) ** 2)

        verts, caras, uvs, m = [], [], [], 3
        for yy in (y - .015, y + .015):
            for k in range(n + 1):
                x = -.5 + k / n
                verts += [(x, yy, z_alto + .085 + (cima(x) - z_alto - .085) * j / m) for j in range(m + 1)]
        capa = (n + 1) * (m + 1)
        for k in range(n):
            for j in range(m):
                i = k * (m + 1) + j
                caras.append([i, i + m + 1, i + m + 2, i + 1])
                caras.append([capa + i, capa + i + 1, capa + i + m + 2, capa + i + m + 1])
            i = k * (m + 1) + m
            caras.append([i, i + m + 1, capa + i + m + 1, capa + i])
        for i in caras:
            uvs.append([(verts[v][2], verts[v][0]) for v in i])
        g.pon(verts, caras, uvs, NOGAL)
        tubo(g, [(-.5 + i / 48, y, cima(-.5 + i / 48) + .006) for i in range(49)], .019, NOGAL, lados=10)

    frente(cabecera, 1.04, 1.06, .13, 3)
    frente(pie, -1.04, .66, .04, 3)
    for x0, x1 in ((-.56, -.528), (.528, .56)):                               # largueros
        tabla(cuerpo, x0, -1.005, .23, x1, 1.005, .39, NOGAL, veta=1)
        tubo(cuerpo, [((x0 + x1) / 2, -1.0 + i * .1, .392) for i in range(21)], .011, NOGAL)
    for y in (-.8, -.4, 0, .4, .8):
        tabla(cuerpo, -.528, y - .05, .3, .528, y + .05, .325, ROBLE, r=.003, veta=0)

    tabla(cuerpo, -.515, -1.0, .325, .515, .995, .37, ROBLE, r=.004)
    colchon(cuerpo, -.515, -.99, .515, .99, .37, .57, LINO, LINO, hundido=.02)
    tope = Grupo()
    colchon(tope, -.515, -.99, .515, .99, .37, .57, LINO, LINO, hundido=.02)
    manta = caer_tela(-.72, .72, -.975, .46, .605, [tope])
    for j, fila in enumerate(manta):                                          # arrugas y pliegues
        for i, p in enumerate(fila):
            r = noise.noise(Vector((p.x * 4.2, p.y * 4.2, p.z * 4.2))) * .008
            r += noise.noise(Vector(((p.x * .6 + p.y) * 9, (p.x - p.y * .4) * 2.2, 0))) * .007
            r += noise.noise(p * 17) * .0022
            if abs(p.x) < .5:
                p.z += r + .004
            else:
                p.x += math.copysign(r * 1.4 + .004, p.x)
    lamina(cuerpo, manta, MANTA_ROJA, .017)
    # la sábana doblada sobre el borde de la manta: se calca de la propia caída
    ny = len(manta) - 1
    vuelta = [[p + Vector((0, 0, .0235 if abs(p.x) < .5 else .0)) + Vector((p.x, 0, 0)).normalized() *
               (0 if abs(p.x) < .5 else .022) for p in manta[j]] for j in range(ny - 11, ny + 1)]
    lamina(cuerpo, vuelta, LINO, .009)
    tubo(cuerpo, [p + Vector((0, -.004, .006)) for p in vuelta[0]], .007, LINO, lados=6)
    almohada(cuerpo, -.02, .73, .555, .72, .42, .15, LINO, giro=math.radians(3), semilla=2.0)

    cabecera.objeto('mio_cama_cabecera', col)
    pie.objeto('mio_cama_pie', col)
    cuerpo.objeto('mio_cama_cuerpo', col)


# ------------------------------------------------------------ 2. ropa de la cama de hierro (enfermería)
def ropa_hospital(nombre, semilla, revuelta):
    col = coleccion(nombre)
    g = Grupo()
    z = .485                                                                  # los muelles del bastidor
    colchon(g, -.405, -.93, .405, .93, z, z + .13, FUNDA, FUNDA, hundido=.035)
    top = z + .13
    almohada(g, .02 * semilla, .68, top - .03, .6, .38, .13, LINO, giro=math.radians(-6 * semilla), semilla=semilla)
    if revuelta:
        tope = Grupo()
        colchon(tope, -.405, -.93, .405, .93, z, top, FUNDA, FUNDA, hundido=.035)
        tela = caer_tela(-.62, .5, -.9, .02, top + .05, [tope])
        lamina(g, tela, MANTA_GRIS, .014)
    else:                                                                     # doblada a los pies
        for k, (dx, dy) in enumerate(((0, 0), (.012, .008), (-.006, -.012))):
            zz = top - .028 + k * .034

            def ondula(p, k=k):
                return p + Vector((0, 0, noise.noise(p * 9 + Vector((k * 3, 0, 0))) * .006
                                   - .02 * (p.x / .4) ** 4))

            tabla(g, -.4 + dx, -.86 + dy, zz, .4 + dx, -.45 + dy, zz + .036, MANTA_GRIS, r=.017, pasos=4,
                  deforma=ondula)
    g.objeto(nombre + '_ropa', col)


# ------------------------------------------------------------ 3. mesas bajas
def mesa_baja(nombre, ancho, fondo, alto):
    col = coleccion(nombre)
    g = Grupo()
    a, f = ancho / 2, fondo / 2
    b = .085                                                                  # marco del tablero
    for x0, y0, x1, y1, veta in ((-a, -f, a, -f + b, 0), (-a, f - b, a, f, 0),
                                 (-a, -f + b, -a + b, f - b, 1), (a - b, -f + b, a, f - b, 1)):
        tabla(g, x0, y0, alto - .034, x1, y1, alto, NOGAL, r=.008, veta=veta)
    tabla(g, -a + b - .001, -f + b - .001, alto - .03, a - b + .001, f - b + .001, alto - .0035, ROBLE, r=.002, veta=0)
    for sy in (-1, 1):                                                        # faldones
        y = sy * (f - .055)
        tabla(g, -a + .07, y - .01, alto - .1, a - .07, y + .01, alto - .033, NOGAL, veta=0)
        tubo(g, [(-a + .09 + i * (ancho - .18) / 20, y + sy * .011, alto - .088) for i in range(21)], .004, NOGAL)
    for sx in (-1, 1):
        x = sx * (a - .055)
        tabla(g, x - .01, -f + .07, alto - .1, x + .01, f - .07, alto - .033, NOGAL, veta=1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (a - .06), sy * (f - .06)

            def afila(p, x=x, y=y):
                k = .56 + .44 * min(1.0, p.z / (alto - .11))
                return Vector((x + (p.x - x) * k, y + (p.y - y) * k, p.z))

            tabla(g, x - .028, y - .028, 0, x + .028, y + .028, alto - .033, NOGAL, r=.006, veta=2, deforma=afila)
            torno(g, x, y, [(.0135, 0), (.018, .004), (.018, .022), (.0135, .026)], LATON, lados=12)
    zb = alto * .3
    for sx in (-1, 1):
        x = sx * (a - .06)
        tabla(g, x - .013, -f + .07, zb - .016, x + .013, f - .07, zb + .016, NOGAL, veta=1)
    n = 5
    for k in range(n):
        y = -f + .085 + k * (fondo - .17) / (n - 1)
        tabla(g, -a + .07, y - .024, zb, a - .07, y + .024, zb + .014, ROBLE, r=.004, veta=0)
    g.objeto(nombre + '_mesa', col)


# ------------------------------------------------------------ 4. mueble de la tele
def mueble_tv():
    col = coleccion('mio_mueble_tv')
    g = Grupo()
    a, f, alto = .5, .24, .46
    tabla(g, -a + .04, -f + .05, 0, a - .04, f - .02, .06, NOGAL, veta=0)      # zócalo retranqueado
    tabla(g, -a, -f + .012, .055, -a + .022, f, alto - .03, NOGAL, veta=2)
    tabla(g, a - .022, -f + .012, .055, a, f, alto - .03, NOGAL, veta=2)
    tabla(g, -a, -f + .012, .055, a, f, .08, NOGAL, veta=0)
    tabla(g, -a + .02, f - .012, .075, a - .02, f, alto - .03, NOGAL, veta=0)
    tabla(g, -a + .02, -f + .03, .08, a - .02, -f + .034, alto - .032, SOMBRA, r=.001, pasos=1)
    tabla(g, -a - .018, -f - .008, alto - .032, a + .018, f + .006, alto, NOGAL, r=.009, pasos=3, veta=0)
    for sx in (-1, 1):                                                         # dos puertas de cuarterón
        x0, x1 = sorted((sx * .003, sx * (a - .026)))
        z0, z1, m = .085, alto - .037, .055
        y0, y1 = -f - .006, -f + .014
        for c in ((x0, z0, x1, z0 + m, 0), (x0, z1 - m, x1, z1, 0), (x0, z0 + m, x0 + m, z1 - m, 2),
                  (x1 - m, z0 + m, x1, z1 - m, 2)):
            tabla(g, c[0], y0, c[1], c[2], y1, c[3], NOGAL, r=.004, veta=c[4])
        tabla(g, x0 + m - .004, y0 + .009, z0 + m - .004, x1 - m + .004, y1 - .004, z1 - m + .004, ROBLE, r=.002, veta=2)
        tabla(g, x0 + m + .022, y0 + .004, z0 + m + .022, x1 - m - .022, y0 + .016, z1 - m - .022, ROBLE, r=.009, veta=2)
        xp, zp = sx * .03, (z0 + z1) / 2
        pomo = Grupo()
        torno(pomo, 0, 0, [(.009, 0), (.006, .008), (.0065, .013), (.0145, .02), (.0155, .026), (.008, .032),
                           (0, .033)], LATON, lados=16)
        g.une(pomo, Matrix.Translation((xp, y0, zp)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
    g.objeto('mio_mueble_tv_cuerpo', col)


# ------------------------------------------------------------ 5. alfombras
def dibujo(nombre, fondo, orla, crema, ocre, semilla):
    """Alfombra tejida: orlas con rombos, campo con celosía y medallón. Se guarda como PNG."""
    PROPIAS.mkdir(exist_ok=True)
    W, H = 1024, 1280
    ancho, largo = 2.3, 2.8
    rng = np.random.default_rng(semilla)
    x = (np.arange(W) + .5) / W * ancho
    y = (np.arange(H) + .5) / H * largo
    X, Y = np.meshgrid(x, y)
    borde = np.minimum(np.minimum(X, ancho - X), np.minimum(Y, largo - Y))
    a_lo_largo = np.where(np.minimum(X, ancho - X) < np.minimum(Y, largo - Y), Y, X)
    img = np.empty((H, W, 3))
    img[:] = fondo

    def pinta(mascara, color):
        img[mascara] = color

    def diente(v, paso):
        return np.abs((v / paso) % 1 - .5) * 2

    # campo: celosía de rombos pequeños
    d = diente(X, .17) + diente(Y, .17)
    pinta(np.abs(d - 1) < .07, np.array(fondo) * .62)
    pinta(d < .24, ocre)
    pinta(d < .1, crema)
    # medallón central
    dx, dy = np.abs(X - ancho / 2), np.abs(Y - largo / 2)
    rombo = dx / .52 + dy / .72
    picos = rombo + .07 * diente(np.arctan2(dy, dx), .2)
    for limite, color in ((1.06, crema), (1.0, orla), (.86, ocre), (.8, fondo), (.62, crema), (.57, orla)):
        pinta(picos < limite, color)
    flor = np.hypot(dx / .2, dy / .26) * (1 + .22 * np.cos(8 * np.arctan2(dy, dx)))
    pinta(flor < 1.0, crema)
    pinta(flor < .72, fondo)
    pinta(flor < .34, ocre)
    # esquinas del campo
    ex, ey = np.minimum(X - .34, ancho - .34 - X), np.minimum(Y - .34, largo - .34 - Y)
    esquina = ex + ey * .8
    pinta((esquina < .34) & (ex > 0) & (ey > 0), orla)
    pinta((np.abs(esquina - .27) < .012) & (ex > 0) & (ey > 0), crema)
    # orlas
    pinta(borde < .34, orla)
    for a, b, color in ((.0, .035, fondo), (.035, .055, crema), (.075, .09, ocre), (.265, .28, ocre),
                        (.3, .32, crema), (.32, .34, fondo)):
        pinta((borde >= a) & (borde < b), color)
    centro = np.abs(borde - .178) / .075
    rombos = diente(a_lo_largo, .19) * 1.0 + centro
    pinta((rombos < .95) & (borde > .09) & (borde < .265), fondo)
    pinta((rombos < .62) & (borde > .09) & (borde < .265), crema)
    pinta((rombos < .34) & (borde > .09) & (borde < .265), ocre)
    # lana: hilo a hilo, pasadas de la trama y desgaste donde se pisa
    hilos = rng.normal(0, .075, (H // 2, W // 2)).repeat(2, 0).repeat(2, 1)
    trama = rng.normal(0, .05, (H // 3 + 1, 1)).repeat(3, 0)[:H]
    nudo = (np.indices((H, W)).sum(0) % 4 < 2) * .05 - .025
    grande = rng.random((11, 9))
    gy, gx = np.linspace(0, 9.999, H), np.linspace(0, 7.999, W)
    iy, ix = gy.astype(int), gx.astype(int)
    fy, fx = (gy - iy)[:, None], (gx - ix)[None, :]
    mancha = (grande[iy][:, ix] * (1 - fy) * (1 - fx) + grande[iy + 1][:, ix] * fy * (1 - fx)
              + grande[iy][:, ix + 1] * (1 - fy) * fx + grande[iy + 1][:, ix + 1] * fy * fx)
    pisado = np.exp(-(((X - ancho * .55) / .55) ** 2 + ((Y - largo * .42) / .8) ** 2))[..., None]
    img = img * (1 + hilos + trama + nudo + (mancha - .5) * .28)[..., None]
    img = img + (img.mean(2, keepdims=True) * 1.25 + .03 - img) * pisado * .34
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = np.clip(img, 0, 1)
    vieja = bpy.data.images.get(nombre + '.png')
    if vieja:
        bpy.data.images.remove(vieja)
    im = bpy.data.images.new(nombre + '.png', W, H, alpha=True)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = str(PROPIAS / f'{nombre}.png')
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def alfombra(nombre, ancho, largo, mat, semilla):
    col = coleccion(nombre)
    g = Grupo()
    nx, ny = int(ancho / .08), int(largo / .08)
    verts, caras, uvs = [], [], []

    def alza(x, y):
        esquina = math.exp(-(((x - ancho / 2) / .22) ** 2 + ((y + largo / 2) / .18) ** 2))
        return .011 + noise.noise(Vector((x * 3.1 + semilla, y * 2.7, 0))) * .0022 + esquina * .022

    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -ancho / 2 + ancho * i / nx, -largo / 2 + largo * j / ny
            verts.append((x, y, max(.004, alza(x, y))))
    for j in range(ny):
        for i in range(nx):
            c = [j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i]
            caras.append(c)
            uvs.append([((verts[k][0] / ancho) + .5, (verts[k][1] / largo) + .5) for k in c])
    g.pon(verts, caras, uvs, mat)
    for sx in (-1, 1):                                                        # ribetes laterales
        tubo(g, [(sx * ancho / 2, -largo / 2 + largo * j / ny, alza(sx * ancho / 2, -largo / 2 + largo * j / ny) - .004)
                 for j in range(ny + 1)], .0075, FLECO, lados=6)
    for sy in (-1, 1):                                                        # flecos hilo a hilo
        x = -ancho / 2 + .008
        while x < ancho / 2:
            y0 = sy * largo / 2
            z0 = alza(x, y0)
            lar = .055 + azar.random() * .035
            curva = (azar.random() - .5) * .045
            tubo(g, [(x, y0, z0), (x + curva * .3, y0 + sy * .018, .006), (x + curva * .7, y0 + sy * lar * .6, .003),
                     (x + curva, y0 + sy * lar, .0025)], .0022, FLECO, lados=3, tapas=False)
            x += .011 + azar.random() * .004
    g.objeto(nombre + '_tejido', col, angulo=80)


dibujo('Alfombra_granate', (.36, .075, .055), (.075, .09, .16), (.66, .55, .37), (.56, .33, .1), 3)
dibujo('Alfombra_oliva', (.2, .22, .12), (.2, .09, .055), (.62, .54, .38), (.5, .36, .14), 11)
GRANATE = material('AlfombraGranate', 'Alfombra_granate.png', ruta=PROPIAS, rugoso=1)
OLIVA = material('AlfombraOliva', 'Alfombra_oliva.png', ruta=PROPIAS, rugoso=1)

cama_dormitorio()
ropa_hospital('mio_ropa_a', 1.0, False)
ropa_hospital('mio_ropa_b', -1.0, True)
mesa_baja('mio_mesa_salon', 1.1, .6, .42)
mesa_baja('mio_mesa_espera', .9, .55, .4)
mueble_tv()
alfombra('mio_alfombra_granate', 2.3, 2.8, GRANATE, 1)
alfombra('mio_alfombra_oliva', 2.3, 2.6, OLIVA, 2)

# En la escena se ven separados; Muebles.blend guarda cada uno en su origen.
sitio = 0.0
for col in escena.collection.children:
    pts = [Vector(c) for o in col.objects for c in o.bound_box]
    ancho = max(p.x for p in pts) - min(p.x for p in pts)
    col['ancho'] = ancho
    print(col.name, 'triángulos', sum(len(p.vertices) - 2 for o in col.objects for p in o.data.polygons),
          'medidas', [round(max(p[i] for p in pts) - min(p[i] for p in pts), 2) for i in range(3)])
bpy.data.libraries.write(str(AQUI / 'Muebles.blend'), {escena}, compress=True)
for col in escena.collection.children:
    sitio += col['ancho'] / 2
    for o in col.objects:
        o.location.x = sitio
    sitio += col['ancho'] / 2 + .5
print('MUEBLES listos')
