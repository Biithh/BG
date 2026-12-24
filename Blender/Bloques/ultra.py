"""Los objetos ultrarrealistas de Almacenes Lucero: fachada, rótulo, carros, carteles, suelo y techo del aparcamiento.

Se ejecuta dentro de Blender desde ultra_montar.py, con las mismas medidas y posiciones que tienda.py
(36 x 37 m; la plaza en y 0-13, la fachada en y = 13). Todo lo que crea va en colecciones «U_*».
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

U_AQUI = Path(__file__).resolve().parent
U_PH = U_AQUI.parent / 'Recursos' / 'PolyHaven'
U_TEX = U_PH / 'Ultra'
U_IMP = U_AQUI / 'Impresos'
GILL = bpy.data.fonts.load(r'C:\Windows\Fonts\GILB____.TTF', check_existing=True)


def col(nombre):
    """La colección «U_nombre» de la escena, vacía."""
    n = 'U_' + nombre
    c = bpy.data.collections.get(n)
    if c is None:
        c = bpy.data.collections.new(n)
    for o in list(c.objects):
        bpy.data.objects.remove(o)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


# ---------------------------------------------------------------- materiales
MAT = {}


def _nuevo(nombre):
    m = bpy.data.materials.get('U_' + nombre) or bpy.data.materials.new('U_' + nombre)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    sal = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], sal.inputs['Surface'])
    MAT[nombre] = m
    return m, nt.nodes.new, nt.links.new, b


def _imagen(n, ruta, dato=False):
    t = n('ShaderNodeTexImage')
    t.image = bpy.data.images.load(str(ruta), check_existing=True)
    if dato:
        t.image.colorspace_settings.name = 'Non-Color'
    return t


def _ruido(n, une, escala, detalle=6.0, estira=(1, 1, 1)):
    geo = n('ShaderNodeNewGeometry')
    mul = n('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = estira
    r = n('ShaderNodeTexNoise')
    r.inputs['Scale'].default_value = escala
    r.inputs['Detail'].default_value = detalle
    r.inputs['Roughness'].default_value = .65
    une(geo.outputs['Position'], mul.inputs[0])
    une(mul.outputs[0], r.inputs['Vector'])
    return r.outputs['Fac']


def _rango(n, une, fuente, de0, de1, a0, a1):
    r = n('ShaderNodeMapRange')
    for k, v in zip((1, 2, 3, 4), (de0, de1, a0, a1)):
        r.inputs[k].default_value = v
    une(fuente, r.inputs[0])
    return r.outputs[0]


def _mezcla(n, une, fac, a, b):
    m = n('ShaderNodeMix')
    m.data_type = 'RGBA'
    for k, v in ((6, a), (7, b)):
        if isinstance(v, (tuple, list)):
            m.inputs[k].default_value = (*v, 1)
        else:
            une(v, m.inputs[k])
    if isinstance(fac, float):
        m.inputs[0].default_value = fac
    else:
        une(fac, m.inputs[0])
    return m.outputs[2]


def _relieve(n, une, altura, fuerza, distancia, normal=None):
    b = n('ShaderNodeBump')
    b.inputs['Strength'].default_value = fuerza
    b.inputs['Distance'].default_value = distancia
    une(altura, b.inputs['Height'])
    if normal:
        une(normal, b.inputs['Normal'])
    return b.outputs['Normal']


def pbr(nombre, base, metros, tinte=(1, 1, 1), relieve=1.0, brillo=1.0, mugre=0.0, ruta=None):
    """Textura fotográfica con relieve y brillo. «metros» = lo que mide una repetición."""
    m, n, une, b = _nuevo(nombre)
    ruta = ruta or U_TEX
    uv, esc = n('ShaderNodeUVMap'), n('ShaderNodeVectorMath')
    esc.operation = 'SCALE'
    esc.inputs['Scale'].default_value = 1 / metros
    une(uv.outputs['UV'], esc.inputs[0])
    d, r, nor = _imagen(n, ruta / f'{base}_diff.jpg'), _imagen(n, ruta / f'{base}_rough.jpg', True), _imagen(n, ruta / f'{base}_nor.jpg', True)
    for t in (d, r, nor):
        une(esc.outputs[0], t.inputs['Vector'])
    tin = n('ShaderNodeVectorMath')
    tin.operation = 'MULTIPLY'
    tin.inputs[1].default_value = tinte
    une(d.outputs['Color'], tin.inputs[0])
    color = tin.outputs[0]
    if mugre:
        f = _rango(n, une, _ruido(n, une, .9, 8, (1, 1, .25)), .45, .75, 0, mugre)
        color = _mezcla(n, une, f, color, (.035, .022, .012))
    une(color, b.inputs['Base Color'])
    pr = n('ShaderNodeMath')
    pr.operation = 'MULTIPLY'
    pr.inputs[1].default_value = brillo
    une(r.outputs['Color'], pr.inputs[0])
    une(pr.outputs[0], b.inputs['Roughness'])
    nm = n('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = relieve
    une(nor.outputs['Color'], nm.inputs['Color'])
    une(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def liso(nombre, color, rugoso, metal=0.0, var=.12, mugre=.25, grano=0.0, escala=7.0, coat=0.0):
    """Pintura, metal o plástico con imperfecciones: brillo desigual, suciedad y grano."""
    m, n, une, b = _nuevo(nombre)
    r = _ruido(n, une, escala, 7)
    une(_rango(n, une, r, .3, .7, max(.02, rugoso - var), min(1, rugoso + var)), b.inputs['Roughness'])
    sucio = _rango(n, une, _ruido(n, une, 2.3, 9, (1, 1, .3)), .48, .72, 0, mugre)
    une(_mezcla(n, une, sucio, color, tuple(c * .35 + .012 for c in color)), b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = .08
    if grano:
        une(_relieve(n, une, _ruido(n, une, 260, 2), grano, .002), b.inputs['Normal'])
    return m


def emisor(nombre, color, fuerza, base=None):
    m, n, une, b = _nuevo(nombre)
    b.inputs['Base Color'].default_value = (*(base or tuple(c * .5 for c in color)), 1)
    b.inputs['Roughness'].default_value = .25
    b.inputs['Emission Color'].default_value = (*color, 1)
    b.inputs['Emission Strength'].default_value = fuerza
    return m


def impreso(nombre, archivo, rugoso=.42, luz=0.0):
    m, n, une, b = _nuevo(nombre)
    uv, t = n('ShaderNodeUVMap'), _imagen(n, U_IMP / archivo)
    une(uv.outputs['UV'], t.inputs['Vector'])
    une(t.outputs['Color'], b.inputs['Base Color'])
    une(t.outputs['Alpha'], b.inputs['Alpha'])
    une(_rango(n, une, _ruido(n, une, 3, 6), .3, .7, rugoso - .12, rugoso + .2), b.inputs['Roughness'])
    une(_relieve(n, une, _ruido(n, une, 8, 3), .25, .02), b.inputs['Normal'])
    if luz:
        une(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = luz
    return m


def vidrio_mat(nombre, reflejo=.09, turbio=.03):
    m = bpy.data.materials.get('U_' + nombre) or bpy.data.materials.new('U_' + nombre)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n, une = nt.nodes.new, nt.links.new
    sal, mix, pasa, bri = n('ShaderNodeOutputMaterial'), n('ShaderNodeMixShader'), n('ShaderNodeBsdfTransparent'), n('ShaderNodeBsdfGlossy')
    canto = n('ShaderNodeLayerWeight')
    canto.inputs['Blend'].default_value = .12
    une(_rango(n, une, canto.outputs['Fresnel'], 0, 1, reflejo * .5, 1), mix.inputs['Fac'])
    une(_rango(n, une, _ruido(n, une, 1.7, 8), .45, .75, turbio, turbio + .25), bri.inputs['Roughness'])
    une(pasa.outputs[0], mix.inputs[1])
    une(bri.outputs[0], mix.inputs[2])
    une(mix.outputs[0], sal.inputs['Surface'])
    MAT[nombre] = m
    return m


def materiales():
    pbr('ladrillo', 'red_brick_03', 1.55, (1.55, 1.2, .9), 1.5, 1.0, .25)
    pbr('yeso', 'painted_plaster_wall', 2.6, (.78, .66, .38), .8, 1.0, .45)
    pbr('asfalto', 'asphalt_02', 2.8, (.95, .82, .62), 1.6, .92, .35)
    pbr('piedra', 'concrete_floor_02', 1.4, (1.05, .92, .66), .7, 1.0, .5)
    pbr('bordillo', 'concrete_floor_02', 1.2, (.8, .7, .5), .8, 1.0, .45)
    pbr('oxido', 'rusty_metal_02', .9, (.5, .4, .3), 1.0, 1.0)
    pbr('roble', 'oak_veneer_01', .8, (.55, .42, .3), .6, .8, ruta=U_PH / 'Texturas')
    liso('cromo', (.66, .66, .64), .27, 1, .06, .2, 0, 14)
    liso('aluminio', (.36, .34, .30), .38, 1, .1, .35, .03, 9)
    liso('bronce', (.035, .026, .018), .34, .85, .12, .3, .03, 8)
    liso('goma', (.012, .011, .01), .72, 0, .1, .4, .25, 30)
    liso('pl_rojo', (.32, .012, .008), .3, 0, .14, .3, .08, 14, coat=.3)
    liso('pl_negro', (.015, .014, .013), .42, 0, .1, .3, .12, 18)
    liso('pl_blanco', (.62, .60, .52), .45, 0, .12, .35, .08, 12)
    liso('granate', (.055, .007, .006), .28, .35, .12, .5, .06, 4, coat=.5)
    liso('retorno', (.16, .012, .01), .32, .6, .1, .25, .02, 9, coat=.3)
    liso('pintura_amarilla', (.72, .46, .015), .55, 0, .15, .55, .2, 9)
    liso('pintura_blanca', (.55, .52, .42), .6, 0, .18, .7, .3, 11)
    liso('acero_blanco', (.6, .57, .46), .42, .2, .1, .3, .03, 9)
    liso('cinta_papel', (.55, .42, .2), .5, 0, .15, .4, .3, 40)
    liso('mancha', (.012, .009, .005), .16, 0, .1, .2, 0, 3)
    liso('coco', (.09, .048, .016), .95, 0, .05, .6, 1.0, 60)
    liso('junta', (.10, .075, .05), .95, 0, .03, .3, .6, 90)
    for i, c in enumerate(((.20, .048, .018), (.28, .072, .024), (.15, .036, .016))):
        liso(f'ladrillo_{i}', c, .82, 0, .1, .45, .8, 30)
    emisor('neon_rojo', (1, .055, .022), 9.0, (.6, .08, .05))
    emisor('neon_calido', (1, .56, .2), 6.0, (.8, .6, .4))
    emisor('acrilico', (1, .72, .38), 2.6)
    emisor('tubo', (1, .9, .66), 7.0)
    emisor('farol', (1, .66, .3), 7.0)
    emisor('apagado', (.6, .55, .4), .0, (.09, .085, .065))
    vidrio_mat('vidrio', .10, .02)
    vidrio_mat('globo', .25, .25)


# ---------------------------------------------------------------- geometría
def _uv_caja(me):
    """UV en metros según hacia dónde mira cada cara."""
    capa = me.uv_layers.new(name='UVMap').data
    for p in me.polygons:
        eje = max(range(3), key=lambda k: abs(p.normal[k]))
        a, b = ((1, 2), (0, 2), (0, 1))[eje]
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            capa[li].uv = (v[a], v[b])


def malla(nombre, V, F, m, c, uv=None, suave=False):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.materials.append(MAT[m])
    me.update()
    if uv is None:
        _uv_caja(me)
    else:
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', [k for f in uv for p in f for k in p])
    if suave:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new(nombre, me)
    c.objects.link(o)
    return o


def bisel(o, ancho, seg=3):
    if ancho > 0:
        o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
        b = o.modifiers.new('bisel', 'BEVEL')
        b.width, b.segments, b.limit_method, b.harden_normals = ancho, seg, 'ANGLE', True
    return o


def prisma(x0, y0, z0, x1, y1, z1, m, c, r=.008, seg=3, nombre='prisma'):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return bisel(malla(nombre, V, F, m, c), min(r, .45 * min(x1 - x0, y1 - y0, z1 - z0)), seg)


def perfil_x(pts, x0, x1, m, c, r=.004, nombre='perfil'):
    """Perfil cerrado (y, z) corrido de x0 a x1: cornisas, alféizares, bordillos."""
    n = len(pts)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    V = [(x0, y, z) for y, z in pts] + [(x1, y, z) for y, z in pts]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    F += [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return bisel(malla(nombre, V, F, m, c), r, 2)


def redondeada(pts, radio, cerrada=False, pasos=5):
    pts = [Vector(p) for p in pts]
    if radio <= 0:
        return pts
    sale, n = [], len(pts)
    for i, p in enumerate(pts):
        if not cerrada and i in (0, n - 1):
            sale.append(p)
            continue
        a, b = pts[i - 1], pts[(i + 1) % n]
        d0, d1 = min(radio, (a - p).length * .45), min(radio, (b - p).length * .45)
        ini, fin = p + (a - p).normalized() * d0, p + (b - p).normalized() * d1
        for k in range(pasos + 1):
            t = k / pasos
            sale.append(ini * (1 - t) ** 2 + p * 2 * t * (1 - t) + fin * t * t)
    return sale


def barra(pts, r, m, c, radio=0.0, cerrada=False, res=2, nombre='barra'):
    """Tubo o alambre que sigue una línea, con los codos redondeados."""
    q = redondeada(pts, radio, cerrada)
    cu = bpy.data.curves.new(nombre, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', r, res, True
    s = cu.splines.new('POLY')
    s.points.add(len(q) - 1)
    for p, v in zip(s.points, q):
        p.co = (*v, 1)
    s.use_cyclic_u = cerrada
    s.use_smooth = True
    cu.materials.append(MAT[m])
    o = bpy.data.objects.new(nombre, cu)
    c.objects.link(o)
    return o


def torno(perfil, origen, eje, m, c, n=28, nombre='torno'):
    """Pieza de revolución: perfil de (radio, altura) alrededor de «eje»."""
    eje = Vector(eje).normalized()
    g = eje.to_track_quat('Z', 'Y')
    o0 = Vector(origen)
    V, F = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        for r, h in perfil:
            V.append(o0 + g @ Vector((r * math.cos(a), r * math.sin(a), h)))
    k = len(perfil)
    for i in range(n):
        j = (i + 1) % n
        for s in range(k - 1):
            F.append((i * k + s, j * k + s, j * k + s + 1, i * k + s + 1))
    o = malla(nombre, V, F, m, c, suave=True)
    o.data.set_sharp_from_angle(angle=math.radians(42))
    return o


def letras(cadena, pos, m, c, ancho=None, tam=1.0, fondo=0.0, relleno='BOTH', encoge=0.0, tubo=0.0, incl=0.0, giro=0.0):
    """Texto en Gill Sans mirando a -Y. Con relleno='NONE' quedan solo los contornos (cantos o tubos de neón)."""
    cu = bpy.data.curves.new(cadena, 'FONT')
    cu.body, cu.font, cu.size, cu.align_x, cu.align_y = cadena, GILL, tam, 'CENTER', 'CENTER'
    o = bpy.data.objects.new(cadena, cu)
    c.objects.link(o)
    if ancho:
        bpy.context.view_layer.update()
        cu.size = tam * ancho / o.dimensions.x
    cu.fill_mode, cu.extrude, cu.offset, cu.bevel_depth, cu.bevel_resolution = relleno, fondo, encoge, tubo, 3
    cu.resolution_u = 8
    cu.materials.append(MAT[m])
    o.location, o.rotation_euler = pos, (math.pi / 2 - incl, 0, giro)
    return o


def fundir(objetos, nombre):
    """Junta las piezas (ya evaluadas) en una malla por material, para repetirlas sin copiarlas."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    cubos = {}
    for o in objetos:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        mat = me.materials[0]
        cubos.setdefault(mat.name, (mat, []))[1].append(me)
    sale = []
    for mat, mallas in cubos.values():
        bm = bmesh.new()
        for me in mallas:
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        junta = bpy.data.meshes.new(f'{nombre}_{mat.name}')
        bm.to_mesh(junta)
        bm.free()
        junta.materials.append(mat)
        junta.polygons.foreach_set('material_index', np.zeros(len(junta.polygons), np.int32))
        sale.append(junta)
    for o in objetos:
        bpy.data.objects.remove(o)
    return sale


