# Sala 0 · Antesala de la puerta acorazada (inicio de partida)
# blender -b --factory-startup -P Blender/Sala0/sala0.py -- [vistas]
# Genera Sala0.blend y los renders de Cycles en Blender/Sala0/Vistas.
# Ejes de Blender: X derecha, Y hacia la puerta, Z arriba. La fachada de paneles está en y = 0;
# la sala amarilla queda detrás (y > 1.6). Medidas en metros.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, "Fuentes", "tex")
MOD = os.path.join(AQUI, "Fuentes", "mod")
PROY = os.path.join(AQUI, "..", "..", "Assets", "Backrooms15", "Texturas")
VISTAS = os.path.join(AQUI, "Vistas")
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MUESTRAS = int(next((a.split("=")[1] for a in args if a.startswith("muestras=")), 220))
SOLO = [a for a in args if "=" not in a]
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- materiales
def img(nodes, ruta, color=True):
    n = nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(ruta, check_existing=True)
    if not color: n.image.colorspace_settings.name = "Non-Color"
    n.projection = "BOX"; n.projection_blend = .25
    return n

def pbr(nombre, carpeta=None, escala=1.0, tinte=None, rugosidad=(0, 1), metal=0.0, normal=1.0,
        base=None, archivo=None, mezcla_tinte=1.0, emision=None, sucio=None, chorretones=0.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = metal
    if carpeta or archivo:
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (escala, escala, escala)
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        def ruta(suf):
            if archivo: return archivo if suf == "diff" else None
            p = os.path.join(TEX, carpeta, f"{carpeta}_{suf}_2k.jpg")
            return p if os.path.exists(p) else None
        d = img(N, ruta("diff")); L.new(mp.outputs[0], d.inputs[0])
        col = d.outputs["Color"]
        if tinte:
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
            mx.inputs["Factor"].default_value = mezcla_tinte
            mx.inputs[6].default_value = (*tinte, 1); L.new(col, mx.inputs[7])
            col = mx.outputs[2]
        L.new(col, bsdf.inputs["Base Color"])
        r = ruta("rough")
        if r:
            rn = img(N, r, False); L.new(mp.outputs[0], rn.inputs[0])
            mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value, mr.inputs[4].default_value = rugosidad
            L.new(rn.outputs["Color"], mr.inputs[0]); L.new(mr.outputs[0], bsdf.inputs["Roughness"])
        else: bsdf.inputs["Roughness"].default_value = sum(rugosidad) / 2
        nr = ruta("nor_gl")
        if nr and normal > 0:
            nn = img(N, nr, False); L.new(mp.outputs[0], nn.inputs[0])
            nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = normal
            L.new(nn.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs[0], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (*(base or (.5, .5, .5)), 1)
        bsdf.inputs["Roughness"].default_value = sum(rugosidad) / 2
    if (carpeta or archivo) and sucio:
        # Variación por pieza y suciedad en rincones y juntas (oclusión ambiental de Cycles).
        base_in = bsdf.inputs["Base Color"].links[0].from_socket
        oi = N.new("ShaderNodeObjectInfo"); vr = N.new("ShaderNodeMapRange")
        vr.inputs[3].default_value, vr.inputs[4].default_value = 1 - sucio[0], 1 + sucio[0] * .4
        L.new(oi.outputs["Random"], vr.inputs[0])
        ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = sucio[2]
        am = N.new("ShaderNodeMapRange"); am.inputs[3].default_value, am.inputs[4].default_value = 1 - sucio[1], 1
        L.new(ao.outputs["AO"], am.inputs[0])
        m1 = N.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "MULTIPLY"; m1.inputs["Factor"].default_value = 1
        L.new(base_in, m1.inputs[6]); L.new(vr.outputs[0], m1.inputs[7])
        m2 = N.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs["Factor"].default_value = 1
        L.new(m1.outputs[2], m2.inputs[6]); L.new(am.outputs[0], m2.inputs[7])
        L.new(m2.outputs[2], bsdf.inputs["Base Color"])
    if chorretones:
        # Chorretones verticales y manchas de suciedad sobre la pintura.
        base_in = bsdf.inputs["Base Color"].links[0].from_socket
        tc2 = N.new("ShaderNodeTexCoord"); mp2 = N.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (3.2, 3.2, .9)
        L.new(tc2.outputs["Object"], mp2.inputs["Vector"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.6; nz.inputs["Detail"].default_value = 8
        L.new(mp2.outputs[0], nz.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = .56; cr.color_ramp.elements[1].position = .78
        L.new(nz.outputs["Fac"], cr.inputs[0])
        mf = N.new("ShaderNodeMath"); mf.operation = "MULTIPLY"; mf.inputs[1].default_value = chorretones
        L.new(cr.outputs["Color"], mf.inputs[0])
        mx3 = N.new("ShaderNodeMix"); mx3.data_type = "RGBA"; mx3.blend_type = "MULTIPLY"
        L.new(mf.outputs[0], mx3.inputs["Factor"]); L.new(base_in, mx3.inputs[6]); mx3.inputs[7].default_value = (.42, .38, .33, 1)
        L.new(mx3.outputs[2], bsdf.inputs["Base Color"])
        rg = N.new("ShaderNodeMath"); rg.operation = "MULTIPLY_ADD"; rg.inputs[1].default_value = .3
        L.new(mf.outputs[0], rg.inputs[0])
        if bsdf.inputs["Roughness"].links:
            L.new(bsdf.inputs["Roughness"].links[0].from_socket, rg.inputs[2]); L.new(rg.outputs[0], bsdf.inputs["Roughness"])
    if emision:
        bsdf.inputs["Emission Color"].default_value = (*emision[0], 1)
        bsdf.inputs["Emission Strength"].default_value = emision[1]
    return m

M = {}
M["suelo"] = pbr("Hormigon", "concrete_floor_damaged_01", .32, (.62, .66, .70), (.55, .9), normal=1.2, sucio=(0, .6, .6))
M["ladrillo"] = pbr("Ladrillo", "brick_wall_09", .45, (.32, .34, .38), (.6, .95))
M["pintura"] = pbr("PanelPintado", "concrete_wall_006", .55, (.74, .79, .82), (.3, .55), metal=.15, normal=.14, mezcla_tinte=.45, sucio=(.16, .7, .45), chorretones=.32)
M["pintura2"] = pbr("PanelPintado2", "concrete_wall_006", .7, (.68, .73, .77), (.34, .6), metal=.15, normal=.16, mezcla_tinte=.5, sucio=(.18, .7, .45), chorretones=.38)
M["oscuro"] = pbr("MetalOscuro", "rusty_metal_02", .8, (.12, .13, .15), (.45, .8), metal=.7, normal=.6, mezcla_tinte=.6)
M["hierro"] = pbr("Hierro", "rusty_metal_02", 1.2, (.2, .21, .23), (.35, .7), metal=.85, normal=.5, mezcla_tinte=.55)
M["techo"] = pbr("TechoHormigon", "concrete_wall_006", .3, (.12, .13, .15), (.7, .95))
M["remache"] = pbr("Remache", base=(.42, .45, .47), rugosidad=(.35, .45), metal=.6)
M["junta"] = pbr("Junta", base=(.02, .02, .025), rugosidad=(.8, .9))
M["cable"] = pbr("Cable", base=(.015, .015, .017), rugosidad=(.45, .55))
M["amarillo"] = pbr("ParedAmarilla", "concrete_wall_006", .5, (1.0, .76, .09), (.55, .8), normal=.3, mezcla_tinte=.3, sucio=(.05, .35, .4))
M["baldosa"] = pbr("Baldosa", archivo=os.path.join(PROY, "Azulejo.png"), escala=.35, tinte=(1.0, .95, .78), rugosidad=(.25, .35))
M["placa"] = pbr("FalsoTecho", archivo=os.path.join(PROY, "Techo.png"), escala=.4, tinte=(1.0, .93, .7), rugosidad=(.8, .9))
M["fluor"] = pbr("Fluorescente", base=(1, 1, 1), emision=((1.0, .9, .62), 9))
M["azul"] = pbr("VentanaAzul", base=(.05, .1, .2), emision=((.16, .42, 1.0), .55))
M["verde"] = pbr("FranjaVerde", base=(.05, .55, .25), rugosidad=(.4, .5))
M["blanco"] = pbr("FranjaBlanca", base=(.85, .85, .82), rugosidad=(.4, .5))
M["pantalla"] = pbr("Pantalla", base=(.01, .02, .015), rugosidad=(.1, .2), emision=((.25, 1.0, .55), 1.4))
M["equipo"] = pbr("Equipo", base=(.78, .76, .70), rugosidad=(.45, .6))
M["frente"] = pbr("FrenteEquipo", base=(.08, .08, .09), rugosidad=(.35, .5))
M["puerta"] = pbr("PuertaMadera", base=(.55, .42, .25), rugosidad=(.5, .7))
M["alfombra"] = pbr("Alfombra", archivo=os.path.join(TEX, "dirty_carpet_diff.jpg"), escala=.6, tinte=(.75, .45, .3), rugosidad=(.85, .95))
M["tablero"] = pbr("TableroCarcasa", base=(.035, .037, .04), rugosidad=(.3, .4), metal=.2)
M["tableropie"] = pbr("TableroPie", base=(.25, .26, .28), rugosidad=(.3, .4), metal=.9)
M["tableropant"] = pbr("TableroPantalla", base=(.01, .015, .02), rugosidad=(.05, .1), emision=((.42, .62, .95), .55))

# ---------------------------------------------------------------- geometría
def obj(nombre, bm, mat, bisel=0.0, padre=None):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o)
    for mt in (mat if isinstance(mat, list) else [mat]): me.materials.append(mt)
    if bisel:
        b = o.modifiers.new("Bisel", "BEVEL"); b.width = bisel; b.segments = 2; b.limit_method = "ANGLE"
    for p in me.polygons: p.use_smooth = bool(bisel)
    if bisel: o.modifiers.new("Normales", "WEIGHTED_NORMAL")
    return o

def caja(nombre, x0, y0, z0, x1, y1, z1, mat, bisel=0.0):
    bm = bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts)
    return obj(nombre, bm, mat, bisel)

def cilindro(nombre, a, b, radio, mat, seg=16):
    a, b = Vector(a), Vector(b); d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=radio, radius2=radio, depth=d.length)
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ rot, verts=bm.verts)
    o = obj(nombre, bm, mat)
    for p in o.data.polygons: p.use_smooth = True
    return o

remaches = bmesh.new()
def remache(p, normal=(0, -1, 0), r=.022, h=.018):
    t = bmesh.new()
    bmesh.ops.create_cone(t, cap_ends=True, segments=10, radius1=r, radius2=r * .75, depth=h)
    rot = Vector(normal).to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(t, matrix=Matrix.Translation(Vector(p) + Vector(normal) * h / 2) @ rot, verts=t.verts)
    me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); remaches.from_mesh(me); bpy.data.meshes.remove(me)

