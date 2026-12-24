"""Pasa las cosas atravesadas, el ventanal y la puerta de lamas al juego. Se ejecuta dentro de raros.py:

    blender -b --factory-startup --python-exit-code 1 -P raros.py -- exportar

Por cada composición y pieza junta la geometría por material, hornea en los vértices la oclusión (contra el
suelo y las paredes de la sala de muestra) y escribe Assets/Raros/raros.bytes, raros.json y Texturas/.
La luz se la pone Unity según el sitio del mapa donde acabe cada copia. Coordenadas de Unity: x = x, y = z, z = y.
"""
import json
import shutil
import numpy as np

DESTINO = RAIZ / 'Assets' / 'Raros'
(DESTINO / 'Texturas').mkdir(parents=True, exist_ok=True)
FUERA = {'raro_ventanal_pasillo', 'raro_puerta_lamas_dentro'}      # los dibuja el juego (sombreador y plano negro)
ADELANTE = {'raro_ventanal': -.06, 'raro_puerta_lamas': -.06}      # marcos y hoja, por delante de la pared


def imagen_de(socket):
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
    d = dict(nombre=mat.name.replace('V_', ''), textura='', color=[1, 1, 1], escala=1.0)
    foto = imagen_de(base)
    if foto:
        ruta = Path(bpy.path.abspath(foto.image.filepath, library=foto.image.library)).resolve()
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
    return d


horno = bpy.data.collections.new('Horno')
escena.collection.children.link(horno)
trozos = []                                      # (composición, pieza, material, objeto)
originales = []
for col in list(escena.collection.children):
    if not col.name.startswith('raro_'):
        continue
    sx, sy = SITIO[col.name][0]
    cubos = {}
    for o in col.objects:
        if o.type != 'MESH':
            continue
        if o.name in FUERA:
            o.hide_render = True
            continue
        originales.append(o)
        pieza = o.name[len(col.name) + 1:] if o.name.startswith(col.name + '_') else 'cuerpo'
        me, m = o.data, o.matrix_world
        me.calc_loop_triangles()
        nm = m.to_3x3().inverted_safe().transposed()
        pos = [m @ v.co + Vector((0, ADELANTE.get(col.name, 0), 0)) for v in me.vertices]
        nor = me.corner_normals
        uvs = me.uv_layers.active.uv if me.uv_layers.active else None
        espejo = m.to_3x3().determinant() < 0
        for t in me.loop_triangles:
            mat = me.materials[t.material_index]
            c = cubos.setdefault((pieza, mat.name), dict(mat=mat, v=[], f=[], i={}))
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
    for (pieza, nombre), c in sorted(cubos.items()):
        me = bpy.data.meshes.new('trozo')
        me.from_pydata([v[0] for v in c['v']], [], c['f'])
        capa = me.uv_layers.new(name='UVMap')
        capa.data.foreach_set('uv', [q for f in c['f'] for i in f for q in c['v'][i][2]])
        me.materials.append(c['mat'])
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        me.normals_split_custom_set_from_vertices([v[1] for v in c['v']])
        me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT')
        o = bpy.data.objects.new(me.name, me)
        horno.objects.link(o)
        trozos.append((col.name, pieza, c['mat'], o, (sx, sy)))
for o in originales:
    bpy.data.objects.remove(o)

escena.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
escena.cycles.device = 'GPU'
escena.cycles.samples = 128
mundo = escena.world or bpy.data.worlds.new('w')
escena.world = mundo
mundo.light_settings.distance = .5
escena.render.bake.target = 'VERTEX_COLORS'
bpy.ops.object.select_all(action='DESELECT')
for *_x, o, _s in trozos:
    o.select_set(True)
bpy.context.view_layer.objects.active = trozos[0][3]
bpy.ops.object.bake(type='AO')

blob = bytearray()
comps = {}
for col, pieza, mat, o, (sx, sy) in trozos:
    me = o.data
    n = len(me.vertices)
    pos = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', pos)
    pos = pos.reshape(n, 3) - np.array((sx, sy, 0), np.float32)
    ao = np.empty(n * 4, np.float32)
    me.color_attributes['ao'].data.foreach_get('color', ao)
    ao = ao.reshape(n, 4)[:, 0]
    me.calc_loop_triangles()
    tris = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', tris)
    tris = tris.reshape(-1, 3)
    nor = np.empty(n * 3, np.float32)
    me.vertex_normals.foreach_get('vector', nor)
    nor = nor.reshape(n, 3)
    uv = np.zeros((n, 2), np.float32)
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', lv)
    luv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.uv.foreach_get('vector', luv)
    uv[lv] = luv.reshape(-1, 2)
    d = material_juego(mat)
    d['nv'], d['ni'], d['pieza'] = n, int(tris.size), pieza
    comps.setdefault(col, []).append(d)
    d['desde'] = len(blob)
    blob += pos[:, [0, 2, 1]].astype(np.float32).tobytes() + nor[:, [0, 2, 1]].tobytes() + uv.tobytes()
    blob += ao.astype(np.float32).tobytes() + tris[:, [0, 2, 1]].astype(np.int32).tobytes()
(DESTINO / 'raros.bytes').write_bytes(bytes(blob))
(DESTINO / 'raros.json').write_text(json.dumps(dict(piezas=[dict(nombre=k, mallas=v) for k, v in comps.items()])),
                                    encoding='utf-8')
for k, v in comps.items():
    print('EXPORTADO', k, 'triángulos', sum(m['ni'] for m in v) // 3)
print('FIN raros bytes', len(blob))