# ---------------------------------------------------------------- el carro de la compra
def _rueda(c):
    """Rueda giratoria con su horquilla. Origen en el suelo, bajo el eje de giro."""
    z = .064
    torno([(.020, -.016), (.047, -.019), (.060, -.015), (.064, -.006), (.064, .006), (.060, .015), (.047, .019), (.020, .016)],
          (0, .022, z), (1, 0, 0), 'goma', c)
    torno([(0, -.021), (.026, -.021), (.029, -.015), (.029, .015), (.026, .021), (0, .021)], (0, .022, z), (1, 0, 0), 'acero_blanco', c, 20)
    torno([(0, -.031), (.008, -.031), (.008, .031), (0, .031)], (0, .022, z), (1, 0, 0), 'cromo', c, 10)
    for sx in (-1, 1):                                                # las dos pletinas de la horquilla
        x = sx * .025
        V = [(x - .002, -.018, .150), (x - .002, .022, .150), (x - .002, .040, z), (x - .002, .022, z - .016), (x - .002, .004, z)]
        V += [(x + .002, y, h) for _, y, h in V]
        F = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)]
        bisel(malla('horquilla', V, F, 'cromo', c), .0012, 2)
    prisma(-.030, -.022, .146, .030, .026, .158, 'cromo', c, .004)
    torno([(0, .156), (.030, .156), (.030, .166), (.012, .170), (.012, .196), (0, .196)], (0, 0, 0), (0, 0, 1), 'cromo', c, 18)


