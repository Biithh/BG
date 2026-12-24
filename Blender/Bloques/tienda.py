"""Almacenes Lucero: la tienda grande, con su aparcamiento bajo techo. Maqueta; no toca el mapa ni el juego.

    blender -b --factory-startup --python-exit-code 1 -P tienda.py [-- fachada entrada pasillo muebles cajas conjunto]

36 x 37 m: delante, la plaza (y 0-13); la fachada en y = 13; dentro, la tienda (y 13,5-37).
"""
import random, time
from pathlib import Path

# las herramientas (materiales, cajas, tubos) son las de maqueta.py
cabeza = (Path(__file__).resolve().parent / 'maqueta.py').read_text(encoding='utf-8')
exec(compile(cabeza.split('# ---------------------------------------------------------------- la arquitectura')[0], 'maqueta.py', 'exec'))

QUE = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['fachada', 'entrada', 'pasillo', 'muebles', 'cajas', 'conjunto']
azar = random.Random(12)
PUESTOS, DE_QUIEN, CAJAS = [], {}, []


def bloquea(x0, y0, z0, x1, y1, z1):
    """Caja de colisión en coordenadas de la tienda."""
    CAJAS.append((x0, y0, z0, x1, y1, z1))


def foto_mat(nombre, ruta, tile, color=(1, 1, 1), rugoso=.85):
    m = material(nombre, color, 'Papel.png', tile, rugoso)
    next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE').image = bpy.data.images.load(str(ruta), check_existing=True)
    MATS[nombre] = m


foto_mat('Ladrillo', ATREZO / 'Texturas' / 'brick_wall_006_diff.jpg', .5, (.95, .82, .6))
foto_mat('AlfombraG', RAIZ / 'Blender' / 'Verticalidad' / 'Texturas' / 'Alfombra_granate.png', 1.0)
foto_mat('AlfombraO', RAIZ / 'Blender' / 'Verticalidad' / 'Texturas' / 'Alfombra_oliva.png', 1.0)
for nombre, color, rugoso, metal, emision in (
        ('Bordillo', (.75, .5, .02), .6, 0, 0), ('Rojo', (.42, .012, .006), .4, 0, 0), ('Blanco', (.7, .68, .6), .5, 0, 0),
        ('Amarillo', (.85, .65, .03), .45, 0, 0), ('Cromo', (.55, .55, .52), .25, 1, 0), ('Mostrador', (.16, .07, .02), .35, 0, 0),
        ('Encimera', (.5, .45, .33), .25, 0, 0), ('Farol', (1, .75, .4), .5, 0, 14)):
    MATS[nombre] = material(nombre, color, rugoso=rugoso, metal=metal, emision=emision)
cristal = bpy.data.materials.new('Cristal')
cristal.use_nodes = True
n, une = cristal.node_tree.nodes, cristal.node_tree.links.new
n.clear()
sal, mix, trans, brillo = (n.new(t) for t in ('ShaderNodeOutputMaterial', 'ShaderNodeMixShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeBsdfGlossy'))
brillo.inputs['Roughness'].default_value = .05
mix.inputs['Fac'].default_value = .07
une(trans.outputs[0], mix.inputs[1])
une(brillo.outputs[0], mix.inputs[2])
une(mix.outputs[0], sal.inputs['Surface'])
MATS['Cristal'] = cristal

# ---------------------------------------------------------------- la obra
V = Volumen()
V.zona('Aparcamiento', rodapie=False)
V.aire('Aparcamiento', 0, 0, 0, 36, 13, 8)
V.aire('Tienda', 0, 13.5, 0, 36, 37, 6)
V.aire('Tienda', 15.6, 13, 0, 20.4, 13.5, 3.2, True)                 # la entrada
for x0, x1 in ((3.0, 13.4), (22.6, 33.0)):                           # escaparates
    V.aire('Tienda', x0, 13, .55, x1, 13.5, 3.1, True)
for x in (8, 18, 28):                                                # pilares de la nave
    for y in (24, 31):
        V.solido(x + 1.6, y, 0, x + 2.1, y + .5, 6)
V.construir()
grupos = {}
for zona, mat, eje, signo, cota, anillo in V.caras():
    u, w = (eje + 1) % 3, (eje + 2) % 3
    pts = []
    for a, b in anillo:
        p = [0.0, 0.0, 0.0]
        p[eje], p[u], p[w] = cota, a, b
        pts.append(Vector(p))
    normal = sum((pts[i].cross(pts[(i + 1) % len(pts)]) for i in range(len(pts))), Vector())
    if normal[eje] * signo < 0:
        pts.reverse()
    g = grupos.setdefault((mat, eje == 2 and signo < 0), ([], [], []))
    i0 = len(g[0])
    g[0].extend(pts)
    g[1].append(tuple(range(i0, i0 + len(pts))))
    g[2].append([(p.x, p.y) if eje == 2 else (p.y, p.z) if eje == 0 else (p.x, p.z) for p in pts])
for (mat, techo), (v, f, uv) in grupos.items():
    objeto(mat, v, f, mat, TECHOS if techo else SALAS, uv)
for x0, y0, z0, x1, y1, z1 in V.molduras(0, .1, .014, {'Tienda', 'Aparcamiento'}):
    caja(x0, y0, z0, x1, y1, z1, 'Friso', bisel=.003)