detalles = []
def panel(nombre, x0, z0, x1, z1, frente, fondo=0.0, mat=None, filas=True):
    """Panel de chapa pintada en la fachada: frente es la y de su cara visible (negativa)."""
    o = caja(nombre, x0 + .012, frente, z0 + .012, x1 - .012, fondo, z1 - .012, mat or M["pintura"], bisel=.018)
    # remaches perimetrales
    w, h = x1 - x0, z1 - z0
    nx, nz = max(2, int(w / .55)), max(2, int(h / .6))
    for i in range(nx + 1):
        x = x0 + .09 + (w - .18) * i / nx
        for z in (z0 + .09, z1 - .09):
            if random.random() < .82: remache((x, frente, z))
    for j in range(1, nz):
        z = z0 + .09 + (h - .18) * j / nz
        for x in (x0 + .09, x1 - .09):
            if random.random() < .82: remache((x, frente, z))
    # placas de cierre con ranura, como en la referencia
    for k in range(random.choice([1, 2, 2, 3])):
        cx = random.uniform(x0 + .25, x1 - .25); cz = random.uniform(z0 + .3, z1 - .3)
        detalles.append(caja(nombre + "_placa%d" % k, cx - .07, frente - .025, cz - .09, cx + .07, frente, cz + .09, M["pintura2"], .006))
        detalles.append(caja(nombre + "_ranura%d" % k, cx - .012, frente - .03, cz - .05, cx + .012, frente - .02, cz + .05, M["junta"]))
    if random.random() < .55:
        cx = random.uniform(x0 + .3, x1 - .3); cz = z0 + .18
        detalles.append(caja(nombre + "_bisagra", cx - .14, frente - .04, cz - .05, cx + .14, frente, cz + .05, M["oscuro"], .008))
        remache((cx - .09, frente - .04, cz)); remache((cx + .09, frente - .04, cz))
    return o

