"""Acabados pintados con nodos de Blender y horneados a texturas (color, relieve y OCR+metal) para lo que se ve de cerca.

`hornear(...)` junta varias Piezas en un atlas, les da coordenadas y normales nuevas y deja T_H_<nombre>_{C,N,M}.png en
Fuente/ue/texturas_nuevas. Guarda en Fuente/ue/horno lo ya hecho y no lo repite si no cambian ni la forma ni el acabado.
Variables: HORNO=borrador hace pruebas rápidas (1/4 del tamaño y pocas muestras).
"""
import hashlib
import json
import os
from pathlib import Path
import bmesh
import bpy
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
TEX = RAIZ / 'Fuente/ue/texturas_nuevas'
CACHE = RAIZ / 'Fuente/ue/horno'
BORRADOR = os.environ.get('HORNO') == 'borrador'
VERSION = 3
acabados = {}                      # nombre → (función, opciones)


class Nodos:
    """Atajos para escribir un material como si fueran cuentas."""
    def __init__(s, m):
        s.t = m.node_tree
        s.g = s.t.nodes.new('ShaderNodeNewGeometry')
        s.P, s.N = s.g.outputs['Position'], s.g.outputs['Normal']

    def poner(s, socket, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, socket)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and len(socket.default_value) == 4:
            socket.default_value = (*v, 1)
        else:
            socket.default_value = v

    def m(s, op, a, b=0., c=None, k=False):
        n = s.t.nodes.new('ShaderNodeMath')
        n.operation, n.use_clamp = op, k
        s.poner(n.inputs[0], a)
        s.poner(n.inputs[1], b)
        if c is not None:
            s.poner(n.inputs[2], c)
        return n.outputs[0]

    def suma(s, *v):
        r = v[0]
        for x in v[1:]:
            r = s.m('ADD', r, x)
        return r

    def por(s, *v):
        r = v[0]
        for x in v[1:]:
            r = s.m('MULTIPLY', r, x)
        return r

    def paso(s, x, a, b, y0=0., y1=1.):
        n = s.t.nodes.new('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        for i, v in enumerate((x, a, b, y0, y1)):
            s.poner(n.inputs[i], v)
        return n.outputs[0]

    def mezcla(s, f, a, b, modo='MIX'):
        n = s.t.nodes.new('ShaderNodeMix')
        n.data_type, n.blend_type = 'RGBA', modo
        s.poner(n.inputs[0], f)
        s.poner(n.inputs[6], a)
        s.poner(n.inputs[7], b)
        return n.outputs[2]

    def escalar(s, v, e):
        n = s.t.nodes.new('ShaderNodeVectorMath')
        n.operation = 'MULTIPLY'
        s.poner(n.inputs[0], v)
        n.inputs[1].default_value = e
        return n.outputs[0]

    def girar(s, v, a):
        n = s.t.nodes.new('ShaderNodeVectorRotate')
        n.rotation_type = 'EULER_XYZ'
        s.poner(n.inputs['Vector'], v)
        n.inputs['Rotation'].default_value = a
        return n.outputs[0]

    def ruido(s, escala, detalle=4, aspero=.55, v=None):
        n = s.t.nodes.new('ShaderNodeTexNoise')
        s.poner(n.inputs['Vector'], s.P if v is None else v)
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = escala, detalle, aspero
        return n.outputs[0]

    def oclusion(s, d):
        n = s.t.nodes.new('ShaderNodeAmbientOcclusion')
        n.samples = 8
        n.inputs['Distance'].default_value = d
        return n.outputs['AO']

    def canto(s, r):
        """0 en lo plano y hasta .3 en una arista viva."""
        n = s.t.nodes.new('ShaderNodeBevel')
        n.samples = 6
        n.inputs['Radius'].default_value = r
        d = s.t.nodes.new('ShaderNodeVectorMath')
        d.operation = 'DOT_PRODUCT'
        s.t.links.new(n.outputs[0], d.inputs[0])
        s.t.links.new(s.N, d.inputs[1])
        return s.m('SUBTRACT', 1., d.outputs['Value'], k=True), n.outputs[0]

    def rayas(s, semilla, cuantas=.66):
        """Arañazos finos en varias direcciones."""
        r = np.random.default_rng(semilla)
        t = None
        for i in range(4):
            v = s.escalar(s.girar(s.P, tuple(r.uniform(0, 6.28, 3))), (900, 5, 5))
            x = s.por(s.paso(s.ruido(1, 1, .5, v), .74, .80), s.paso(s.ruido(3.5, 2, .5, s.escalar(s.P, (1 + i * .37, 1.3, 1 - i * .11))), cuantas - .08, cuantas + .06))
            t = x if t is None else s.m('MAXIMUM', t, x)
        return t

    def imagen(s, im, vecino=False):
        u = s.t.nodes.new('ShaderNodeUVMap')
        u.uv_map = 'UVMap'
        n = s.t.nodes.new('ShaderNodeTexImage')
        n.image, n.extension = im, 'EXTEND'
        s.t.links.new(u.outputs[0], n.inputs[0])
        return n.outputs[0]

    def alto(s):
        x = s.t.nodes.new('ShaderNodeSeparateXYZ')
        s.t.links.new(s.P, x.inputs[0])
        return x.outputs[2]

    def bulto(s, h, base):
        n = s.t.nodes.new('ShaderNodeBump')
        n.inputs['Strength'].default_value, n.inputs['Distance'].default_value = 1, 1
        s.poner(n.inputs['Height'], h)
        s.t.links.new(base, n.inputs['Normal'])
        return n.outputs[0]


# Cada acabado devuelve color, aspereza, metal, altura (m) y normal de partida.
def pintura(n, c, desgaste=1., oxido=1., sucio=1., rug=.46, piel=1., metal=0., marca=None, tinta=(.62, .61, .56), franjas=None, canto=.0035):
    grande, medio, fino = n.ruido(1.6, 4), n.ruido(11, 6, .6), n.ruido(85, 5, .6)
    borde, redondo = n.canto(canto)
    ao = n.oclusion(.07)
    v = n.suma(n.por(medio, .55), n.por(fino, .45))
    roza = n.paso(n.suma(v, n.por(borde, 1.25 * desgaste)), .628, .648)                    # hasta el metal
    imprima = n.paso(n.suma(v, n.por(borde, 1.25 * desgaste)), .608, .628)
    mancha = n.suma(n.por(n.ruido(3.1, 9, .66), .8), n.por(grande, .25), n.por(borde, .55), n.por(n.m('SUBTRACT', 1., ao), .16))
    herrumbre = n.por(n.paso(mancha, .640 - .035 * oxido, .705 - .035 * oxido), min(1, oxido))
    chorro = n.por(n.paso(n.ruido(1, 4, .6, n.escalar(n.P, (22, 22, .9))), .52, .72), n.paso(n.ruido(2.2, 3), .48, .66), .55 * oxido)
    polvo = n.m('MULTIPLY', n.suma(n.por(n.m('SUBTRACT', 1., ao), 1.1), n.paso(n.alto(), .35, 0, 0, .35), n.por(n.paso(grande, .45, .75), .22)), sucio, k=True)
    raya = n.rayas(int(c[0] * 1e4) % 97)
    base = c
    if franjas:
        x = n.t.nodes.new('ShaderNodeSeparateXYZ')
        n.t.links.new(n.P, x.inputs[0])
        base = n.mezcla(n.paso(n.m('PINGPONG', n.suma(x.outputs[0], x.outputs[2]), franjas), franjas * .49, franjas * .51), (.50, .27, .012), (.016, .016, .016))
    tono = n.mezcla(n.paso(medio, .3, .7), n.mezcla(1., base, (.80, .80, .80), 'MULTIPLY'), n.mezcla(1., base, (1.16, 1.15, 1.12), 'MULTIPLY'))
    if marca is not None:
        tono = n.mezcla(n.por(n.imagen(marca), n.paso(v, .66, .56, 0, .92)), tono, tinta)
    tono = n.mezcla(n.por(raya, .5), tono, n.mezcla(.35, tono, (.40, .39, .37)))
    tono = n.mezcla(imprima, tono, (.10, .055, .035))
    tono = n.mezcla(roza, tono, (.40, .385, .36))
    ox = n.mezcla(n.paso(fino, .35, .65), (.055, .020, .009), (.21, .080, .026))
    tono = n.mezcla(n.por(chorro, .8), tono, (.10, .052, .026))
    tono = n.mezcla(herrumbre, tono, ox)
    tono = n.mezcla(n.por(polvo, .85), tono, (.030, .026, .021))
    limpio = n.m('SUBTRACT', 1., n.m('MAXIMUM', herrumbre, polvo), k=True)
    me = n.por(n.m('MAXIMUM', roza, metal), limpio)
    ru = n.suma(rug, n.por(n.m('SUBTRACT', medio, .5), .45), n.por(raya, -.08))
    ru = n.m('ADD', n.por(ru, limpio), n.por(n.m('SUBTRACT', 1., limpio), .86), k=True)
    h = n.suma(n.por(n.ruido(520, 2), .00010 * piel), n.por(n.ruido(3.3, 2), .0045), n.por(imprima, -.00022), n.por(herrumbre, n.ruido(260, 4, .7), .0011), n.por(raya, -.00010))
    return tono, ru, me, h, redondo, ao


def plastico(n, c, amarillo=1., sucio=1., rug=.50, letras=None, tinta=(.05, .045, .04), grano=1., canto=.0022):
    grande, medio, fino = n.ruido(3.2, 4), n.ruido(24, 6, .6), n.ruido(160, 4, .6)
    borde, redondo = n.canto(canto)
    ao = n.oclusion(.035)
    viejo = n.paso(n.suma(grande, n.por(medio, .25)), .45, .85, 0, .8 * amarillo)
    tono = n.mezcla(viejo, c, n.mezcla(1., c, (.94, .80, .54), 'MULTIPLY'))
    if letras is not None:
        tono = n.mezcla(n.por(n.imagen(letras), .92), tono, tinta)
    roce = n.paso(n.suma(n.por(medio, .5), n.por(fino, .5), n.por(borde, .8)), .66, .72)
    tono = n.mezcla(n.por(roce, .35), tono, (.10, .085, .065))
    mugre = n.m('MULTIPLY', n.suma(n.por(n.m('SUBTRACT', 1., ao), 1.25), n.por(n.paso(n.ruido(7, 8, .68), .56, .74), .30)), sucio, k=True)
    tono = n.mezcla(n.por(mugre, .75), tono, (.062, .048, .030))
    raya = n.rayas(11, .7)
    ru = n.m('ADD', n.suma(rug, n.por(n.m('SUBTRACT', medio, .5), .3), n.por(mugre, .2)), n.por(raya, .1), k=True)
    h = n.suma(n.por(n.ruido(1500, 2, .5), .00009 * grano), n.por(raya, -.00005))
    return tono, ru, 0., h, redondo, ao


def cromado(n, c=(.52, .51, .49), rug=.20, picado=1., marca=None):
    medio, fino = n.ruido(18, 7, .65), n.ruido(210, 4, .6)
    borde, redondo = n.canto(.002)
    ao = n.oclusion(.03)
    pic = n.m('MULTIPLY', n.paso(n.suma(n.por(medio, .6), n.por(fino, .4), n.por(n.m('SUBTRACT', 1., ao), .08)), .585, .64), picado, k=True)
    roza = n.rayas(5, .58)
    tono = n.mezcla(n.por(n.m('SUBTRACT', 1., ao), .6), c, (.09, .08, .07))
    if marca is not None:
        tono = n.mezcla(n.imagen(marca), tono, (.015, .015, .015))
    tono = n.mezcla(pic, tono, (.11, .055, .026))
    ru = n.suma(rug, n.por(medio, .22), n.por(pic, .45), n.por(roza, .15))
    return tono, ru, n.m('SUBTRACT', 1., n.por(pic, .9)), n.suma(n.por(pic, -.00012), n.por(roza, -.00004), n.por(fino, .00002)), redondo, ao


def goma(n, c=(.018, .018, .018), rug=.72):
    medio = n.ruido(30, 6)
    ao = n.oclusion(.04)
    _, redondo = n.canto(.002)
    polvo = n.por(n.paso(n.ruido(6, 7, .65), .45, .75), .5)
    return n.mezcla(polvo, c, (.075, .068, .058)), n.suma(rug, n.por(medio, .2)), 0., n.por(n.ruido(700, 2), .00006), redondo, ao


def carton(n, etiqueta=None, cinta=False):
    grande, fibra = n.ruido(5, 5), n.ruido(1, 5, .7, n.escalar(n.P, (60, 60, 420)))
    borde, redondo = n.canto(.004)
    ao = n.oclusion(.05)
    onda = n.t.nodes.new('ShaderNodeSeparateXYZ')
    n.t.links.new(n.P, onda.inputs[0])
    canal = n.m('SINE', n.por(onda.outputs[0], 2 * np.pi / .0065))
    tono = n.mezcla(n.paso(fibra, .3, .7), (.30, .185, .095), (.41, .265, .145))
    tono = n.mezcla(n.paso(n.suma(n.ruido(14, 7, .65), n.por(borde, .7)), .60, .74, 0, .6), tono, (.21, .125, .065))
    ru, h = n.suma(.82, n.por(grande, .1)), n.suma(n.por(canal, .00012), n.por(grande, .0055), n.por(fibra, .0002))
    if cinta:
        tono, ru = n.mezcla(n.paso(grande, .4, .7), (.24, .145, .055), (.33, .21, .09)), n.suma(.16, n.por(n.ruido(40, 5), .2))
        h = n.suma(n.por(canal, .00005), n.por(n.ruido(26, 5, .6), .0016))
    if etiqueta is not None:
        tono, ru, h = n.mezcla(n.por(n.paso(n.ruido(20, 6), .5, .8), .3), n.imagen(etiqueta), (.35, .30, .22)), .6, n.por(n.ruido(30, 3), .0008)
    return tono, ru, 0., h, redondo, ao


def material(nombre):
    f, op = acabados[nombre]
    m = bpy.data.materials.new('H_' + nombre)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    n = Nodos(m)
    color, ru, me, h, redondo, ao = f(n, **op)
    n.c = n.t.nodes.new('ShaderNodeCombineColor')
    for i, x in enumerate((ao, ru, me)):
        n.poner(n.c.inputs[i], x)
    n.e = n.t.nodes.new('ShaderNodeEmission')
    n.b = n.t.nodes.new('ShaderNodeBsdfDiffuse')
    n.t.links.new(n.bulto(h, redondo), n.b.inputs['Normal'])
    n.s = n.t.nodes.new('ShaderNodeOutputMaterial')
    n.color = color
    n.i = n.t.nodes.new('ShaderNodeTexImage')
    n.t.nodes.active = n.i
    return m, n


def gpu(spp):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == 'OPTIX'
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'GPU', spp, False


def hornear(nombre, piezas, res, mat, defs, spp=64):
    if BORRADOR:
        res, spp = res // 4, 8
    usados = sorted({x for p in piezas for x in p.m})
    v = np.concatenate([np.array(p.v) for p in piezas])[:, [0, 2, 1]]
    assert np.isfinite(v).all(), ('puntos sin valor', nombre)
    caras, mats, uv, k = [], [], [], 0
    for p in piezas:
        caras += [[i + k for i in f] for f in p.f]
        mats += [usados.index(x) for x in p.m]
        uv += [np.asarray(q, float) for q in p.uv]
        k += len(p.v)
    uv = np.concatenate(uv).astype(np.float32)
    fuente = Path(__file__).read_text(encoding='utf8').split('def material(')[0]
    def opciones(x):
        f, o = acabados[x]
        return [f.__name__, {a: (hashlib.md5(np.array(b.pixels[:], np.float32).tobytes()).hexdigest() if isinstance(b, bpy.types.Image) else b) for a, b in o.items()}]
    clave = hashlib.md5(v.round(5).tobytes() + json.dumps([caras, mats, [opciones(x) for x in usados], res, spp, VERSION, fuente]).encode() + uv.round(5).tobytes()).hexdigest()
    CACHE.mkdir(parents=True, exist_ok=True)
    guardado = CACHE / (nombre + '.npz')
    ficheros = {t: TEX / f'T_H_{nombre}_{t}.png' for t in 'CNM'}
    if guardado.exists() and all(f.exists() for f in ficheros.values()) and (z := np.load(guardado))['clave'] == clave:
        nuevas, normales = z['uv'], z['n']
        print('HORNO', nombre, 'sin cambios')
    else:
        me = bpy.data.meshes.new('horno')
        me.from_pydata(v.tolist(), [], caras)
        hechos = [material(x) for x in usados]
        for m, _ in hechos:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', mats)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel())
        me.uv_layers.new(name='Horno')
        me.uv_layers.active = me.uv_layers['Horno']
        me.uv_layers['Horno'].active_render = True
        bm = bmesh.new()
        bm.from_mesh(me)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(4) < np.radians(50)
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new('horno', me)
        bpy.context.collection.objects.link(o)
        otros = [x for x in bpy.context.scene.objects if x is not o and not x.hide_render]
        for x in otros:
            x.hide_render = True
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=np.radians(50), island_margin=0, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(margin_method='FRACTION', margin=3. / res, rotate=True, shape_method='AABB')
        bpy.ops.object.mode_set(mode='OBJECT')
        w = o.modifiers.new('w', 'WEIGHTED_NORMAL')
        w.keep_sharp = True
        gpu(spp)
        s = bpy.context.scene
        s.render.bake.margin = 4 if BORRADOR else 10
        s.render.bake.margin_type = 'EXTEND'
        nl = len(me.loops)
        for t in 'CMN':
            im = bpy.data.images.new('b', res, res, alpha=False)
            im.colorspace_settings.name = 'sRGB' if t == 'C' else 'Non-Color'
            for m, n in hechos:
                n.i.image = im
                if t == 'N':
                    n.t.links.new(n.b.outputs[0], n.s.inputs[0])
                else:
                    n.t.links.new(n.e.outputs[0], n.s.inputs[0])
                    for l in list(n.e.inputs[0].links):
                        n.t.links.remove(l)
                    n.poner(n.e.inputs[0], n.color if t == 'C' else n.c.outputs[0])
            bpy.ops.object.bake(type='NORMAL' if t == 'N' else 'EMIT')
            im.filepath_raw, im.file_format = str(ficheros[t]), 'PNG'
            im.save()
            assert t != 'C' or np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3].max() > .01, ('horneado vacío', nombre)
            bpy.data.images.remove(im)
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        normales = np.empty(nl * 3, np.float32)
        ev.corner_normals.foreach_get('vector', normales)
        normales = normales.reshape(-1, 3)
        nuevas = np.empty(nl * 2, np.float32)
        me.uv_layers['Horno'].data.foreach_get('uv', nuevas)
        nuevas = nuevas.reshape(-1, 2)
        bpy.data.objects.remove(o)
        for m, _ in hechos:
            bpy.data.materials.remove(m)
        for x in otros:
            x.hide_render = False
        np.savez(guardado, clave=clave, uv=nuevas, n=normales)
        print('HORNO', nombre, res, 'hecho')
    # Las piezas pasan a tener un solo material.
    m = mat('h_' + nombre, tex=None)
    defs['X_h_' + nombre]['horno'] = 'T_H_' + nombre
    vista(m, ficheros)
    i = 0
    for p in piezas:
        for j, f in enumerate(p.f):
            p.uv[j] = nuevas[i:i + len(f)]
            p.no.append(normales[i:i + len(f)])
            i += len(f)
        p.m = ['h_' + nombre] * len(p.f)


def vista(m, ficheros):
    """El mismo material, para los renders de Blender."""
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    def im(k):
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(str(ficheros[k]))
        n.image.colorspace_settings.name = 'sRGB' if k == 'C' else 'Non-Color'
        return n.outputs[0]
    t.links.new(im('C'), b.inputs['Base Color'])
    s = t.nodes.new('ShaderNodeSeparateColor')
    t.links.new(im('M'), s.inputs[0])
    t.links.new(s.outputs[1], b.inputs['Roughness'])
    t.links.new(s.outputs[2], b.inputs['Metallic'])
    n = t.nodes.new('ShaderNodeNormalMap')
    t.links.new(im('N'), n.inputs['Color'])
    t.links.new(n.outputs[0], b.inputs['Normal'])
