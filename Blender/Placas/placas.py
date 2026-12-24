"""Placas sueltas del falso techo, para revisarlas en Blender antes de pasarlas al juego.
Escena aparte BG_Placas: no toca las demás. PASO = 'montar' | 'ver' (con VISTA = nombre de cámara)."""
import math, random
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector, noise

AQUI = Path(__file__).resolve().parent
TEX = AQUI.parent / 'Revision15' / 'Texturas'
ESCENA = 'BG_Placas'
H, C = 2.70, .60                     # altura del techo y lado de la cuadrícula (el del juego)
S, G = .582, .016                    # placa y su grosor
azar = random.Random(12)


# ---------- materiales ----------
def material(nombre, color, rugoso, metal=0., grano=0., escala=60., variar=0.):
    m = bpy.data.materials.new('PLA_' + nombre)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rugoso
    p.inputs['Metallic'].default_value = metal
    if grano or variar:
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        r = nt.nodes.new('ShaderNodeTexNoise')
        r.inputs['Scale'].default_value = escala
        r.inputs['Detail'].default_value = 6
        nt.links.new(geo.outputs['Position'], r.inputs['Vector'])
        if variar:
            mr = nt.nodes.new('ShaderNodeMapRange')
            mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .3, .7
            mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1 - variar, 1 + variar
            nt.links.new(r.outputs['Fac'], mr.inputs['Value'])
            mul = nt.nodes.new('ShaderNodeVectorMath')
            mul.operation = 'SCALE'
            mul.inputs[0].default_value = color
            nt.links.new(mr.outputs[0], mul.inputs['Scale'])
            nt.links.new(mul.outputs[0], p.inputs['Base Color'])
        if grano:
            b = nt.nodes.new('ShaderNodeBump')
            b.inputs['Strength'].default_value = 1
            b.inputs['Distance'].default_value = grano
            nt.links.new(r.outputs['Fac'], b.inputs['Height'])
            nt.links.new(b.outputs[0], p.inputs['Normal'])
    return m


def cara_de_placa(nombre, mancha=0.):
    """La textura del techo del juego (sin su borde pintado, que aquí es perfil de verdad) con goteras."""
    m = bpy.data.materials.new('PLA_' + nombre)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = .9

    def imagen(archivo, dato):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(str(TEX / archivo), check_existing=True)
        if dato:
            t.image.colorspace_settings.name = 'Non-Color'
        return t

    color, relieve = imagen('Techo.png', False), imagen('TechoBump.png', True)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    r = nt.nodes.new('ShaderNodeTexNoise')
    r.inputs['Scale'].default_value = 2.3
    r.inputs['Detail'].default_value = 7
    r.inputs['Distortion'].default_value = .4
    L.new(geo.outputs['Position'], r.inputs['Vector'])
    rampa = nt.nodes.new('ShaderNodeValToRGB')                       # cerco de humedad: borde más oscuro
    e = rampa.color_ramp.elements
    e[0].position, e[0].color = .54 - mancha, (1, 1, 1, 1)
    e[1].position, e[1].color = .575 - mancha, (.50, .34, .17, 1)
    nuevo = rampa.color_ramp.elements.new(.60 - mancha)
    nuevo.color = (.74, .60, .38, 1)
    L.new(r.outputs['Fac'], rampa.inputs['Fac'])
    mezcla = nt.nodes.new('ShaderNodeMix')
    mezcla.data_type, mezcla.blend_type = 'RGBA', 'MULTIPLY'
    mezcla.inputs['Factor'].default_value = 1
    L.new(color.outputs['Color'], mezcla.inputs[6])
    L.new(rampa.outputs['Color'], mezcla.inputs[7])
    L.new(mezcla.outputs[2], p.inputs['Base Color'])
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = .6
    b.inputs['Distance'].default_value = .003
    L.new(relieve.outputs['Color'], b.inputs['Height'])
    L.new(b.outputs[0], p.inputs['Normal'])
    return m


# ---------- geometría ----------
def objeto(nombre, me, col):
    o = bpy.data.objects.new(nombre, me)
    col.objects.link(o)
    return o


def malla(nombre, b, mats, col):
    me = bpy.data.meshes.new(nombre)
    b.to_mesh(me)
    b.free()
    for m in mats:
        me.materials.append(m)
    return objeto(nombre, me, col)


