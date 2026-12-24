"""Las dos puertas del Nivel 0, mismo diseño y medidas que puertas.py, con acabado fotorrealista.
Solo Blender: texturas 4K, geometría de herrajes y renders para aprobar. No toca Unity.

  blender -b --factory-startup -P puertas_ultra.py -- [muestras] [porcentaje] [vistas,separadas,por,comas]
También se puede ejecutar en un Blender abierto (MCP): monta su propia escena «Puertas ultra» y no toca
las demás; ARGS = [muestras, porcentaje, vistas] ocupa el sitio de la línea de órdenes.
"""
import bpy as b, bmesh, math, sys, random, numpy as np
from pathlib import Path
from mathutils import Vector

D = Path(__file__).parent
TEX = D / 'Texturas'; TEX.mkdir(exist_ok=True)
FUENTES = D.parents[1] / 'Recursos/PolyHaven/Texturas'
args = globals().get('ARGS', sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
MUESTRAS = int(args[0]) if args else 192
PORCENTAJE = int(args[1]) if len(args) > 1 else 100
VISTAS = [v for v in args[2].split(',') if v] if len(args) > 2 else None

if b.app.background:
    b.ops.wm.read_factory_settings(use_empty=True)
    s = b.context.scene
else:
    vieja = b.data.scenes.get('Puertas ultra')
    if vieja:
        datos = {o.data for o in vieja.collection.all_objects if o.data}           # solo lo creado aquí
        mats = {m for d_ in datos for m in getattr(d_, 'materials', []) if m}
        imgs = {n.image for m in mats if m.node_tree for n in m.node_tree.nodes if getattr(n, 'image', None)}
        for o in list(vieja.collection.all_objects): b.data.objects.remove(o, do_unlink=True)
        b.data.scenes.remove(vieja)
        for grupo in (datos, mats, imgs):
            for q in list(grupo):
                if not q.users: b.data.batch_remove([q])
    s = b.data.scenes.new('Puertas ultra')
    b.context.window_manager.windows[0].scene = s
random.seed(7)

# ====================================================================== texturas (las genera texturas.py)
def lee(nombre, datos):
    im = b.data.images.load(str(TEX / (nombre + '.png')))
    if datos: im.colorspace_settings.name = 'Non-Color'
    return im


texturas = [(lee(n + '_color', False), lee(n + '_normal', True), lee(n + '_rugoso', True),
             lee(n + '_barniz', True), lee(n + '_barniz_rugoso', True)) for n in ('Nogal', 'Moho')]

# ====================================================================== materiales
def principled(n):
    m = b.data.materials.new(n); m.use_nodes = True
    return m, m.node_tree, next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')


def pon(p, nombre, valor):
    if nombre in p.inputs: p.inputs[nombre].default_value = valor


def plano(n, color, rugoso=.55, metal=0.0):
    m, t, p = principled(n)
    pon(p, 'Base Color', (*color, 1)); pon(p, 'Roughness', rugoso); pon(p, 'Metallic', metal)
    return m


def imagen(t, img):
    nd = t.nodes.new('ShaderNodeTexImage'); nd.image = img; nd.interpolation = 'Cubic'; nd.extension = 'MIRROR'; return nd


def madera_puerta(nombre, maps):
    m, t, p = principled(nombre)
    color, normal, rugoso, barniz, barniz_r = maps
    t.links.new(imagen(t, color).outputs[0], p.inputs['Base Color'])
    t.links.new(imagen(t, rugoso).outputs[0], p.inputs['Roughness'])
    t.links.new(imagen(t, barniz).outputs[0], p.inputs['Coat Weight'])
    t.links.new(imagen(t, barniz_r).outputs[0], p.inputs['Coat Roughness'])
    nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(imagen(t, normal).outputs[0], nm.inputs['Color'])
    t.links.new(nm.outputs[0], p.inputs['Normal'])
    pon(p, 'Specular IOR Level', .4); pon(p, 'Coat IOR', 1.46)
    return m


def nodo(t, tipo, **v):
    nd = t.nodes.new(tipo)
    for k, val in v.items(): setattr(nd, k, val)
    return nd


def mates(t, op, a, c=None):
    nd = nodo(t, 'ShaderNodeMath', operation=op)
    for k, v in enumerate([a, c]):
        if v is None: continue
        if isinstance(v, (int, float)): nd.inputs[k].default_value = v
        else: t.links.new(v, nd.inputs[k])
    return nd.outputs[0]


def ruido_nodo(t, coord, escala, detalle=6, rug=.6, estira=(1, 1, 1)):
    mp = t.nodes.new('ShaderNodeMapping'); t.links.new(coord, mp.inputs['Vector']); mp.inputs['Scale'].default_value = estira
    nz = t.nodes.new('ShaderNodeTexNoise'); t.links.new(mp.outputs[0], nz.inputs['Vector'])
    nz.inputs['Scale'].default_value = escala; nz.inputs['Detail'].default_value = detalle; nz.inputs['Roughness'].default_value = rug
    return nz.outputs['Fac']


def rampa(t, v, a, c):
    nd = t.nodes.new('ShaderNodeMapRange'); nd.interpolation_type = 'SMOOTHSTEP'
    t.links.new(v, nd.inputs['Value']); nd.inputs['From Min'].default_value = a; nd.inputs['From Max'].default_value = c
    return nd.outputs['Result']


def tinta(t, a, color, factor):
    nd = nodo(t, 'ShaderNodeMix', data_type='RGBA')
    t.links.new(factor, nd.inputs['Factor'])
    for nombre, v in (('A', a), ('B', color)):
        ent = next(e for e in nd.inputs if e.name == nombre and e.type == 'RGBA')
        if isinstance(v, tuple): ent.default_value = (*v, 1)
        else: t.links.new(v, ent)
    return next(o for o in nd.outputs if o.type == 'RGBA')


def madera_maciza(nombre, color, horizontal=False, moho=False, barniz=.35):
    """Cerco y cantos: nogal barnizado con veta de textura, roces, mugre en los rincones."""
    m, t, p = principled(nombre)
    co = t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    mp = t.nodes.new('ShaderNodeMapping'); t.links.new(co, mp.inputs['Vector'])
    # u a través de la veta, v a lo largo
    sx = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(mp.outputs[0], sx.inputs[0])
    u = mates(t, 'ADD', sx.outputs['Z' if horizontal else 'X'], mates(t, 'MULTIPLY', sx.outputs['Y'], .7))
    v = sx.outputs['X' if horizontal else 'Z']
    cb = t.nodes.new('ShaderNodeCombineXYZ')
    t.links.new(mates(t, 'MULTIPLY', u, 2.6), cb.inputs['X']); t.links.new(mates(t, 'MULTIPLY', v, .55), cb.inputs['Y'])
    tx = t.nodes.new('ShaderNodeTexImage'); tx.image = b.data.images.load(str(FUENTES / 'fine_grained_wood_diff.jpg'), check_existing=True)
    t.links.new(cb.outputs[0], tx.inputs['Vector'])
    gris = t.nodes.new('ShaderNodeRGBToBW'); t.links.new(tx.outputs[0], gris.inputs[0])
    media = .5 * (color[0] + color[1])
    k = rampa(t, gris.outputs[0], .016, .075)
    base = tinta(t, tuple(q * .45 for q in color), tuple(q * 1.9 for q in color), k)
    mota = ruido_nodo(t, co, 9, 8)
    base = tinta(t, base, tuple(q * .5 for q in color), mates(t, 'MULTIPLY', rampa(t, mota, .5, .72), .55))
    # roces y barniz saltado sobre todo abajo y en las aristas
    punta = t.nodes.new('ShaderNodeNewGeometry').outputs['Pointiness']
    bajo = rampa(t, sx.outputs['Z'], .45, .0)
    golpes = rampa(t, ruido_nodo(t, co, 38, 7, .75), .63, .70)
    roce = mates(t, 'MULTIPLY', golpes, mates(t, 'ADD', mates(t, 'MULTIPLY', bajo, .9), mates(t, 'MULTIPLY', rampa(t, punta, .53, .66), .35)))
    base = tinta(t, base, (.16, .085, .04), mates(t, 'MINIMUM', roce, 1))
    ao = t.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .035
    mugre = rampa(t, ao.outputs['AO'], .95, .45)
    base = tinta(t, base, (.006, .0045, .003), mates(t, 'MULTIPLY', mugre, .7))
    rug = mates(t, 'ADD', .28, mates(t, 'MULTIPLY', ruido_nodo(t, co, 6, 5), .22))
    rug = mates(t, 'ADD', rug, mates(t, 'ADD', mates(t, 'MULTIPLY', roce, .3), mates(t, 'MULTIPLY', mates(t, 'SUBTRACT', 1, k), .12)))
    capa = mates(t, 'SUBTRACT', barniz, mates(t, 'MINIMUM', roce, barniz))
    altura = mates(t, 'ADD', mates(t, 'MULTIPLY', k, .8), mates(t, 'MULTIPLY', ruido_nodo(t, co, 420, 3), .15))
    if moho:
        zona = mates(t, 'ADD', mates(t, 'MULTIPLY', rampa(t, sx.outputs['Z'], .8, .0), .24), mates(t, 'MULTIPLY', ruido_nodo(t, co, 7.5, 12, .8), 1))
        zona = mates(t, 'ADD', zona, mates(t, 'MULTIPLY', mates(t, 'SUBTRACT', ruido_nodo(t, co, 48, 5, .7), .5), .5))
        mh = mates(t, 'MULTIPLY', rampa(t, zona, .66, .80), .9)
        motas = mates(t, 'MULTIPLY', rampa(t, ruido_nodo(t, co, 95, 3), .60, .68), rampa(t, zona, .52, .70))
        verde = tinta(t, (.012, .020, .008), (.055, .072, .030), rampa(t, ruido_nodo(t, co, 180, 4), .42, .66))
        base = tinta(t, base, verde, mates(t, 'MINIMUM', mates(t, 'ADD', mh, motas), 1))
        vello = mates(t, 'MINIMUM', mates(t, 'ADD', mh, motas), 1)
        rug = mates(t, 'ADD', rug, mates(t, 'MULTIPLY', vello, .4))
        capa = mates(t, 'MULTIPLY', capa, mates(t, 'SUBTRACT', 1, vello))
        altura = mates(t, 'ADD', altura, mates(t, 'MULTIPLY', vello, ruido_nodo(t, co, 300, 3)))
    t.links.new(base, p.inputs['Base Color'])
    t.links.new(rug, p.inputs['Roughness']); t.links.new(capa, p.inputs['Coat Weight'])
    pon(p, 'Coat Roughness', .26); pon(p, 'Specular IOR Level', .3)
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .00035; bp.inputs['Strength'].default_value = .55
    t.links.new(altura, bp.inputs['Height']); t.links.new(bp.outputs[0], p.inputs['Normal'])
    return m


def laton(nombre, pulido=0.0, sucio=1.0):
    """Latón envejecido: el mismo tono, con pátina en los rincones, microarañazos y brillo donde se toca."""
    m, t, p = principled(nombre)
    co = t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    ao = t.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .009
    hueco = rampa(t, ao.outputs['AO'], .97, .5)
    nubes = ruido_nodo(t, co, 38, 9, .68)
    patina = mates(t, 'MINIMUM', mates(t, 'ADD', mates(t, 'MULTIPLY', hueco, 1.1), mates(t, 'MULTIPLY', rampa(t, nubes, .44, .72), .85)), 1)
    patina = mates(t, 'MULTIPLY', patina, sucio * (1 - pulido * .8))
    base = tinta(t, (.50, .285, .082), (.105, .058, .020), patina)
    oxido = mates(t, 'MULTIPLY', rampa(t, ruido_nodo(t, co, 260, 5, .7), .60, .72), mates(t, 'ADD', patina, .15))
    base = tinta(t, base, (.040, .048, .028), mates(t, 'MINIMUM', oxido, .75))
    t.links.new(base, p.inputs['Base Color'])
    pon(p, 'Metallic', 1.0)
    rayas = ruido_nodo(t, co, 900, 3, .6, (.06, 1, 1))
    rug = mates(t, 'ADD', .27 - .13 * pulido, mates(t, 'MULTIPLY', patina, .26))
    rug = mates(t, 'ADD', rug, mates(t, 'MULTIPLY', rampa(t, ruido_nodo(t, co, 120, 4), .5, .75), .14 * (1 - pulido * .5)))
    t.links.new(rug, p.inputs['Roughness'])
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .00012; bp.inputs['Strength'].default_value = .5
    alt = mates(t, 'ADD', rayas, mates(t, 'MULTIPLY', ruido_nodo(t, co, 520, 2), .7))
    t.links.new(alt, bp.inputs['Height']); t.links.new(bp.outputs[0], p.inputs['Normal'])
    return m


brass, brass_mano, brass_placa = laton('Latón gastado'), laton('Latón pulido por la mano', .85), laton('Latón de placa', .1, 1.15)
negro = plano('Bakelita', (.004, .003, .002), .45)
nogal_cerco = madera_maciza('Cerco nogal', (.027, .011, .0042))
nogal_dintel = madera_maciza('Dintel nogal', (.027, .011, .0042), horizontal=True)
moho_cerco = madera_maciza('Cerco moho', (.022, .0095, .0038), moho=True)
moho_dintel = madera_maciza('Dintel moho', (.022, .0095, .0038), horizontal=True, moho=True)
canto_nogal = madera_maciza('Canto nogal', (.030, .012, .0045), barniz=.55)
canto_moho = madera_maciza('Canto moho', (.024, .013, .006), moho=True, barniz=.3)

# ====================================================================== geometría
def activo(o):
    b.ops.object.select_all(action='DESELECT'); o.select_set(True); b.context.view_layer.objects.active = o


def suaviza(o, angulo=35):
    activo(o); b.ops.object.shade_smooth_by_angle(angle=math.radians(angulo))


def acabado(o, r=0.0, seg=4):
    if r:
        md = o.modifiers.new('Canto', 'BEVEL'); md.width = r; md.segments = seg; md.harden_normals = True
        activo(o); b.ops.object.shade_smooth()
        b.ops.object.modifier_apply(modifier=md.name)
    return o


def caja(n, cx, cy, cz, w, d, hh, m, r=.0015):
    b.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz)); o = b.context.object
    o.scale = (w, d, hh); b.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.name = n; o.data.materials.append(m)
    return acabado(o, r)