def texto(cadena, pos, tamano, mat, giro=0.0, incl=0.0, grosor=.012, col=None):
    c = bpy.data.curves.new(cadena, 'FONT')
    c.body, c.size, c.align_x, c.align_y, c.extrude, c.bevel_depth = cadena, tamano, 'CENTER', 'CENTER', grosor, grosor * .5
    c.materials.append(MATS[mat])
    o = bpy.data.objects.new(cadena, c)
    o.location, o.rotation_euler = pos, (math.pi / 2 - incl, 0, giro)
    (col or COSAS).objects.link(o)
    return o


def area(x, y, z, energia, color=(1, .87, .56), lado=.6, abajo=True):
    l = bpy.data.lights.new('l', 'AREA')
    l.shape, l.size, l.energy, l.color = 'SQUARE', lado, energia, color
    o = bpy.data.objects.new('l', l)
    o.location = (x, y, z)
    if not abajo:
        o.rotation_euler = (math.pi / 2, 0, 0)                       # mira hacia +y
    o.visible_camera = False
    LUCES.objects.link(o)


# ---------------------------------------------------------------- la fachada
def ladrillo(x0, z0, x1, z1, y0=12.9, y1=13.0):
    caja(x0, y0, z0, x1, y1, z1, 'Ladrillo', bisel=.004)


for x0, x1, z0, z1 in ((0, 3.0, 0, 3.1), (13.4, 15.6, 0, 3.2), (20.4, 22.6, 0, 3.2), (33.0, 36, 0, 3.1),
                       (3.0, 13.4, 0, .55), (22.6, 33.0, 0, .55), (0, 13.4, 3.1, 4.5), (22.6, 36, 3.1, 4.5), (13.4, 22.6, 3.2, 4.5)):
    ladrillo(x0, z0, x1, z1)
for x in (14.2, 21.1):                                               # los dos pilares de la puerta
    caja(x, 12.25, 0, x + .7, 12.9, 4.12, 'Ladrillo', bisel=.02)
    caja(x - .08, 12.17, 0, x + .78, 12.9, .5, 'Friso', bisel=.03)
    caja(x - .1, 12.15, 4.12, x + .8, 12.95, 4.32, 'Friso', bisel=.03)
    for z in (1.9, 3.35):
        caja(x + .24, 12.17, z - .22, x + .46, 12.25, z + .22, 'Metal', bisel=.02)
        caja(x + .27, 12.08, z - .18, x + .43, 12.18, z + .18, 'Farol', bisel=.05)
        area(x + .35, 12.0, z, 18, (1, .72, .38), .2)
for x0, x1 in ((0, 14.1), (21.9, 36)):
    caja(x0, 12.82, 4.5, x1, 13.0, 4.72, 'Friso', bisel=.02)

# el rótulo: dos palabras y un lucero de neón entre ellas
caja(10.6, 12.55, 4.35, 25.4, 12.92, 7.15, 'Panel', bisel=.08)
texto('ALMACENES', (14.0, 12.5, 6.05), .98, 'Neon', grosor=.04)
texto('LUCERO', (22.2, 12.5, 6.05), 1.2, 'Neon', grosor=.04)
texto('TODO  PARA  EL  HOGAR', (18.0, 12.5, 4.85), .52, 'NeonClaro', grosor=.02)
for z in (4.5, 7.0):
    tubo((10.85, 12.5, z), (25.15, 12.5, z), .035, 'NeonClaro', 8)
for x in (10.85, 25.15):
    tubo((x, 12.5, 4.5), (x, 12.5, 7.0), .035, 'NeonClaro', 8)
for radio, fino, mat in ((.78, .14, 'NeonClaro'), (.42, .42, 'Neon')):
    pts = [(18.2 + math.sin(a) * r, 12.48, 5.98 + math.cos(a) * r)
           for i in range(8) for a, r in ((math.pi / 4 * i, radio if i % 2 == 0 else radio * fino + .12),)]
    for p, q in zip(pts, pts[1:] + pts[:1]):
        tubo(p, q, .032, mat, 8)
area(18, 11.6, 5.9, 90, (1, .3, .1), 3.0, abajo=False)

# bordillo amarillo y marquesina
caja(0, 11.7, 0, 15.3, 12.9, .16, 'Bordillo', bisel=.03)
caja(20.7, 11.7, 0, 36, 12.9, .16, 'Bordillo', bisel=.03)

# puertas y escaparates de cristal
for x0, x1, z0 in ((3.0, 13.4, .55), (22.6, 33.0, .55)):
    caja(x0, 13.18, z0, x1, 13.2, 3.1, 'Cristal', bisel=0)
    for i in range(9):
        x = x0 + (x1 - x0) * i / 8
        caja(x - .035, 13.12, z0, x + .035, 13.26, 3.1, 'Metal')
    for z in (z0, 2.45, 3.04):
        caja(x0, 13.12, z, x1, 13.26, z + .06, 'Metal')
for x in (15.6, 16.75, 19.2, 20.35):                                 # el marco de la entrada, abierta en el centro
    caja(x, 13.1, 0, x + .07, 13.24, 3.2, 'Metal')
for x0, x1 in ((15.67, 16.75), (19.27, 20.35)):
    caja(x0, 13.16, .12, x1, 13.18, 2.55, 'Cristal', bisel=0)
    for z in (.05, 1.05, 2.55):
        caja(x0, 13.13, z, x1, 13.21, z + .07, 'Metal')
for z in (2.6, 3.14):
    caja(15.6, 13.1, z, 20.42, 13.24, z + .07, 'Metal')
texto('ENTRADA', (18, 13.06, 2.88), .34, 'NeonClaro')


