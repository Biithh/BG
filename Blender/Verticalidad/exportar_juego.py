"""Pasa Las Fosas y El Atrio al juego. Se ejecuta dentro de salas.py:

    blender -b --factory-startup --python-exit-code 1 -P salas.py -- exportar

Junta la geometría por material, hornea en los vértices la luz de Cycles y escribe en Assets/Verticalidad:
salas.bytes (mallas y colisión), salas.json (materiales, puertas, lámparas, cajas y pasos) y Texturas/.
Coordenadas de Unity relativas a la pieza: x = x, y = z, z = y de Blender.
"""
import json, math, shutil, struct, time
import bmesh
import bpy
import numpy as np
from mathutils import Vector

T0 = time.time()
DESTINO = RAIZ / 'Assets' / 'Verticalidad'
(DESTINO / 'Texturas').mkdir(parents=True, exist_ok=True)
ARISTA = .4                                     # arista máxima de lo que se ilumina por vértices
MUESTRAS = 384


def marca(t):
    print(f'T {time.time() - T0:6.1f} s  {t}', flush=True)


def U(p):
    return (p[0], p[2], p[1])


# ------------------------------------------------------------ puertas
puertas = []
for d in PUERTAS_PUESTAS:
    if d['lejos']:                              # arriba no se llega: van fijas y muy aligeradas
        for o in d['objetos']:
            o.data = adelgaza(o.data.copy(), .12)
        continue
    g = math.radians(d['giro'])
    frente = (math.sin(g), -math.cos(g))        # hacia dónde mira la cara buena
    puertas.append(dict(x=d['cx'] - frente[0] * .131 + (X_ATRIO), y=d['z'], z=d['cy'] - frente[1] * .131,
                        fx=frente[0], fz=frente[1], moho=d['variante'] == 'Moho'))
    for o in d['objetos']:                      # en el juego es la puerta que se abre con E
        bpy.data.objects.remove(o)
bpy.context.view_layer.update()

# ------------------------------------------------------------ cajas de los muebles
mallas = [o for o in list(SALA1.objects) + list(SALA2.objects) if o.type == 'MESH']
cajas = []
for o in mallas:
    if o.get('g') != 'hab_atrezo' or o.get('sin_caja'):
        continue
    p = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    lo, hi = p.min(0), p.max(0)
    d = hi - lo
    if d[2] < .09 or min(d[0], d[1]) < .045 or lo[2] - (PISO if lo[2] > 1 else 0) > 1.2:
        continue                                # alfombras, cuadros y lo que cuelga
    c, t = (lo + hi) / 2, d
    cajas.append(dict(x=float(c[0]), y=float(c[2]), z=float(c[1]), w=float(t[0]), h=float(t[2]), d=float(t[1])))

# ------------------------------------------------------------ cubos por material
def lienzo(mat):
    """La pintura de un cuadro: sus esquinas quedan bajo el marco, así que no vale iluminarla solo por ellas."""
    return any(n.type == 'TEX_IMAGE' and n.image and ('canvas' in n.image.filepath or 'artwork' in n.image.filepath)
               for n in mat.node_tree.nodes)