def _cesta(c):
    """Todo el carro menos las ruedas. El frente mira a -Y; las ruedas van en (±.205, -.38) y (±.235, .33)."""
    A = [Vector(p) for p in ((-.270, .360, .985), (.270, .360, .985), (.232, -.480, .945), (-.232, -.480, .945))]
    B = [Vector(p) for p in ((-.228, .300, .600), (.228, .300, .600), (.190, -.405, .665), (-.190, -.405, .665))]
    barra(A, .0105, 'cromo', c, .06, True, 3)
    barra(B, .0065, 'cromo', c, .05, True)
    for f in (.34, .67):
        barra([a.lerp(b, f) for a, b in zip(A, B)], .0034, 'cromo', c, .05, True, 1)
    for k in range(4):                                                # varillas verticales de cada costado
        a0, a1, b0, b1 = A[k], A[(k + 1) % 4], B[k], B[(k + 1) % 4]
        n = max(4, round((a1 - a0).length / .047))
        for i in range(1, n):
            t = i / n
            barra([a0.lerp(a1, t), b0.lerp(b1, t)], .0027, 'cromo', c, res=1)
    for i in range(1, 10):                                            # el fondo
        t = i / 10
        barra([B[0].lerp(B[1], t), B[3].lerp(B[2], t)], .0027, 'cromo', c, res=1)
    for i in range(1, 5):
        t = i / 5
        barra([B[0].lerp(B[3], t), B[1].lerp(B[2], t)], .0045, 'cromo', c, res=1)
    # el asiento plegable: rejilla abatida y la tapa con el nombre
    s = [Vector(p) for p in ((-.232, .320, .760), (.232, .320, .760), (.222, .155, .775), (-.222, .155, .775))]
    barra(s, .005, 'cromo', c, .03, True)
    for i in range(1, 9):
        barra([s[0].lerp(s[1], i / 9), s[3].lerp(s[2], i / 9)], .0026, 'cromo', c, res=1)
    for sx in (-1, 1):
        barra([(sx * .222, .157, .775), (sx * .236, .215, .93)], .0045, 'cromo', c)
    pend = Vector((0, .361 - .345, .975 - .79))
    pts = [Vector((-.215, .345, .79)), Vector((.215, .345, .79)), Vector((.235, .345, .79)) + pend * .93, Vector((-.235, .345, .79)) + pend * .93]
    atras = Vector((0, .012, -.001))
    malla('tapa', [p + atras for p in pts], [(1, 0, 3, 2)], 'tapa_lucero', c, [[(1, 0), (0, 0), (0, 1), (1, 1)]])
    malla('tapa_dorso', pts, [(0, 1, 2, 3)], 'pl_rojo', c)
    barra([p + atras * .6 for p in pts], .008, 'pl_rojo', c, .025, True)
    # el chasis: dos largueros curvados de la barra de empuje a las ruedas
    for sx in (-1, 1):
        barra([(sx * .262, .468, 1.035), (sx * .258, .355, .93), (sx * .244, .330, .26), (sx * .236, .330, .195)], .0155, 'cromo', c, .09, res=3)
        barra([(sx * .244, .330, .30), (sx * .210, -.375, .235), (sx * .205, -.380, .195)], .0155, 'cromo', c, .08, res=3)
        barra([(sx * .236, .325, .55), (sx * .228, .30, .598), (sx * .19, -.20, .645)], .009, 'cromo', c, .03)
        barra([(sx * .212, -.34, .236), (sx * .192, -.36, .66)], .008, 'cromo', c)
        prisma(sx * .212 - .022, -.425, .215, sx * .212 + .022, -.37, .262, 'pl_negro', c, .018)
    barra([(-.244, .331, .30), (.244, .331, .30)], .011, 'cromo', c)
    barra([(-.208, -.385, .235), (.208, -.385, .235)], .011, 'cromo', c)
    for i in range(1, 8):                                             # la rejilla de abajo
        t = i / 8
        barra([(-.236 + .472 * t, .31, .292), (-.204 + .408 * t, -.30, .246)], .0036, 'cromo', c, res=1)
    for y, z, a in ((.30, .298, .238), (.0, .273, .221), (-.29, .247, .206)):
        barra([(-a, y, z), (a, y, z)], .0045, 'cromo', c, res=1)
    # la barra: tubo, funda de plástico con topes y la cajita de la moneda
    barra([(-.262, .468, 1.035), (.262, .468, 1.035)], .011, 'cromo', c)
    torno([(0, -.208), (.016, -.206), (.0215, -.196), (.0205, -.19), (.0185, -.18), (.0185, .18), (.0205, .19), (.0215, .196), (.016, .206), (0, .208)],
          (0, .468, 1.035), (1, 0, 0), 'pl_rojo', c, 24)
    for sx in (-1, 1):
        torno([(0, -.024), (.019, -.024), (.024, -.016), (.024, .016), (.019, .024), (0, .024)], (sx * .244, .468, 1.035), (1, 0, 0), 'pl_negro', c, 18)
    prisma(.055, .452, 1.050, .145, .505, 1.086, 'pl_negro', c, .012)
    prisma(.078, .503, 1.064, .122, .508, 1.070, 'cromo', c, .001)
    cadena = [(.095 + .006 * math.sin(i * 2.4), .495 - .004 * i, 1.048 - .016 * i) for i in range(9)]
    barra(cadena, .0028, 'cromo', c, res=1)