def torno(n, origen, direccion, perfil, m, lados=64):
    """Sólido de revolución: perfil [(radio, avance)] a lo largo de 'direccion'."""
    me = b.data.meshes.new(n); bm = bmesh.new()
    anillos = [[bm.verts.new((r * math.cos(6.2831853 * k / lados), r * math.sin(6.2831853 * k / lados), a)) for k in range(lados)] for r, a in perfil]
    for q, p_ in zip(anillos, anillos[1:]):
        for k in range(lados): bm.faces.new((q[k], q[(k + 1) % lados], p_[(k + 1) % lados], p_[k]))
    bm.faces.new(list(reversed(anillos[0]))); bm.faces.new(anillos[-1])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = b.data.objects.new(n, me); s.collection.objects.link(o)
    o.location = origen; o.rotation_euler = Vector(direccion).to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(m); suaviza(o, 40)
    return o


def corta(o, herramienta):
    md = o.modifiers.new('Corte', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = herramienta; md.solver = 'EXACT'
    activo(o); b.ops.object.modifier_apply(modifier=md.name)
    b.data.objects.remove(herramienta, do_unlink=True)


def tornillo(cx, cy, cz, lado, r=.0042):
    """Cabeza avellanada con arandela y ranura, cada una girada a su aire."""
    o = torno('Tornillo', (cx, cy, cz), (0, lado, 0), [(r * 1.18, -.001), (r * 1.18, .0002), (r, .0004), (r * .93, .0011), (r * .6, .0016), (r * .2, .0017)], brass, 32)
    ranura = caja('Ranura', cx, cy + lado * .0017, cz, r * 2.4, .0016, r * .26, negro, .0001)
    ranura.rotation_euler.y = random.uniform(0, math.pi)
    fondo = ranura.copy(); fondo.data = ranura.data.copy(); s.collection.objects.link(fondo)
    fondo.scale = (.78, .2, .85); fondo.location.y = cy + lado * .00095
    b.context.view_layer.update()
    corta(o, ranura)


def herrajes(X, lado):
    """lado -1: cara que mira a la cámara. Misma placa, roseta, manilla recta y bocallave."""
    yf = lado * .023                                             # cara de la hoja
    placa = caja('Placa', X - .529, yf + lado * .0035, 1.01, .058, .007, .212, brass_placa, .0022)
    for z in (.91, 1.107): tornillo(X - .529, yf + lado * .007, z, lado)
    # escudo de la llave: aro escalonado con el ojo calado
    esc = torno('Bocallave', (X - .529, yf + lado * .0065, .953), (0, lado, 0),
                [(.0215, 0), (.0215, .0022), (.0198, .0038), (.0158, .0042), (.0148, .0032), (.010, .0032), (.0095, .0046)], brass)
    ojo = torno('Ojo', (X - .529, yf, .9575), (0, lado, 0), [(.0036, 0), (.0036, .02)], negro, 24)
    pie = caja('Pie ojo', X - .529, yf + lado * .01, .9505, .0032, .02, .012, negro, .0001)
    b.context.view_layer.update()
    corta(esc, ojo); corta(esc, pie)
    caja('Fondo cerradura', X - .529, yf + lado * .0072, .953, .011, .0006, .022, negro, 0)
    # roseta, cuello y manilla
    torno('Roseta', (X - .529, yf + lado * .0065, 1.052), (0, lado, 0),
          [(.036, 0), (.036, .0035), (.0345, .0062), (.0300, .0078), (.0285, .0062), (.0255, .0062), (.0238, .0098), (.0185, .0122), (.0178, .0135)], brass)
    torno('Cuello', (X - .529, yf + lado * .018, 1.052), (0, lado, 0),
          [(.0175, 0), (.0175, .003), (.0148, .006), (.0148, .030), (.0162, .033), (.0162, .040), (.0152, .043)], brass)
    yl = yf + lado * .062
    torno('Manilla', (X - .541, yl, 1.052), (1, 0, 0),
          [(.006, 0), (.0118, .0012), (.0138, .004), (.0142, .010), (.0138, .024), (.0136, .030), (.0142, .031), (.0142, .139),
           (.0136, .140), (.0136, .142), (.0146, .143), (.0146, .147), (.0128, .1496), (.007, .151), (.002, .1515)], brass_mano, 72)


def bisagra(X, z):
    hx, hy = X + .6415, -.0245
    largo, hueco = .095, .0009
    tramo = (largo - 4 * hueco) / 5
    for k in range(5):
        z0 = z - largo / 2 + k * (tramo + hueco)
        torno('Nudillo', (hx, hy, z0), (0, 0, 1), [(.0090, 0), (.0100, .0009), (.0100, tramo - .0009), (.0090, tramo)], brass, 40)
    torno('Alma', (hx, hy, z - largo / 2), (0, 0, 1), [(.0062, 0), (.0062, largo)], negro, 24)
    for sg in (-1, 1):
        torno('Remate', (hx, hy, z + sg * largo / 2), (0, 0, sg), [(.0072, 0), (.0078, .0016), (.0055, .0034), (.0062, .0058), (.0038, .0082), (.001, .0090)], brass, 40)
    caja('Pala', hx - .012, -.0236, z, .022, .0016, largo, brass, .0004)
    for dz in (-.03, 0, .03): tornillo(hx - .016, -.0244, z + dz, -1, .0031)


def puerta(X, moho):
    cara = madera_puerta('Humedad' if moho else 'Roble', texturas[moho])
    canto_m = canto_moho if moho else canto_nogal
    cm, dm = (moho_cerco, moho_dintel) if moho else (nogal_cerco, nogal_dintel)
    # hoja: las dos caras con su chapa (proyección XZ, como antes) y los cuatro cantos de madera maciza
    hoja = caja('Hoja', X, 0, 1.066, 1.28, .046, 2.112, cara, 0)
    hoja.data.materials.append(canto_m)
    uv = hoja.data.uv_layers.active.data
    for poly in hoja.data.polygons:
        if abs(poly.normal.y) < .5: poly.material_index = 1
        for li in poly.loop_indices:
            p_ = hoja.data.vertices[hoja.data.loops[li].vertex_index].co
            u_ = p_.x / 1.28 + .5
            uv[li].uv = (u_ if poly.normal.y <= .5 else 1 - u_, p_.z / 2.112 + .5)
    acabado(hoja, .0022)
    # cerco: mismas jambas y dintel, con el fondo y el ancho que tiene en el juego, más el forro interior
    for sg in (-1, 1):
        caja('Jamba', X + sg * .7188, 0, 1.0625, .0868, .258, 2.125, cm, .0042)
        dentro = .6525 if sg > 0 else .6437             # del lado de las bisagras deja sitio al nudillo
        caja('Forro', X + sg * (dentro + .676) / 2, 0, 1.0625, .676 - dentro, .206, 2.125, cm, .0016)
    caja('Dintel', X, 0, 2.17, 1.524, .262, .09, dm, .0042)
    caja('Forro alto', X, 0, 2.1285, 1.352, .206, .007, dm, .001)
    caja('Junta', X, -.1292, 2.1252, 1.352, .0006, .0009, negro, 0)
    # herrajes
    herrajes(X, -1); herrajes(X, 1)
    for z in (.22, 1.03, 1.85): bisagra(X, z)
    # resbalón en el canto y cerradero en la jamba
    caja('Frente resbalon', X - .6402, 0, 1.052, .0012, .026, .16, brass_placa, .0004)
    caja('Resbalon', X - .642, -.001, 1.052, .004, .016, .034, brass_mano, .0012)
    caja('Cerradero', X - .6435, -.001, 1.052, .0014, .03, .19, brass_placa, .0005)
    # pletina del umbral
    caja('Umbral', X, 0, .0035, 1.352, .206, .007, brass_placa, .0022)


puerta(-.94, 0)
puerta(.94, 1)

# ---------------------------------------------------------------- entorno (solo para el render)
def textura_entorno(n, ruta, escala, rug=.85, relieve=None, tinte=(1, 1, 1)):
    m, t, p = principled(n)
    co = t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    sx = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(co, sx.inputs[0])
    cb = t.nodes.new('ShaderNodeCombineXYZ')
    t.links.new(mates(t, 'MULTIPLY', sx.outputs['X'], escala), cb.inputs['X'])
    t.links.new(mates(t, 'MULTIPLY', sx.outputs['Z' if n == 'Papel' else 'Y'], escala), cb.inputs['Y'])
    tx = t.nodes.new('ShaderNodeTexImage'); tx.image = b.data.images.load(str(ruta)); t.links.new(cb.outputs[0], tx.inputs['Vector'])
    col = tinta(t, tx.outputs[0], tuple(q * .7 for q in tinte), mates(t, 'MULTIPLY', rampa(t, ruido_nodo(t, co, 2.2, 8, .65), .48, .75), .35))
    t.links.new(col, p.inputs['Base Color']); pon(p, 'Roughness', rug)
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .002; bp.inputs['Strength'].default_value = .5
    t.links.new(tx.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], p.inputs['Normal'])
    return m