# Sala de la antesala ------------------------------------------------
X0, X1, Y0, ZT = -7.0, 7.0, -14.0, 9.0
# Suelo y paredes por tramos de 3,5 m: en Unity cada trozo recibe sus propias luces.
def tramos(a, b, paso=3.5):
    n = max(1, round((b - a) / paso)); return [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]
for i, (xa, xb) in enumerate(tramos(X0, X1)):
    for j, (ya, yb) in enumerate(tramos(Y0, 1.7)):
        caja("Suelo_%d_%d" % (i, j), xa, ya, -.2, xb, yb, 0, M["suelo"])
for j, (ya, yb) in enumerate(tramos(Y0, 0)):
    caja("ParedIzq_%d" % j, X0 - .3, ya, 0, X0, yb, ZT, M["ladrillo"])
    caja("ParedDer_%d" % j, X1, ya, 0, X1 + .3, yb, ZT, M["ladrillo"])
for i, (xa, xb) in enumerate(tramos(X0, X1)):
    caja("ParedFondo_%d" % i, xa, Y0 - .3, 0, xb, Y0, ZT, M["techo"])
caja("Techo", X0, Y0, ZT, X1, 1.7, ZT + .3, M["techo"])

# Fondo macizo de la fachada y marco del hueco (1,6 m de espesor)
HX, HZ = 1.15, 3.8
caja("MacizoIzq", X0, 0, 0, -HX, 1.6, ZT, M["oscuro"])
caja("MacizoDer", HX, 0, 0, X1, 1.6, ZT, M["oscuro"])
caja("MacizoDintel", -HX, 0, HZ, HX, 1.6, ZT, M["oscuro"])
caja("Umbral", -1.75, -.25, 0, 1.75, 1.6, .045, M["oscuro"], .01)
# Marco oscuro alrededor del hueco
caja("MarcoIzq", -1.75, -.16, 0, -HX, 0, HZ + .5, M["junta"])
caja("MarcoDer", HX, -.16, 0, 1.75, 0, HZ + .5, M["junta"])
caja("MarcoSup", -1.75, -.16, HZ, 1.75, 0, HZ + .5, M["junta"])

