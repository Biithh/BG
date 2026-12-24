"""Pasa Almacenes Lucero al juego. Se ejecuta dentro de tienda.py:

    blender -b --factory-startup --python-exit-code 1 -P tienda.py -- exportar

Simplifica los modelos, junta la geometría por material, hornea en los vértices la luz de Cycles y escribe
Assets/Tienda (tienda.bytes, tienda.json, Texturas/). Lo monta Assets/Editor/TiendaMontaje.cs.
Coordenadas de Unity relativas a la pieza: x = x, y = z, z = y de Blender. La portada del Nivel 0 va aparte,
centrada en su pie y mirando a +Z de Unity.
"""
import json, struct, time
import bmesh

T0 = time.time()
DESTINO = RAIZ / 'Assets' / 'Tienda'
(DESTINO / 'Texturas').mkdir(parents=True, exist_ok=True)
ARISTA, MUESTRAS = .35, 96
PORTADA_X = 100.0                                    # dónde se hornea la portada, lejos de la tienda


def marca(t):
    print(f'T {time.time() - T0:6.1f} s  {t}', flush=True)


# ------------------------------------------------------------ la portada del Nivel 0 y la puerta de cinta
MATS['Cinta'] = material('Cinta', (.02, .30, 1.0), rugoso=.55)
desgarro = random.Random(5)


def cinta(a, b, y, ancho=.048):
    """Una tira de cinta de carrocero pegada a la pared, de a a b (x, z): algo torcida y rasgada en las puntas."""
    a, b = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
    eje = (b - a).normalized()
    lado = Vector((-eje.z, 0, eje.x))
    n, m = max(2, int((b - a).length / .06)), 5
    fase = desgarro.uniform(0, 6)
    verts, uvs = [], []
    for i in range(n + 1):
        t = i / n
        desvio = .004 * math.sin(t * 5 + fase) + .002 * math.sin(t * 13 + fase * 2)
        for k in range(m):
            s = k / (m - 1) - .5
            p = a.lerp(b, t) + lado * (desvio + s * ancho + desgarro.uniform(-.0008, .0008))
            if i in (0, n):
                p += eje * desgarro.uniform(-.011, .011)
            p.y = y + desgarro.uniform(0, .0007)             # arrugas
            verts.append(p)
            uvs.append((t * (b - a).length, s * ancho))
    caras = []
    for i in range(n):
        for k in range(m - 1):
            c = [i * m + k, (i + 1) * m + k, (i + 1) * m + k + 1, i * m + k + 1]
            if (verts[c[1]] - verts[c[0]]).cross(verts[c[2]] - verts[c[0]]).y < 0:
                c.reverse()                                  # de cara a la tienda (+Y)
            caras.append(tuple(c))
    objeto('cinta', [tuple(v) for v in verts], caras, 'Cinta', COSAS, [[uvs[j] for j in c] for c in caras])


def puerta_cinta(x):
    """El hueco marcado con cinta azul en una pared que mira a +Y."""
    antes = set(S.collection.all_objects)
    cinta((x - .50, .085), (x - .512, 2.165), .0025)
    cinta((x + .492, .004), (x + .505, 2.215), .0025)
    cinta((x - .548, 2.108), (x + .598, 2.15), .0042)
    return set(S.collection.all_objects) - antes


puerta_cinta(18.0)                                   # la salida, en el aparcamiento
LA_PORTADA = puerta_cinta(PORTADA_X)                 # la entrada, en el Nivel 0
# pared, suelo y luz de apoyo para hornear la portada del Nivel 0 (no se exportan)
APOYO = [objeto('apoyo', [(PORTADA_X - 3, -.001, 0), (PORTADA_X + 3, -.001, 0), (PORTADA_X + 3, -.001, 3.2), (PORTADA_X - 3, -.001, 3.2)],
                [(0, 1, 2, 3)], 'Papel', SALAS, [[(0, 0), (6, 0), (6, 3.2), (0, 3.2)]]),
         objeto('apoyo', [(PORTADA_X - 3, 0, -.001), (PORTADA_X + 3, 0, -.001), (PORTADA_X + 3, 3, -.001), (PORTADA_X - 3, 3, -.001)],
                [(0, 1, 2, 3)], 'Moqueta', SALAS, [[(0, 0), (6, 0), (6, 3), (0, 3)]])]