papel = textura_entorno('Papel', D.parents[1] / 'Revision15/Texturas/Papel.png', 1.5, tinte=(.45, .36, .2))
moqueta = textura_entorno('Moqueta', FUENTES / 'dirty_carpet_diff.jpg', .9, .95, tinte=(.2, .17, .1))
rodapie = plano('Rodapie', (.42, .36, .22), .55)
caja('Suelo', 0, 0, -.055, 10, 9, .11, moqueta, 0)
for x0, x1 in [(-4.5, -1.702), (-.178, .178), (1.702, 4.5)]:
    caja('Muro', (x0 + x1) / 2, 0, 1.8, x1 - x0, .2, 3.6, papel, 0)
    caja('Rodapie', (x0 + x1) / 2, -.107, .045, x1 - x0, .014, .09, rodapie, .003)
for X in (-.94, .94):
    caja('Muro alto', X, 0, 2.9075, 1.525, .2, 1.385, papel, 0)
    caja('Fondo', X, .17, 1.07, 1.36, .02, 2.14, negro, 0)

# ====================================================================== luz, cámaras y render
def luz(pos, hacia, color, energia, tam):
    b.ops.object.light_add(type='AREA', location=pos); o = b.context.object
    o.data.energy = energia; o.data.color = color; o.data.size = tam
    o.rotation_euler = (Vector(hacia) - o.location).to_track_quat('-Z', 'Y').to_euler()


