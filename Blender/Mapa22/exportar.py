"""Exporta el mapa (su geometría y muebles, nuestras lámparas y objetos) a Unity con la luz horneada.
Se ejecuta dentro de escena.py:

    blender -b --disable-autoexec --python-exit-code 1 -P Blender/Mapa22/escena.py -- exportar [muestras] [lado_atlas]

Las superficies de la arquitectura llevan mapas de luz (Color*.exr: la luz fija con su color y sus
rebotes, más sus luces; Luz*.exr: solo las que parpadean, G grupo A y B grupo B, a la mitad de
resolución) y todo lo demás lleva la misma luz horneada en los vértices.
Sale en Assets/Mapa: mapa22.bytes, mapa22.json, Luz*.exr, Color*.exr, Texturas/.
La tabla de color (Grado.bytes) la hace aparte grado.py.
"""
import collections, os, shutil, sys, time
import numpy as np

T0 = time.time()


def marca(t):
    print(f"T {time.time() - T0:7.1f} s  {t}", flush=True)


DESTINO = Path(os.environ.get('M22_DESTINO') or RAIZ / 'Assets' / 'Mapa')     # M22_DESTINO: hornear aparte
(DESTINO / 'Texturas').mkdir(parents=True, exist_ok=True)
LADO = ANCHO if ANCHO >= 1024 else 4096
NATLAS = 4
CH = 20.0                                                   # trozos para que Unity descarte lo que no se ve
OX, OY = base_['x'] - 36.0, base_['puerta_y'] + 24.0       # la puerta de la base queda donde ya estaba
LMAX = .6                                                   # arista máxima de lo que se ilumina por vértices
LARGO = dict(Rodapie=1.8, Bordillo=1.5, Yeso=1.2)           # las molduras son kilómetros de tira fina
bpy.context.view_layer.update()

ORIGEN = json.load(open(SUBIDAS.parent / 'Nivel20.json'))
MATS_JSON = {m['name']: m for m in ORIGEN['materials']}


def u_(p):
    return (p[0] - OX, p[2], p[1] - OY)


# ------------------------------------------------------------------ arquitectura: rectángulos del volumen
def cortes(a, b):
    k = math.floor(a / CH) + 1
    r = [a]
    while k * CH < b - 1e-4:
        if k * CH > a + 1e-4:
            r.append(k * CH)
        k += 1
    r.append(b)
    return list(zip(r[:-1], r[1:]))


PLANOS_XZ = ('Papel', 'Rayas', 'Lunares', 'Azulejo', 'Zocalo', 'Lino', 'Mosaico', 'Revoco', 'Rodapie', 'Yeso')


def texuv(mat, eje, signo, p):
    if eje == 2:
        return (p[0], p[1])
    if mat in PLANOS_XZ:
        return (p[0] + p[1], p[2])
    if eje == 0:
        return (p[1] * signo, p[2])
    return (-p[0] * signo, p[2])


CARAS = []                                                  # (mat, esquinas, normal, uv)
for zona, mat, eje, signo, c, ring in V.caras():
    u, v = (eje + 1) % 3, (eje + 2) % 3
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[eje] = hi[eje] = c
    lo[u], hi[u] = min(p[0] for p in ring), max(p[0] for p in ring)
    lo[v], hi[v] = min(p[1] for p in ring), max(p[1] for p in ring)
    for l, h in restar(lo, hi, eje):
        tu = cortes(l[u], h[u]) if u != 2 else [(l[u], h[u])]
        tv = cortes(l[v], h[v]) if v != 2 else [(l[v], h[v])]
        for a0, a1 in tu:
            for b0, b1 in tv:
                pts = []
                for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                    p = [0, 0, 0]
                    p[eje], p[u], p[v] = c, a, b
                    pts.append(tuple(p))
                pts = pts[::signo]
                n = [0, 0, 0]
                n[eje] = signo
                CARAS.append((mat, pts, tuple(n), [texuv(mat, eje, signo, p) for p in pts]))
marca(f'arquitectura: {len(CARAS)} rectángulos')

# ------------------------------------------------------------------ sus arcos y columnas (mismo código)
FUENTE_REV = (REV / 'backrooms.py').read_text(encoding='utf-8')


def de_rev(desde, hasta, entorno):
    a = FUENTE_REV.index(desde)
    exec(compile(FUENTE_REV[a:FUENTE_REV.index(hasta, a)], 'backrooms.py', 'exec'), entorno)