def pegatina(x, z, r, mat, cadena, y=13.08):
    tubo((x, y, z), (x, y + .02, z), r, mat, 20)
    texto(cadena, (x, y - .012, z), r * .75, 'Blanco' if mat == 'Rojo' else 'Rojo', grosor=.002)


for x, z, r, mat, cadena in ((16.2, 1.7, .3, 'Rojo', '-50%'), (19.8, 1.55, .26, 'Amarillo', '-70%'), (5.2, 2.2, .42, 'Rojo', '-50%'),
                             (11.6, 1.5, .34, 'Amarillo', '2x1'), (25.0, 2.15, .4, 'Amarillo', '-30%'), (30.8, 1.6, .36, 'Rojo', 'HOY')):
    pegatina(x, z, r, mat, cadena)


def cartelon(x, y, giro, lineas, ancho=2.4, alto=1.5, incl=.22):
    """Cartel de liquidación apoyado y ladeado."""
    antes = set(COSAS.objects)
    caja(-ancho / 2, 0, 0, ancho / 2, .05, alto, 'Blanco', bisel=.01)
    for dz in (.04, alto - .12):
        caja(-ancho / 2 + .05, -.006, dz, ancho / 2 - .05, 0, dz + .08, 'Rojo', bisel=0)
    for k, (cadena, tamano) in enumerate(lineas):
        texto(cadena, (0, -.012, alto - .42 - k * .46), tamano, 'Rojo', grosor=.004)
    m = Matrix.Translation((x, y, abs(math.sin(incl)) * ancho / 2)) @ Matrix.Rotation(giro, 4, 'Z') @ Matrix.Rotation(incl, 4, 'Y') @ Matrix.Rotation(-.18, 4, 'X')
    for o in set(COSAS.objects) - antes:
        o.matrix_world = m @ o.matrix_basis
    bloquea(x - ancho / 2, y - .35, 0, x + ancho / 2, y + .2, alto)


cartelon(24.6, 11.6, -.12, (('¡LIQUIDACIÓN!', .29), ('TODO DEBE', .34), ('IRSE HOY', .34)))
cartelon(11.6, 11.45, .2, (('OFERTA', .5), ('MUEBLES', .42), ('DESDE 9,99', .3)), 2.0, 1.66, -.1)

# ---------------------------------------------------------------- los modelos
PROTOS = {}


def piezas_de(nombre):
    """Cada modelo, partido en los objetos sueltos que traiga (juntando lo que se toca)."""
    if nombre in PROTOS:
        return PROTOS[nombre]
    antes = set(bpy.data.objects)
    carpeta = ATREZO / nombre
    blend = sorted(carpeta.glob('*.blend'))
    if blend:
        with bpy.data.libraries.load(str(blend[0])) as (origen, destino):
            destino.objects = origen.objects
        for o in destino.objects:
            S.collection.objects.link(o)
    else:
        bpy.ops.import_scene.gltf(filepath=str(sorted(carpeta.glob('*.gltf'))[0]))
    bpy.context.view_layer.update()
    nuevos = set(bpy.data.objects) - antes
    mallas = []
    for o in nuevos:
        if o.type == 'MESH' and len(o.data.vertices):
            m = o.matrix_world.copy()
            v = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get('co', v)
            v = v.reshape(-1, 3) @ np.array(m.to_3x3(), np.float32).T + np.array(m.translation, np.float32)
            mallas.append((o.data, m, v.min(0), v.max(0)))
    for o in nuevos:
        bpy.data.objects.remove(o)
    grupos = []
    for me, m, lo, hi in mallas:
        junto = [g for g in grupos if np.all(lo <= g[2] + .015) and np.all(g[1] <= hi + .015)]
        nuevo = [[(me, m)], lo, hi]
        for g in junto:
            nuevo = [nuevo[0] + g[0], np.minimum(nuevo[1], g[1]), np.maximum(nuevo[2], g[2])]
            grupos.remove(g)
        grupos.append(nuevo)

    def centrado(piezas, lo, hi):
        c = Matrix.Translation((-float(lo[0] + hi[0]) / 2, -float(lo[1] + hi[1]) / 2, -float(lo[2])))
        return [(me, c @ m) for me, m in piezas], Vector([float(d) for d in hi - lo])

    sueltas = [centrado(*g) for g in grupos]
    entera = centrado([p for g in grupos for p in g[0]], np.min([g[1] for g in grupos], 0), np.max([g[2] for g in grupos], 0))
    PROTOS[nombre] = sueltas, entera
    for s in sueltas + [entera]:
        DE_QUIEN[id(s)] = nombre
    print('M', nombre, len(sueltas), [round(d, 2) for d in entera[1]], flush=True)
    return PROTOS[nombre]


def coloca(pieza, x, y, z, giro=0.0, escala=1.0):
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Scale(escala, 4)
    PUESTOS.append((pieza, m))
    d = pieza[1] * escala
    if z < .13 and max(d.x, d.y) >= .35 and d.z >= .3:
        e = [m @ Vector((sx * pieza[1].x / 2, sy * pieza[1].y / 2, k * pieza[1].z)) for sx in (-1, 1) for sy in (-1, 1) for k in (0, 1)]
        bloquea(*[min(v[i] for v in e) for i in range(3)], *[max(v[i] for v in e) for i in range(3)])
    for me, propia in pieza[0]:
        o = bpy.data.objects.new('x', me)
        o.matrix_world = m @ propia
        COSAS.objects.link(o)


