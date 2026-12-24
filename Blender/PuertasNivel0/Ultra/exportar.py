"""Pasa las puertas aprobadas a Unity (Assets/PuertasNivel0/Ultra): hornea la madera maciza y el latón,
empaqueta los mapas de la hoja y escribe las mallas. Se ejecuta en el Blender abierto, con la escena
«Puertas ultra» montada, por pasos: PASO = 'preparar', 'nogal', 'moho' y 'escribir'.
"""
import bpy as b, bmesh, shutil, struct, math, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix

D = Path(__file__).parent
SALIDA = D.parents[2] / 'Assets/PuertasNivel0/Ultra'
SALIDA.mkdir(parents=True, exist_ok=True)
PASO = globals().get('PASO', 'preparar')
X = -.94                                    # la puerta de nogal; la de moho es la misma, en +.94
HOJA, MANILLA, MARCO = 0, 1, 2
DE_MANILLA = ('Cuello', 'Manilla')
DE_MARCO = ('Jamba', 'Forro', 'Forro alto', 'Dintel', 'Junta', 'Cerradero', 'Umbral')
ENTORNO = ('Muro', 'Muro alto', 'Rodapie', 'Suelo', 'Fondo')
CAMBIO = {'Cerco nogal': 'Cerco moho', 'Dintel nogal': 'Dintel moho', 'Canto nogal': 'Canto moho'}
raiz = lambda n: n.split('.')[0]


def activa(escena):
    b.context.window_manager.windows[0].scene = escena


def elige(o):
    b.ops.object.select_all(action='DESELECT'); o.select_set(True); b.context.view_layer.objects.active = o