# Paneles de la fachada inferior
for s in (-1, 1):
    def P(n, a, z0, b, z1, f, **k):
        xa, xb = sorted((s * a, s * b)); return panel(n + ("I" if s < 0 else "D"), xa, z0, xb, z1, f, **k)
    P("ColExt", 6.9, .1, 4.3, 2.95, -.14); P("ColExt2", 6.9, 2.95, 4.3, 4.35, -.14)
    P("Lateral", 4.3, .1, 1.75, 3.15, -.3); P("Lateral2", 4.3, 3.15, 1.75, 4.35, -.3)
    caja("Cantonera" + str(s), min(s * 4.32, s * 4.26), -.34, .1, max(s * 4.32, s * 4.26), -.12, 4.35, M["oscuro"], .01)
# Repisa corrida
caja("Repisa", -6.9, -.42, 4.35, 6.9, 0, 4.55, M["oscuro"], .015)
# Cuerpo superior: caja central saliente y paneles laterales
for i, (a, b) in enumerate([(-3.3, 0), (0, 3.3)]):
    panel("CentroA%d" % i, a, 4.55, b, 6.25, -.34)
    panel("CentroB%d" % i, a, 6.25, b, 7.55, -.34, mat=M["pintura2"])
caja("CentroTapa", -3.32, -.36, 7.55, 3.32, 0, 7.68, M["oscuro"], .01)
for s in (-1, 1):
    for i, (a, b) in enumerate([(3.3, 5.0), (5.0, 6.9)]):
        xa, xb = sorted((s * a, s * b))
        panel("Alto%d%s" % (i, "I" if s < 0 else "D"), xa, 4.55, xb, 7.45, -.16, mat=M["pintura2"] if i else M["pintura"])

# Hojas de la puerta abiertas hacia dentro (gruesas, con remaches en la cara que mira al hueco)
for s in (-1, 1):
    hoja = caja("Hoja" + ("I" if s < 0 else "D"), 0, -.16, .02, 1.18, .16, HZ - .04, M["pintura"], .02)
    hoja.rotation_euler.z = math.radians(82 if s < 0 else 98)
    hoja.location = (s * (HX - .17), .3, 0)
    cara = -.169 if s < 0 else .169
    rb = bmesh.new()
    for x in (.12, .45, .78, 1.06):
        for z in (.25, 1.05, 1.95, 2.85, 3.5):
            t = bmesh.new(); bmesh.ops.create_cone(t, cap_ends=True, segments=10, radius1=.022, radius2=.017, depth=.018)
            bmesh.ops.rotate(t, verts=t.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90 if s < 0 else -90), 3, "X"))
            bmesh.ops.translate(t, vec=(x, cara, z), verts=t.verts)
            me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); rb.from_mesh(me); bpy.data.meshes.remove(me)
    ro = obj(hoja.name + "_Remaches", rb, M["remache"]); ro.parent = hoja
    for z in (.9, 2.9):
        y0, y1 = (-.22, -.16) if s < 0 else (.16, .22)
        bb = caja(hoja.name + "_Cerrojo%d" % z, .9, y0, z - .12, 1.12, y1, z + .12, M["oscuro"], .008); bb.parent = hoja