CARRO = {}


def carro_proto():
    if not CARRO:
        c = col('proto')
        _cesta(c)
        CARRO['cesta'] = fundir(list(c.objects), 'cesta')
        _rueda(c)
        CARRO['rueda'] = fundir(list(c.objects), 'rueda')
        bpy.data.collections.remove(c)


def _copias(mallas, m, c, nombre):
    for me in mallas:
        o = bpy.data.objects.new(nombre, me)
        o.matrix_world = m
        c.objects.link(o)


def carro(x, y, giro, tumbado=0.0, carga=0):
    """El mismo sitio, giro y colisión que el carro de tienda.py."""
    carro_proto()
    c = bpy.data.collections.get('U_carros') or col('carros')
    g = math.radians(giro)
    ex, ey = abs(math.cos(g)) * .3 + abs(math.sin(g)) * .5, abs(math.sin(g)) * .3 + abs(math.cos(g)) * .5
    bloquea(x - ex, y - ey, 0, x + ex, y + ey, .6 if tumbado else 1.05)
    m = Matrix.Translation((x, y, .3 if tumbado else 0)) @ Matrix.Rotation(g, 4, 'Z') @ Matrix.Rotation(tumbado, 4, 'Y')
    _copias(CARRO['cesta'], m, c, 'carro')
    gira = random.Random(int(x * 97 + y * 31))
    nido = abs(giro) % 180 < 1 and not tumbado                        # en la fila, las ruedas alineadas
    for px, py in ((-.205, -.38), (.205, -.38), (-.235, .33), (.235, .33)):
        a = 0 if (nido or py > 0) else gira.uniform(-1.6, 1.6)
        _copias(CARRO['rueda'], m @ Matrix.Translation((px, py, 0)) @ Matrix.Rotation(a, 4, 'Z'), c, 'rueda')
    z = .64
    for _ in range(carga):
        s = azar.choice([s for s in MERCANCIA if max(s[1].x, s[1].y) < .4 and s[1].z < .4])
        coloca(s, x + azar.uniform(-.08, .08), y + azar.uniform(-.14, .14), z, azar.uniform(0, 360))
        z += s[1].z * .5