GEO = collections.defaultdict(bmesh.new)
entorno = dict(bpy=bpy, bmesh=bmesh, math=math, Matrix=Matrix, Vector=Vector, mapa=mapa, V=V, GEO=GEO,
               frame=lambda x, y, z=0, a=0: Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z'))
de_rev('for zona,eje,c,p0,p1,r,arr,hi in mapa.ARCOS:', 'for eje,c,p,z,hoja in mapa.PUERTAS:', entorno)
de_rev('for i,(x,y,z0,z1,r) in enumerate(mapa.COLUMNAS):', '# ----------------------------------------------------------------- objetos', entorno)


def uv_curva(k, cj, f, co, nrm):
    if k == 'Columna':
        x, y, _, _, r = mapa.COLUMNAS[cj]
        cc = f.calc_center_median()
        a0 = math.atan2(cc.y - y, cc.x - x)
        d = math.atan2(co.y - y, co.x - x) - a0
        return (r * (a0 + (d + math.pi) % (2 * math.pi) - math.pi), co.z)
    if k == 'Boveda':
        _, eje, c, _, _, r, arr, _ = mapa.ARCOS[cj]
        q = co.x - c if eje == 'y' else co.y - c
        return (r * math.atan2(co.z - arr, q), co.y if eje == 'y' else co.x)
    ax = max(range(3), key=lambda i: abs(nrm[i]))
    return texuv(k, ax, 1 if nrm[ax] > 0 else -1, co)


# ------------------------------------------------------------------ todo lo demás: a triángulos por trozos
def nuevo_buffer():
    return dict(pos=[], nor=[], uv=[], idx=[], mapa={})


VERT = collections.defaultdict(nuevo_buffer)                # (grupo, material) -> buffer


def vertice(buf, p, n, uv):
    clave = (round(p[0], 4), round(p[1], 4), round(p[2], 4), round(n[0], 2), round(n[1], 2), round(n[2], 2),
             round(uv[0], 4), round(uv[1], 4))
    k = buf['mapa'].get(clave)
    if k is None:
        k = buf['mapa'][clave] = len(buf['pos'])
        buf['pos'].append((p[0], p[1], p[2]))
        buf['nor'].append((n[0], n[1], n[2]))
        buf['uv'].append((uv[0], uv[1]))
    return k


def medio(a, b):
    return (a[0].lerp(b[0], .5), (a[1] + b[1]).normalized(), ((a[2][0] + b[2][0]) / 2, (a[2][1] + b[2][1]) / 2))


def partir(a, b, c, sale, lmax):
    """Parte un triángulo por las aristas largas; la decisión es por arista, así que no quedan juntas en T."""
    largo = [(a[0] - b[0]).length > lmax, (b[0] - c[0]).length > lmax, (c[0] - a[0]).length > lmax]
    n = sum(largo)
    if n == 0:
        sale.append((a, b, c))
    elif n == 3:
        ab, bc, ca = medio(a, b), medio(b, c), medio(c, a)
        for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)):
            partir(*t, sale, lmax)
    elif n == 1:
        if largo[1]:
            a, b, c = b, c, a
        elif largo[2]:
            a, b, c = c, a, b
        m = medio(a, b)
        partir(a, m, c, sale, lmax)
        partir(m, b, c, sale, lmax)
    else:                                                   # que las dos largas sean ab y bc
        if not largo[0]:
            a, b, c = b, c, a
        elif not largo[1]:
            a, b, c = c, a, b
        ab, bc = medio(a, b), medio(b, c)
        partir(ab, b, bc, sale, lmax)
        partir(a, ab, bc, sale, lmax)
        partir(a, bc, c, sale, lmax)