def caja(b, centro, medidas, mat=0):
    r = bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation(centro) @ Matrix.Diagonal((*medidas, 1)))
    for f in {f for v in r['verts'] for f in v.link_faces}:
        f.material_index = mat


def placa(nombre, contorno, mats, col, rotos=(), comba=0., lados=1, centro=(0, 0)):
    """Prisma de placa: cara vista (0) abajo, dorso (1) arriba, canto (2) y canto roto (3)."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new('uv')
    if lados > 1:                                                    # rejilla, para poder combarla
        xs = [p[0] for p in contorno]; ys = [p[1] for p in contorno]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        V = [[b.verts.new((x0 + (x1 - x0) * i / lados, y0 + (y1 - y0) * j / lados,
                           -comba * math.sin(math.pi * i / lados) * math.sin(math.pi * j / lados)))
              for i in range(lados + 1)] for j in range(lados + 1)]
        for j in range(lados):
            for i in range(lados):
                b.faces.new((V[j][i], V[j + 1][i], V[j + 1][i + 1], V[j][i + 1]))
    else:
        b.faces.new([b.verts.new((x, y, 0)) for x, y in contorno])
    abajo, borde = list(b.faces), [e for e in b.edges if len(e.link_faces) == 1]
    arriba = {v: b.verts.new(v.co + Vector((0, 0, G))) for v in list(b.verts)}
    for f in abajo:
        b.faces.new([arriba[v] for v in f.verts][::-1])
    for e in borde:
        u, v = e.verts
        b.faces.new((u, v, arriba[v], arriba[u]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.normal_update()
    for f in b.faces:
        if f.normal.z < -.5:
            f.material_index = 0
        elif f.normal.z > .5:
            f.material_index = 1
        else:
            c = f.calc_center_median()
            f.material_index = 3 if any((c.xy - Vector(p)).length < .03 for p in rotos) else 2
        for lp in f.loops:
            lp[uv].uv = (.5 + (lp.vert.co.x - centro[0]) / C * .96, .5 + (lp.vert.co.y - centro[1]) / C * .96)
    return malla(nombre, b, mats, col)


def cuadrado(dx=0., dy=0., s=S):
    h = s / 2
    return [(dx - h, dy - h), (dx + h, dy - h), (dx + h, dy + h), (dx - h, dy + h)]


def cable(nombre, puntos, radio, mat, col):
    c = bpy.data.curves.new(nombre, 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = '3D', radio, 3, True
    s = c.splines.new('BEZIER')
    s.bezier_points.add(len(puntos) - 1)
    for p, q in zip(s.bezier_points, puntos):
        p.co = q
        p.handle_left_type = p.handle_right_type = 'AUTO'
    c.materials.append(mat)
    return objeto(nombre, c, col)


def cilindro(b, a, z, radio, mat=0, lados=16):
    a, z = Vector(a), Vector(z)
    d = z - a
    r = bmesh.ops.create_cone(b, cap_ends=True, segments=lados, radius1=radio, radius2=radio, depth=d.length,
                              matrix=Matrix.Translation((a + z) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    for f in {f for v in r['verts'] for f in v.link_faces}:
        f.material_index = mat


# ---------- montaje ----------
def montar():
    vieja = bpy.data.scenes.get(ESCENA)
    if vieja:
        for o in list(vieja.collection.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for c in list(vieja.collection.children):
            bpy.data.collections.remove(c)
    for grupo in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for x in list(grupo):
            if x.users == 0:
                grupo.remove(x)
    S_ = vieja or bpy.data.scenes.new(ESCENA)
    if bpy.context.window:
        bpy.context.window.scene = S_
    col = S_.collection

    frente = cara_de_placa('Frente', -.062)
    humeda = cara_de_placa('FrenteHumeda', .055)
    dorso = material('Dorso', (.17, .15, .11), .95, grano=.002, escala=90, variar=.35)
    canto = material('Canto', (.36, .32, .23), .95, grano=.0012, escala=300, variar=.25)
    roto = material('Roto', (.52, .47, .35), 1, grano=.006, escala=140, variar=.3)
    perfil = material('Perfil', (.090, .083, .060), .48, metal=.35, variar=.2, escala=14)
    losa = material('Losa', (.10, .095, .085), .95, grano=.012, escala=9, variar=.4)
    galva = material('Galva', (.36, .37, .37), .42, metal=.85, variar=.18, escala=22)
    negro = material('CableNegro', (.008, .008, .008), .42)
    gris = material('CableGris', (.30, .29, .25), .5)
    rojo = material('CableRojo', (.22, .012, .006), .45)
    cobre = material('Cobre', (.75, .32, .12), .35, metal=1)
    papel = material('Pared', (.45, .34, .08), .85, grano=.0007, escala=220, variar=.07)
    M, MH = [frente, dorso, canto, roto], [humeda, dorso, canto, roto]

    def pon(o, x, y, z=H + .001, giro=(0, 0, 0)):
        o.location, o.rotation_euler = (x, y, z), [math.radians(a) for a in giro]
        return o

    # los huecos especiales, por el centro de su casilla
    COLGANDO, ABIERTA, ROTA, CORRIDA, ESQUINA, HUNDIDA = (-.9, .3), (.3, .9), (.9, .3), (-.3, -.3), (.9, -.3), (-.9, 1.5)
    especiales = [COLGANDO, ABIERTA, ROTA, CORRIDA, ESQUINA, HUNDIDA]
    base = placa('placa_base', cuadrado(), M, col)
    mesh = base.data
    bpy.data.objects.remove(base)
    for a in range(-6, 6):
        for b_ in range(-5, 5):
            x, y = a * C + C / 2, b_ * C + C / 2
            if any(math.hypot(x - ex, y - ey) < .1 for ex, ey in especiales):
                continue
            o = objeto(f'placa_{a}_{b_}', mesh, col)
            pon(o, x, y, H + .001 + azar.uniform(0, .0025), (azar.uniform(-.25, .25), azar.uniform(-.25, .25), 0))

    # perfiles en T
    b = bmesh.new()
    for k in range(-5, 6):
        y = k * C
        caja(b, (0, y, H - .0004), (7.2, .024, .0012))
        caja(b, (0, y, H + .016), (7.2, .0016, .032))
        caja(b, (0, y, H + .033), (7.2, .006, .0035))
    for k in range(-6, 7):
        x = k * C
        caja(b, (x, 0, H - .0005), (.024, 6.0, .0012))
        caja(b, (x, 0, H + .016), (.0016, 6.0, .032))
    malla('perfiles', b, [perfil], col)

    # 1. colgando: sujeta solo por el borde derecho
    o = placa('colgando', cuadrado(-S / 2), M, col, centro=(-S / 2, 0))
    pon(o, COLGANDO[0] + S / 2, COLGANDO[1], H + .004, (3, -58, -3))

    # 2. corrida: apoyada encima del perfil, deja una rendija negra
    pon(placa('corrida', cuadrado(), M, col), CORRIDA[0] + .25, CORRIDA[1] - .02, H + .034, (.6, -1.6, 8))

    # 3. esquina caída: se ha salido del perfil por una punta
    o = placa('esquina', cuadrado(), M, col)
    o.rotation_mode = 'AXIS_ANGLE'
    o.location = (ESQUINA[0] + .07, ESQUINA[1] + .05, H - .045)
    eje = Vector((-1, 1, 0)).normalized()                            # diagonal: baja la punta cercana izquierda
    o.rotation_axis_angle = (math.radians(24), *eje)
    if (Matrix.Rotation(math.radians(24), 4, eje) @ Vector((-S / 2, -S / 2, 0))).z > 0:
        o.rotation_axis_angle = (math.radians(-24), *eje)

    # 4. hundida y empapada
    pon(placa('hundida', cuadrado(), MH, col, comba=.075, lados=16), *HUNDIDA, H - .012, (-3, 2.2, 0))

    # 5. partida: una mitad sigue puesta y la otra cuelga del borde cercano
    h = S / 2
    linea = []
    for i in range(33):
        x = -h + S * i / 32
        diente = noise.noise(Vector((x * 9, 3.1, 0))) * .10 + noise.noise(Vector((x * 31, 7.7, 0))) * .05 + azar.uniform(-.008, .008)
        linea.append((x, .04 - x * .12 + diente))
    linea[0], linea[-1] = (-h, linea[0][1]), (h, linea[-1][1])
    cerca = [(-h, -h), (h, -h)] + linea[::-1]
    lejos = linea + [(h, h), (-h, h)]
    o = placa('partida_colgando', [(x, y + h) for x, y in cerca], M, col, rotos=[(x, y + h) for x, y in linea], centro=(0, h))
    pon(o, ROTA[0], ROTA[1] - h, H + .003, (-62, 2, 0))
    o = placa('partida_puesta', [(x, y - h) for x, y in lejos], M, col, rotos=[(x, y - h) for x, y in linea], centro=(0, -h))
    pon(o, ROTA[0], ROTA[1] + h, H + .001, (5, .6, 0))
    for k in range(9):                                               # esquirlas enganchadas en el perfil
        r = azar.uniform(.008, .022)
        t = [(r * math.cos(a), r * math.sin(a)) for a in sorted(azar.uniform(0, 6.28) for _ in range(5))]
        o = placa(f'esquirla{k}', t, [frente, roto, roto, roto], col)
        pon(o, ROTA[0] + azar.choice((-1, 1)) * (h - .006), ROTA[1] + azar.uniform(-.25, .15), H + .003,
            (azar.uniform(-30, 30), azar.uniform(-30, 30), azar.uniform(0, 360)))

    # 6. hueco abierto: cables que asoman
    ax, ay = ABIERTA
    cable('cable_negro', [(ax - .5, ay + .3, H + .20), (ax - .16, ay + .1, H + .07), (ax - .04, ay - .02, H - .24),
                          (ax + .10, ay + .03, H - .30), (ax + .17, ay + .12, H - .02), (ax + .5, ay + .35, H + .14)], .0075, negro, col)
    cable('cable_gris', [(ax + .45, ay - .2, H + .16), (ax + .12, ay - .12, H + .04), (ax + .05, ay - .08, H - .18),
                         (ax + .015, ay - .05, H - .47)], .0058, gris, col)
    for k, (dx, m_) in enumerate(((-.008, rojo), (.009, negro), (.001, gris))):
        punta = (ax + .015 + dx * 3, ay - .05 + dx, H - .52 - k * .006)
        cable(f'hilo{k}', [(ax + .015, ay - .05, H - .468), (ax + .015 + dx * 1.6, ay - .05, H - .494), punta], .0019, m_, col)
        cable(f'cobre{k}', [punta, (punta[0] + dx * .7, punta[1], punta[2] - .014)], .0009, cobre, col)

    # el hueco del falso techo: forjado, conducto, tubos y tirantes
    b = bmesh.new()
    caja(b, (0, 0, H + .56), (7.4, 6.2, .04))
    for y in (-1.8, -.3, 1.2, 2.4):
        caja(b, (0, y, H + .49), (7.4, .16, .10))
    malla('forjado', b, [losa], col)
    b = bmesh.new()
    cilindro(b, (.06, -3, H + .27), (.06, 3, H + .27), .125, 0, 28)
    for k in range(-12, 13):
        cilindro(b, (.06, k * .24, H + .27), (.06, k * .24 + .014, H + .27), .131, 0, 28)
    cilindro(b, (-3, 1.12, H + .12), (3, 1.12, H + .12), .017)
    cilindro(b, (-3, .55, H + .10), (3, .55, H + .10), .011)
    caja(b, (.62, 0, H + .20), (.14, 6, .004))                       # bandeja de cables
    for dx in (-.07, .07):
        caja(b, (.62 + dx, 0, H + .222), (.004, 6, .045))
    for a in range(-6, 7, 2):
        for b_ in range(-5, 6, 2):
            cilindro(b, (a * C, b_ * C, H + .032), (a * C + .015, b_ * C, H + .55), .0018, 0, 6)
    malla('instalaciones', b, [galva], col)
    for k, m_ in enumerate((negro, gris, negro)):
        x = .58 + k * .035
        cable(f'manguera{k}', [(x, -3, H + .212), (x + .01, -1, H + .216), (x - .008, .4, H + .21), (x, 3, H + .214)], .006, m_, col)

    b = bmesh.new()
    caja(b, (0, 3.02, H / 2), (7.4, .04, H))
    caja(b, (-3.62, 0, H / 2), (.04, 6.0, H))
    malla('paredes', b, [papel], col)
    b = bmesh.new()
    caja(b, (0, 0, -.02), (7.4, 6.2, .04))
    malla('suelo', b, [material('Suelo', (.20, .14, .05), 1, grano=.004, escala=300, variar=.2)], col)

    # luz cálida de sala: rebote desde abajo, dos luminarias fuera de cuadro y un hilo dentro del hueco
    def luz(nombre, pos, potencia, color, tam, giro=(0, 0, 0), tipo='AREA'):
        l = bpy.data.lights.new(nombre, tipo)
        l.energy, l.color = potencia, color
        if tipo == 'AREA':
            l.size = tam
        else:
            l.shadow_soft_size = tam
        o = objeto(nombre, l, col)
        o.location, o.rotation_euler = pos, [math.radians(a) for a in giro]
        return o

    calido = (1, .80, .50)
    luz('rebote', (0, 0, .25), 34, (1, .76, .40), 4.5, (180, 0, 0))
    luz('lamp_a', (-2.1, -1.2, H - .09), 34, calido, .9)
    luz('lamp_b', (2.1, 1.2, H - .09), 28, calido, .9)
    luz('rasante', (1.7, -1.5, H - .5), 14, calido, .12, tipo='POINT')
    luz('hueco', (ax - .25, ay + .15, H + .38), 2.6, (1, .72, .42), .04, tipo='POINT')
    for k, (x, y) in enumerate((COLGANDO, CORRIDA, ROTA, ESQUINA)):     # que se intuya lo que hay encima
        luz(f'hueco{k}', (x + .2, y - .15, H + .34), 1.1, (1, .72, .42), .04, tipo='POINT')

    def camara(nombre, desde, hacia, lente):
        c = bpy.data.cameras.new('cam_' + nombre)
        c.lens = lente
        o = objeto('cam_' + nombre, c, col)
        o.location = desde
        o.rotation_euler = (Vector(hacia) - Vector(desde)).to_track_quat('-Z', 'Y').to_euler()

    camara('general', (.6, -2.5, 1.42), (-.02, .28, 2.62), 26)
    camara('colgando', (-.15, -.62, 1.78), (-.98, .33, 2.5), 34)
    camara('abierta', (.62, -.02, 1.72), (.24, .9, 2.66), 34)
    camara('partida', (.45, -.75, 1.75), (.9, .28, 2.55), 36)
    camara('corrida', (-.15, -1.08, 1.75), (-.3, -.28, 2.69), 36)
    camara('esquina', (.5, -1.12, 1.75), (.9, -.3, 2.66), 36)
    camara('hundida', (-.35, .55, 1.85), (-.92, 1.5, 2.64), 36)

    w = bpy.data.worlds.get('PLA_Mundo') or bpy.data.worlds.new('PLA_Mundo')
    w.use_nodes = True
    fondo = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    fondo.inputs['Color'].default_value = (.02, .014, .006, 1)
    fondo.inputs['Strength'].default_value = 1
    S_.world = w
    S_.render.engine = 'CYCLES'
    S_.cycles.device = 'GPU'
    S_.cycles.samples = 160
    S_.cycles.use_denoising = True
    S_.view_settings.view_transform = 'AgX'
    S_.view_settings.exposure = 0
    print('montado:', len(col.all_objects), 'objetos')


def ver(vista, ancho=1600, alto=1000):
    S_ = bpy.data.scenes[ESCENA]
    bpy.context.window.scene = S_
    S_.camera = S_.collection.all_objects['cam_' + vista]
    S_.render.resolution_x, S_.render.resolution_y = ancho, alto
    (AQUI / 'Vistas').mkdir(exist_ok=True)
    S_.render.filepath = str(AQUI / 'Vistas' / (vista + '.png'))
    bpy.ops.render.render(write_still=True, scene=S_.name)
    bpy.data.libraries.write(str(AQUI / 'Placas.blend'), {S_}, fake_user=True, compress=True)
    print('render', S_.render.filepath)


if globals().get('PASO') == 'montar':
    montar()
elif globals().get('PASO') == 'ver':
    ver(VISTA, *globals().get('TAM', (1600, 1000)))