# ---------------------------------------------------------------- el rótulo
def _estrella(cx, cz, radio, cintura, y):
    return [(cx + math.sin(math.pi / 4 * i) * (radio if i % 2 == 0 else cintura), y,
             cz + math.cos(math.pi / 4 * i) * (radio if i % 2 == 0 else cintura)) for i in range(8)]


def rotulo():
    c = col('rotulo')
    x0, x1, z0, z1 = 10.6, 25.4, 4.35, 7.15
    prisma(x0, 12.60, z0, x1, 12.93, z1, 'granate', c, .05, 5)
    # el marco de aluminio, con sus tornillos
    for a, b, d, e in ((x0, x1, z0, z0 + .10), (x0, x1, z1 - .10, z1), (x0, x0 + .10, z0 + .10, z1 - .10), (x1 - .10, x1, z0 + .10, z1 - .10)):
        prisma(a, 12.545, d, b, 12.615, e, 'aluminio', c, .016, 3)
    for z in (z0 + .05, z1 - .05):
        for i in range(25):
            torno([(0, 0), (.022, 0), (.018, .010), (0, .013)], (x0 + .12 + i * (x1 - x0 - .24) / 24, 12.545, z), (0, -1, 0), 'cromo', c, 10)
    for x in (12.0, 15.5, 20.5, 24.0):                                # anclajes y cables hasta la pared
        prisma(x - .09, 12.66, z1 - .01, x + .09, 13.0, z1 + .05, 'aluminio', c, .008)
        prisma(x - .07, 12.95, z1 + .02, x + .07, 13.0, z1 + .22, 'aluminio', c, .006)
    for x in (17.5, 18.5):                                            # los dos tubos de la corriente, rectos a la pared
        barra([(x, 12.76, z1), (x, 12.76, z1 + .22), (x, 13.0, z1 + .22)], .018, 'aluminio', c, .07)

    def neon(pts, mat, cerrado=True, radio=.08, cada=.62):
        barra(pts, .021, mat, c, radio, cerrado, 3)
        largo = [(Vector(b) - Vector(a)).length for a, b in zip(pts, pts[1:] + (pts[:1] if cerrado else []))]
        for (a, b), L in zip(zip(pts, pts[1:] + (pts[:1] if cerrado else [])), largo):
            for k in range(1, max(1, int(L / cada)) + 1):
                p = Vector(a).lerp(Vector(b), k / (int(L / cada) + 1))
                torno([(0, 0), (.011, 0), (.007, .03), (.017, .052), (.017, .066), (0, .066)], (p.x, 12.60, p.z), (0, -1, 0), 'vidrio', c, 8)

    neon([(x0 + .23, 12.515, z0 + .23), (x1 - .23, 12.515, z0 + .23), (x1 - .23, 12.515, z1 - .23), (x0 + .23, 12.515, z1 - .23)], 'neon_calido')
    # letras corpóreas: chapa del fondo, canto, reborde y el tubo de neón dentro
    for cadena, cx, ancho in (('ALMACENES', 14.05, 5.9), ('LUCERO', 22.15, 4.85)):
        base = letras(cadena, (cx, 12.565, 6.05), 'retorno', c, ancho, fondo=.012)
        tam = base.data.size
        letras(cadena, (cx, 12.49, 6.05), 'retorno', c, tam=tam, fondo=.075, relleno='NONE')
        letras(cadena, (cx, 12.418, 6.05), 'aluminio', c, tam=tam, relleno='NONE', tubo=.0085)
        letras(cadena, (cx, 12.470, 6.05), 'neon_rojo', c, tam=tam, relleno='NONE', encoge=-.036 * tam, tubo=.017)
    letras('TODO  PARA  EL  HOGAR', (18.0, 12.575, 4.88), 'aluminio', c, 7.35, fondo=.012, tubo=.004)
    letras('TODO  PARA  EL  HOGAR', (18.0, 12.540, 4.88), 'acrilico', c, 7.3, fondo=.014)
    # el lucero
    for radio, cintura, mat, y in ((.80, .19, 'neon_calido', 12.49), (.55, .135, 'neon_rojo', 12.47)):
        neon(_estrella(18.2, 5.98, radio, cintura, y), mat, radio=.025, cada=.5)
    pts = _estrella(18.2, 5.98, .9, .25, 12.56)
    V = pts + [(x, 12.60, z) for x, _, z in pts]
    F = [tuple(range(8))] + [(i, i + 8, (i + 1) % 8 + 8, (i + 1) % 8) for i in range(8)]
    bisel(malla('chapa_lucero', V, F, 'retorno', c), .006, 2)
    area(18, 11.6, 5.9, 75, (1, .28, .1), 3.0, abajo=False)


# ---------------------------------------------------------------- la fachada
def farolillo(x, z, c):
    """Aplique de latón con fanal de cristal y jaula."""
    prisma(x - .12, 12.215, z - .27, x + .12, 12.25, z + .27, 'bronce', c, .018, 4)
    for dz in (-.235, .235):
        torno([(0, 0), (.016, 0), (.012, .008), (0, .011)], (x, 12.215, z + dz), (0, -1, 0), 'cromo', c, 10)
    y = 12.11
    prisma(x - .03, y, z - .03, x + .03, 12.22, z + .03, 'bronce', c, .012)
    torno([(0, -.155), (.055, -.150), (.066, -.12), (.066, .12), (.055, .150), (0, .155)], (x, y, z), (0, 0, 1), 'farol', c, 24)
    for dz in (-.155, 0, .155):
        barra([(x + .078 * math.cos(a), y + .078 * math.sin(a), z + dz) for a in (math.pi * 2 * i / 20 for i in range(20))],
              .0055, 'bronce', c, cerrada=True)
    for i in range(6):
        a = math.pi / 3 * i
        barra([(x + .078 * math.cos(a), y + .078 * math.sin(a), z - .16), (x + .078 * math.cos(a), y + .078 * math.sin(a), z + .16)], .0055, 'bronce', c)
    torno([(.10, .165), (.095, .185), (.03, .235), (.012, .24), (.012, .265), (0, .27)], (x, y, z), (0, 0, 1), 'bronce', c, 24)
    torno([(0, -.24), (.012, -.235), (.02, -.19), (.085, -.175), (.085, -.163), (0, -.163)], (x, y, z), (0, 0, 1), 'bronce', c, 24)
    area(x, 12.0, z, 16, (1, .70, .36), .2)