def meter(grupo, mat, tri):
    if mat in LARGO:                                        # las caras pegadas al muro o al suelo no se ven
        c = (tri[0][0] + tri[1][0] + tri[2][0]) / 3 + (tri[0][1] + tri[1][1] + tri[2][1]).normalized() * .012
        if int(V.en(c.x, c.y, c.z)) == 0:
            return
    trozos_ = []
    partir(*tri, trozos_, LARGO.get(mat, LMAX))
    for t in trozos_:
        g = grupo
        if g is None:
            c = (t[0][0] + t[1][0] + t[2][0]) / 3
            g = (int(c.x // CH), int(c.y // CH))
        buf = VERT[g, mat]
        buf['idx'].extend(vertice(buf, *q) for q in t)


for clave, bm in GEO.items():
    k, ci, cj = clave
    bm.normal_update()
    for f in bm.faces:
        nrm = f.normal
        esquinas = [(lp.vert.co.copy(), (lp.vert.normal if f.smooth else nrm).copy(), uv_curva(k, cj, f, lp.vert.co, nrm)) for lp in f.loops]
        for i in range(1, len(esquinas) - 1):
            meter(None, k, (esquinas[0], esquinas[i], esquinas[i + 1]))
marca('arcos y columnas')

LAMPARAS_PIEZAS = ('panel', 'tubos', 'cristal', 'tubo_roto', 'cable')
CAJAS = []                                                  # colisiones de nuestros objetos
MAT_OBJ = {}                                                # nombre -> material de Blender, para los que no son suyos
piezas_lampara, originales = [], []
dg = bpy.context.evaluated_depsgraph_get()
SALA_OBJS = set(bpy.data.collections['Sala0'].all_objects)
for o in list(S.collection.all_objects):
    if o.type not in ('MESH', 'CURVE') or o in SALA_OBJS:
        continue
    nombre = o.name.split('.')[0]
    if nombre in LAMPARAS_PIEZAS and 'lamp' in o:
        piezas_lampara.append(o)
        continue
    originales.append(o)
    if re.match(r'^[A-Za-z]+_1\d{3}_\d+', nombre) or nombre == 'agua' or (nombre.startswith('parche_') and nombre != 'parche_Rodapie'):
        continue
    puerta = re.match(r'^Movil(\d{3})_', nombre)
    grupo = ('puerta', int(puerta.group(1))) if puerta else None
    if nombre.startswith('obj_') and o.type == 'MESH' and len(o.data.polygons) > 4000:   # escaneos demasiado densos
        o.modifiers.new('aligerar', 'DECIMATE').ratio = 4000 / len(o.data.polygons)
        dg.update()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    M = o.matrix_world
    Rn = M.to_3x3().inverted_safe().transposed()
    espejo = M.to_3x3().determinant() < 0
    pos = [M @ v.co for v in me.vertices]
    nor = [(Rn @ Vector(n.vector)).normalized() for n in me.corner_normals]
    capa = me.uv_layers.active
    uvs = [tuple(d.uv) for d in capa.data] if capa else None
    mats = me.materials
    for t in me.loop_triangles:
        m = mats[t.material_index] if mats else None
        if m is None:
            continue
        clave = m.name
        if re.sub(r'\.\d{3}$', '', clave) in MATS_JSON:          # el mismo mueble de su tabla, importado otra vez
            clave = re.sub(r'\.\d{3}$', '', clave)
        if clave not in MATS_JSON:
            MAT_OBJ[clave] = m
        tri = [(pos[v], nor[lp], uvs[lp] if uvs else (pos[v].x + pos[v].y, pos[v].z)) for v, lp in zip(t.vertices, t.loops)]
        if espejo:
            tri = tri[::-1]
        meter(grupo, clave, tri)
    if nombre.startswith('obj_') and pos:
        a = [min(p[i] for p in pos) for i in range(3)]
        b = [max(p[i] for p in pos) for i in range(3)]
        CAJAS.append([(a[i] + b[i]) / 2 for i in range(3)] + [b[i] - a[i] for i in range(3)])
    ev.to_mesh_clear()
marca(f"muebles: {sum(len(b['idx']) for b in VERT.values()) // 3} triángulos, {sum(len(b['pos']) for b in VERT.values())} vértices")
_cuenta = collections.Counter()
for (g_, m_), b_ in VERT.items():
    _cuenta[m_] += len(b_['idx']) // 3
print('triángulos por material', _cuenta.most_common(30), flush=True)

# ------------------------------------------------------------------ piezas de las lámparas
rng2 = random.Random(31)
LAMP = []                                                   # (x, y, z, potencia, grupo, estado)
for l in D['lamparas']:
    pot = dict(encendida=1., parcial=.75, parpadea=.6, apagada=0., rota=.22 if l.get('chispa') else 0.)[l['estado']]
    grupo = rng2.choice([1, 2]) if l['estado'] == 'parpadea' else 2 if l.get('chispa') else 0
    LAMP.append((l['x'], l['y'], l['z'], pot, grupo, l['estado']))

COLOR = {}


def color_de(m):
    if m not in COLOR:
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        e = p.inputs['Emission Strength'].default_value
        COLOR[m] = (tuple(p.inputs['Emission Color' if e > 0 else 'Base Color'].default_value)[:3], e if e > 0 else 0.)
    return COLOR[m]


partes = collections.defaultdict(lambda: dict(pos=[], nor=[], col=[], uv0=[], uv1=[], idx=[]))
dg = bpy.context.evaluated_depsgraph_get()
for o in piezas_lampara:
    nombre = o.name.split('.')[0]
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    M = o.matrix_world
    R = M.to_3x3().inverted_safe().transposed()
    n_lamp = o.get('lamp', -1)
    origen = LAMP[n_lamp][:2] if n_lamp >= 0 else (M.translation.x, M.translation.y)
    dest = partes[int(origen[0] // CH), int(origen[1] // CH)]
    vidrio = nombre == 'cristal'
    indice = {}
    normales = [Vector(n.vector) for n in me.corner_normals]
    for t in me.loop_triangles:
        m = me.materials[t.material_index]
        col, emis = color_de(m)
        for loop, v in zip(t.loops, t.vertices):
            nrm = (R @ normales[loop]).normalized()
            clave = (v, t.material_index, round(nrm.x, 2), round(nrm.y, 2), round(nrm.z, 2))
            if clave not in indice:
                p = M @ me.vertices[v].co
                indice[clave] = len(dest['pos'])
                dest['pos'].append(tuple(p))
                dest['nor'].append(tuple(nrm))
                if n_lamp >= 0 and nombre in ('panel', 'tubos'):
                    pot, grupo = LAMP[n_lamp][3], LAMP[n_lamp][4]
                else:
                    pot, grupo = .45, 0                     # restos y cables: luz de las lámparas vecinas
                dest['col'].append((*col, .55 if vidrio else 1.))
                reflejo = m.name == 'Reflector'
                dest['uv0'].append((emis, grupo))
                dest['uv1'].append((pot * (1.5 if reflejo else .45), 1. if vidrio else 0.))
            dest['idx'].append(indice[clave])
    ev.to_mesh_clear()
marca('lámparas')

# ------------------------------------------------------------------ materiales que no vienen en su tabla
NUEVOS = {}


def aguas_arriba(sock):
    pila = [l.from_node for l in sock.links]
    vistos = set()
    while pila:
        n = pila.pop()
        if n in vistos:
            continue
        vistos.add(n)
        if n.type == 'TEX_IMAGE' and n.image:
            return n.image
        pila += [l.from_node for i in n.inputs if i.type != 'VECTOR' for l in i.links]
    return None


def buscar(im):
    if im.filepath:
        r = Path(bpy.path.abspath(im.filepath))
        if r.is_file():
            return r
    tallo = Path((im.filepath or im.name).replace('\\', '/')).name
    tallo = re.sub(r'\.(png|jpg|jpeg|exr)$', '', re.sub(r'\.\d{3}$', '', tallo)).replace('_2k', '')
    for raiz_ in (PH, SUBIDAS):
        for f in raiz_.rglob(tallo + '*'):
            if f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.exr') and f.stem.replace('_2k', '') == tallo:
                return f
    return None


def copiar(im):
    """Deja la textura en Assets/Mapa/Texturas; las EXR pasan a PNG de 8 bits."""
    ruta = buscar(im)
    if ruta is None:
        print('sin textura para nuestro mueble:', im.name, flush=True)
        return None
    if ruta.suffix.lower() != '.exr':
        nombre = re.sub(r'[^A-Za-z0-9_.-]', '_', ruta.name)
        shutil.copyfile(ruta, DESTINO / 'Texturas' / nombre)
        return 'Mapa22/' + nombre
    nombre = re.sub(r'[^A-Za-z0-9_.-]', '_', ruta.stem) + '.png'
    src = bpy.data.images.load(str(ruta), check_existing=False)
    src.colorspace_settings.name = 'Non-Color'
    w, h = src.size
    px = np.empty(w * h * 4, np.float32)
    src.pixels.foreach_get(px)
    bpy.data.images.remove(src)
    out = bpy.data.images.new(nombre, w, h, alpha=True, float_buffer=False)
    out.colorspace_settings.name = 'Non-Color'
    out.pixels.foreach_set(np.clip(px, 0, 1))
    out.filepath_raw = str(DESTINO / 'Texturas' / nombre)
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)
    return 'Mapa22/' + nombre


for nombre, m in MAT_OBJ.items():
    p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    rec = dict(name=nombre, color=[.5, .5, .5], rough=.6, metal=0., tile=1.0, propio=True)
    if p:
        bc = p.inputs['Base Color']
        rec['color'] = list(bc.default_value)[:3]
        rec['rough'] = p.inputs['Roughness'].default_value
        rec['metal'] = 0. if p.inputs['Metallic'].is_linked else p.inputs['Metallic'].default_value
        im = aguas_arriba(bc)
        base = copiar(im) if im else None
        if base:
            rec['base'] = base
            rec['color'] = [1, 1, 1]
        nm = aguas_arriba(p.inputs['Normal'])
        normal = copiar(nm) if nm else None
        if normal:
            rec['normal'] = normal
        es = p.inputs['Emission Strength'].default_value
        if es > 0 and not p.inputs['Emission Color'].is_linked:
            rec['emission'] = [c * es for c in list(p.inputs['Emission Color'].default_value)[:3]]
    NUEVOS[nombre] = rec
print('materiales nuestros', sorted(NUEVOS), flush=True)


def registro(nombre):
    return MATS_JSON.get(nombre) or NUEVOS.get(nombre) or dict(name=nombre, color=[.4, .4, .4], rough=.6, metal=0., tile=1.0)


# Lo que sus materiales de Blender multiplican a la textura (oclusión, manchas, variación).
ATENUA = dict(Moqueta=.58, Papel=.86, Techo=.88, Rayas=.9, Lunares=.9)
_medias = {}


def albedo(nombre):
    """Color (lineal) que rebota cada material; solo cuenta para la luz indirecta."""
    r = registro(nombre)
    c = np.array(r['color'][:3], np.float64)
    b = r.get('cutout') or r.get('base')
    if b:
        if b not in _medias:
            ruta = DESTINO / 'Texturas' / b[7:] if b.startswith('Mapa22/') else SUBIDAS / b
            im = bpy.data.images.load(str(ruta), check_existing=False)
            im.scale(128, 128)
            px = np.empty(128 * 128 * 4, np.float32)
            im.pixels.foreach_get(px)
            bpy.data.images.remove(im)
            px = px.reshape(-1, 4)
            rgb = (px[:, :3][px[:, 3] > .3] if (px[:, 3] > .3).any() else px[:, :3]).astype(np.float64)
            _medias[b] = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4).mean(0)
        c = c * _medias[b]
    return tuple(np.clip(c * ATENUA.get(nombre, 1.0), .012, .85))


# ------------------------------------------------------------------ fuera los originales (quedan la base y sus luces)
bpy.data.batch_remove(originales + piezas_lampara)

# ------------------------------------------------------------------ reparto en los mapas de luz
def lados(e):
    return (Vector(e[1]) - Vector(e[0])).length, (Vector(e[3]) - Vector(e[0])).length


def empaquetar(densidad):
    tam = [(max(2, int(a * densidad) + 1), max(2, int(b * densidad) + 1)) for a, b in (lados(c[1]) for c in CARAS)]
    orden = sorted(range(len(CARAS)), key=lambda k: (-tam[k][1], -tam[k][0]))
    sitio = [None] * len(CARAS)
    atlas, x, y, fila = 0, 0, 0, 0
    for k in orden:
        w, h = tam[k][0] + 2, tam[k][1] + 2
        if x + w > LADO:
            x, y, fila = 0, y + fila, 0
        if y + h > LADO:
            atlas, x, y, fila = atlas + 1, 0, 0, 0
        sitio[k] = (atlas, x + 1, y + 1, tam[k][0], tam[k][1])
        x, fila = x + w, max(fila, h)
    return atlas + 1, sitio


area = sum(a * b for a, b in (lados(c[1]) for c in CARAS))
dens = (NATLAS * LADO * LADO * .9 / area) ** .5
while True:
    n, SITIO = empaquetar(dens)
    if n <= NATLAS:
        break
    dens *= .96
marca(f'atlas: {round(area)} m2 a {dens:.1f} px/m')


def uv_luz(k):
    _, x, y, w, h = SITIO[k]
    return [((x + .5) / LADO, (y + .5) / LADO), ((x + w - .5) / LADO, (y + .5) / LADO),
            ((x + w - .5) / LADO, (y + h - .5) / LADO), ((x + .5) / LADO, (y + h - .5) / LADO)]


# ------------------------------------------------------------------ escena de horneado
# Color = luz fija con su color y sus rebotes (casi toda). Luz = solo las que parpadean (G grupo A, B grupo B).
IMG = {'Luz': [bpy.data.images.new(f'Luz{a}', LADO // 2, LADO // 2, alpha=False, float_buffer=True) for a in range(NATLAS)],
       'Color': [bpy.data.images.new(f'Color{a}', LADO, LADO, alpha=False, float_buffer=True) for a in range(NATLAS)]}
MATS_H, NODOS_IMG, EMISORES, ALBEDOS = {}, {}, [], []


def mat_horno(nombre, a=None):
    clave = (nombre, a)
    if clave not in MATS_H:
        m, nt, p = nuevo(f'h_{nombre}_{a}')
        v = albedo(nombre)
        ALBEDOS.append((p, v))
        p.inputs['Roughness'].default_value = 1
        p.inputs['Specular IOR Level'].default_value = 0
        if a is not None:
            t = nt.nodes.new('ShaderNodeTexImage')
            nt.nodes.active = t
            NODOS_IMG[clave] = t
        em = registro(nombre).get('emission')
        if em and max(em) > 0 and nombre != 'FocoAgua':
            fuerte = max(em)
            p.inputs['Emission Color'].default_value = (*[c / fuerte for c in em], 1)
            EMISORES.append((p, fuerte))
        if registro(nombre).get('transparent') or 'glass' in nombre.lower() or nombre.endswith('_bulb'):
            t = nt.nodes.new('ShaderNodeBsdfTransparent')          # el vidrio no hace sombra al horneado
            salida = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            nt.links.new(t.outputs[0], salida.inputs['Surface'])
        MATS_H[clave] = m
    return MATS_H[clave]


def objeto(nombre, verts, caras_, mats_idx, mats_, uvs=None):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras_)
    if uvs is not None:
        me.uv_layers.new(name='luz').data.foreach_set('uv', np.array(uvs, np.float32).ravel())
    for m in mats_:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', np.array(mats_idx, np.int32))
    me.update()
    o = bpy.data.objects.new(nombre, me)
    COL.objects.link(o)
    return o


HORNO = []
for a in range(NATLAS):
    verts, caras_, uvs, mats_, idx_mat, nombres_m = [], [], [], [], [], {}
    for k, (mat, e, _, _) in enumerate(CARAS):
        if SITIO[k][0] != a:
            continue
        n0 = len(verts)
        verts += e
        caras_.append((n0, n0 + 1, n0 + 2, n0 + 3))
        uvs += uv_luz(k)
        if mat not in nombres_m:
            nombres_m[mat] = len(mats_)
            mats_.append(mat_horno(mat, a))
        idx_mat.append(nombres_m[mat])
    HORNO.append(objeto(f'horno{a}', verts, caras_, idx_mat, mats_, uvs))

# una sola malla para todo lo que se ilumina por vértices: un solo horneado por pasada
verts, caras_, idx_mat, mats_, nombres_m, DONDE = [], [], [], [], {}, {}
for clave, b in VERT.items():
    mat = clave[1]
    n0 = len(verts)
    DONDE[clave] = (n0, len(b['pos']))
    verts += b['pos']
    if mat not in nombres_m:
        nombres_m[mat] = len(mats_)
        mats_.append(mat_horno(mat))
    ii = b['idx']
    for t in range(0, len(ii), 3):
        if len({ii[t], ii[t + 1], ii[t + 2]}) == 3:
            caras_.append((n0 + ii[t], n0 + ii[t + 1], n0 + ii[t + 2]))
            idx_mat.append(nombres_m[mat])
VERTICES = objeto('vertices', verts, caras_, idx_mat, mats_)
ME = VERTICES.data
assert len(ME.vertices) == len(verts)
ME.polygons.foreach_set('use_smooth', np.ones(len(ME.polygons), bool))
ME.update()

# luces suyas que se quedan (focos bajo el agua y lámparas de pie) y las nuestras
suyas = [o for o in S.collection.all_objects if o.type == 'LIGHT' and o not in SALA_OBJS]
for o in list(SALA_OBJS):
    if o.type == 'LIGHT':
        bpy.data.objects.remove(o)
CANAL = {0: (1, 0, 0), 1: (0, 1, 0), 2: (0, 0, 1)}
nuestras = []
for k, (x, y, z, pot, grupo, estado) in enumerate(LAMP):
    if pot <= 0:
        continue
    l = D['lamparas'][k]
    a = bpy.data.lights.new('p', 'AREA')
    a.shape = 'RECTANGLE'
    ancho = .55 if l['estrecha'] else 1.1
    a.size, a.size_y = ancho, 1.1
    if l['estrecha'] and l['sala'] == 1:
        a.size, a.size_y = 1.1, ancho
    a.color = CALIDO if grupo == 0 else CANAL[grupo]
    a.energy = 112 * dict(encendida=1., parcial=.75, parpadea=.6, rota=.22)[estado] * (altura(x, y, z) / 2.7) ** 1.1
    o = bpy.data.objects.new('luz', a)
    COL.objects.link(o)
    o.location = (x, y, (z - .5) if estado == 'rota' else z - .122)
    o['grupo'] = grupo
    nuestras.append(o)

fondo.inputs['Color'].default_value = (0, 0, 0, 1)
S.cycles.samples = MUESTRAS
S.cycles.use_adaptive_sampling = False
S.cycles.use_denoising = False
S.cycles.max_bounces = 5
S.cycles.diffuse_bounces = 4
S.cycles.sample_clamp_indirect = 6
S.cycles.sample_clamp_direct = 0
marca(f'escena de horneado: {len(nuestras)} lámparas, {len(suyas)} luces suyas, {len(ME.vertices)} vértices')


# ------------------------------------------------------------------ puntos donde se mide la luz de los vértices
# Hornear en el propio vértice deja negros los que tocan otra superficie (zócalos, patas, uniones) y la
# mancha se estira por la cara. Cada vértice se mide en un triángulo diminuto propio, metido un poco
# hacia sus caras y separado de la superficie, y con un texel para él.
from mathutils.bvhtree import BVHTree

P_V = np.array([v for b in VERT.values() for v in b['pos']], np.float64)
N_V = np.array([v for b in VERT.values() for v in b['nor']], np.float64)
TRI = np.array([c for c in caras_], np.int64)
_, primero, muestra_de = np.unique(np.round(np.c_[P_V * 1000, N_V * 8]).astype(np.int64), axis=0, return_index=True, return_inverse=True)
muestra_de = muestra_de.ravel()
NM = len(primero)
P_M, N_M = P_V[primero], N_V[primero]


def acumular(indices, valores):
    return np.stack([np.bincount(indices, valores[:, k], NM) for k in range(3)], 1)


centro = P_V[TRI].mean(1)
hacia = sum(acumular(muestra_de[TRI[:, c]], centro - P_V[TRI[:, c]]) for c in range(3))
hacia /= np.maximum(sum(np.bincount(muestra_de[TRI[:, c]], minlength=NM) for c in range(3)), 1)[:, None]
largo_h = np.linalg.norm(hacia, axis=1, keepdims=True)
direccion = hacia / np.maximum(largo_h, 1e-9)
CANDIDATOS = [P_M + direccion * np.clip(largo_h * t, a, b) + N_M * .005
              for t, a, b in ((.08, .004, .03), (.4, .01, .15), (.75, .02, .35))]

ocl_v, ocl_c = [], []
for o in HORNO:
    n0 = len(ocl_v)
    ocl_v += [tuple(v.co) for v in o.data.vertices]
    ocl_c += [tuple(n0 + i for i in f.vertices) for f in o.data.polygons]
n0 = len(ocl_v)
ocl_v += P_V.tolist()
transparentes = {nombres_m[n] for n in nombres_m if registro(n).get('transparent') or 'glass' in n.lower() or n.endswith('_bulb')}
ocl_c += [(a + n0, b + n0, c + n0) for (a, b, c), m in zip(caras_, idx_mat) if m not in transparentes]
ARBOL = BVHTree.FromPolygons(ocl_v, ocl_c)
del ocl_v, ocl_c

elegido = CANDIDATOS[0].copy()
valido = np.zeros(NM, bool)
pendientes = np.arange(NM)
normales = N_M.tolist()
for cand in CANDIDATOS:
    puntos_ = cand[pendientes].tolist()
    libres = []
    for k, q in zip(pendientes.tolist(), puntos_):
        n = normales[k]
        _, hn, _, d = ARBOL.ray_cast(q, n, .4)
        # tapado: algo pegado, o la cara de dentro de un sólido
        if d is None or (d > .012 and hn[0] * n[0] + hn[1] * n[1] + hn[2] * n[2] < 0):
            libres.append(k)
    libres = np.array(libres, np.int64)
    elegido[libres] = cand[libres]
    valido[libres] = True
    pendientes = pendientes[~valido[pendientes]]
del ARBOL
marca(f'{NM} puntos de medida, {len(pendientes)} metidos dentro de algo')

ANCHO_I = 2048
ALTO_I = (NM + ANCHO_I - 1) // ANCHO_I
ref = np.where(np.abs(N_M[:, 2:3]) < .9, np.array([0., 0., 1.]), np.array([1., 0., 0.]))
ta = np.cross(N_M, ref)
ta /= np.maximum(np.linalg.norm(ta, axis=1, keepdims=True), 1e-9)
tb = np.cross(N_M, ta)
r_ = .001
esq = np.stack([elegido - ta * r_ - tb * r_ * .6, elegido + ta * r_ - tb * r_ * .6, elegido + tb * r_ * 1.2], 1).reshape(-1, 3)
tx, ty = np.arange(NM) % ANCHO_I, np.arange(NM) // ANCHO_I
uvm = np.stack([np.c_[tx + .02, ty + .02], np.c_[tx + .98, ty + .02], np.c_[tx + .5, ty + .98]], 1) / [ANCHO_I, ALTO_I]
me = bpy.data.meshes.new('muestras')
me.vertices.add(3 * NM)
me.vertices.foreach_set('co', esq.astype(np.float32).ravel())
me.loops.add(3 * NM)
me.loops.foreach_set('vertex_index', np.arange(3 * NM, dtype=np.int32))
me.polygons.add(NM)
me.polygons.foreach_set('loop_start', np.arange(0, 3 * NM, 3, dtype=np.int32))
me.uv_layers.new(name='luz').data.foreach_set('uv', uvm.astype(np.float32).ravel())
me.update(calc_edges=True)
m_med, nt, p_ = nuevo('h_muestras')
p_.inputs['Base Color'].default_value = (.5, .5, .5, 1)
NODO_MED = nt.nodes.new('ShaderNodeTexImage')
nt.nodes.active = NODO_MED
me.materials.append(m_med)
MUESTRAS_O = bpy.data.objects.new('muestras', me)
COL.objects.link(MUESTRAS_O)
MUESTRAS_O.visible_shadow = False             # (con todas las visibilidades apagadas Cycles no hornea nada)

pares = np.concatenate([muestra_de[TRI[:, [a, b]]] for a, b in ((0, 1), (1, 2), (2, 0))])
pares = np.concatenate([pares, pares[:, ::-1]])
pares = pares[pares[:, 0] != pares[:, 1]]


def vecinos(val, sirve):
    s_ = sirve[pares[:, 1]]
    i, j = pares[s_, 0], pares[s_, 1]
    n = np.bincount(i, minlength=NM)
    return acumular(i, val[j]) / np.maximum(n, 1)[:, None], n > 0


def repartir(val):
    """Los tapados toman la luz de sus vecinos y todo se suaviza un poco."""
    sirve = valido.copy()
    for _ in range(6):
        media, hay = vecinos(val, sirve)
        nuevos = ~sirve & hay
        if not nuevos.any():
            break
        val[nuevos] = media[nuevos]
        sirve |= nuevos
    media, hay = vecinos(val, sirve)
    val[hay] = val[hay] * .6 + media[hay] * .4
    return val


def seleccionar(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def hornear(juego_):
    for (nombre, a), nodo in NODOS_IMG.items():
        nodo.image = IMG[juego_][a]
    for a, o in enumerate(HORNO):
        seleccionar(o)
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=2, use_clear=True)
        marca(f'{juego_}{a} horneado')
    img = bpy.data.images.new(f'muestras_{juego_}', ANCHO_I, ALTO_I, alpha=False, float_buffer=True)
    NODO_MED.image = img
    seleccionar(MUESTRAS_O)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True)
    px = np.empty(ANCHO_I * ALTO_I * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    val = repartir(px.reshape(-1, 4)[:NM, :3].astype(np.float64))
    marca(f'{juego_} en vértices: media {val.mean(axis=0)}, a oscuras {(val.sum(1) < 1e-5).mean():.3f}')
    return val[muestra_de].astype(np.float32)




def pasada(fija):
    """La fija rebota en color; la de parpadeo, en gris, para que sus dos canales sean comparables."""
    for p, v in ALBEDOS:
        g = .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
        p.inputs['Base Color'].default_value = (*(v if fija else (g, g, g)), 1)
    for o in nuestras:
        o.hide_render = (o['grupo'] == 0) != fija
    for o in suyas:
        o.hide_render = not fija
    for p, fuerza in EMISORES:
        p.inputs['Emission Strength'].default_value = fuerza if fija else 0


pasada(False)
S.cycles.samples = max(48, MUESTRAS // 2)
V_LUZ = hornear('Luz')
pasada(True)
S.cycles.samples = MUESTRAS
V_COLOR = np.minimum(hornear('Color'), 16)
from limpiar_mundo import suavizar_vertices
suavizar_vertices(P_V, N_V, TRI, [V_LUZ, V_COLOR])

# ------------------------------------------------------------------ limpiar y guardar los mapas
from limpiar_mundo import limpiar_mundo

ajuste = S.render.image_settings
ajuste.file_format = 'OPEN_EXR'
ajuste.color_depth = '16'
ajuste.color_mode = 'RGB'
ajuste.exr_codec = 'ZIP'
S.view_settings.view_transform = 'Raw'
S.view_settings.look = 'None'
S.view_settings.exposure = 0


def pixeles(img):
    lado = img.size[0]
    px = np.empty(lado * lado * 4, np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(lado, lado, 4)


PX = {juego_: [pixeles(img) for img in imagenes] for juego_, imagenes in IMG.items()}
limpiar_mundo([[px[..., :3] for px in PX[j]] for j in ('Color', 'Luz')],          # vistas: se limpian en su sitio
              [(np.array(c[1], np.float64), *SITIO[k]) for k, c in enumerate(CARAS)], LADO, marca)
for juego_, imagenes in IMG.items():
    for a, img in enumerate(imagenes):
        img.pixels.foreach_set(PX[juego_][a].ravel())
        print(juego_, a, 'max', float(PX[juego_][a][..., :3].max()), flush=True)
        img.save_render(str(DESTINO / f'{juego_}{a}.exr'), scene=S)
marca('mapas guardados')


# ------------------------------------------------------------------ suelo mojado cerca de las piscinas
def ruido_m(x, y, freq, semilla):
    """Ruido de valor sobre coordenadas en metros."""
    r = np.random.default_rng(semilla).random((512, 512)).astype(np.float32)
    u, v = x * freq, y * freq
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    i0, i1, j0, j1 = i % 512, (i + 1) % 512, j % 512, (j + 1) % 512
    return (r[j0, i0] * (1 - fu) + r[j0, i1] * fu) * (1 - fv) + (r[j1, i0] * (1 - fu) + r[j1, i1] * fu) * fv


def fbm_m(x, y, freq, octavas, semilla):
    s, amp, tot = 0, 1., 0.
    for k in range(octavas):
        s = s + amp * ruido_m(x, y, freq * 2 ** k, semilla + k)
        tot += amp
        amp *= .55
    return s / tot


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def guardar_png(ruta, canales):
    alto, ancho = canales[0].shape
    im = bpy.data.images.new(ruta.stem, ancho, alto, alpha=True, float_buffer=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack(canales).astype(np.float32).ravel())
    im.filepath_raw = str(ruta)
    im.file_format = 'PNG'
    im.save()


ANCHO_M, ALTO_M = plano.ANCHO_X, plano.ANCHO_Y
MX, MY = 2048, 1860
xs = (np.arange(MX, dtype=np.float32) + .5) * ANCHO_M / MX
ys = (np.arange(MY, dtype=np.float32) + .5) * ALTO_M / MY
X, Y = np.meshgrid(xs, ys)
cerca_bajo = plano.cercania().astype(np.float32)
ci = np.clip((Y / plano.P_CERCA - .5), 0, cerca_bajo.shape[0] - 1.001)
cj = np.clip((X / plano.P_CERCA - .5), 0, cerca_bajo.shape[1] - 1.001)
i0, j0 = ci.astype(int), cj.astype(int)
fi, fj = ci - i0, cj - j0
cerca_ = ((cerca_bajo[i0, j0] * (1 - fj) + cerca_bajo[i0, j0 + 1] * fj) * (1 - fi)
          + (cerca_bajo[i0 + 1, j0] * (1 - fj) + cerca_bajo[i0 + 1, j0 + 1] * fj) * fi)
grande = (fbm_m(X, Y, .23, 4, 11) - .5) * 1.45 + .5
medio_ = (fbm_m(X, Y, 1.27, 5, 23) - .5) * 1.5 + .5
campo = grande + (medio_ - .5) * .75 + .06 * cerca_
humedo = suave(.40, .56, campo) * suave(0, .6, cerca_)
charco = suave(.62, .69, campo) * suave(.3, 1, cerca_)
borde = suave(.41, .46, campo) * (1 - suave(.46, .51, campo)) * suave(.3, 1, cerca_)
manchas = suave(.45, .72, (fbm_m(X, Y, .9, 6, 41) - .5) * 1.5 + .5)
guardar_png(DESTINO / 'Texturas' / 'Humedad.png', [humedo, charco, borde, manchas])
CU = np.arange(512, dtype=np.float32)


def repetible(ciclos, octavas, semilla):
    s, amp, tot = 0, 1., 0.
    for k in range(octavas):
        n = ciclos * 2 ** k
        r = np.random.default_rng(semilla + k).random((n, n)).astype(np.float32)
        u = CU * n / 512
        i = u.astype(int)
        f = u - i
        f = f * f * (3 - 2 * f)
        a_, b_ = i % n, (i + 1) % n
        fila0 = r[a_][:, a_] * (1 - f) + r[a_][:, b_] * f
        fila1 = r[b_][:, a_] * (1 - f) + r[b_][:, b_] * f
        s = s + amp * (fila0 * (1 - f[:, None]) + fila1 * f[:, None])
        tot += amp
        amp *= .55
    return s / tot


guardar_png(DESTINO / 'Texturas' / 'Ruido.png', [repetible(8, 6, 51), repetible(32, 4, 61), repetible(256, 1, 71), repetible(4, 5, 81)])

# muros del plano (para que el suelo mojado no refleje lámparas de la sala de al lado)
ox = (np.arange(ANCHO_M * 2) + .5) / 2
oy = (np.arange(ALTO_M * 2) + .5) / 2
OXg, OYg = np.meshgrid(ox, oy)
libre_ = np.zeros(OXg.shape, bool)
for z in (1.6, 2.35, -.6, -2.0):
    libre_ |= V.en(OXg, OYg, np.full_like(OXg, z)) > 0
o1 = (~libre_).astype(np.float32)
guardar_png(DESTINO / 'Texturas' / 'Muros.png', [o1, o1, o1, np.ones_like(o1)])
marca('humedad y muros')

# ------------------------------------------------------------------ escritura (coordenadas de Unity)
blob = bytearray()
MALLAS = []


def escribir(nombre, tipo, mat, grupo, pos, nor, arrays, idx, atlas=0):
    pos = np.array(pos, np.float32)
    pos = np.stack([pos[:, 0] - OX, pos[:, 2], pos[:, 1] - OY], 1).astype(np.float32)
    nor = np.array(nor, np.float32)[:, [0, 2, 1]]
    tri = np.array(idx, np.uint32).reshape(-1, 3)[:, [0, 2, 1]]        # al cambiar de mano se invierte el giro
    d = dict(nombre=nombre, tipo=tipo, mat=mat, atlas=atlas, cx=grupo[0], cy=grupo[1], nv=len(pos), nt=len(tri) * 3, desde=len(blob))
    for arr in (pos, nor, *arrays):
        blob.extend(np.ascontiguousarray(arr, np.float32).tobytes())
    blob.extend(np.ascontiguousarray(tri, np.uint32).tobytes())
    MALLAS.append(d)


grupos = collections.defaultdict(list)
for k, (mat, e, _, _) in enumerate(CARAS):
    c = (sum(p[0] for p in e) / 4, sum(p[1] for p in e) / 4)
    grupos[(int(c[0] // CH), int(c[1] // CH)), mat, SITIO[k][0]].append(k)
for (trozo, mat, a), lista in sorted(grupos.items()):
    pos, nor, uv0, uv1, idx = [], [], [], [], []
    for k in lista:
        _, e, nrm, uv = CARAS[k]
        n0 = len(pos)
        pos += e
        nor += [nrm] * 4
        uv0 += uv
        uv1 += uv_luz(k)
        idx += [n0, n0 + 1, n0 + 2, n0, n0 + 2, n0 + 3]
    escribir(f'{mat}_{trozo[0]}_{trozo[1]}_{a}', 'E', mat, trozo, pos, nor, (np.array(uv0, np.float32), np.array(uv1, np.float32)), idx, a)

for (grupo, mat), b in sorted(VERT.items(), key=lambda kv: str(kv[0])):
    n0, n = DONDE[grupo, mat]
    puerta = grupo[0] == 'puerta'
    g = (grupo[1], -1) if puerta else grupo
    escribir(f"{'Puerta' if puerta else 'V'}_{mat}_{g[0]}_{g[1]}", 'P' if puerta else 'V', mat, g, b['pos'], b['nor'],
             (np.array(b['uv'], np.float32), V_LUZ[n0:n0 + n], V_COLOR[n0:n0 + n]), b['idx'])

for trozo, d in sorted(partes.items()):
    escribir(f'Lamparas_{trozo[0]}_{trozo[1]}', 'L', 'Lampara', trozo, d['pos'], d['nor'],
             (np.array(d['col'], np.float32), np.array(d['uv0'], np.float32), np.array(d['uv1'], np.float32)), d['idx'])
(DESTINO / 'mapa22.bytes').write_bytes(bytes(blob))


def caja_u(x, y, z, w, d, h):
    p = u_((x, y, z))
    return dict(x=p[0], y=p[1], z=p[2], w=max(w, .02), h=max(h, .02), d=max(d, .02))


layout = json.loads((REV / 'layout.json').read_text(encoding='utf-8'))
colisiones = [caja_u(*b) for b in layout['colliders'] if not plano.dentro(b[0], b[1], BLOQUE_B)]
colisiones += [caja_u(x, y, (a + b) / 2, 2 * r, 2 * r, b - a) for x, y, a, b, r in mapa.COLUMNAS]
colisiones += [caja_u(*c) for c in CAJAS]

# rutas desde la puerta de la base (las usa la prueba automática)
cols = [[x, y, (a + b) / 2, 2 * r, 2 * r, b - a] for x, y, a, b, r in mapa.COLUMNAS]
hojas = [(c - 1.04, p - 1.6, c - .24, p + 1.6) if e == 'y' else (p - 1.6, c - 1.04, p + 1.6, c - .24) for e, c, p, z, h in mapa.PUERTAS if h]
_, ruta = V.alcance((base_['x'], 70.6, 0), layout['colliders'] + cols + CAJAS, caros=hojas)
rutas, sin_camino = [], []
for n, p in mapa.DESTINOS.items():
    r = ruta(p)
    if r is None:
        sin_camino.append(n)
        continue
    r = [r[i] for i in range(0, len(r), 2)] + [r[-1]]
    r = [(base_['x'], base_['puerta_y'] - 1.6, 0.0)] + r
    rutas.append(dict(n=n, p=[c for q in r for c in u_(q)]))
print('sin camino', sin_camino, flush=True)

mats_usados = sorted({m['mat'] for m in MALLAS if m['mat'] != 'Lampara'})
materiales = []
for n in mats_usados:
    r = dict(registro(n))
    r['color'] = list(r['color'])
    materiales.append(r)

hojas_puerta = []
for row in ORIGEN['leaves']:
    p = u_(row)
    hojas_puerta.append(dict(x=p[0], y=p[1], z=p[2], giro=row[3]))
json.dump(dict(
    origen=[-OX, -OY], lado=[ANCHO_M, ALTO_M], trozo=CH, mallas=MALLAS, materiales=materiales,
    colisiones=colisiones,
    lamparas=[dict(x=x - OX, y=z, z=y - OY, p=p, g=g, mx=.6 if not l['estrecha'] else .6 if l['sala'] == 1 else .3,
                   mz=.6 if not l['estrecha'] else .3 if l['sala'] == 1 else .6) for (x, y, z, p, g, e), l in zip(LAMP, D['lamparas'])],
    puertas=hojas_puerta,
    aguas=[dict(x0=a[0] - OX, z0=a[1] - OY, x1=a[2] - OX, z1=a[3] - OY, fondo=a[4], nivel=a[5]) for a in mapa.AGUA],
    sonidos=[dict(x=q[0] - OX, y=q[2], z=q[1] - OY) for q in ORIGEN['sonido']],
    vado=[dict(x=q[0] - OX, y=0, z=q[1] - OY) for q in mapa.VADO],
    rutas=rutas,
    vistas=[dict(n=n, ojo=list(u_(v['ojo'])), mira=list(u_(v['mira']))) for n, v in D['vistas'].items()]),
    open(DESTINO / 'mapa22.json', 'w'))
marca(f'EXPORTADO {len(MALLAS)} mallas, {len(blob) // 1048576} MB, {len(colisiones)} colisiones, {len(rutas)} rutas')