def pon(nombre, x, y, z=0.0, giro=0.0, escala=1.0):
    """El modelo entero, apoyado en z. El frente mira a -Y con giro 0."""
    coloca(piezas_de(nombre)[1], x, y, z, giro, escala)


def niveles(nombre):
    """Alturas de las baldas: caras que miran arriba con bastante superficie."""
    pieza = piezas_de(nombre)[1]
    areas = {}
    for me, m in pieza[0]:
        g = m.to_3x3()
        for p in me.polygons:
            if (g @ p.normal).normalized().z < .95:
                continue
            z = round((m @ p.center).z * 50) / 50
            areas[z] = areas.get(z, 0) + p.area * abs(g.determinant()) ** (2 / 3)
    base = pieza[1].x * pieza[1].y
    hojas = []
    for z in sorted(areas):
        if areas[z] > base * .3 and (not hojas or z - hojas[-1] > .14):
            hojas.append(z)
    return hojas


MENUDOS = '''ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 ceramic_vase_04 brass_vase_01 brass_pot_01 pot_enamel_01 jug_01 tea_set_01
vintage_microwave vintage_electric_kettle vintage_radio_transceiver boombox cassette_player Camera_01 rubber_duck_toy football
chess_set garden_gnome horse_statue_01 marble_bust_01 wooden_bucket_01 wine_bottles_01
spray_paint_bottles bleach_bottle all_purpose_cleaner metal_toolbox book_encyclopedia_set_01 mantel_clock_01 Lantern_01
vintage_oil_lamp cardboard_box_01 Television_01 alarm_clock_01 standing_picture_frame_01'''.split()
MERCANCIA = [s for nombre in MENUDOS for s in piezas_de(nombre)[0] if .03 < s[1].z < .75 and max(s[1].x, s[1].y) < .75]


def estanteria(nombre, x, y, giro, lleno=.92):
    pon(nombre, x, y, 0, giro)
    d = piezas_de(nombre)[1][1]
    hojas = niveles(nombre)
    rot = Matrix.Rotation(math.radians(giro), 3, 'Z')
    for i, z in enumerate(hojas):
        libre = (hojas[i + 1] - z - .04) if i + 1 < len(hojas) else .5
        if z > 2.3 or libre < .12:
            continue
        u = -d.x / 2 + .04
        while u < d.x / 2 - .08:
            caben = [s for s in MERCANCIA if s[1].z <= libre * 1.25 and max(s[1].x, s[1].y) <= d.y * 1.35]
            if not caben:
                break
            s = azar.choice(caben)
            escala = min(1.0, libre / s[1].z, d.y * .95 / max(s[1].x, s[1].y), (d.x / 2 - u) / s[1].x)
            if escala < .55:
                break
            giro_s = azar.uniform(-14, 14)
            ancho = s[1].x * escala
            if azar.random() < lleno:
                p = rot @ Vector((u + ancho / 2, azar.uniform(-.03, .02), 0))
                coloca(s, x + p.x, y + p.y, z + .005, giro + giro_s, escala)
            u += ancho + azar.uniform(.02, .09)


# ---------------------------------------------------------------- la plaza
pon('covered_car', 9.4, 7.4, 0, 78)
for k in range(9):
    for x0 in (2.0, 22.4):
        caja(x0 + k * 1.45, 5.6, .002, x0 + k * 1.45 + .09, 9.6, .006, 'Blanco', bisel=0)
for x0 in (2.0, 22.4):
    caja(x0, 9.6, .002, x0 + 11.69, 9.69, .006, 'Blanco', bisel=0)
for x in (3.0, 8.4, 27.6, 33.0):
    pon('street_lamp_01', x, 10.6, 0, 0)
    area(x, 10.6, 3.55, 55, (1, .72, .4), .35)
for x, y, g in ((30.2, 10.4, 25), (31.1, 10.9, 200)):
    pon('plastic_crate_02', x, y, 0, g)
pon('metal_trash_can', 34.2, 11.0, .0, 10)
pon('hand_truck', 29.0, 11.4, .16, -30)
pon('WetFloorSign_01', 22.6, 9.4, 0, 30)
pon('painted_wooden_bench', 28.5, 4.0, 0, 190) if (ATREZO / 'painted_wooden_bench').exists() else None
for x, y, z, g in ((32.4, 9.0, 0, 10), (32.9, 9.1, .34, 40), (33.3, 8.6, 0, -20), (32.6, 8.4, 0, 70)):
    pon('cardboard_box_01', x, y, z, g)
for x in (6, 18, 30):
    for y in (3.5, 9):
        caja(x - .6, y - .18, 7.93, x + .6, y + .18, 7.99, 'Tubo' if (x, y) != (6, 3.5) else 'Apagado', LUCES)
        if (x, y) != (6, 3.5):
            area(x, y, 7.9, 70, lado=.9)

# ---------------------------------------------------------------- dentro: techo y carteles colgados
for i, x in enumerate((4, 11, 18, 25, 32)):
    for j, y in enumerate((16.5, 22, 27.5, 33.5)):
        on = (i * 3 + j) % 7 != 4
        caja(x - .75, y - .16, 5.93, x + .75, y + .16, 5.99, 'Tubo' if on else 'Apagado', LUCES)
        if on:
            area(x, y, 5.88, 105, (1, .91, .7), .8)