obj("Remaches", remaches, M["remache"])

# Cerchas, vigas, tuberías y cables del techo -------------------------
for y in (-12.5, -9.5, -6.5, -3.5, -1.0):
    caja("Viga%.1f" % y, X0, y - .09, 8.1, X1, y + .09, 8.14, M["hierro"])
    caja("VigaAlma%.1f" % y, X0, y - .012, 8.14, X1, y + .012, 8.56, M["hierro"])
    caja("VigaAla%.1f" % y, X0, y - .09, 8.56, X1, y + .09, 8.6, M["hierro"])
    for x in [X0 + .7 * i for i in range(21)]:
        cilindro("Diag%.1f_%.1f" % (y, x), (x, y, 8.15), (x + .35, y, 8.55), .012, M["hierro"], 6)
for x in (-5.0, -2.2, 2.2, 5.0):
    caja("Correa%.1f" % x, x - .06, Y0, 8.6, x + .06, 0, 8.72, M["hierro"])
def cable_curvo(nombre, pts, radio=.018, mat=None):
    cu = bpy.data.curves.new(nombre, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = radio; cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts): bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(nombre, cu); o.data.materials.append(mat or M["cable"]); sc.collection.objects.link(o); return o
for k in range(16):
    x = random.uniform(-6.5, 6.5); y0, y1 = -13.5, -.6
    sag = random.uniform(.15, .55)
    cable_curvo("CableTecho%d" % k, [(x, y0, 8.05), (x + random.uniform(-.4, .4), (y0 + y1) / 2, 8.05 - sag), (x + random.uniform(-.3, .3), y1, 8.05)], random.uniform(.008, .022))
for k, z in enumerate((7.7, 7.85, 8.0)):
    cilindro("TuboTecho%d" % k, (-6.8, -13.8, z), (-6.8, -.5, z), .06 + .02 * k, M["hierro"])
    cilindro("TuboTechoD%d" % k, (6.75, -13.8, z - .3), (6.75, -.5, z - .3), .05 + .015 * k, M["hierro"])
# Tuberías y conductos de la pared izquierda (parte baja)
for k, z in enumerate((.6, .85, 1.1, 1.9, 2.3)):
    cilindro("TuboPared%d" % k, (-6.85, -11, z), (-6.85, -.3, z), .035 + .01 * (k % 2), M["hierro"])
for y in (-8.5, -5.2, -2.1):
    cilindro("Bajante%.1f" % y, (-6.82, y, 0), (-6.82, y, 3.5), .05, M["hierro"])
    for z in (.6, 1.6, 2.6): caja("Abraz%.1f%.1f" % (y, z), -7.0, y - .03, z - .02, -6.75, y + .03, z + .02, M["oscuro"])
for k in range(5):
    cable_curvo("CablePared%d" % k, [(-6.9, -11 + k * .3, 3.2 - k * .1), (-6.88, -6, 2.9 - k * .12), (-6.9, -.4, 3.1 - k * .1)], .01)

# Entreplanta izquierda con barandilla y ventanal azul ---------------
caja("Entreplanta", X0, -9.5, 3.55, -5.6, -.5, 3.75, M["hierro"], .01)
for y in [-9.5 + .9 * i for i in range(11)]:
    cilindro("Poste%.1f" % y, (-5.65, y, 3.75), (-5.65, y, 4.85), .022, M["hierro"], 8)
for z in (4.85, 4.45, 4.1):
    cilindro("Pasamano%.2f" % z, (-5.65, -9.5, z), (-5.65, -.5, z), .02 if z < 4.8 else .028, M["hierro"], 8)
for i in range(4):
    y0 = -9.2 + i * 2.15
    caja("Ventanal%d" % i, X0 + .01, y0, 3.95, X0 + .05, y0 + 1.9, 6.4, M["azul"])
    caja("MarcoV%d" % i, X0 + .02, y0 - .07, 3.9, X0 + .1, y0, 6.45, M["oscuro"])
    for z in (4.8, 5.6): caja("Travesano%d%.1f" % (i, z), X0 + .02, y0, z, X0 + .09, y0 + 1.9, z + .05, M["oscuro"])