def luz_pareja(me, luz):
    """Cada cuadro entero, con la luz de su parte descubierta."""
    padre = list(range(len(me.vertices)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = i = padre[padre[i]]
        return i

    for p in me.polygons:
        for v in p.vertices[1:]:
            padre[raiz(v)] = raiz(p.vertices[0])
    islas = {}
    for i in range(len(me.vertices)):
        islas.setdefault(raiz(i), []).append(i)
    for ids in islas.values():
        luz[ids] = np.percentile(luz[ids], 85, axis=0)


sueltos = {n for n in PROTOS if not n.startswith('mio_')}   # modelos densos: no hace falta partirlos
cubos, col_v, col_t = {}, [], []
for o in mallas:
    me, m = o.data, o.matrix_world
    me.calc_loop_triangles()
    nm = m.to_3x3().inverted_safe().transposed()
    pos = [m @ v.co for v in me.vertices]
    nor = me.corner_normals
    uvs = me.uv_layers.active.uv if me.uv_layers.active else None
    denso = o.name.split('.')[0] in sueltos or o.name.startswith('puerta')
    espejo = m.to_3x3().determinant() < 0
    for t in me.loop_triangles:
        mat = me.materials[t.material_index]
        c = cubos.setdefault((mat.name, denso and not lienzo(mat)), dict(mat=mat, v=[], f=[], i={}))
        cara = []
        for li in t.loops:
            p = pos[me.loops[li].vertex_index]
            n = (nm @ Vector(nor[li].vector)).normalized()
            uv = uvs[li].vector if uvs else (0, 0)
            clave = (round(p.x, 4), round(p.y, 4), round(p.z, 4), round(n.x, 1), round(n.y, 1), round(n.z, 1),
                     round(uv[0], 4), round(uv[1], 4))
            k = c['i'].get(clave)
            if k is None:
                k = c['i'][clave] = len(c['v'])
                c['v'].append((p.copy(), n, (uv[0], uv[1])))
            cara.append(k)
        if espejo:
            cara.reverse()
        if len(set(cara)) == 3:
            c['f'].append(cara)
    # colisión: la arquitectura (los muebles van por cajas; las puertas y las lámparas no chocan)
    if o.get('g') not in ('hab_atrezo', 'panel', 'hab_panel') and not o.name.startswith(('puerta', 'marco', 'tubo')):
        base = len(col_v)
        col_v += [U(p) for p in pos]
        col_t += [(base + t.vertices[0], base + t.vertices[2], base + t.vertices[1]) for t in me.loop_triangles]
for o in mallas:
    bpy.data.objects.remove(o)
marca(f'{len(cubos)} cubos')

horno = bpy.data.collections.new('Horno')
escena.collection.children.link(horno)
objetos = []
for k, ((nombre, denso), c) in enumerate(sorted(cubos.items())):
    me = bpy.data.meshes.new(f'cubo{k}')
    me.from_pydata([v[0] for v in c['v']], [], c['f'])
    capa = me.uv_layers.new(name='UVMap')
    capa.data.foreach_set('uv', [q for f in c['f'] for i in f for q in c['v'][i][2]])
    me.materials.append(c['mat'])
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.normals_split_custom_set_from_vertices([v[1] for v in c['v']])
    fino = lienzo(c['mat'])
    if not denso and not nombre.startswith(('V_Tubo', 'V_Marco', 'V_Negro')):
        def tope(e):            # fino junto al suelo, de metro en metro hasta -12 y sin partir en lo hondo
            alto = max(v.co.z for v in e.verts)
            if fino:
                return .08
            return ARISTA if alto > -1 else ARISTA * 2.5 if alto > -11.9 else 1e9
        bm = bmesh.new()
        bm.from_mesh(me)
        for _ in range(9):
            largas = [e for e in bm.edges if e.calc_length() > tope(e)]
            if not largas:
                break
            bmesh.ops.subdivide_edges(bm, edges=largas, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
    me.color_attributes.new('luz', 'FLOAT_COLOR', 'POINT')
    o = bpy.data.objects.new(me.name, me)
    horno.objects.link(o)
    objetos.append((o, c['mat'], denso))
marca(f'vértices {sum(len(o.data.vertices) for o, _m, _d in objetos)}')

# ------------------------------------------------------------ hornear
escena.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
escena.cycles.device = 'GPU'
escena.cycles.samples = MUESTRAS
escena.cycles.max_bounces = 8
escena.cycles.sample_clamp_indirect = 8
escena.render.bake.target = 'VERTEX_COLORS'
bpy.ops.object.select_all(action='DESELECT')
for o, _m, _d in objetos:
    o.select_set(True)
bpy.context.view_layer.objects.active = objetos[0][0]
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
marca('horneado')


# ------------------------------------------------------------ materiales
def imagen_de(socket):
    """La foto que alimenta un enchufe, subiendo por los enlaces."""
    pila = [l.from_node for l in socket.links]
    while pila:
        n = pila.pop(0)
        if n.type == 'TEX_IMAGE' and n.image:
            return n
        pila += [l.from_node for e in n.inputs for l in e.links]
    return None


def material_juego(mat):
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    base = bsdf.inputs['Base Color']
    d = dict(nombre=mat.name.replace('V_', ''), textura='', color=[1, 1, 1], escala=1.0, emision=0.0)
    foto = imagen_de(base)
    if foto:
        ruta = Path(bpy.path.abspath(foto.image.filepath, library=foto.image.library)).resolve()
        if DESTINO.parent in ruta.parents:
            d['textura'] = ruta.relative_to(RAIZ).as_posix()
        else:
            copia = DESTINO / 'Texturas' / ruta.name
            if not copia.exists() or ruta.stat().st_mtime > copia.stat().st_mtime:
                shutil.copyfile(ruta, copia)
            d['textura'] = copia.relative_to(RAIZ).as_posix()
        for n in mat.node_tree.nodes:
            if n.type == 'VECT_MATH' and n.operation == 'MULTIPLY' and not n.inputs[1].is_linked:
                d['color'] = list(n.inputs[1].default_value)
            if n.type == 'VECT_MATH' and n.operation == 'SCALE' and not n.inputs['Scale'].is_linked:
                d['escala'] = n.inputs['Scale'].default_value
    else:
        d['color'] = list(base.default_value)[:3]
    if bsdf.inputs['Emission Strength'].default_value > 0 and max(list(bsdf.inputs['Emission Color'].default_value)[:3]) > 0:
        d['emision'] = bsdf.inputs['Emission Strength'].default_value
        d['color'] = list(bsdf.inputs['Emission Color'].default_value)[:3]
    return d


# ------------------------------------------------------------ escribir
blob = bytearray()
materiales = []
for o, mat, denso in objetos:
    me = o.data
    n = len(me.vertices)
    pos = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', pos)
    pos = pos.reshape(n, 3)
    luz = np.empty(n * 4, np.float32)
    me.color_attributes['luz'].data.foreach_get('color', luz)
    luz = luz.reshape(n, 4)[:, :3]
    if lienzo(mat):
        luz_pareja(me, luz)
    me.calc_loop_triangles()
    tris = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', tris)
    tris = tris.reshape(-1, 3)
    if not denso:                               # una pasada de suavizado contra el grano
        suma, cuenta = luz.copy(), np.ones(n)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            np.add.at(suma, tris[:, a], luz[tris[:, b]])
            np.add.at(suma, tris[:, b], luz[tris[:, a]])
            np.add.at(cuenta, tris[:, a], 1)
            np.add.at(cuenta, tris[:, b], 1)
        luz = (suma / cuenta[:, None]).astype(np.float32)
    nor = np.empty(n * 3, np.float32)
    me.vertex_normals.foreach_get('vector', nor)
    nor = nor.reshape(n, 3)
    uv = np.zeros((n, 2), np.float32)
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', lv)
    luv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.uv.foreach_get('vector', luv)
    uv[lv] = luv.reshape(-1, 2)
    fosa = pos[:, 0] < ANCHO_F + 2
    hondo = np.where(fosa & (pos[:, 2] < -.2), np.clip(1 + pos[:, 2] / 32.0, 0, 1) ** 1.4, 1.0)     # pozos: a los 32 m ya no se ve nada
    luz = (luz * hondo[:, None]).astype(np.float32)
    # La luz de Cycles muere a los pocos metros y la caída sería a ciegas: un resto que baja hasta unos
    # 40 m, distinto en cada cara para que las esquinas se lean.
    bajo = fosa & (pos[:, 2] < -.2)
    arriba = bajo & (pos[:, 2] > -1.2) & (pos[:, 2] < -.8)
    if arriba.any():
        cara = np.select([nor[:, 0] > .5, nor[:, 0] < -.5, nor[:, 1] > .5], [1.0, .7, .85], .58)
        resto = luz[arriba].mean(0) * (np.clip(1 + pos[:, 2] / 46.0, 0, 1) ** 2.2 * cara)[:, None] * .85
        luz = np.where(bajo[:, None], np.maximum(luz, resto), luz).astype(np.float32)
    d = material_juego(mat)
    d['nv'], d['ni'] = n, tris.size
    materiales.append(d)
    blob += pos[:, [0, 2, 1]].tobytes() + nor[:, [0, 2, 1]].tobytes() + uv.tobytes() + luz.tobytes()
    blob += tris[:, [0, 2, 1]].astype(np.int32).tobytes()
blob += struct.pack('<ii', len(col_v), len(col_t) * 3)
blob += np.array(col_v, np.float32).tobytes() + np.array(col_t, np.int32).tobytes()
(DESTINO / 'salas.bytes').write_bytes(bytes(blob))

# ------------------------------------------------------------ lámparas y pasos
lamparas = [dict(x=o.location.x, y=o.location.z, z=o.location.y)
            for o in list(SALA1.objects) + list(SALA2.objects) if o.type == 'LIGHT' and o.data.type == 'AREA']
for q in lamparas:                              # la colocación del atrio no mueve .location
    pass
lamparas = [dict(x=o.matrix_world.translation.x, y=o.matrix_world.translation.z, z=o.matrix_world.translation.y)
            for o in list(SALA1.objects) + list(SALA2.objects) if o.type == 'LIGHT' and o.data.type == 'AREA']

CX = ANCHO_F / 2


def paso(nombre, x0, y0, x1, y1, destino=None, mira=0.0, atrio=False, alto=2.3):
    """Caja que, al pisarla, lleva a destino (en la pieza) o, sin destino, a la zona amarilla."""
    dx = X_ATRIO if atrio else 0.0
    d = dict(nombre=nombre, x=(x0 + x1) / 2 + dx, y=alto / 2, z=(y0 + y1) / 2, w=x1 - x0, h=alto, d=y1 - y0,
             amarilla=destino is None, tx=0.0, ty=0.0, tz=0.0, mira=mira)
    if destino:
        d.update(tx=destino[0], ty=.05, tz=destino[1])
    return d


FOSAS_DENTRO = (CX, 1.3)
pasos = [
    paso('salir', 6.2, -7.0, 7.8, -6.3, atrio=True),
    paso('a_fosas', 4.18, 28.1, 5.62, 28.75, FOSAS_DENTRO, atrio=True),
    paso('fosas_volver', CX - .8, -.75, CX + .8, -.12, (X_ATRIO + 4.9, 26.3), mira=180),
    paso('fosas_salida', CX - .8, LARGO_F + .12, CX + .8, LARGO_F + .75),
    paso('oeste', -12.45, 11.2, -11.8, 13.0, atrio=True),
    paso('este_norte', 21.7, 15.3, 23.5, 15.95, atrio=True),
    paso('este_sur', 21.7, 2.05, 23.5, 2.7, atrio=True),
    paso('zigzag', 15.7, 25.3, 17.5, 25.95, atrio=True),
]
datos = dict(materiales=materiales, puertas=puertas, lamparas=lamparas, cajas=cajas, pasos=pasos,
             entrada=dict(x=X_ATRIO + 7.0, y=.05, z=-4.6, mira=0.0),
             fosas=dict(x0=0, z0=0, x1=ANCHO_F, z1=LARGO_F, x=FOSAS_DENTRO[0], z=FOSAS_DENTRO[1]))
(DESTINO / 'salas.json').write_text(json.dumps(datos), encoding='utf-8')
marca(f"FIN materiales {len(materiales)} triángulos {sum(m['ni'] for m in materiales) // 3} "
      f"colisión {len(col_t)} cajas {len(cajas)} puertas {len(puertas)} lámparas {len(lamparas)} "
      f"bytes {len(blob)}")