area(PORTADA_X - .8, 1.6, 2.8, 16, (1, .9, .66), .8)
area(PORTADA_X + .9, 1.9, 2.8, 10, (1, .9, .66), .8)
lamparas = [o.location for o in LUCES.objects if o.type == 'LIGHT' and o.location.x < 50 and o.location.z > 3]
bpy.context.view_layer.update()

# ------------------------------------------------------------ arrays de una malla
CUBOS = {}                                           # (grupo, material) -> lista de (pos, nor, uv, tris)
# Lo colgado: sus lienzos tienen las esquinas bajo el marco, así que cada pieza lleva una sola luz.
COLGADOS = {'fancy_picture_frame_01', 'hanging_picture_frame_02', 'hanging_picture_frame_03', 'ornate_mirror_01', 'wall_clock',
            'standing_picture_frame_01'}
PAREJOS = []                                         # por cada pieza colgada: [(cubo, trozo)]


def sacar(me):
    """De una malla evaluada: por material, sus vértices (posición, normal, uv) y triángulos."""
    me.calc_loop_triangles()
    nl, nt = len(me.loops), len(me.loop_triangles)
    if not nt:
        return []
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    lv = np.empty(nl, np.int32)
    me.loops.foreach_get('vertex_index', lv)
    nor = np.empty(nl * 3, np.float32)
    me.corner_normals.foreach_get('vector', nor)
    uv = np.zeros(nl * 2, np.float32)
    if me.uv_layers.active:
        me.uv_layers.active.uv.foreach_get('vector', uv)
    tri = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get('loops', tri)
    mi = np.empty(nt, np.int32)
    me.loop_triangles.foreach_get('material_index', mi)
    co, nor, uv, tri = co.reshape(-1, 3), nor.reshape(-1, 3), uv.reshape(-1, 2), tri.reshape(-1, 3)
    sale = []
    for k in np.unique(mi):
        mat = me.materials[k] if k < len(me.materials) else None
        if mat is None:
            continue
        loops = tri[mi == k].ravel()
        clave = np.c_[lv[loops], np.round(nor[loops] * 20), np.round(uv[loops] * 4096)].astype(np.int64)
        _, primero, donde = np.unique(clave, axis=0, return_index=True, return_inverse=True)
        u = loops[primero]
        sale.append((mat, co[lv[u]], nor[u], uv[u], donde.reshape(-1, 3).astype(np.int32)))
    return sale


def echar(grupo, partes, m):
    """Añade las partes, movidas con la matriz m, a sus cubos. Devuelve dónde ha quedado cada una."""
    donde = []
    M = np.array(m.to_3x3(), np.float32)
    t = np.array(m.translation, np.float32)
    N = np.array(m.to_3x3().inverted_safe().transposed(), np.float32)
    for mat, pos, nor, uv, tri in partes:
        if mat.name.lower().endswith('_glass'):      # el cristal de cuadros y relojes saldría opaco
            continue
        n = nor @ N.T
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        cubo = CUBOS.setdefault((grupo, mat.name), [mat, []])[1]
        donde.append(((grupo, mat.name), len(cubo)))
        cubo.append((pos @ M.T + t, n, uv, tri))
    return donde


# ------------------------------------------------------------ los modelos colocados, simplificados
usos = {}
for pieza, _m in PUESTOS:
    usos[DE_QUIEN[id(pieza)]] = usos.get(DE_QUIEN[id(pieza)], 0) + 1