def colgado(x, y, cadena, ancho=3.0, z=3.9):
    caja(x - ancho / 2, y, z, x + ancho / 2, y + .08, z + .72, 'Rojo', bisel=.02)
    texto(cadena, (x, y - .012, z + .36), .36, 'Blanco', grosor=.006)
    for dx in (-ancho / 2 + .15, ancho / 2 - .15):
        tubo((x + dx, y + .04, z + .72), (x + dx, y + .04, 6), .008, 'Metal', 6)


colgado(7, 19.6, 'HOGAR  Y  MENAJE', 3.6)
colgado(25.5, 18.6, 'MUEBLES', 2.8)
colgado(28, 32.6, 'ELECTRÓNICA', 3.4)
colgado(7.4, 30.3, 'ALMACÉN', 2.6)
colgado(18, 17.2, 'OFERTAS  -50 %', 3.4, 4.1)

# ---------------------------------------------------------------- las cajas y los carros
for x0 in (10.4, 22.4):
    caja(x0, 16.2, 0, x0 + 3.2, 17.1, .92, 'Mostrador', bisel=.02)
    bloquea(x0 - .08, 16.12, 0, x0 + 3.28, 17.18, .98)
    caja(x0 - .08, 16.12, .92, x0 + 3.28, 17.18, .98, 'Encimera', bisel=.015)
    for k in range(6):
        caja(x0 + .1 + k * .52, 16.17, .12, x0 + .5 + k * .52, 16.2, .8, 'Madera', bisel=.008)
    pon('CashRegister_01', x0 + .65, 16.65, .98, 180)
    for i, nombre in enumerate(('wicker_basket_01', 'mantel_clock_01', 'vintage_oil_lamp')):
        pon(nombre, x0 + 1.55 + i * .6, 16.65, .98, 10 * i)
    tubo((x0 + 3.0, 16.65, .98), (x0 + 3.0, 16.65, 2.3), .022, 'Cromo', 8)
    caja(x0 + 2.72, 16.6, 2.3, x0 + 3.28, 16.68, 2.68, 'Amarillo', bisel=.02)
    texto('CAJA', (x0 + 3.0, 16.59, 2.49), .2, 'Rojo', grosor=.003)
    texto('CAJA', (x0 + 3.0, 16.69, 2.49), .2, 'Rojo', math.pi, grosor=.003)