def sardinel(x0, x1, z, c, alto=.25):
    """Fila de ladrillos de canto sobre un hueco, uno a uno."""
    g = random.Random(int(x0 * 10))
    paso = (x1 - x0) / round((x1 - x0) / .082)
    prisma(x0, 12.893, z, x1, 12.95, z + alto, 'junta', c, 0)
    x = x0
    while x < x1 - .01:
        dy = g.uniform(0, .006)
        prisma(x + .006, 12.868 - dy, z + .005, x + paso - .006, 12.95, z + alto - .005, f'ladrillo_{g.randrange(3)}', c, .007, 2)
        x += paso


def pilar(x, c):
    """Pilar de ladrillo con basa y capitel de piedra moldurados."""
    prisma(x, 12.25, .5, x + .7, 12.9, 4.12, 'ladrillo', c, .012)
    for dx, dy, z0, z1 in ((.11, .11, 0, .17), (.08, .08, .17, .42), (.055, .055, .42, .47), (.02, .02, .47, .53),
                           (.03, .03, 4.08, 4.13), (.065, .065, 4.13, 4.18), (.10, .10, 4.18, 4.29), (.075, .075, 4.29, 4.35)):
        prisma(x - dx, 12.25 - dy, z0, x + .7 + dx, 12.95, z1, 'piedra', c, .014, 3)
    for z in (1.9, 3.35):
        farolillo(x + .35, z, c)


def escaparate(x0, x1, c):
    prisma(x0, 13.185, .55, x1, 13.195, 3.1, 'vidrio', c, 0)
    for i in range(9):
        x = x0 + (x1 - x0) * i / 8
        a = .045 if i in (0, 8) else .028
        prisma(x - a, 13.10, .56, x + a, 13.27, 3.1, 'bronce', c, .009, 2)
        prisma(x - a * .45, 13.078, .56, x + a * .45, 13.10, 3.1, 'aluminio', c, .006, 2)    # tapajuntas
        for lado in (-1, 1):
            prisma(x + lado * a - .006, 13.168, .6, x + lado * a + .006, 13.214, 3.06, 'goma', c, .002)
    for z, alto in ((.55, .085), (2.45, .055), (3.02, .085)):
        prisma(x0, 13.092, z, x1, 13.27, z + alto, 'bronce', c, .01, 2)
        for dz in (-.009, alto):
            prisma(x0, 13.168, z + dz, x1, 13.214, z + dz + .009, 'goma', c, .002)
    perfil_x([(13.0, .60), (13.02, .55), (12.83, .515), (12.82, .50), (12.82, .455), (12.85, .45), (12.86, .475), (12.90, .47), (13.0, .47)],
             x0 - .09, x1 + .09, 'piedra', c, .006)


def puerta(c):
    for x in (15.6, 16.75, 19.2, 20.35):
        prisma(x, 13.09, 0, x + .07, 13.25, 3.2, 'bronce', c, .012, 2)
    for x0, x1 in ((15.67, 16.75), (19.27, 20.35)):
        prisma(x0, 13.165, .14, x1, 13.175, 2.55, 'vidrio', c, 0)
        for a, b in ((x0, x0 + .055), (x1 - .055, x1)):
            prisma(a, 13.135, .05, b, 13.205, 2.62, 'aluminio', c, .009, 2)
        for z0, z1 in ((.015, .14), (1.02, 1.08), (2.55, 2.62)):
            prisma(x0, 13.138, z0, x1, 13.202, z1, 'aluminio', c, .009, 2)
        hx = x1 - .16 if x0 < 18 else x0 + .16                        # el tirador, junto al paso
        barra([(hx, 13.135, .78), (hx, 13.075, .80), (hx, 13.075, 1.48), (hx, 13.135, 1.50)], .017, 'cromo', c, .03, res=3)
    prisma(15.6, 13.05, 2.62, 20.42, 13.27, 2.70, 'aluminio', c, .012, 2)          # la caja del motor
    prisma(15.6, 13.10, 3.13, 20.42, 13.25, 3.2, 'bronce', c, .012, 2)
    torno([(0, .046), (.035, .04), (.055, .02), (.06, 0)], (18, 13.05, 2.66), (0, -1, 0), 'pl_negro', c, 20)    # el sensor
    prisma(16.9, 13.085, 2.74, 19.1, 13.17, 3.10, 'bronce', c, .02)                 # el cajón de luz «ENTRADA»
    prisma(16.95, 13.072, 2.79, 19.05, 13.09, 3.05, 'acrilico', c, .006)
    letras('ENTRADA', (18, 13.066, 2.92), 'retorno', c, 1.55, fondo=.004)
    for dy, z in ((13.12, .004), (13.22, .004)):
        prisma(15.67, dy - .012, 0, 20.35, dy + .012, z + .008, 'cromo', c, .003)
    prisma(16.75, 12.02, 0, 19.25, 13.08, .012, 'goma', c, .006)                    # el felpudo
    prisma(16.85, 12.12, .008, 19.15, 12.98, .02, 'coco', c, .005)