def presupuesto(nombre, pieza):
    lado = max(pieza[1])
    if nombre == 'cardboard_box_01':
        return 60
    if 'shelves' in nombre or 'bookshelf' in nombre:
        return 2200
    if nombre in COLGADOS:
        return 600
    if lado < .8:
        return 200 if usos[nombre] >= 8 else 600
    return 900 if usos[nombre] >= 20 else 3500


SIMPLE = {}


def simplificado(pieza):
    if id(pieza) in SIMPLE:
        return SIMPLE[id(pieza)]
    mats, bm = [], bmesh.new()
    for me, propia in pieza[0]:
        tmp = me.copy()
        tmp.transform(propia)
        remap = []
        for m in tmp.materials:
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        mi = np.empty(len(tmp.polygons), np.int32)
        tmp.polygons.foreach_get('material_index', mi)
        if remap:
            tmp.polygons.foreach_set('material_index', np.array(remap, np.int32)[np.minimum(mi, len(remap) - 1)])
        for capa in tmp.uv_layers:                   # al juntar, las capas tienen que llamarse igual
            capa.name = 'UVMap'
            break
        antes = len(bm.faces)
        indices = np.empty(len(tmp.polygons), np.int32)
        tmp.polygons.foreach_get('material_index', indices)
        bm.from_mesh(tmp)
        bm.faces.ensure_lookup_table()
        for k, f in enumerate(bm.faces[antes:]):
            f.material_index = int(indices[k])
        bpy.data.meshes.remove(tmp)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    nueva = bpy.data.meshes.new('simple')
    bm.to_mesh(nueva)
    bm.free()
    for m in mats:
        nueva.materials.append(m)
    o = bpy.data.objects.new('simple', nueva)
    S.collection.objects.link(o)
    nombre = DE_QUIEN[id(pieza)]
    tris = sum(len(p.vertices) - 2 for p in nueva.polygons)
    meta = presupuesto(nombre, pieza)
    if tris > meta:
        o.modifiers.new('d', 'DECIMATE').ratio = meta / tris
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.set_sharp_from_angle(angle=math.radians(40))
    SIMPLE[id(pieza)] = sacar(me)
    bpy.data.meshes.remove(me)
    bpy.data.objects.remove(o)
    return SIMPLE[id(pieza)]


for pieza, m in PUESTOS:
    donde = echar('tienda', simplificado(pieza), m)
    if DE_QUIEN[id(pieza)] in COLGADOS:
        PAREJOS.append(donde)
marca(f'{len(PUESTOS)} cosas colocadas, {len(SIMPLE)} modelos simplificados')