for y in (-9.4, -5.0, -.6):
    caja("Pilar%.1f" % y, -5.72, y - .1, 0, -5.52, y + .1, 3.55, M["hierro"], .01)
# Rejilla vertical derecha (otra estructura con barandilla, en penumbra)
caja("EntreplantaD", 5.8, -8.5, 4.6, X1, -1.2, 4.78, M["hierro"], .01)
for z in (5.0, 5.4, 5.8):
    cilindro("PasamanoD%.1f" % z, (5.82, -8.5, z), (5.82, -1.2, z), .02, M["hierro"], 8)
for y in [-8.5 + .73 * i for i in range(11)]:
    cilindro("PosteD%.1f" % y, (5.82, y, 4.78), (5.82, y, 5.85), .02, M["hierro"], 8)

# Sala amarilla al otro lado -----------------------------------------
YA, YB, XA, ZA = 1.6, 15.0, 5.0, 3.0
caja("AmSuelo", -XA, YA, -.2, XA, YB, .002, M["baldosa"])
caja("AmIzq", -XA - .2, YA, 0, -XA, YB, ZA, M["amarillo"])
caja("AmDer", XA, YA, 0, XA + .2, YB, ZA, M["amarillo"])
caja("AmFondo", -XA, YB, 0, XA, YB + .2, ZA, M["amarillo"])
caja("AmFrenteI", -XA, YA, 0, -HX, YA + .05, ZA, M["amarillo"])
caja("AmFrenteD", HX, YA, 0, XA, YA + .05, ZA, M["amarillo"])
caja("AmDintel", -HX, YA - .05, ZA, HX, YA + .05, HZ, M["oscuro"])
caja("AmTecho", -XA, YA, ZA, XA, YB, ZA + .1, M["placa"])
for y in (3.5, 6.5, 9.5, 12.5):
    for x in (-2.0, 2.0):
        caja("Fluor%.0f%.0f" % (x, y), x - .65, y - .16, ZA - .04, x + .65, y + .16, ZA, M["fluor"])
        l = bpy.data.lights.new("LuzAm%.0f%.0f" % (x, y), "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = 1.3, .32
        l.energy = 34; l.color = (1.0, .8, .38)
        lo = bpy.data.objects.new(l.name, l); lo.location = (x, y, ZA - .05); sc.collection.objects.link(lo)
for y in (5, 8, 11, 14):
    caja("Correa%.0f" % y, -XA, y - .03, ZA - .12, XA, y + .03, ZA - .06, M["equipo"])
# Puerta interior, mesa y poste de franjas, al fondo
caja("PuertaMarco", -XA + .01, 12.2, 0, -XA + .06, 13.3, 2.15, M["equipo"])
caja("Puerta", -XA + .02, 12.28, 0, -XA + .07, 13.22, 2.08, M["puerta"])
caja("MesaAm", -2.6, 13.4, .72, -1.2, 14.2, .76, M["equipo"])
for x in (-2.55, -1.25):
    for y in (13.45, 14.15): cilindro("PataAm%.2f%.2f" % (x, y), (x, y, 0), (x, y, .72), .02, M["hierro"], 8)
for k in range(6):
    caja("Franja%d" % k, 1.8, 14.6, .15 * k, 2.1, 14.95, .15 * k + .15, M["verde"] if k % 2 == 0 else M["blanco"])
caja("CajaAm", 2.6, 13.8, 0, 3.2, 14.4, .45, M["equipo"])

# Atrezo importado de Poly Haven (CC0) ---------------------------------
def importar(nombre, pos, rot=0.0, escala=1.0):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MOD, nombre, nombre + "_2k.gltf"))
    nuevos = [o for o in bpy.data.objects if o not in antes]
    raiz = bpy.data.objects.new(nombre, None); sc.collection.objects.link(raiz)
    for o in nuevos:
        if o.parent is None: o.parent = raiz
    raiz.location = pos; raiz.rotation_euler.z = math.radians(rot); raiz.scale = (escala,) * 3
    return raiz
# La mesa de trabajo (aparatos, portátil, flexo y sus cables) está en mesa.py y se exporta aparte con mesa_juego.py.
importar("medical_box", (6.2, -1.2, 0), 60)
importar("boombox", (6.52, -5.15, .134), -90, .85)
importar("korean_fire_extinguisher_01", (-6.2, -.55, 0), 15)
importar("metal_jerrycan", (-5.55, -.7, 0), -10)
importar("metal_toolbox", (-4.95, -.85, 0), 25)
importar("cardboard_box_01", (6.3, -4.3, 0), 12)
importar("cardboard_box_01", (6.35, -4.35, .34), 40, .9)