luz((-1.4, -1.1, 2.95), (-1, 0, 1), (1, .79, .51), 100, 1.0)
luz((1.6, -1.2, 2.84), (1, 0, .8), (1, .94, .76), 112, 1.0)
luz((0, -3, 1.5), (0, 0, .9), (1, .93, .8), 40, 2.2)
luz((-2.9, -.75, 1.5), (0, 0, 1.0), (1, .9, .7), 16, .25)        # rasante: saca el relieve
s.world = b.data.worlds.new('Interior'); s.world.use_nodes = True
fondo = next(q for q in s.world.node_tree.nodes if q.type == 'BACKGROUND')
fondo.inputs['Color'].default_value = (.14, .135, .11, 1)

s.render.engine = 'CYCLES'
prefs = b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use = d.type == 'OPTIX'
s.cycles.device = 'GPU'; s.cycles.samples = MUESTRAS; s.cycles.adaptive_threshold = .012
s.cycles.use_denoising = True
s.render.use_persistent_data = True
s.view_settings.view_transform = 'AgX'
s.render.resolution_percentage = PORCENTAJE

b.ops.object.camera_add(); cam = s.camera = b.context.object

# nombre: (ojo, mira, focal, ancho, alto)
CAMARAS = {
    'General': ((0, -5.22, 1.43), (0, 0, 1.12), 48, 1600, 1093),
    'Manilla_nogal': ((-1.20, -.56, 1.19), (-1.42, 0, 1.01), 58, 1200, 1200),
    'Manilla_moho': ((1.05, -1.23, 1.20), (.42, 0, 1.02), 48, 1600, 1093),
    'Moho_bajo': ((.74, -1.45, .62), (.95, 0, .36), 50, 1600, 1093),
    'Bisagra_cerco': ((-.66, -.74, 2.02), (-.29, 0, 1.89), 60, 1200, 1200),
}
b.ops.file.pack_all()
for nombre, (ojo, mira, focal, ancho, alto_) in CAMARAS.items():
    if VISTAS is not None and nombre not in VISTAS: continue
    cam.location = ojo; cam.rotation_euler = (Vector(mira) - Vector(ojo)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = focal; cam.data.clip_start = .02
    s.render.resolution_x = ancho; s.render.resolution_y = alto_
    s.render.filepath = str(D / (nombre + '.png'))
    b.ops.render.render(write_still=True)
    print('RENDER', nombre, flush=True)

if VISTAS is None or not b.app.background:
    b.ops.wm.save_as_mainfile(filepath=str(D / 'PuertasUltra.blend'), compress=True, copy=True)
print('TRIANGULOS', sum(len(p.vertices) - 2 for o in s.objects if o.type == 'MESH' for p in o.data.polygons))