def pegatina(x, z, r, archivo, y):
    """Vinilo pegado en el cristal."""
    c = bpy.data.collections['U_carteles']
    n = 40
    nombre = archivo[:-4]
    if nombre not in MAT:
        impreso(nombre, archivo, .3, .12)
    V = [(x, y, z)] + [(x + r * math.cos(2 * math.pi * i / n), y, z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    uv = [[((V[k][0] - x) / (2 * r) + .5, (V[k][2] - z) / (2 * r) + .5) for k in f] for f in F]
    malla('pegatina', V, F, nombre, c, uv)


def cartelon(x, y, giro, archivo, ancho, alto, incl):
    """Plancha de cartón pluma impresa, algo alabeada, con cinta y un puntal detrás."""
    c = bpy.data.collections['U_carteles']
    nombre = archivo[:-4]
    impreso(nombre, archivo)
    nx, nz, g = 24, 18, .016
    antes = set(c.objects)

    def comba(u, w):
        return .022 * math.sin(math.pi * u) * (w - .3) + .006 * math.sin(u * 9 + w * 5) * w

    for dorso, mat in ((0.0, nombre), (g, 'pl_blanco')):
        V = [(-ancho / 2 + ancho * i / nx, dorso + comba(i / nx, k / nz), alto * k / nz) for k in range(nz + 1) for i in range(nx + 1)]
        F, uv = [], []
        for k in range(nz):
            for i in range(nx):
                a = k * (nx + 1) + i
                f = [a, a + 1, a + nx + 2, a + nx + 1]
                q = [(i / nx, k / nz), ((i + 1) / nx, k / nz), ((i + 1) / nx, (k + 1) / nz), (i / nx, (k + 1) / nz)]
                if dorso:
                    f, q = f[::-1], q[::-1]
                F.append(tuple(f))
                uv.append(q)
        malla('cartel', V, F, mat, c, uv, True)
    canto = [(-ancho / 2 + ancho * i / nx, comba(i / nx, 0), 0) for i in range(nx + 1)]
    canto += [(ancho / 2, comba(1, k / nz), alto * k / nz) for k in range(1, nz + 1)]
    canto += [(ancho / 2 - ancho * i / nx, comba(1 - i / nx, 1), alto) for i in range(1, nx + 1)]
    canto += [(-ancho / 2, comba(0, 1 - k / nz), alto * (1 - k / nz)) for k in range(1, nz)]
    V = [(px, py, pz) for px, py, pz in canto] + [(px, py + g, pz) for px, py, pz in canto]
    n = len(canto)
    malla('canto', V, [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], 'cinta_papel', c)
    for sx, ang in ((-1, .7), (1, -.6)):                              # cinta de embalar en las esquinas
        px, pz = sx * (ancho / 2 - .09), alto - .07
        ex, ez = Vector((math.cos(ang), math.sin(ang))), Vector((-math.sin(ang), math.cos(ang)))
        esq = [Vector((px, pz)) + ex * a + ez * b for a, b in ((-.16, -.035), (.16, -.035), (.16, .035), (-.16, .035))]
        malla('celo', [(p.x, comba((p.x + ancho / 2) / ancho, min(1, p.y / alto)) - .0022, p.y) for p in esq], [(0, 1, 2, 3)], 'cinta_papel', c)
    barra([(-ancho * .3, .03, alto * .74), (-ancho * .3, .48, .02)], .022, 'roble', c, res=1)
    barra([(ancho * .3, .03, alto * .74), (ancho * .3, .48, .02)], .022, 'roble', c, res=1)
    bpy.context.view_layer.update()
    m = Matrix.Translation((x, y, abs(math.sin(incl)) * ancho / 2)) @ Matrix.Rotation(giro, 4, 'Z') @ Matrix.Rotation(incl, 4, 'Y') @ Matrix.Rotation(-.18, 4, 'X')
    for o in set(c.objects) - antes:
        o.matrix_world = m @ o.matrix_basis
    bloquea(x - ancho / 2, y - .35, 0, x + ancho / 2, y + .2, alto)


def colgado(x, y, cadena, ancho=3.0, z=3.9):
    """Pancarta colgada de dos cables."""
    c = bpy.data.collections.get('U_pancartas') or col('pancartas')
    archivo = {'HOGAR  Y  MENAJE': 'hogar', 'MUEBLES': 'muebles', 'ELECTRÓNICA': 'electronica', 'ALMACÉN': 'almacen', 'OFERTAS  -50 %': 'ofertas'}[cadena]
    impreso(archivo, archivo + '.png', .45, .08)
    x0, x1 = x - ancho / 2, x + ancho / 2
    prisma(x0, y + .004, z, x1, y + .03, z + .72, 'pl_rojo', c, .006)
    malla('pancarta', [(x0, y, z), (x1, y, z), (x1, y, z + .72), (x0, y, z + .72)], [(0, 1, 2, 3)], archivo, c, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    for dx in (x0 + .15, x1 - .15):
        barra([(dx, y + .017, z + .72), (dx, y + .017, 6)], .006, 'cromo', c, res=1)
        torno([(0, 0), (.028, 0), (.028, .02), (0, .025)], (dx, y + .017, z + .71), (0, 0, 1), 'cromo', c, 12)


def pancartas_pared():
    c = bpy.data.collections.get('U_pancartas') or col('pancartas')
    for y, archivo in ((19.0, 'ultimos'), (27.0, 'todo50')):
        impreso(archivo, archivo + '.png', .45, .05)
        prisma(0, y - 2.4, 3.5, .05, y + 2.4, 4.7, 'pl_blanco', c, .01)
        malla('pancarta', [(.055, y - 2.4, 3.5), (.055, y + 2.4, 3.5), (.055, y + 2.4, 4.7), (.055, y - 2.4, 4.7)], [(0, 1, 2, 3)],
              archivo, c, [[(0, 0), (1, 0), (1, 1), (0, 1)]])


def bordillo(x0, x1, c):
    """Bordillo de hormigón por piezas, con el canto pintado de amarillo y gastado."""
    g = random.Random(int(x0 + 3))
    x = x0
    while x < x1 - .02:
        b = min(x1, x + 1.2)
        dz = g.uniform(-.004, .004)
        perfil_x([(12.9, 0), (11.70, 0), (11.70, .115 + dz), (11.745, .16 + dz), (12.9, .16 + dz)], x + .004, b - .004, 'bordillo', c, .008)
        perfil_x([(11.697, .02), (11.697, .117 + dz), (11.743, .163 + dz), (11.90, .1615 + dz), (11.90, .156 + dz), (11.75, .156 + dz),
                  (11.705, .11 + dz), (11.705, .02)], x + .006, b - .006, 'pintura_amarilla', c, .001)
        x = b


def suelo_plaza(c):
    g = random.Random(21)
    V = [(0, 0, .004), (36, 0, .004), (36, 13, .004), (0, 13, .004)]
    malla('asfalto', V, [(0, 1, 2, 3)], 'asfalto', c)

    def raya(x0, y0, x1, y1):
        """Pintura de tráfico: a trozos y con los bordes comidos."""
        L = max(x1 - x0, y1 - y0)
        n = int(L / .06)
        largo_x = x1 - x0 > y1 - y0
        V, F = [], []
        for i in range(n + 1):
            t = i / n
            a, b = g.uniform(-.006, .006), g.uniform(-.006, .006)
            if largo_x:
                V += [(x0 + L * t, y0 + a, .0062), (x0 + L * t, y1 + b, .0062)]
            else:
                V += [(x0 + a, y0 + L * t, .0062), (x1 + b, y0 + L * t, .0062)]
        for i in range(n):
            if g.random() > .035:
                f = (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
                F.append(f if largo_x else f[::-1])
        malla('raya', V, F, 'pintura_blanca', c)

    for x0 in (2.0, 22.4):
        for k in range(9):
            raya(x0 + k * 1.45, 5.6, x0 + k * 1.45 + .09, 9.6)
        raya(x0, 9.6, x0 + 11.69, 9.69)
    for _ in range(26):                                               # manchas de aceite
        cx, cy, r = g.uniform(1, 35), g.uniform(2, 11), g.uniform(.05, .3)
        n = 18
        V = [(cx, cy, .0052)] + [(cx + r * math.cos(2 * math.pi * i / n) * g.uniform(.5, 1.25),
                                  cy + r * math.sin(2 * math.pi * i / n) * g.uniform(.5, 1.25), .0052) for i in range(n)]
        malla('mancha', V, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], 'mancha', c)
    for x in (12.6, 23.4):                                            # sumideros
        prisma(x - .32, 10.95, 0, x + .32, 11.45, .012, 'oxido', c, .004)
        for i in range(9):
            prisma(x - .27 + i * .062, 11.0, .008, x - .245 + i * .062, 11.4, .017, 'oxido', c, .003)


def luminaria(x, y, z, on, c, largo=1.2):
    """Pantalla de fluorescentes empotrada."""
    a = largo / 2
    for d in ((-a - .05, -.22, a + .05, -.19), (-a - .05, .19, a + .05, .22), (-a - .05, -.19, -a, .19), (a, -.19, a + .05, .19)):
        prisma(x + d[0], y + d[1], z - .045, x + d[2], y + d[3], z, 'acero_blanco', c, .006, 2)
    for dy in (-.09, .09):
        barra([(x - a + .02, y + dy, z - .016), (x + a - .02, y + dy, z - .016)], .016, 'tubo' if on else 'apagado', c)
    for k in range(int(largo / .1) + 1):                              # las lamas
        prisma(x - a + k * .1 - .002, y - .19, z - .05, x - a + k * .1 + .002, y + .19, z - .03, 'aluminio', c, 0)


def techo_plaza():
    c = col('techo')
    for i in range(61):
        x = i * .6
        prisma(max(0, x - .012), 0, 7.985, min(36, x + .012), 13, 7.999, 'acero_blanco', c, .003, 1)
    for k in range(22):
        y = k * .6
        prisma(0, y, 7.983, 36, y + .024, 7.998, 'acero_blanco', c, .003, 1)
    for x in (6, 18, 30):
        for y in (3.5, 9):
            on = (x, y) != (6, 3.5)
            luminaria(x, y, 7.985, on, c)
            if on:
                area(x, y, 7.9, 70, lado=.9)


def fachada():
    materiales()
    impreso('tapa_lucero', 'asiento.png', .35)
    c = col('fachada')
    # el paño de ladrillo con los mismos huecos
    for x0, x1, z0, z1 in ((0, 3.0, 0, 3.1), (13.4, 15.6, 0, 3.2), (20.4, 22.6, 0, 3.2), (33.0, 36, 0, 3.1),
                           (3.0, 13.4, 0, .47), (22.6, 33.0, 0, .47), (0, 13.4, 3.34, 4.5), (22.6, 36, 3.34, 4.5),
                           (13.4, 15.6, 3.2, 4.5), (20.4, 22.6, 3.2, 4.5), (15.6, 20.4, 3.44, 4.5),
                           (0, 3.0, 3.1, 3.34), (33.0, 36, 3.1, 3.34)):
        prisma(x0, 12.9, z0, x1, 13.0, z1, 'ladrillo', c, 0)
    for x0, x1 in ((3.0, 13.4), (22.6, 33.0)):
        sardinel(x0, x1, 3.1, c, .24)
        escaparate(x0, x1, c)
    sardinel(15.6, 20.4, 3.2, c, .24)
    for x0, x1 in ((0, 15.6), (20.4, 36)):                            # zócalo de piedra
        x = x0
        while x < x1 - .01:
            b = min(x1, x + .9)
            if not (13.4 > x >= 3.0 - .9 and x >= 3.0 and b <= 13.4):
                prisma(x + .004, 12.87, .16, b - .004, 12.93, .36, 'piedra', c, .01, 2)
            x = b
    for x in (14.2, 21.1):
        pilar(x, c)
    for x0, x1 in ((0, 14.1), (21.9, 36)):                            # cornisa
        perfil_x([(13.0, 4.45), (12.87, 4.45), (12.86, 4.49), (12.835, 4.50), (12.82, 4.55), (12.78, 4.575), (12.77, 4.66),
                  (12.79, 4.665), (12.79, 4.69), (13.0, 4.74)], x0, x1, 'piedra', c, .006)
    for x0, x1, z0 in ((0, 10.6, 4.70), (10.6, 25.4, 4.5), (25.4, 36, 4.70)):
        prisma(x0, 12.975, z0, x1, 13.01, 8, 'yeso', c, 0)
    for x in (5.2, 30.8):                                             # juntas, caja de registro y tubería
        prisma(x - .008, 12.968, 4.74, x + .008, 12.98, 8, 'junta', c, .002)
        prisma(x + 1.6, 12.90, 6.5, x + 2.0, 12.975, 6.95, 'aluminio', c, .012)
        barra([(x + 1.8, 12.95, 6.95), (x + 1.8, 12.95, 8.0)], .022, 'aluminio', c)
    for x0, x1, y0, y1 in ((0, .012, 0, 13), (35.988, 36, 0, 13)):    # los lados del aparcamiento
        prisma(x0, y0, 0, x1, y1, 8, 'yeso', c, 0)
    puerta(c)
    bordillo(0, 15.3, c)
    bordillo(20.7, 36, c)
    suelo_plaza(col('suelo'))
    rotulo()
    carteles = col('carteles')
    for x, z, r, archivo, y in ((16.2, 1.7, .3, 'peg_50.png', 13.162), (19.8, 1.55, .26, 'peg_70.png', 13.162), (5.2, 2.2, .42, 'peg_50.png', 13.182),
                                (11.6, 1.5, .34, 'peg_2x1.png', 13.182), (25.0, 2.15, .4, 'peg_30.png', 13.182), (30.8, 1.6, .36, 'peg_hoy.png', 13.182)):
        pegatina(x, z, r, archivo, y)
    cartelon(24.6, 11.6, -.12, 'liquidacion.png', 2.4, 1.5, .22)
    cartelon(11.6, 11.45, .2, 'oferta.png', 2.0, 1.66, -.1)
    col('carros')
    col('pancartas')
    CARRO.clear()