# ------------------------------------------------------------ la obra y lo hecho a mano
for o in list(S.collection.all_objects):
    if o.type == 'FONT':
        o.data.resolution_u, o.data.bevel_depth = 2, 0
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
col_v, col_t = [], []
propios = [o for o in list(S.collection.all_objects) if o.type in ('MESH', 'CURVE', 'FONT') and o.name.split('.')[0] != 'x' and o not in APOYO]
for o in propios:
    grupo = 'portal' if o in LA_PORTADA else 'tienda'
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    nombres = [c.name for c in o.users_collection]
    obra = 'salas' in nombres or 'techos' in nombres
    if o.type == 'MESH' and o.name.split('.')[0] not in ('tubo',):
        bm = bmesh.new()
        bm.from_mesh(me)
        for _ in range(10):
            largas = [e for e in bm.edges if e.calc_length() > ARISTA]
            if not largas:
                break
            bmesh.ops.subdivide_edges(bm, edges=largas, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        if o.name.split('.')[0] == 'Moqueta':       # bajo el sintasol no se ve
            tapadas = [f for f in bm.faces if f.normal.z > .9 and abs(f.calc_center_median().z) < .002 and f.calc_center_median().y > 13.55
                       and f.calc_center_median().x < 50]
            bmesh.ops.delete(bm, geom=tapadas, context='FACES')
        bm.to_mesh(me)
        bm.free()
    partes = sacar(me)
    m = o.matrix_world
    echar(grupo, partes, m)
    if obra and grupo == 'tienda':
        for _mat, pos, _n, _uv, tri in partes:
            base = len(col_v)
            col_v += [(float(p[0]), float(p[2]), float(p[1])) for p in (m @ Vector(q) for q in pos.tolist())]
            col_t += [(base + a, base + c, base + b) for a, b, c in tri.tolist()]
    bpy.data.meshes.remove(me)
marca(f'{len(propios)} piezas de obra')

# cajas de lo que no es arquitectura
for x0, x1 in ((3.0, 13.4), (22.6, 33.0)):
    bloquea(x0, 13.14, .5, x1, 13.24, 3.1)           # escaparates
for x0, x1 in ((15.6, 16.8), (19.2, 20.4)):
    bloquea(x0, 13.1, 0, x1, 13.24, 3.2)             # las hojas fijas de la entrada
for x in (14.2, 21.1):
    bloquea(x, 12.25, 0, x + .7, 12.9, 4.1)
for x0, x1, z0, z1 in ((0, 3.0, 0, 3.1), (13.4, 15.6, 0, 3.2), (20.4, 22.6, 0, 3.2), (33.0, 36, 0, 3.1), (3.0, 13.4, 0, .55), (22.6, 33.0, 0, .55)):
    bloquea(x0, 12.9, z0, x1, 13.0, z1)

# ------------------------------------------------------------ una malla por material
bpy.data.batch_remove(propios + APOYO[:0] + [o for o in S.collection.all_objects if o.type in ('MESH', 'CURVE', 'FONT') and o.name.split('.')[0] == 'x'])
horno = bpy.data.collections.new('Horno')
S.collection.children.link(horno)
objetos = []
for (grupo, nombre), (mat, trozos) in sorted(CUBOS.items()):
    base, pos, nor, uv, tri = 0, [], [], [], []
    for p, n, u, t in trozos:
        pos.append(p)
        nor.append(n)
        uv.append(u)
        tri.append(t + base)
        base += len(p)
    pos, nor, uv, tri = np.concatenate(pos), np.concatenate(nor), np.concatenate(uv), np.concatenate(tri)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    objetos.append((mat, grupo, nombre, pos, nor, uv, tri))


def malla_de(nombre, lista):
    """Una sola malla con varios materiales: se hornea de una vez."""
    pos = np.concatenate([x[3] for x in lista]).astype(np.float32)
    bases = np.cumsum([0] + [len(x[3]) for x in lista])
    tri = np.concatenate([x[6] + b for x, b in zip(lista, bases)]).astype(np.int32)
    uv = np.concatenate([x[5] for x in lista]).astype(np.float32)
    me = bpy.data.meshes.new(nombre)
    me.vertices.add(len(pos))
    me.vertices.foreach_set('co', pos.ravel())
    me.loops.add(tri.size)
    me.loops.foreach_set('vertex_index', tri.ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set('loop_start', np.arange(0, tri.size, 3, dtype=np.int32))
    for x in lista:
        me.materials.append(x[0])
    me.polygons.foreach_set('material_index', np.repeat(np.arange(len(lista), dtype=np.int32), [len(x[6]) for x in lista]))
    me.update(calc_edges=True)
    me.uv_layers.new(name='UVMap').uv.foreach_set('vector', uv[tri.ravel()].ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.color_attributes.new('luz', 'FLOAT_COLOR', 'POINT')
    o = bpy.data.objects.new(nombre, me)
    horno.objects.link(o)
    return o, bases


opacos = [x for x in objetos if x[2] != 'Cristal']
vidrios = [x for x in objetos if x[2] == 'Cristal']
HORNO, BASES = malla_de('horno', opacos)
if vidrios:
    malla_de('vidrios', vidrios)
marca(f'{len(objetos)} materiales, {sum(len(x[3]) for x in objetos)} vértices, {sum(len(x[6]) for x in objetos)} triángulos')

# ------------------------------------------------------------ hornear
mundo = bpy.data.worlds.new('w')
S.world = mundo
mundo.use_nodes = True
next(n for n in mundo.node_tree.nodes if n.type == 'BACKGROUND').inputs['Color'].default_value = (.004, .003, .001, 1)
S.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
S.cycles.device = 'GPU'
S.cycles.samples = MUESTRAS
S.cycles.max_bounces = 6
S.cycles.sample_clamp_indirect = 8
S.render.bake.target = 'VERTEX_COLORS'
bpy.ops.object.select_all(action='DESELECT')
HORNO.select_set(True)
bpy.context.view_layer.objects.active = HORNO
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
marca('horneado')


# ------------------------------------------------------------ materiales
def imagen_de(socket):
    pila = [l.from_node for l in socket.links]
    while pila:
        n = pila.pop(0)
        if n.type == 'TEX_IMAGE' and n.image:
            return n.image
        pila += [l.from_node for e in n.inputs for l in e.links]
    return None


HECHAS = {}


def textura(im):
    if im.name in HECHAS:
        return HECHAS[im.name]
    ruta = Path(bpy.path.abspath(im.filepath)).resolve() if im.filepath else None
    if ruta and (RAIZ / 'Assets') in ruta.parents and DESTINO not in ruta.parents:
        HECHAS[im.name] = ruta.relative_to(RAIZ).as_posix()
        return HECHAS[im.name]
    base = ''.join(c if c.isalnum() or c in '-_' else '_' for c in (ruta.stem if ruta else im.name))
    alfa = not ruta or ruta.suffix.lower() == '.png'
    destino = DESTINO / 'Texturas' / (base + ('.png' if alfa else '.jpg'))
    copia = im.copy()
    w, h = copia.size
    if max(w, h) > 512:
        copia.scale(max(1, w * 512 // max(w, h)), max(1, h * 512 // max(w, h)))
    copia.filepath_raw, copia.file_format = str(destino), 'PNG' if alfa else 'JPEG'
    copia.save()
    bpy.data.images.remove(copia)
    HECHAS[im.name] = destino.relative_to(RAIZ).as_posix()
    return HECHAS[im.name]


EMISION = dict(Tubo=4.0, Neon=1.5, NeonClaro=1.3, Farol=3.0)


def material_juego(mat, nombre):
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    d = dict(nombre=nombre, textura='', color=[1, 1, 1], escala=1.0, emision=0.0, vidrio=nombre == 'Cristal')
    if not bsdf:
        return d
    base = bsdf.inputs['Base Color']
    im = imagen_de(base)
    if im:
        d['textura'] = textura(im)
        for n in mat.node_tree.nodes:
            if n.type == 'VECT_MATH' and n.operation == 'MULTIPLY' and not n.inputs[1].is_linked:
                d['color'] = list(n.inputs[1].default_value)
            if n.type == 'VECT_MATH' and n.operation == 'SCALE' and not n.inputs['Scale'].is_linked:
                d['escala'] = n.inputs['Scale'].default_value
    else:
        d['color'] = list(base.default_value)[:3]
    if nombre == 'CoffeeTable_01':                      # en Blender el metalizado la deja oscura
        d['color'] = [.14, .09, .07]
    if nombre in EMISION:
        d['emision'] = EMISION[nombre]
        d['color'] = list(bsdf.inputs['Emission Color'].default_value)[:3]
    return d


# ------------------------------------------------------------ escribir
blob = bytearray()
materiales = []
TODA = np.empty(len(HORNO.data.vertices) * 4, np.float32)
HORNO.data.color_attributes['luz'].data.foreach_get('color', TODA)
TODA = TODA.reshape(-1, 4)[:, :3].astype(np.float64)
k_opaco, inicio = 0, {}
for mat, grupo, nombre, *_ in objetos:
    if nombre != 'Cristal':
        base = BASES[k_opaco]
        for k, trozo in enumerate(CUBOS[grupo, nombre][1]):
            inicio[(grupo, nombre), k] = (base, len(trozo[0]))
            base += len(trozo[0])
        k_opaco += 1
for donde in PAREJOS:
    ids = np.concatenate([np.arange(inicio[c][0], inicio[c][0] + inicio[c][1]) for c in donde])
    TODA[ids] = np.percentile(TODA[ids], 85, axis=0)
k_opaco = 0
for mat, grupo, nombre, pos, nor, uv, tri in objetos:
    n = len(pos)
    if nombre == 'Cristal':
        luz = np.ones((n, 3))
    else:
        luz = TODA[BASES[k_opaco]:BASES[k_opaco] + n]
        k_opaco += 1
    suma, cuenta = luz.copy(), np.ones(n)            # una pasada de suavizado contra el grano
    for a, b in ((0, 1), (1, 2), (2, 0)):
        np.add.at(suma, tri[:, a], luz[tri[:, b]])
        np.add.at(suma, tri[:, b], luz[tri[:, a]])
        np.add.at(cuenta, tri[:, a], 1)
        np.add.at(cuenta, tri[:, b], 1)
    luz = (suma / cuenta[:, None]).astype(np.float32)
    liso = (np.abs(pos[:, 1]) < .002) & (np.abs(nor[:, 1]) > .9)     # la pared de la cinta, sin manchas
    if liso.any():
        lados = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
        lados = lados[liso[lados[:, 0]] & liso[lados[:, 1]]]
        lados = np.concatenate([lados, lados[:, ::-1]])
        vecinos = np.bincount(lados[:, 0], minlength=n) + 1
        for _ in range(40):
            total = luz.copy()
            for c in range(3):
                total[:, c] += np.bincount(lados[:, 0], weights=luz[lados[:, 1], c], minlength=n).astype(np.float32)
            luz[liso] = total[liso] / vecinos[liso, None]
    p = pos.copy()
    if grupo == 'portal':
        p[:, 0] -= PORTADA_X
    d = material_juego(mat, nombre)
    d.update(grupo=grupo, nv=n, ni=int(tri.size))
    materiales.append(d)
    blob += p[:, [0, 2, 1]].astype(np.float32).tobytes() + nor[:, [0, 2, 1]].astype(np.float32).tobytes()
    blob += uv.astype(np.float32).tobytes() + luz.tobytes()
    blob += tri[:, [0, 2, 1]].astype(np.int32).tobytes()
blob += struct.pack('<ii', len(col_v), len(col_t) * 3)
blob += np.array(col_v, np.float32).tobytes() + np.array(col_t, np.int32).tobytes()
(DESTINO / 'tienda.bytes').write_bytes(bytes(blob))

cajas = [dict(x=(a + d) / 2, y=(c + f) / 2, z=(b + e) / 2, w=d - a, h=f - c, d=e - b) for a, b, c, d, e, f in CAJAS]
datos = dict(materiales=materiales, cajas=cajas, lamparas=[dict(x=p.x, y=p.z, z=p.y) for p in lamparas],
             entrada=dict(x=18.0, y=.05, z=1.9),
             centro=dict(x=18.0, y=4.0, z=18.5, w=38.0, h=10.0, d=39.0))
(DESTINO / 'tienda.json').write_text(json.dumps(datos), encoding='utf-8')
marca(f"FIN materiales {len(materiales)} triángulos {sum(m['ni'] for m in materiales) // 3} cajas {len(cajas)} "
      f"colisión {len(col_t)} texturas {len(HECHAS)} bytes {len(blob)}")