# Regleta donde acaban los cables de la mesa.
caja("Regleta", 6.58, -2.9, 0, 6.82, -2.3, .07, M["equipo"], .01)
caja("Enchufe", 6.975, -2.68, .2, 7.0, -2.52, .34, M["equipo"], .004)
cable_curvo("CableRegleta", [(6.8, -2.6, .035), (6.93, -2.6, .05), (6.975, -2.6, .27)], .009)

# Zona de estar acogedora (derecha, al fondo) -----------------------------
caja("Alfombra", 2.3, -11.6, 0, 6.6, -7.6, .012, M["alfombra"])
importar("sofa_02", (6.15, -9.6, .012), -90)
importar("mid_century_lounge_chair", (3.1, -10.4, .012), 120)
importar("coffee_table_round_01", (4.6, -9.6, .012), 0, .75)
importar("modified_thermos", (4.45, -9.5, .38), 0)
importar("potted_plant_01", (6.45, -11.75, 0), 30)
importar("potted_plant_02", (6.4, -7.2, 0), 0)
importar("steel_frame_shelves_01", (6.5, -5.2, 0), -90, .1)
importar("plastic_crate_02", (6.5, -5.0, 1.146), -90)
importar("plastic_crate_02", (6.5, -5.35, .64), -86)
importar("potted_plant_02", (-6.3, -12.8, 0), 40)
importar("vintage_telephone_wall_clock", (X1 - .01, -9.6, 2.4), -90)

# Tablero: tablet grande sobre pie, en el lado izquierdo, mirando al centro de la nave.
# (Será interactivo con las misiones; ahora es solo el objeto.)
TX, TY = -4.35, -5.2
caja("Tablero_Base", TX - .3, TY - .38, 0, TX + .3, TY + .38, .04, M["tableropie"], .01)
cilindro("Tablero_Mastil", (TX - .05, TY, .04), (TX - .05, TY, 1.02), .045, M["tableropie"], 20)
tab = caja("Tablero_Carcasa", -.03, -.62, -.4, .03, .62, .4, M["tablero"], .025)
pan = caja("Tablero_Pantalla", .03, -.57, -.355, .036, .57, .355, M["tableropant"])
pan.parent = tab
# UV de la pantalla (0..1 en la cara frontal) e imagen del menú de misiones.
_bm = bmesh.new(); _bm.from_mesh(pan.data); _uv = _bm.loops.layers.uv.new("UVMap")
for _f in _bm.faces:
    for _l in _f.loops: _l[_uv].uv = ((_l.vert.co.y + .57) / 1.14, (_l.vert.co.z + .355) / .71)
_bm.to_mesh(pan.data); _bm.free()
_nt = M["tableropant"].node_tree
_img = _nt.nodes.new("ShaderNodeTexImage")
_img.image = bpy.data.images.load(os.path.join(AQUI, "..", "..", "Assets", "Sala0", "Texturas", "tablero_ui.png"))
_bsdf = next(n for n in _nt.nodes if n.type == "BSDF_PRINCIPLED")
_nt.links.new(_img.outputs["Color"], _bsdf.inputs["Emission Color"]); _bsdf.inputs["Emission Strength"].default_value = 1.6
tab.location = (TX + .02, TY, 1.33); tab.rotation_euler = (0, math.radians(-18), 0)

# Lámparas colgantes cálidas sobre la nave y apliques en las paredes
CALIDA = (1.0, .74, .46)
for x, y in ((-2.6, -9.4), (2.6, -9.4), (-2.6, -4.6), (2.6, -4.6)):
    importar("hanging_industrial_lamp", (x, y, 5.7), 0)
    cilindro("CableLampara%.0f%.0f" % (x, y), (x, y, 5.69), (x, y, 8.1), .006, M["cable"], 6)
    l = bpy.data.lights.new("Colgante%.0f%.0f" % (x, y), "POINT"); l.energy = 520; l.color = CALIDA; l.shadow_soft_size = .12
    lo = bpy.data.objects.new(l.name, l); lo.location = (x, y, 4.42); sc.collection.objects.link(lo)