def carro(x, y, giro, tumbado=0.0, carga=0):
    antes = set(COSAS.objects)
    g = math.radians(giro)
    ex, ey = abs(math.cos(g)) * .3 + abs(math.sin(g)) * .5, abs(math.sin(g)) * .3 + abs(math.cos(g)) * .5
    bloquea(x - ex, y - ey, 0, x + ex, y + ey, .6 if tumbado else 1.05)
    arriba, abajo = ((-.27, -.45), (.27, -.45), (.27, .42), (-.27, .42)), ((-.22, -.36), (.22, -.36), (.22, .34), (-.22, .34))
    for z, aro in ((.98, arriba), (.52, abajo), (.75, [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(arriba, abajo)])):
        for p, q in zip(aro, aro[1:] + aro[:1]):
            tubo((*p, z), (*q, z), .012 if z == .98 else .006, 'Cromo', 6)
    for k in range(4):                                               # las varillas
        a0, a1, b0, b1 = arriba[k], arriba[(k + 1) % 4], abajo[k], abajo[(k + 1) % 4]
        n_v = 9 if abs(a1[1] - a0[1]) > .5 else 6
        for i in range(n_v + 1):
            t = i / n_v
            tubo((a0[0] + (a1[0] - a0[0]) * t, a0[1] + (a1[1] - a0[1]) * t, .98),
                 (b0[0] + (b1[0] - b0[0]) * t, b0[1] + (b1[1] - b0[1]) * t, .52), .0045, 'Cromo', 5)
    for i in range(8):
        x_ = -.22 + i * .44 / 7
        tubo((x_, -.36, .52), (x_, .34, .52), .0045, 'Cromo', 5)
    for sx in (-.22, .22):
        tubo((sx, -.34, .09), (sx, -.36, .52), .012, 'Cromo', 8)
        tubo((sx, .34, .09), (sx, .34, .52), .012, 'Cromo', 8)
        tubo((sx, -.34, .2), (sx, .34, .2), .01, 'Cromo', 8)
        tubo((sx, .42, .98), (sx, .56, 1.04), .012, 'Cromo', 8)
        for sy in (-.34, .34):
            tubo((sx - .02, sy, .065), (sx + .02, sy, .065), .065, 'Cuero', 12)
    tubo((-.25, .56, 1.04), (.25, .56, 1.04), .018, 'Rojo', 10)
    z = .53
    for _ in range(carga):
        s = azar.choice([s for s in MERCANCIA if max(s[1].x, s[1].y) < .4 and s[1].z < .4])
        coloca(s, azar.uniform(-.08, .08), azar.uniform(-.18, .18), z, azar.uniform(0, 360))
        z += s[1].z * .5
    m = Matrix.Translation((x, y, .3 if tumbado else 0)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Rotation(tumbado, 4, 'Y')
    for o in set(COSAS.objects) - antes:
        o.matrix_world = m @ o.matrix_basis


for k in range(5):
    carro(14.4, 14.6 + k * .42, 0)
carro(19.9, 18.6, 35, carga=3)
carro(13.2, 21.4, 160, carga=2)
carro(21.4, 29.2, -60, tumbado=1.5)
carro(27.5, 8.0, 115)

# ---------------------------------------------------------------- pasillos de estanterías (izquierda)
ESTANTES = ('steel_frame_shelves_01', 'steel_frame_shelves_02', 'steel_frame_shelves_03', 'steel_frame_shelves_01', 'wooden_bookshelf_worn')
for nombre in ESTANTES:
    print('BALDAS', nombre, niveles(nombre), flush=True)
for fila, x in enumerate((2.0, 4.9, 7.8, 12.9)):
    for cara, giro in ((-1, -90), (1, 90)):
        if fila == 0 and cara == -1:
            continue
        nombre = ESTANTES[(fila * 2 + (cara > 0)) % 4]
        ancho, hondo = piezas_de(nombre)[1][1].x, piezas_de(nombre)[1][1].y
        y = 20.4
        while y + ancho < 30.6:
            estanteria(nombre, x + cara * (hondo / 2 + .02), y + ancho / 2, giro)
            y += ancho + .03
# la pared izquierda, forrada
y = 14.6
while y < 35.5:
    nombre = ESTANTES[int(y) % 3]
    d = piezas_de(nombre)[1][1]
    estanteria(nombre, d.y / 2 + .06, y + d.x / 2, 90)
    y += d.x + .05

# ---------------------------------------------------------------- electrónica y almacén (al fondo)
x = 20.6
while x < 34.6:
    nombre = ESTANTES[int(x) % 2]
    d = piezas_de(nombre)[1][1]
    pon(nombre, x + d.x / 2, 36.95 - d.y / 2, 0, 0)
    hojas = niveles(nombre)
    for i, z in enumerate(hojas):
        libre = (hojas[i + 1] - z - .03) if i + 1 < len(hojas) else .6
        tele = piezas_de('Television_01' if (i + int(x)) % 3 else 'television_02')[1]
        e = min(1.0, libre / tele[1].z, (d.x - .06) / tele[1].x)
        if e > .4:
            coloca(tele, x + d.x / 2, 36.9 - d.y / 2, z + .005, azar.uniform(-8, 8), e)
    x += d.x + .08
for k in range(9):                                                   # teles sueltas apiladas
    pon('Television_01', 31.5 + (k % 3) * .75, 33.6 + (k // 3) * .1, (k // 3) * .44, azar.uniform(-25, 25))
for k in range(150):                                                 # el almacén de cajas
    cx, cy = azar.uniform(2.2, 14.5), azar.uniform(32.4, 36.3)
    for h in range(azar.choice((1, 1, 2, 3, 4, 5))):
        pon('cardboard_box_01', cx + azar.uniform(-.04, .04), cy, h * .345, azar.uniform(-18, 18))
for nombre, x, y, g in (('wooden_crate_01', 3.0, 31.4, 8), ('wooden_crate_02', 5.4, 31.7, -15), ('wooden_crate_02', 10.6, 31.5, 30),
                        ('wooden_ladder_02', 13.8, 31.6, 90), ('hand_truck', 8.4, 31.3, 160), ('wooden_bucket_01', 11.8, 31.2, 0)):
    pon(nombre, x, y, 0, g)

# ---------------------------------------------------------------- muebles expuestos (derecha)


def alfombra(x0, y0, x1, y1, mat):
    objeto('alfombra', [(x0, y0, .006), (x1, y0, .006), (x1, y1, .006), (x0, y1, .006)], [(0, 1, 2, 3)], mat, COSAS,
           [[(0, 0), (1, 0), (1, 1), (0, 1)]])


def etiqueta(x, y, precio, z=0.0):
    tubo((x, y, z), (x, y, z + .62), .012, 'Cromo', 6)
    caja(x - .19, y - .012, z + .62, x + .19, y + .012, z + .88, 'Amarillo', bisel=.008)
    texto(precio, (x, y - .016, z + .75), .12, 'Rojo', grosor=.002)


alfombra(22.0, 19.4, 26.0, 23.2, 'AlfombraG')                        # saloncito
pon('sofa_03', 24.0, 22.6, 0, 0)
pon('CoffeeTable_01', 24.0, 21.0, 0, 0)
pon('ArmChair_01', 22.3, 20.6, 0, 65)
pon('mid_century_lounge_chair', 25.8, 20.7, 0, -70)
pon('tea_set_01', 24.0, 21.0, .47, 0)
etiqueta(25.9, 19.5, '249,99')
alfombra(28.4, 19.4, 32.4, 23.2, 'AlfombraO')                        # otro
pon('sofa_02', 30.4, 22.7, 0, 0, 1.15)
pon('modern_coffee_table_01', 30.4, 21.1, 0, 0)
pon('modern_arm_chair_01', 28.9, 20.6, 0, 60)
pon('Ottoman_01', 31.9, 20.9, 0, 0)
etiqueta(28.6, 19.5, '189,00')
for x, nombre in ((34.9, 'vintage_grandfather_clock_01'), ):
    for k in range(4):
        pon(nombre, x, 17.6 + k * .9, 0, -90)
alfombra(21.6, 25.6, 25.2, 29.0, 'AlfombraO')                        # dormitorio
pon('GothicBed_01', 23.4, 27.6, 0, 0)
pon('ClassicNightstand_01', 21.9, 28.6, 0, 0)
pon('desk_lamp_arm_01', 21.9, 28.6, .72, 40)
pon('vintage_day_bed', 26.6, 27.8, 0, -90)
etiqueta(25.2, 25.8, '399,99')
pon('WoodenTable_02', 31.0, 26.8, 0, 0)                              # comedor
for dx, dy, g in ((-.9, 0, 90), (.9, 0, -90), (-.3, -.75, 0), (.4, .75, 180), (-.4, .75, 180)):
    pon('dining_chair_02' if dx < 0 else 'WoodenChair_01', 31.0 + dx, 26.8 + dy, 0, g)
pon('ceramic_vase_02', 31.0, 26.8, .8, 0)
etiqueta(32.6, 25.6, '129,50')
for k, nombre in enumerate(('GothicCabinet_01', 'painted_wooden_cabinet', 'vintage_cabinet_01', 'drawer_cabinet', 'GothicCabinet_01',
                            'painted_wooden_cabinet', 'vintage_cabinet_01')):
    pon(nombre, 35.45, 22.0 + k * 1.55, 0, -90)
    if nombre == 'drawer_cabinet':
        pon('mantel_clock_01', 35.4, 22.0 + k * 1.55, .95, -90)
for k in range(5):                                                   # sillas de oficina y de plástico apiladas
    pon('plastic_monobloc_chair_01', 17.2, 32.0, k * .11, 20)
    pon('plastic_monobloc_chair_01', 18.1, 32.1, k * .11, -15)
for k in range(3):
    pon('wooden_stool_02', 16.2 + k * .55, 30.6, 0, 33 * k)
for y in (18.6, 24.6):                                               # isletas de ofertas en el pasillo central
    for k in range(3):
        pon('plastic_crate_01', 17.4 + k * .62, y, 0, 3 * k)
        for i in range(3):
            s = azar.choice(MERCANCIA)
            coloca(s, 17.4 + k * .62 + azar.uniform(-.15, .15), y + azar.uniform(-.1, .1), .25 + i * .03, azar.uniform(0, 360), .8)
    etiqueta(19.5, y - .3, '2 x 1')
for x, y in ((27.0, 16.2), (28.0, 16.0), (29.1, 16.3), (30.0, 16.1), (31.2, 16.2), (32.3, 16.0)):   # junto al escaparate
    pon('standing_picture_frame_01', x, y, 0, azar.uniform(-30, 30), 1.6)
    pon(azar.choice(('ceramic_vase_01', 'brass_vase_01', 'horse_statue_01', 'garden_gnome')), x + .4, y + .3, 0, azar.uniform(0, 360))
for x, nombre in ((24.0, 'ornate_mirror_01'), (26.2, 'ornate_mirror_01'), (32.0, 'ornate_mirror_01')):
    pon(nombre, x, 29.9, 0, 0)
pon('Chandelier_01', 24.0, 21.0, 4.2, 0)
pon('Chandelier_01', 30.4, 21.0, 4.4, 40)
for x, y in ((5.6, 16.4), (7.4, 16.9), (27.6, 17.6), (33.6, 14.6), (4.0, 15.0), (8.6, 14.8)):      # escaparates por dentro
    pon(azar.choice(('mid_century_lounge_chair', 'ArmChair_01', 'modern_arm_chair_01', 'Ottoman_01')), x, y, 0, azar.uniform(-40, 40))
for x in (4.4, 6.6, 9.4, 11.8, 24.2, 26.4, 28.8, 31.6):
    nombre = azar.choice(('side_table_01', 'side_table_tall_01' if (ATREZO / 'side_table_tall_01').exists() else 'side_table_01'))
    pon(nombre, x, 14.1, 0, 0)
    pon(azar.choice(('ceramic_vase_03', 'vintage_oil_lamp', 'mantel_clock_01', 'Lantern_01', 'marble_bust_01')), x, 14.1,
        piezas_de(nombre)[1][1].z, 0)

# ---------------------------------------------------------------- más género: centro, paredes y aparcamiento
# suelo de sintasol a cuadros en la sala de ventas
px = np.zeros((128, 128, 4), np.float32)
px[..., 3] = 1
ruido = np.random.default_rng(4).random((128, 128)).astype(np.float32)
for i, j, c in ((0, 0, (.62, .56, .40)), (1, 1, (.62, .56, .40)), (0, 1, (.36, .24, .13)), (1, 0, (.36, .24, .13))):
    px[i * 64:i * 64 + 64, j * 64:j * 64 + 64, :3] = np.array(c, np.float32) * (.9 + .2 * ruido[i * 64:i * 64 + 64, j * 64:j * 64 + 64, None])
px[::64, :, :3] *= .6
px[:, ::64, :3] *= .6
im = bpy.data.images.new('sintasol', 128, 128, alpha=True)
im.pixels.foreach_set(px.ravel())
im.pack()
MATS['Sintasol'] = material('Sintasol', (1, 1, 1), 'Papel.png', 1.0, .35)
nodo = next(n for n in MATS['Sintasol'].node_tree.nodes if n.type == 'TEX_IMAGE')
nodo.image, nodo.interpolation = im, 'Linear'
objeto('suelo', [(0, 13.5, .003), (36, 13.5, .003), (36, 37, .003), (0, 37, .003)], [(0, 1, 2, 3)], 'Sintasol', SALAS,
       [[(0, 13.5), (36, 13.5), (36, 37), (0, 37)]])

# dos góndolas más en el centro
for x in (15.3, 20.3):
    for cara, giro in ((-1, -90), (1, 90)):
        nombre = 'steel_frame_shelves_01'
        ancho, hondo = piezas_de(nombre)[1][1].x, piezas_de(nombre)[1][1].y
        y = 21.4
        while y + ancho < 29.6:
            estanteria(nombre, x + cara * (hondo / 2 + .02), y + ancho / 2, giro, .95)
            y += ancho + .03
# mostradores bajos y montones en el pasillo central
for y in (21.8, 27.2):
    pon('wooden_display_shelves_01', 17.9, y, 0, 90)
    for k in range(5):
        coloca(azar.choice(MERCANCIA), 17.9 - .42 + k * .21, y, 1.555, azar.uniform(0, 360), .55)
for x0, y0 in ((16.9, 29.6), (18.9, 24.3)):                          # palés de cajas
    caja(x0 - .6, y0 - .4, 0, x0 + .6, y0 + .4, .12, 'Madera', bisel=.01)
    for i in range(3):
        for j in range(2):
            for h in range(azar.choice((1, 2, 3))):
                pon('cardboard_box_01', x0 - .4 + i * .4, y0 - .2 + j * .4, .12 + h * .345, 90 + azar.uniform(-6, 6))
# fondo: electrodomésticos apilados
for k in range(7):
    x = 14.9 + k * .8
    for h in range(azar.choice((2, 3, 4))):
        pon('vintage_microwave' if k % 3 else 'Television_01', x, 36.4, h * (.53 if k % 3 else .46), azar.uniform(-7, 7), .9 if k % 3 else 1.0)

# paredes altas: cuadros, espejos, relojes y pancartas
CUADROS = [n for n in ('fancy_picture_frame_01', 'hanging_picture_frame_02', 'hanging_picture_frame_03', 'ornate_mirror_01', 'wall_clock')
           if (ATREZO / n).exists()]
for k in range(34):                                                  # pared derecha
    n = azar.choice(CUADROS)
    pon(n, 35.93, 15.0 + (k % 17) * 1.28, 2.7 + (k // 17) * 1.0 + azar.uniform(-.1, .1), -90, 1.0 if n == 'wall_clock' else 1.25)
for k in range(24):                                                  # pared del fondo
    n = azar.choice(CUADROS)
    pon(n, 2.0 + k * 1.42, 36.93, 3.0 + (k % 2) * .75, 0, 1.0 if n == 'wall_clock' else 1.25)
for y, cadena in ((19.0, '¡ÚLTIMOS DÍAS!'), (27.0, 'TODO AL 50 %')):   # pared izquierda
    caja(0, y - 2.4, 3.5, .06, y + 2.4, 4.7, 'Blanco', bisel=.01)
    caja(.06, y - 2.4, 3.56, .07, y + 2.4, 3.68, 'Rojo', bisel=0)
    caja(.06, y - 2.4, 4.52, .07, y + 2.4, 4.64, 'Rojo', bisel=0)
    texto(cadena, (.09, y, 4.1), .55, 'Rojo', math.pi / 2, grosor=.006)

# aparcamiento: carros abandonados y basura
for k in range(4):
    carro(22.2 + k * .0, 10.7 - k * .42, 180)
carro(14.0, 6.4, -35)
carro(31.0, 7.6, 70, carga=2)
carro(3.4, 4.2, 20, tumbado=-1.5)
for x, y, g in ((2.2, 11.0, 10), (2.9, 11.2, 70), (2.4, 10.5, -30), (33.6, 10.2, 0)):
    pon('cardboard_box_01', x, y, 0, g)

if 'exportar' in QUE:
    exec(compile((AQUI / 'exportar_tienda.py').read_text(encoding='utf-8'), 'exportar_tienda.py', 'exec'))
    sys.exit(0)

# ---------------------------------------------------------------- las vistas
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
S.cycles.samples = 40
S.cycles.adaptive_threshold = .03
S.cycles.use_denoising = True
S.cycles.sample_clamp_indirect = 8
S.render.resolution_x, S.render.resolution_y = 1280, 720
S.render.use_persistent_data = True
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = .9
(AQUI / 'Vistas').mkdir(exist_ok=True)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in COSAS.objects if o.type == 'MESH')
print('OBJETOS', sum(1 for o in COSAS.objects if o.type == 'MESH'), 'TRIANGULOS', tris, flush=True)
VISTAS = dict(fachada=((19.2, .7, 1.65), (17.8, 12.6, 2.9), 62), entrada=((18.0, 13.9, 1.75), (17.0, 27.0, 1.2), 66),
              pasillo=((10.3, 19.2, 1.65), (10.1, 30.0, 1.1), 62), muebles=((20.2, 17.6, 2.5), (29.0, 25.0, .5), 62),
              cajas=((16.6, 20.4, 1.7), (10.6, 15.2, .9), 66))


def foto(nombre, pos, mira, fov, orto=None):
    c = bpy.data.cameras.new(nombre)
    c.sensor_fit, c.angle_y = 'VERTICAL', math.radians(fov)
    if orto:
        c.type, c.ortho_scale = 'ORTHO', orto
    o = bpy.data.objects.new(nombre, c)
    o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    S.collection.objects.link(o)
    S.camera = o
    S.render.filepath = str(AQUI / 'Vistas' / f'tienda_{nombre}.png')
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print('VISTA', nombre, round(time.time() - t0), 's', flush=True)


for nombre, (pos, mira, fov) in VISTAS.items():
    if nombre in QUE:
        foto(nombre, pos, mira, fov)
if 'conjunto' in QUE:
    TECHOS.hide_render = True
    for o in LUCES.objects:
        if o.type == 'MESH':
            o.hide_render = True
    S.view_settings.exposure = .8
    foto('conjunto', (18 - 22, 18.5 - 40, 48), (18, 18.5, 0), 50, orto=50)