def afina(o, paso):
    """Parte las aristas largas: la luz del mapa se guarda en los vértices."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(8):
        largas = [e for e in bm.edges if e.calc_length() > paso]
        if not largas: break
        bmesh.ops.subdivide_edges(bm, edges=largas, cuts=1, use_grid_fill=True)
    bm.to_mesh(o.data); bm.free()


def junta(nombre, objetos):
    b.ops.object.select_all(action='DESELECT')
    for o in objetos: o.select_set(True)
    b.context.view_layer.objects.active = objetos[0]
    b.ops.object.join(); o = objetos[0]; o.name = nombre
    b.ops.object.transform_apply(location=True, rotation=True, scale=True)      # vértices = mundo
    return o


def despliega(o):
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UVMap')
    elige(o); b.ops.object.mode_set(mode='EDIT'); b.ops.mesh.select_all(action='SELECT')
    b.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003)
    b.ops.object.mode_set(mode='OBJECT')


def preparar():
    origen = b.data.scenes['Puertas ultra']
    vieja = b.data.scenes.get('Puertas horneado')
    if vieja:
        for o in list(vieja.collection.all_objects): b.data.objects.remove(o, do_unlink=True)
        b.data.scenes.remove(vieja)
    s = b.data.scenes.new('Puertas horneado'); activa(s)
    grupos = {'B_hoja': [], 'B_madera': [], 'B_laton': []}
    for o in origen.collection.all_objects:
        if o.type != 'MESH' or raiz(o.name) in ENTORNO: continue
        centro = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
        if centro.x > 0: continue
        nombre = raiz(o.name)
        destino = MANILLA if nombre in DE_MANILLA else MARCO if nombre in DE_MARCO else HOJA
        trozos = [('B_hoja', 0), ('B_madera', 1)] if nombre == 'Hoja' else [(None, None)]
        for grupo, ranura in trozos:
            c = o.copy(); c.data = o.data.copy(); s.collection.objects.link(c)
            if grupo:                                  # de la hoja: caras chapadas por un lado, cantos por otro
                bm = bmesh.new(); bm.from_mesh(c.data)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != ranura], context='FACES')
                bm.to_mesh(c.data); bm.free()
            else:
                mat = raiz(c.data.materials[0].name)
                grupo = 'B_madera' if mat.startswith(('Cerco', 'Dintel', 'Canto')) else 'B_laton'
            largo = max(c.dimensions)
            if grupo != 'B_laton' or largo > .5: afina(c, .09 if grupo == 'B_hoja' else .12)
            a = c.data.attributes.get('destino') or c.data.attributes.new('destino', 'INT', 'FACE')
            a.data.foreach_set('value', np.full(len(c.data.polygons), destino, np.int32))
            grupos[grupo].append(c)
    s.view_layers[0].update()
    for nombre, objetos in grupos.items():
        o = junta(nombre, objetos)
        if nombre != 'B_hoja': despliega(o)
        o.data.calc_loop_triangles()
        print(nombre, 'piezas unidas, triángulos', len(o.data.loop_triangles))


def imagen(nombre, lado, datos):
    im = b.data.images.get(nombre)
    if im: b.data.images.remove(im)
    im = b.data.images.new(nombre, lado, lado, alpha=True, is_data=datos)
    return im


def pixeles(im):
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px)
    return px.reshape(im.size[1], im.size[0], 4)


def guarda(nombre, px, datos):
    h, w = px.shape[:2]
    im = b.data.images.new('_g', w, h, alpha=True, is_data=datos)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.ascontiguousarray(px, np.float32).ravel())
    im.filepath_raw = str(SALIDA / (nombre + '.png')); im.file_format = 'PNG'; im.save()
    b.data.images.remove(im)


def hornea(objeto, prefijo, lado, cambio):
    """Cuatro pasadas sobre copias de los materiales: color, (rugoso, barniz, rugoso del barniz), metal y normal."""
    originales = list(objeto.data.materials)
    copias = []
    for i, m in enumerate(originales):
        fuente = b.data.materials[cambio[raiz(m.name)]] if raiz(m.name) in cambio else m
        c = fuente.copy(); copias.append(c); objeto.data.materials[i] = c
    salidas = {}
    for canal in ('color', 'mascara', 'metal', 'normal'):
        im = imagen('_h_' + canal, lado, canal != 'color'); salidas[canal] = im
        for c in copias:
            t = c.node_tree
            p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
            out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            destino = t.nodes.new('ShaderNodeTexImage'); destino.image = im
            for n in t.nodes: n.select = False
            destino.select = True; t.nodes.active = destino
            if canal == 'normal':
                t.links.new(p.outputs[0], out.inputs['Surface']); continue
            e = t.nodes.new('ShaderNodeEmission')

            def pasa(entrada, a):
                if entrada.is_linked: t.links.new(entrada.links[0].from_socket, a)
                else:
                    v = entrada.default_value
                    a.default_value = tuple(v) if hasattr(v, '__len__') else v
            if canal == 'color': pasa(p.inputs['Base Color'], e.inputs['Color'])
            else:
                cc = t.nodes.new('ShaderNodeCombineColor')
                if canal == 'mascara':
                    for k, n in enumerate(('Roughness', 'Coat Weight', 'Coat Roughness')): pasa(p.inputs[n], cc.inputs[k])
                else:
                    for k in range(3): pasa(p.inputs['Metallic'], cc.inputs[k])
                t.links.new(cc.outputs[0], e.inputs['Color'])
            t.links.new(e.outputs[0], out.inputs['Surface'])
        elige(objeto)
        if canal == 'normal': b.ops.object.bake(type='NORMAL', margin=12, use_clear=True)
        else: b.ops.object.bake(type='EMIT', margin=12, use_clear=True)
    mascara = pixeles(salidas['mascara']).copy()
    mascara[:, :, 3] = pixeles(salidas['metal'])[:, :, 0]
    guarda(prefijo + '_color', pixeles(salidas['color']), False)
    guarda(prefijo + '_normal', pixeles(salidas['normal']), True)
    guarda(prefijo + '_mascara', mascara, True)
    for i, m in enumerate(originales): objeto.data.materials[i] = m
    for c in copias: b.data.materials.remove(c)
    for im in salidas.values(): b.data.images.remove(im)


def mascara_hoja(nombre):
    def lee(sufijo, datos=True):
        im = b.data.images.load(str(D / 'Texturas' / (nombre + sufijo + '.png')), check_existing=False)
        if datos: im.colorspace_settings.name = 'Non-Color'
        px = pixeles(im)[:, :, 0].copy(); b.data.images.remove(im); return px
    r, g, bb = lee('_rugoso'), lee('_barniz'), lee('_barniz_rugoso')
    guarda('Hoja_' + nombre + '_mascara', np.dstack((r, g, bb, np.zeros_like(r))), True)
    for s in ('color', 'normal'):
        shutil.copyfile(D / 'Texturas' / f'{nombre}_{s}.png', SALIDA / f'Hoja_{nombre}_{s}.png')


def variante(moho):
    s = b.data.scenes['Puertas horneado']; activa(s)
    s.render.engine = 'CYCLES'; s.cycles.device = 'GPU'; s.cycles.samples = 24
    s.world = b.data.scenes['Puertas ultra'].world
    objetos = [b.data.objects[n] for n in ('B_hoja', 'B_madera', 'B_laton')]
    # la madera de moho usa el ruido en coordenadas del mundo: se hornea donde está su puerta
    dx = 1.88 if moho else 0
    for o in objetos: o.location.x = dx
    s.view_layers[0].update()
    nombre = 'Moho' if moho else 'Nogal'
    hornea(b.data.objects['B_madera'], 'Madera_' + nombre, 2048, CAMBIO if moho else {})
    if not moho: hornea(b.data.objects['B_laton'], 'Laton', 2048, {})
    for o in objetos: o.location.x = 0
    mascara_hoja(nombre)
    print('horneado', nombre)


def escribir():
    """Mallas en coordenadas de Unity (x = -x de Blender, y = z, z = -y), con el orden de vértices invertido."""
    origen = {HOJA: Vector((X + .64, 0, 0)), MANILLA: Vector((X - .529, 0, 1.052)), MARCO: Vector((X, 0, 0))}
    blob = bytearray()
    for destino in (HOJA, MANILLA, MARCO):
        verts, indice, sub = [], {}, ([], [], [])
        for k, nombre in enumerate(('B_hoja', 'B_madera', 'B_laton')):
            me = b.data.objects[nombre].data
            me.calc_loop_triangles()
            normales = me.corner_normals
            uvs = me.uv_layers[0].uv
            a = me.attributes['destino'].data
            o = origen[destino]
            for t in me.loop_triangles:
                if a[t.polygon_index].value != destino: continue
                tri = []
                for li in t.loops:
                    p = me.vertices[me.loops[li].vertex_index].co - o
                    n = normales[li].vector
                    uv = uvs[li].vector
                    v = (-p.x, p.z, -p.y, -n.x, n.z, -n.y, uv.x, uv.y)
                    clave = (k,) + tuple(round(q, 5) for q in v)
                    i = indice.get(clave)
                    if i is None: i = indice[clave] = len(verts); verts.append(v)
                    tri.append(i)
                sub[k].extend((tri[0], tri[2], tri[1]))
        arr = np.array(verts, np.float32)
        blob += struct.pack('<i', len(verts))
        blob += arr[:, 0:3].tobytes() + arr[:, 3:6].tobytes() + arr[:, 6:8].tobytes()
        for idx in sub:
            blob += struct.pack('<i', len(idx)) + np.array(idx, np.int32).tobytes()
        lo, hi = arr[:, :3].min(0), arr[:, :3].max(0)
        print(('hoja', 'manilla', 'marco')[destino], 'vértices', len(verts), 'triángulos', [len(q) // 3 for q in sub],
              'de', np.round(lo, 3).tolist(), 'a', np.round(hi, 3).tolist())
    (SALIDA / 'mallas.bytes').write_bytes(bytes(blob))
    # la escena temporal ya no hace falta
    s = b.data.scenes['Puertas horneado']
    mallas = [o.data for o in s.collection.all_objects]
    for o in list(s.collection.all_objects): b.data.objects.remove(o, do_unlink=True)
    b.data.scenes.remove(s)
    for m in mallas:
        if not m.users: b.data.meshes.remove(m)
    activa(b.data.scenes['Puertas ultra'])


if PASO == 'preparar': preparar()
elif PASO == 'escribir': escribir()
else: variante(PASO == 'moho')