for x, y, rot in ((X1 - .01, -12.2, -90), (X1 - .01, -6.6, -90), (X0 + .01, -12.2, 90), (X0 + .01, -3.0, 90)):
    importar("industrial_wall_lamp", (x, y, 2.6), rot)
    l = bpy.data.lights.new("Aplique%.0f%.0f" % (x, y), "POINT"); l.energy = 70; l.color = CALIDA; l.shadow_soft_size = .08
    lo = bpy.data.objects.new(l.name, l); lo.location = (x - .25 if x > 0 else x + .25, y, 2.5); sc.collection.objects.link(lo)
l = bpy.data.lights.new("LuzTablero", "POINT"); l.energy = 25; l.color = (.55, .75, 1.0)
lo = bpy.data.objects.new(l.name, l); lo.location = (TX + .9, TY - .6, 2.2); sc.collection.objects.link(lo)

# Luz -------------------------------------------------------------------
w = bpy.data.worlds.new("Mundo"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.004, .007, .014, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1
def area(nombre, pos, rot, size, energia, color, sy=None):
    l = bpy.data.lights.new(nombre, "AREA"); l.energy = energia; l.color = color
    if sy: l.shape = "RECTANGLE"; l.size, l.size_y = size, sy
    else: l.size = size
    o = bpy.data.objects.new(nombre, l); o.location = pos; o.rotation_euler = [math.radians(a) for a in rot]
    sc.collection.objects.link(o); return o
AZUL = (.32, .55, 1.0)
area("CenitalAzul", (0, -5.5, 8.0), (0, 0, 0), 6, 260, AZUL, 4)
area("FachadaAzul", (0, -8.5, 7.6), (-55, 0, 0), 8, 300, (.4, .6, 1.0), 2.5)
area("RebotIzq", (-5.0, -6.0, 5.6), (0, -70, 0), 6, 150, AZUL, 3)
area("RebotDer", (6.2, -3.5, 3.5), (0, 75, 0), 3, 60, (.3, .5, 1.0), 2)
area("EntreplantaLuz", (-6.6, -4.8, 5.0), (0, 90, 0), 8, 280, (.35, .62, 1.0), 2.2)
area("TechoContraluz", (0, -6.0, 7.0), (180, 0, 0), 10, 160, (.25, .5, 1.0), 8)
area("Derrame", (0, 1.9, 2.7), (-62, 0, 0), 1.9, 300, (1.0, .72, .22), 1.2)

# Render ----------------------------------------------------------------
sc.render.engine = "CYCLES"
pref = bpy.context.preferences.addons["cycles"].preferences
for tipo in ("OPTIX", "CUDA"):
    try:
        pref.compute_device_type = tipo; pref.get_devices()
        if any(d.type == tipo for d in pref.devices): break
    except TypeError: pass
for d in pref.devices: d.use = d.type != "CPU"
sc.cycles.device = "GPU"
sc.cycles.samples = MUESTRAS; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = 1200, 900
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except TypeError: pass
sc.view_settings.exposure = .25
sc.render.film_transparent = False

def camara(nombre, pos, mira, lente=24):
    c = bpy.data.cameras.new(nombre); c.lens = lente; c.clip_start = .05
    o = bpy.data.objects.new(nombre, c); sc.collection.objects.link(o); o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return o
vistas = {
    "General": camara("General", (0, -11.6, 1.75), (0, 0, 3.6), 22),
    "Puerta": camara("Puerta", (-.4, -3.6, 1.65), (0, 4, 1.6), 30),
    "Paneles": camara("Paneles", (-1.4, -3.2, 1.7), (-3.6, 0, 2.2), 35),
    "Mesa": camara("Mesa", (3.1, -4.6, 1.5), (5.4, -2.7, .85), 32),
    "Jugador": camara("Jugador", (0, -8.0, 1.61), (0, 0, 2.2), 24),
    "Estar": camara("Estar", (.6, -12.8, 1.6), (5.0, -8.6, .8), 26),
    "Tablero": camara("TableroVista", (-2.3, -6.4, 1.6), (-4.3, -5.2, 1.25), 32),
    "Estanteria": camara("EstanteriaVista", (4.6, -5.6, 1.5), (6.5, -5.2, .8), 30),
    "Cables": camara("CablesVista", (3.6, -4.6, 1.6), (6.2, -2.6, .3), 30),
}
os.makedirs(VISTAS, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "Sala0.blend"))
for n, c in vistas.items():
    if SOLO and n not in SOLO: continue
    sc.camera = c; sc.render.filepath = os.path.join(VISTAS, n + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", n, flush=True)
