# Mesa de trabajo de la Sala 0: osciloscopio, medidor de campo, generador, portátil, flexo y mesa.
# blender -b --factory-startup -P mesa.py -- [Vista ...] [muestras=64] [escala=100]
# Antes: descargar.py (modelos 4K) y mesa_texturas.py (serigrafías). Guarda Mesa.blend y Vistas/Mesa_*.png.
# Mismas coordenadas que sala0.py (la mesa mira a -X). Colección «Mesa»: lo que irá al juego; «Plató»: solo para renders.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
from mesa_datos import *
T = os.path.join(AQUI, "Mesa"); M4 = os.path.join(AQUI, "Fuentes", "mod4k"); TEX = os.path.join(AQUI, "Fuentes", "tex")
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = dict(a.split("=") for a in args if "=" in a); SOLO = [a for a in args if "=" not in a]
JUEGO = "juego" in opt      # malla ligera para Unity
random.seed(11); mm = .001; rad = math.radians
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
COL = {n: bpy.data.collections.new(n) for n in ("Mesa", "Plató")}
for c in COL.values(): sc.collection.children.link(c)

# ------------------------------------------------------------------ materiales
class G:
    """Atajo para montar grafos de nodos."""
    def __init__(s, nombre):
        s.m = bpy.data.materials.new(nombre); s.m.use_nodes = True; s.t = s.m.node_tree
        s.b = next(n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED")
    def n(s, tipo, ent=None, **p):
        x = s.t.nodes.new("ShaderNode" + tipo)
        for k, v in p.items(): setattr(x, k, v)
        for k, v in (ent or {}).items(): s.p(x.inputs[k], v)
        return x
    def p(s, ent, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, ent)
        else: ent.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and ent.type == "RGBA" else v
    def set(s, **k):
        for a, v in k.items(): s.p(s.b.inputs[a.replace("_", " ")], v)
        return s.m
    def mat(s, op, a, b=0.0): return s.n("Math", {0: a, 1: b}, operation=op, use_clamp=op in ("ADD", "MULTIPLY")).outputs[0]
    def mez(s, f, a, b, modo="MIX"): return s.n("Mix", {0: f, 6: a, 7: b}, data_type="RGBA", blend_type=modo).outputs[2]
    def ruido(s, esc, det=4, vec=None, a=.4, b=.6):
        v = vec or s.n("TexCoord").outputs["Object"]
        r = s.n("TexNoise", {"Vector": v, "Scale": esc, "Detail": det}).outputs[0]
        return s.n("MapRange", {0: r, 1: a, 2: b}).outputs[0]
    def img(s, ruta, dato=False, ext="REPEAT"):
        i = bpy.data.images.load(ruta, check_existing=True)
        if dato: i.colorspace_settings.name = "Non-Color"
        return s.n("TexImage", image=i, extension=ext).outputs["Color"]
    def polvo(s, color, rug, k=.5):
        """Polvo posado en las caras que miran hacia arriba."""
        z = s.n("SeparateXYZ", {0: s.n("NewGeometry").outputs["Normal"]}).outputs[2]
        arriba = s.n("MapRange", {0: z, 1: .55, 2: 1.0}).outputs[0]
        f = s.mat("MULTIPLY", s.mat("MULTIPLY", arriba, s.mat("ADD", s.ruido(9, 8, a=.35, b=.75), .25)), k)
        return s.mez(f, color, (.30, .27, .22)), s.n("Mix", {0: f, 2: rug, 3: .92}).outputs[0]

def pintura(nombre, color, rug=.42, grano=.00012, desgaste=1.0, metal=(.33, .32, .30), polvo=.4, martillo=False):
    """Chapa pintada: piel de naranja, grasa, amarilleo, aristas gastadas y polvo."""
    if JUEGO: desgaste *= .45
    g = G(nombre); oc = g.n("TexCoord").outputs["Object"]
    c = g.mez(g.ruido(4.5, 6, oc, .35, .7), color, tuple(v * k for v, k in zip(color, (.90, .85, .74))))
    ao = g.n("AmbientOcclusion", {"Distance": .02}, samples=8).outputs["AO"]
    c = g.mez(g.mat("MULTIPLY", g.mat("SUBTRACT", 1.0, ao), .75), c, tuple(v * .22 for v in color))
    est = g.n("Mapping", {"Vector": oc, "Scale": (3, 55, 160)}).outputs[0]
    ar = g.ruido(3.2, 2, est, .70, .72); c = g.mez(g.mat("MULTIPLY", ar, .4), c, tuple(min(1, v * 1.45 + .05) for v in color))
    rg = g.n("MapRange", {0: g.ruido(13, 7, oc, .3, .7), 3: rug - .09, 4: rug + .13}).outputs[0]
    ma = g.ruido(7, 9, g.n("Mapping", {"Vector": oc, "Location": (3.1, 1.7, 5.3)}).outputs[0], .54, .68)
    c = g.mez(g.mat("MULTIPLY", ma, .38), c, tuple(v * k for v, k in zip(color, (.52, .45, .34)))); rg = g.mat("ADD", rg, g.mat("MULTIPLY", ma, .16))
    # arista: diferencia entre la normal y la normal redondeada
    be = g.n("Bevel", {"Radius": .0055}, samples=8).outputs[0]; ge = g.n("NewGeometry").outputs["Normal"]
    d = g.n("VectorMath", {0: be, 1: ge}, operation="DOT_PRODUCT").outputs["Value"]
    ed = g.n("MapRange", {0: d, 1: .998, 2: .955}).outputs[0]
    w = g.mat("MULTIPLY", g.mat("MULTIPLY", ed, g.ruido(38, 9, oc, .47, .54)), desgaste)
    c, rg = g.polvo(c, rg, polvo); c = g.mez(w, c, metal)
    h = g.n("TexVoronoi" if martillo else "TexNoise", {"Vector": oc, "Scale": 330 if martillo else 750}).outputs[0]
    bump = g.n("Bump", {"Height": h, "Distance": grano, "Strength": .8 if martillo else .45})
    return g.set(Base_Color=c, Roughness=rg, Metallic=0.0 if JUEGO else g.mat("MULTIPLY", w, .9), Normal=bump.outputs[0])

def simple(nombre, color, rug=.4, metal=0.0, grano=0, polvo=0, var=.08, **k):
    g = G(nombre); r = g.n("MapRange", {0: g.ruido(60, 6, a=.3, b=.7), 3: rug - var, 4: rug + var}).outputs[0]; c = color
    if polvo: c, r = g.polvo(color, r, polvo)
    if grano: k["Normal"] = g.n("Bump", {"Height": g.n("TexNoise", {"Vector": g.n("TexCoord").outputs["Object"], "Scale": 1500.}).outputs[0], "Distance": grano, "Strength": .5}).outputs[0]
    return g.set(Base_Color=c, Roughness=r, Metallic=metal, **k)

def impreso(nombre, archivo, rug=.4, brillo=0, ext="EXTEND", **k):
    """Superficie con imagen (UV 0..1). brillo > 0: pantalla encendida tras un cristal."""
    g = G(nombre); c = g.img(os.path.join(T, archivo + ".png"), ext=ext)
    if brillo:
        hu = g.n("MapRange", {0: g.ruido(22, 8, a=.45, b=.8), 3: rug, 4: rug + .16}).outputs[0]
        return g.set(Base_Color=(.012, .016, .015), Emission_Color=c, Emission_Strength=brillo, Roughness=hu, **k)
    r = g.n("MapRange", {0: g.ruido(16, 7, a=.3, b=.7), 3: rug - .08, 4: rug + .12}).outputs[0]
    b = g.n("Bump", {"Height": g.n("TexNoise", {"Vector": g.n("TexCoord").outputs["Object"], "Scale": 900.}).outputs[0], "Distance": .00006, "Strength": .4}).outputs[0]
    return g.set(Base_Color=c, Roughness=r, Normal=b, **k)

M = dict(
    crema=pintura("CajaCrema", (.47, .43, .33)), gris=pintura("CajaMartillada", (.115, .135, .135), .36, .0004, 1.0, (.42, .41, .39), .5, True),
    tostada=pintura("CajaTostada", (.34, .30, .225)), marco=simple("MarcoPlastico", (.050, .050, .048), .46, 0, .00008, .35),
    marcocl=pintura("MarcoClaro", (.27, .255, .21), .45, desgaste=.35, metal=(.12, .11, .09)),
    negro=simple("PlasticoNegro", (.016, .016, .017), .38, 0, .00005, .22), goma=simple("Goma", (.02, .02, .02), .78, 0, .0001, .3),
    interior=simple("Interior", (.004, .004, .004), .9), aluminio=simple("AluminioTorneado", (.72, .71, .68), .27, 1.0),
    niquel=simple("Niquel", (.62, .59, .53), .24, 1.0, var=.1), laton=simple("Laton", (.72, .50, .22), .3, 1.0),
    blanco=simple("Puntero", (.75, .73, .66), .5), teflon=simple("Teflon", (.70, .68, .60), .45),
    tecla=simple("TeclaClara", (.40, .38, .32), .42, 0, .00005, .25), teclao=simple("TeclaOscura", (.12, .125, .13), .42, 0, .00005, .25),
    roja=simple("BornaRoja", (.42, .018, .012), .3), rojo_led=simple("LedRojo", (.3, .01, .01), .2, Emission_Color=(1, .05, .02), Emission_Strength=4.),
    verde_led=simple("LedVerde", (.02, .2, .05), .2, Emission_Color=(.12, 1, .25), Emission_Strength=5.), led_off=simple("LedApagado", (.09, .035, .012), .2),
    cable=simple("CableNegro", (.014, .014, .014), .5, polvo=.3), aguja=simple("Aguja", (.01, .01, .01), .5),
    p_osc=impreso("PanelOsciloscopio", "panel_osc", .44), p_med=impreso("PanelMedidor", "panel_med", .4), p_gen=impreso("PanelGenerador", "panel_gen", .42),
    crt=impreso("TuboOsciloscopio", "crt", .05, 2.6, Coat_Weight=.6, Coat_Roughness=.03), vfd=impreso("VisorGenerador", "vfd", .05, 3.0),
    esf_a=impreso("EsferaA", "esfera_a", .6), esf_b=impreso("EsferaB", "esfera_b", .6), et_cal=impreso("EtiquetaCal", "et_cal", .5),
    et_inv=impreso("EtiquetaInv", "et_inv", .35), et_cinta=impreso("CintaRotulada", "et_cinta", .3))
g = G("CristalFino"); M["cristal"] = g.set(Base_Color=(1., 1., 1.), Roughness=.04, Transmission_Weight=1.0, IOR=1.15)

# ------------------------------------------------------------------ geometría (en metros, frente hacia -Y)
def nuevo(nombre, bm, mat, bisel=0, seg=3, padre=None, col="Mesa", suave=True):
    if JUEGO: seg = min(seg, 2)
    me = bpy.data.meshes.new(nombre); bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nombre, me); COL[col].objects.link(o)
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = suave
    if bisel:
        b = o.modifiers.new("Bisel", "BEVEL"); b.width = bisel; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = rad(30); b.harden_normals = True
        o.modifiers.new("Normales", "WEIGHTED_NORMAL").keep_sharp = True
    elif suave: me.set_sharp_from_angle(angle=rad(32))
    if padre: o.parent = padre
    return o
def caja_bm(a, b, bm=None):
    bm = bm or bmesh.new(); r = bmesh.ops.create_cube(bm, size=1); v = r["verts"]
    for q in v: q.co = [a[i] + (q.co[i] + .5) * (b[i] - a[i]) for i in range(3)]
    return bm
def caja(n, a, b, mat, bisel=0, seg=3, padre=None, col="Mesa"): return nuevo(n, caja_bm(a, b), mat, bisel, seg, padre, col, bool(bisel))
def torno(perfil, n=48, estrias=0, prof=0, desde=0, hasta=0, bm=None, M0=Matrix()):
    """Revolución alrededor de Z; estrías en los anillos [desde, hasta)."""
    if JUEGO and n > 12: n = max(10, n // 2)
    bm = bm or bmesh.new(); an = []
    for k, (r, z) in enumerate(perfil):
        fila = []
        for i in range(n):
            a = 2 * math.pi * i / n; q = r
            if estrias and desde <= k < hasta: q -= prof * (.5 + .5 * math.cos(a * estrias)) ** 2
            fila.append(bm.verts.new(M0 @ Vector((q * math.cos(a), q * math.sin(a), z))))
        an.append(fila)
    for f0, f1 in zip(an, an[1:]):
        for i in range(n): bm.faces.new((f0[i], f0[(i + 1) % n], f1[(i + 1) % n], f1[i]))
    bm.faces.new(an[-1]); bm.faces.new(list(reversed(an[0]))); return bm
AL_FRENTE = Matrix.Rotation(rad(90), 4, "X")      # +Z local -> -Y (sale del panel)
def pieza(n, bm, mat, pos, padre, giro=0, M1=AL_FRENTE, bisel=0):
    o = nuevo(n, bm, mat, bisel, padre=padre); o.matrix_local = Matrix.Translation(pos) @ M1 @ Matrix.Rotation(rad(-giro), 4, "Z"); return o

def mando(n, pos, r, giro, padre, tapa="aluminio", cuerpo="negro"):
    h = r * .95 + 4 * mm; R = r * 1.22; e = max(14, int(r / mm * 1.7))
    pieza(n, torno([(R, .4 * mm), (R, 1.6 * mm), (R * .97, 2.3 * mm), (r * 1.04, 3 * mm), (r, 3.6 * mm), (r * .95, h - 1.2 * mm), (r * .90, h - .3 * mm), (r * .84, h), (r * .74, h), (r * .72, h - .7 * mm)], e * 6, e, .055 * r, 4, 7), M[cuerpo], pos, padre, giro)
    pieza(n + "_tapa", torno([(r * .715, h - .8 * mm), (r * .715, h - .45 * mm), (r * .66, h - .1 * mm), (r * .15, h - .25 * mm)], 48), M[tapa], pos, padre, giro)
    pieza(n + "_raya", caja_bm((-.55 * mm, r * .30, h - .3 * mm), (.55 * mm, r * .90, h + .12 * mm)), M["blanco"] if tapa != "aluminio" else M["negro"], pos, padre, giro)
    pieza(n + "_indice", caja_bm((-.5 * mm, r * 1.03, 2.2 * mm), (.5 * mm, R * 1.0, 2.75 * mm)), M["blanco"], pos, padre, giro)

def bnc(n, pos, padre):
    pieza(n + "_tuerca", torno([(7.4 * mm, 0), (7.4 * mm, 1.6 * mm), (6.9 * mm, 2.1 * mm), (5 * mm, 2.1 * mm)], 6), M["niquel"], pos, padre, 11)
    bm = torno([(6 * mm, .2 * mm), (6 * mm, 3.2 * mm), (4.8 * mm, 3.4 * mm), (4.8 * mm, 12 * mm), (4.5 * mm, 12.4 * mm), (4.0 * mm, 12.4 * mm), (3.9 * mm, 4 * mm)], 40)
    for s in (0, 180): torno([(1 * mm, 0), (1 * mm, 6 * mm), (.8 * mm, 6.2 * mm)], 14, bm=bm, M0=Matrix.Rotation(rad(s), 4, "Z") @ Matrix.Translation((0, 0, 8.5 * mm)) @ Matrix.Rotation(rad(90), 4, "Y"))
    pieza(n, bm, M["niquel"], pos, padre)
    pieza(n + "_aisl", torno([(3.6 * mm, 3.9 * mm), (3.6 * mm, 4.4 * mm), (2 * mm, 4.4 * mm), (2 * mm, 10 * mm), (1 * mm, 10 * mm), (.9 * mm, 6 * mm)], 28), M["teflon"], pos, padre)
def palanca(n, pos, padre, arriba=True):
    pieza(n + "_tuerca", torno([(5.6 * mm, 0), (5.6 * mm, 1.5 * mm), (5.1 * mm, 2 * mm), (3.4 * mm, 2 * mm)], 6), M["niquel"], pos, padre, 17)
    pieza(n + "_cuello", torno([(3.2 * mm, 0), (3.2 * mm, 4.6 * mm), (2.6 * mm, 5.2 * mm)], 28), M["niquel"], pos, padre)
    pieza(n, torno([(1.1 * mm, 3 * mm), (1.35 * mm, 8 * mm), (2.0 * mm, 14 * mm), (2.0 * mm, 15.2 * mm), (1.5 * mm, 16.2 * mm), (.6 * mm, 16.6 * mm)], 24), M["niquel"], pos, padre, M1=AL_FRENTE @ Matrix.Rotation(rad(-16 if arriba else 16), 4, "X"))
def tornillo(n, pos, padre, M1=AL_FRENTE, r=2.7):
    bm = torno([(r * mm, 0), (r * mm, .5 * mm), (r * .72 * mm, 1.15 * mm), (r * .2 * mm, 1.35 * mm)], 24); a = random.uniform(0, 90)
    pieza(n, bm, M["niquel"], pos, padre, a, M1)
    for q in (0, 90): pieza(n + "_ph%d" % q, caja_bm((-r * .58 * mm, -.32 * mm, .9 * mm), (r * .58 * mm, .32 * mm, 1.42 * mm)), M["interior"], pos, padre, a + q, M1)
def led(n, pos, padre, mat):
    pieza(n + "_aro", torno([(2.6 * mm, 0), (2.6 * mm, 1 * mm), (2.2 * mm, 1.4 * mm), (1.8 * mm, 1.4 * mm)], 28), M["niquel"], pos, padre)
    pieza(n, torno([(1.75 * mm, 0), (1.75 * mm, 1.7 * mm), (1.5 * mm, 2.5 * mm), (.9 * mm, 3.1 * mm), (.3 * mm, 3.3 * mm)], 20), M[mat], pos, padre)
def boton(n, pos, w, h, padre, mat="tecla", sale=3.2):
    x, y, z = pos; e = .7 * mm
    caja(n + "_foso", (x - w / 2 - e, y - .15 * mm, z - h / 2 - e), (x + w / 2 + e, y + .5 * mm, z + h / 2 + e), M["interior"], padre=padre)
    bm = caja_bm((x - w / 2, y - sale * mm, z - h / 2), (x + w / 2, y, z + h / 2))
    for v in bm.verts:
        if v.co.y < y - 1 * mm: v.co.x = x + (v.co.x - x) * .90; v.co.z = z + (v.co.z - z) * .88
    return nuevo(n, bm, M[mat], .7 * mm, 3, padre)
def plano_uv(n, x0, z0, x1, z1, y, mat, padre, comba=0, m=1):
    """Rectángulo mirando a -Y con UV 0..1; comba: abombado hacia fuera del cristal."""
    if JUEGO: m = (m + 1) // 2
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = {}
    for i in range(m + 1):
        for j in range(m + 1):
            u, v = i / m, j / m; V[i, j] = (bm.verts.new((x0 + (x1 - x0) * u, y - comba * (1 - ((2 * u - 1) ** 2 + (2 * v - 1) ** 2) / 2), z0 + (z1 - z0) * v)), u, v)
    for i in range(m):
        for j in range(m):
            q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]; f = bm.faces.new([a[0] for a in q])
            for l, a in zip(f.loops, q): l[uv].uv = a[1:]
    return nuevo(n, bm, mat, padre=padre)
def marco(n, x0, z0, x1, z1, y, ancho, sale, hondo, mat, padre):
    """Embocadura: aro que sobresale del panel y cae en bisel hacia dentro."""
    bm = bmesh.new(); an = []
    for d, yy in ((0, y), (.0, y - sale), (ancho * .55, y - sale), (ancho, y + hondo)):
        r = min(4 * mm + d * .2, 8 * mm); X0, Z0, X1, Z1 = x0 - ancho + d, z0 - ancho + d, x1 + ancho - d, z1 + ancho - d; fila = []
        for cx, cz, a0 in ((X1 - r, Z1 - r, 0), (X0 + r, Z1 - r, 90), (X0 + r, Z0 + r, 180), (X1 - r, Z0 + r, 270)):
            for k in range(7): a = rad(a0 + 15 * k); fila.append(bm.verts.new((cx + r * math.cos(a), yy, cz + r * math.sin(a))))
        an.append(fila)
    N = len(an[0])
    for f0, f1 in zip(an, an[1:]):
        for i in range(N): bm.faces.new((f0[i], f1[i], f1[(i + 1) % N], f0[(i + 1) % N]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = nuevo(n, bm, mat, .5 * mm, 2, padre); return o
def placa(n, x0, z0, x1, z1, y0, y1, huecos, mat, padre, bisel=0):
    """Placa maciza con ventanas rectangulares, en cuadrícula de quads (sin booleanos)."""
    xs = sorted({x0, x1, *(h[0] for h in huecos), *(h[2] for h in huecos)}); zs = sorted({z0, z1, *(h[1] for h in huecos), *(h[3] for h in huecos)})
    lleno = lambda i, k: 0 <= i < len(xs) - 1 and 0 <= k < len(zs) - 1 and not any(h[0] <= (xs[i] + xs[i + 1]) / 2 <= h[2] and h[1] <= (zs[k] + zs[k + 1]) / 2 <= h[3] for h in huecos)
    bm = bmesh.new(); V = {}
    def v(i, k, y):
        if (i, k, y) not in V: V[i, k, y] = bm.verts.new((xs[i], y, zs[k]))
        return V[i, k, y]
    for i in range(len(xs) - 1):
        for k in range(len(zs) - 1):
            if not lleno(i, k): continue
            q = [(i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)]
            bm.faces.new([v(*c, y0) for c in q]); bm.faces.new([v(*c, y1) for c in reversed(q)])
            for (a, b), (di, dk) in zip(zip(q, q[1:] + q[:1]), ((0, -1), (1, 0), (0, 1), (-1, 0))):
                if not lleno(i + di, k + dk): bm.faces.new([v(*b, y0), v(*a, y0), v(*a, y1), v(*b, y1)])
    return nuevo(n, bm, M[mat], bisel, 4, padre, suave=bool(bisel))
def rejillas(o, ranuras, hondo):
    """Hunde ranuras (eje, signo, mínimos, máximos) en las caras planas de una caja ya biselada."""
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); bm.from_object(o, dg); o.modifiers.clear()
    for eje, sg in {(e, g) for e, g, _, _ in ranuras}:
        rs = [q for q in ranuras if q[:2] == (eje, sg)]; plana = lambda f: f.normal[eje] * sg > .999
        for k in (i for i in range(3) if i != eje):
            for c in sorted({round(q[m][k], 6) for q in rs for m in (2, 3)}):
                no = Vector((0, 0, 0)); no[k] = 1; co = no * c; bm.normal_update(); fs = [f for f in bm.faces if plana(f)]
                bmesh.ops.bisect_plane(bm, geom=list({x for f in fs for x in (*f.verts, *f.edges)}) + fs, plane_co=co, plane_no=no, dist=1e-7)
        bm.normal_update()
        def dentro(f):
            c = f.calc_center_median(); return any(all(q[2][k] < c[k] < q[3][k] for k in range(3) if k != eje) for q in rs)
        sel = [f for f in bm.faces if plana(f) and dentro(f)]; ex = bmesh.ops.extrude_face_region(bm, geom=sel)["geom"]
        bmesh.ops.delete(bm, geom=[f for f in sel if f.is_valid], context="FACES_ONLY"); d = Vector((0, 0, 0)); d[eje] = -sg * hondo
        bmesh.ops.translate(bm, vec=d, verts=[x for x in ex if isinstance(x, bmesh.types.BMVert)])
        for x in ex:
            if isinstance(x, bmesh.types.BMVert):
                for f in x.link_faces: f.material_index = 1
    me = o.data; bm.to_mesh(me); bm.free()
    if len(me.materials) < 2: me.materials.append(M["interior"])
    for a in [a.name for a in me.attributes if "normal" in a.name or a.name == "sharp_edge"]: me.attributes.remove(me.attributes[a])
    for p in me.polygons: p.use_smooth = max(abs(c) for c in p.normal) < .9995   # planas: lisas de verdad; solo se suaviza el bisel

def aparato(nombre, D, prof, m_caja, m_marco, m_panel, ventanas, pie=11, rejilla_sup=True):
    """Caja de chapa envolvente, marco frontal, panel serigrafiado hundido, rejillas, tornillos y patas. Origen: base, centro, frente en y=0."""
    raiz = bpy.data.objects.new(nombre, None); COL["Mesa"].objects.link(raiz); raiz.empty_display_size = .05
    w, h, b = D["w"] * mm, D["h"] * mm, 7 * mm; X = w / 2 + b; z0 = pie * mm; Z = z0 + h + 2 * b; N = nombre + "_"
    c = nuevo(N + "Caja", caja_bm((-X + 1.2 * mm, 12.6 * mm, z0 + 1.2 * mm), (X - 1.2 * mm, prof, Z - 1.2 * mm)), M[m_caja], 2.6 * mm, 4, raiz)
    ran = []; n = int((prof - .13) / (9 * mm))
    for g in (-1, 1):
        for i in range(n):
            y = .075 + i * 9 * mm
            for k in range(2 if h > .1 else 1):
                za, zb = (z0 + .030, Z - .030) if h <= .1 else ((z0 + .034, z0 + .034 + (h - .07) * .45) if k == 0 else (Z - .034 - (h - .07) * .45, Z - .034))
                ran.append((0, g, (0, y, za), (0, y + 3.4 * mm, zb)))
    if rejilla_sup:
        for k in range(3):
            for i in range(int(w * .68 / (10 * mm))):
                x = -w * .34 + i * 10 * mm; y = prof - .165 + k * .046; ran.append((2, 1, (x, y, 0), (x + 3.6 * mm, y + .038, 0)))
    rejillas(c, ran, 6 * mm)
    placa(N + "Marco", -X, z0, X, Z, 0, 13 * mm, [(-w / 2, z0 + b, w / 2, Z - b)], m_marco, raiz, 2.2 * mm)
    P = lambda x, z, y=4: Vector((-w / 2 + x * mm, y * mm, z0 + b + z * mm)); p0, p1 = P(0, 0), P(D["w"], D["h"], 7)
    hu = [(P(a, c0).x, P(a, c0).z, P(d, e).x, P(d, e).z) for a, c0, d, e in ((q[0] - 1.5, q[1] - 1.5, q[2] + 1.5, q[3] + 1.5) for q in ventanas)]
    pa = placa(N + "Panel", p0.x, p0.z, p1.x, p1.z, p0.y, p1.y, hu, m_panel, raiz)
    bm = bmesh.new(); bm.from_mesh(pa.data); uv = bm.loops.layers.uv.new("UVMap")
    for fa in bm.faces:
        for l in fa.loops: l[uv].uv = ((l.vert.co.x - p0.x) / w, (l.vert.co.z - p0.z) / h)
    bm.to_mesh(pa.data); bm.free()
    for x in (4.5, D["w"] - 4.5):
        for z in (4.5, D["h"] - 4.5): tornillo(N + "Torn%d_%d" % (x, z), P(x, z), raiz, r=2.3)
    for s in (-1, 1):
        for y in (.035, prof - .03):
            for z in (z0 + .017, Z - .017): tornillo(N + "TornL%d_%d_%d" % (s, y * 1000, z * 1000), Vector((s * (X - 1.2 * mm), y, z)), raiz, Matrix.Rotation(rad(90 * s), 4, "Y"), 3.1)
        for y in (.035, prof - .035): nuevo(N + "Pata%d_%d" % (s, y * 1000), torno([(8 * mm, 0), (9 * mm, 1.5 * mm), (10.5 * mm, z0 + 1.6 * mm)], 32, M0=Matrix.Translation((s * (X - .03), y, 0))), M["goma"], padre=raiz)
    # panel trasero: placa, ventilador simulado por rejilla y toma de red
    caja(N + "Trasera", (-X + .02, prof - .5 * mm, z0 + .012), (X - .02, prof + 1.5 * mm, Z - .012), M["marco"], .6 * mm, padre=raiz)
    caja(N + "Toma", (-X + .04, prof, z0 + .022), (-X + .072, prof + .012, z0 + .046), M["negro"], 1.2 * mm, padre=raiz)
    raiz["z"] = Z; raiz["x"] = X; raiz["prof"] = prof; return raiz, P

def comunes(n, D, P, raiz, tapa="aluminio"):
    for i, (x, z, r, a, t) in enumerate(D.get("grandes", [])): mando(n + "_MandoG%d" % i, P(x, z), r * mm, a, raiz, tapa)
    for i, (x, z, r, a, t) in enumerate(D.get("peq", [])): mando(n + "_MandoP%d" % i, P(x, z), r * mm, a, raiz, tapa)
    for i, q in enumerate(D.get("bnc", [])): bnc(n + "_BNC%d" % i, P(q[0], q[1]), raiz)
    for i, q in enumerate(D.get("toggles", [])): palanca(n + "_Palanca%d" % i, P(q[0], q[1]), raiz, i != 1)

# --- Osciloscopio
osc, P = aparato("Osciloscopio", OSC, .43, "crema", "marcocl", "p_osc", [OSC["crt"]]); comunes("Osc", OSC, P, osc)
x0, z0, x1, z1 = OSC["crt"]; a, b = P(x0, z0), P(x1, z1)
marco("Osc_Embocadura", a.x, a.z, b.x, b.z, a.y, 7 * mm, 5 * mm, 5 * mm, M["marco"], osc)
plano_uv("Osc_Tubo", a.x - 1 * mm, a.z - 1 * mm, b.x + 1 * mm, b.z + 1 * mm, a.y + 5.5 * mm, M["crt"], osc, 2.6 * mm, 24)
boton("Osc_Red", P(*OSC["boton"]), 13 * mm, 9 * mm, osc, "teclao", 5); led("Osc_Led", P(*OSC["led"]), osc, "verde_led")
# asa abatible: dos brazos con pivote y travesaño de agarre por detrás
X, Zc = osc["x"], .5 * (osc["z"] + 11 * mm)
cu = bpy.data.curves.new("Osc_Asa", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 5.2 * mm; cu.bevel_resolution = 6; sp = cu.splines.new("POLY")
pts = []; A0, B0 = Vector((X + 9 * mm, .17, Zc)), Vector((X + 9 * mm, .475, Zc + .055)); r = .03; dd = (B0 - A0).normalized()
pts.append(A0); 
for k in range(9): t = rad(90 * k / 8); pts.append(B0 - dd * r + dd * r * math.sin(t) + Vector((-r + r * math.cos(t), 0, 0)))
pts += [Vector((-p.x, p.y, p.z)) for p in reversed(pts)]; sp.points.add(len(pts) - 1)
for q, p in zip(sp.points, pts): q.co = (*p, 1)
asa = bpy.data.objects.new("Osc_Asa", cu); cu.materials.append(M["marco"]); COL["Mesa"].objects.link(asa); asa.parent = osc
for s in (-1, 1): pieza("Osc_Pivote%d" % s, torno([(15 * mm, -1 * mm), (15 * mm, 10 * mm), (14 * mm, 13 * mm), (11 * mm, 14.5 * mm), (4 * mm, 14.5 * mm)], 48), M["marco"], Vector((s * (X - 1.5 * mm), .17, Zc)), osc, M1=Matrix.Rotation(rad(90 * s), 4, "Y"))
def pegatina(n, x0, z0, x1, z1, y, mat, padre, giro=0): 
    o = plano_uv(n, -(x1 - x0) / 2, -(z1 - z0) / 2, (x1 - x0) / 2, (z1 - z0) / 2, 0, M[mat], padre); return o
o = pegatina("Osc_Cal", 0, 0, .05, .03, 0, "et_cal", osc); o.matrix_local = Matrix.Translation((-X + 1.2 * mm - .15 * mm, .062, osc["z"] - .040)) @ Matrix.Rotation(rad(-90), 4, "Z") @ Matrix.Rotation(rad(3), 4, "Y")
o.location = (-.085, .06, osc["z"] - 1.2 * mm + .15 * mm); o.rotation_euler = (rad(-90), 0, rad(4))

# --- Medidor de campo de dos agujas
med, P = aparato("Medidor", MED, .36, "gris", "marco", "p_med", MED["medidores"], rejilla_sup=False); comunes("Med", MED, P, med)
for i, ((x0, z0, x1, z1), ang) in enumerate(zip(MED["medidores"], (-3, 9))):
    a, b = P(x0, z0), P(x1, z1); plano_uv("Med_Esfera%d" % i, a.x, a.z, b.x, b.z, a.y + 7 * mm, M["esf_" + "ab"[i]], med)
    marco("Med_Embocadura%d" % i, a.x, a.z, b.x, b.z, a.y, 4.5 * mm, 5 * mm, 7 * mm, M["negro"], med)
    k = (x1 - x0) / 1120 * mm; cx, cz = (a.x + b.x) / 2, a.z - 40 * k   # mismo pivote que la esfera dibujada
    bm = caja_bm((-.35 * mm, -.15 * mm, 150 * k), (.35 * mm, .15 * mm, 640 * k))
    for v in bm.verts:
        if v.co.z > 500 * k: v.co.x *= .35
    ag = nuevo("Med_Aguja%d" % i, bm, M["aguja"], padre=med, suave=False); ag.location = (cx, a.y + 4.6 * mm, cz); ag.rotation_euler.y = rad(ang)
    nuevo("Med_Cubo%d" % i, torno([(17 * mm, 0), (17 * mm, 2.4 * mm), (15.6 * mm, 3 * mm)], 64, M0=Matrix.Translation((cx, a.y + 6.8 * mm, a.z + 1 * mm)) @ AL_FRENTE), M["negro"], padre=med)
    caja("Med_Cristal%d" % i, (a.x - 1 * mm, a.y - .6 * mm, a.z - 1 * mm), (b.x + 1 * mm, a.y + .4 * mm, b.z + 1 * mm), M["cristal"], padre=med)
    pieza("Med_Cero%d" % i, torno([(2.6 * mm, 0), (2.6 * mm, 1.2 * mm), (2.1 * mm, 1.7 * mm)], 24), M["negro"], Vector((cx, a.y - .6 * mm, a.z + 7 * mm)), med)
for i, (x, z, k) in enumerate(MED["leds"]): led("Med_Led%d" % i, P(x, z), med, ("led_off", "rojo_led", "verde_led")[k])
for i, (x, z, k) in enumerate(MED["bornas"]):
    pieza("Med_BornaB%d" % i, torno([(6.6 * mm, 0), (6.6 * mm, 2 * mm), (5.8 * mm, 2.6 * mm)], 36), M["negro"], P(x, z), med)
    pieza("Med_Borna%d" % i, torno([(5.6 * mm, 2.4 * mm), (5.8 * mm, 3.4 * mm), (5.8 * mm, 10.5 * mm), (5.2 * mm, 11.4 * mm), (2.4 * mm, 11.4 * mm), (2.3 * mm, 6 * mm)], 72, 12, .7 * mm, 1, 4), M["negro" if k else "roja"], P(x, z), med)
# --- Generador / frecuencímetro
gen, P = aparato("Generador", GEN, .33, "tostada", "marco", "p_gen", [GEN["vfd"]]); comunes("Gen", GEN, P, gen)
x0, z0, x1, z1 = GEN["vfd"]; a, b = P(x0, z0), P(x1, z1)
marco("Gen_Embocadura", a.x, a.z, b.x, b.z, a.y, 3.5 * mm, 2.4 * mm, 3 * mm, M["negro"], gen); plano_uv("Gen_Visor", a.x, a.z, b.x, b.z, a.y + 3.2 * mm, M["vfd"], gen)
for i, (x, z) in enumerate(GEN["funciones"]): boton("Gen_F%d" % i, P(x, z), 17 * mm, 7 * mm, gen, "teclao" if i else "tecla", 3.6 if i else 2.0)
fuente = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf")
for (x, z), t in zip(GEN["teclas"], GEN["letras"]):
    boton("Gen_T" + t, P(x, z), 14 * mm, 12 * mm, gen, "tecla" if t not in "↑↓·" else "teclao")
    if t in "↑↓": t = {"↑": "+", "↓": "–"}[t]
    c = bpy.data.curves.new("Gen_Letra" + t, "FONT"); c.body = t; c.font = fuente; c.size = 7 * mm; c.align_x = "CENTER"; c.align_y = "CENTER"
    c.materials.append(M["negro"] if t.isdigit() else M["blanco"]); q = bpy.data.objects.new(c.name, c); COL["Mesa"].objects.link(q); q.parent = gen
    q.location = P(x, z) - Vector((0, 3.27 * mm, 0)); q.rotation_euler.x = rad(90)
boton("Gen_Red", P(*GEN["boton"]), 11 * mm, 8 * mm, gen, "teclao", 5)
o = pegatina("Gen_Inv", 0, 0, .054, .018, 0, "et_inv", gen); o.location = (.135, .035, gen["z"] - 1.05 * mm); o.rotation_euler = (rad(-90), 0, rad(-2))
o = pegatina("Med_Cinta", 0, 0, .075, .0108, 0, "et_cinta", med); o.location = (.075, -.12 * mm, med["z"] - 3.6 * mm); o.rotation_euler = (0, rad(.5), 0); o.scale = (.8, 1, .55)

# ------------------------------------------------------------------ mesa, portátil y flexo (Poly Haven, CC0, 4K)
def importar(n, pos, rot, esc=1.0):
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(M4, n, n + "_4k.gltf")); nv = [o for o in bpy.data.objects if o not in antes]
    raiz = bpy.data.objects.new(n, None); COL["Mesa"].objects.link(raiz)
    for o in nv:
        for c in list(o.users_collection): c.objects.unlink(o)
        COL["Mesa"].objects.link(o)
        if o.parent is None: o.parent = raiz
    raiz.location = pos; raiz.rotation_euler.z = rad(rot); raiz.scale = (esc,) * 3; return raiz, nv
TAB = .7885
importar("metal_office_desk", (5.55, -2.6, 0), -90)
lap, nv = importar("classic_laptop", (5.42, -2.70, TAB), -84, .54)
scr = next(o for o in nv if o.name.startswith("classic_laptop_screen"))
scr.matrix_local = scr.matrix_local @ Matrix.Rotation(rad(-14), 4, "X")
for s in scr.material_slots:
    if "screen" in s.material.name: s.material = M["lcd"] = impreso("PantallaPortatil", "portatil", .30, 1.5, "REPEAT")
flex, nv = importar("desk_lamp_arm_01", (6.032, -2.33, TAB), 90)
for ob, x, y, z, rz in ((osc, 5.21, -3.24, TAB, -84), (med, 5.225, -1.935, TAB, -91.5), (gen, 5.235, -1.94, TAB + med["z"] - 1.2 * mm, -88.5)):
    ob.location = (x, y, z); ob.rotation_euler.z = rad(rz)
bpy.context.view_layer.update()

# --- Cables: red por detrás y un coaxial del generador al canal 1
def cable(n, pts, r, mat="cable", col="Mesa"):
    c = bpy.data.curves.new(n, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 5; c.resolution_u = 24; s = c.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for b, p in zip(s.bezier_points, pts): b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"
    bpy.context.view_layer.update()
    for b in s.bezier_points:      # lo apoyado en la mesa o el suelo no se hunde
        if abs(b.co.z - TAB - r) < .002 or b.co.z < .006:
            a, d = b.handle_left.copy(), b.handle_right.copy(); b.handle_left_type = b.handle_right_type = "FREE"; a.z = d.z = b.co.z; b.handle_left, b.handle_right = a, d
    o = bpy.data.objects.new(n, c); c.materials.append(M[mat]); COL[col].objects.link(o); return o
def macho(n, ap, i):
    """Conector BNC macho enchufado; devuelve la punta del cable."""
    h = bpy.data.objects[n + "_BNC%d" % i]
    for k, (bm, mt) in enumerate(((torno([(7 * mm, 4.5 * mm), (7.3 * mm, 5 * mm), (7.3 * mm, 15 * mm), (6.6 * mm, 16 * mm), (5 * mm, 16.4 * mm), (5 * mm, 22 * mm), (4.2 * mm, 22.6 * mm)], 72, 18, .5 * mm, 1, 4), "niquel"), (torno([(4.3 * mm, 22 * mm), (4.3 * mm, 32 * mm), (3.2 * mm, 40 * mm), (2.7 * mm, 41 * mm)], 32), "goma"))):
        o = nuevo("%s_Macho%d_%d" % (n, i, k), bm, M[mt], padre=ap); o.matrix_local = h.matrix_local
    return h.matrix_world @ Vector((0, 0, .040)), h.matrix_world @ Vector((0, 0, .075))
p0, p1 = macho("Gen", gen, 0); q0, q1 = macho("Osc", osc, 0)
r = 2.6 * mm; zt = TAB + r
cable("Coaxial", [p0, p1 + Vector((-.012, -.004, -.022)), Vector((5.158, -2.20, TAB + .045)), Vector((5.175, -2.30, zt)), Vector((5.165, -2.55, zt)), Vector((5.185, -2.86, zt)), q1 + Vector((-.005, .02, -.016)), q0], r)
for k, (ob, y1) in enumerate(((osc, -3.12), (med, -1.80), (gen, -1.76))):
    t = bpy.data.objects[ob.name + "_Toma"]; loc = Vector((-ob["x"] + .056, ob["prof"] + .012, 11 * mm + .034)); w = ob.matrix_world @ loc; ex = ob.matrix_world.to_3x3() @ Vector((0, 1, 0))
    caja(ob.name + "_Clavija", loc + Vector((-.011, 0, -.008)), loc + Vector((.011, .024, .008)), M["goma"], 2 * mm, padre=ob)
    a = w + ex * .024
    cable("CableRed%d" % k, [a, a + ex * .05 + Vector((0, 0, -.012)), Vector((6.06, y1, TAB + .012)), Vector((6.085, y1 - .02, .55)), Vector((6.10, y1 - .05, .16)), Vector((6.17, (y1 * 2 - 2.6) / 3, .004)), Vector((6.38, -2.6 + k * .06, .004)), Vector((6.66, -2.6 + k * .05, .004)), Vector((6.70, -2.6 + k * .05, .06))], 3.4 * mm)

# ------------------------------------------------------------------ plató con los materiales de la sala
def pared(nombre, carpeta, esc, tinte, co, uvs, nor=1.0):
    g = G(nombre); mp = g.n("Mapping", {"Vector": g.n("TexCoord").outputs["UV"], "Scale": (esc,) * 3}).outputs[0]
    def im(suf, dato=False):
        n = g.n("TexImage", {"Vector": mp}, image=bpy.data.images.load(os.path.join(TEX, carpeta, carpeta + "_" + suf + "_2k.jpg")))
        if dato: n.image.colorspace_settings.name = "Non-Color"
        return n.outputs[0]
    g.set(Base_Color=g.mez(1.0, im("diff"), tinte, "MULTIPLY"), Roughness=im("rough", True), Normal=g.n("NormalMap", {"Color": im("nor_gl", True), "Strength": nor}).outputs[0])
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); f = bm.faces.new([bm.verts.new(c) for c in co])
    for l, u in zip(f.loops, uvs): l[uv].uv = u
    nuevo(nombre, bm, g.m, col="Plató")
pared("P_Suelo", "concrete_floor_damaged_01", .32, (.62, .66, .70), [(0, -8, 0), (7, -8, 0), (7, 0, 0), (0, 0, 0)], [(0, -8), (7, -8), (7, 0), (0, 0)], 1.2)
pared("P_Ladrillo", "brick_wall_09", .45, (.42, .43, .46), [(7, 0, 0), (7, -8, 0), (7, -8, 5), (7, 0, 5)], [(0, 0), (-8, 0), (-8, 5), (0, 5)])
pared("P_Panel", "concrete_wall_006", .55, (.60, .63, .65), [(0, -.3, 0), (7, -.3, 0), (7, -.3, 5), (0, -.3, 5)], [(0, 0), (7, 0), (7, 5), (0, 5)], .2)
def luz(n, tipo, pos, e, color, mira=None, col="Plató", **k):
    l = bpy.data.lights.new(n, tipo); l.energy = e; l.color = color
    for a, v in k.items(): setattr(l, a, v)
    o = bpy.data.objects.new(n, l); COL[col].objects.link(o); o.location = pos
    if mira is not None: o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return o
luz("Colgante", "POINT", (2.6, -4.6, 4.42), 520, (1, .78, .54), shadow_soft_size=.14)
luz("Relleno", "AREA", (1.0, -1.2, 3.4), 60, (.62, .76, 1), (5.5, -2.6, .8), size=2.6)
luz("Contra", "AREA", (6.6, -5.6, 2.9), 60, (1, .84, .66), (5.5, -2.6, .9), size=1.0)
bo = next(o for o in flex.children if o.type == "MESH"); bv = [bo.matrix_world @ bo.data.vertices[i].co for p in bo.data.polygons if "light" in bo.material_slots[p.material_index].material.name for i in p.vertices]
cen = sum(bv, Vector()) / len(bv); eje = bo.matrix_world.to_3x3() @ Vector((0, .36, -1)); luz("Bombilla", "SPOT", cen + eje.normalized() * .035, 75, (1, .74, .44), cen + eje, "Mesa", spot_size=rad(118), spot_blend=.5, shadow_soft_size=.025)
for s in bo.material_slots:
    if "light" in s.material.name: next(n for n in s.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 14
sc.world = bpy.data.worlds.new("Mundo"); sc.world.use_nodes = True; next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.010, .012, .016, 1)

if JUEGO:
    for c in bpy.data.curves:
        if c.bevel_depth: c.bevel_resolution = 2; c.resolution_u = 9
        else: c.resolution_u = 2
    sc["bombilla"] = list(cen + eje.normalized() * .035); sc["eje"] = list(eje.normalized())
# ------------------------------------------------------------------ render
sc.render.engine = "CYCLES"; pref = bpy.context.preferences.addons["cycles"].preferences
for tipo in ("OPTIX", "CUDA"):
    try:
        pref.compute_device_type = tipo; pref.refresh_devices()
        if any(d.type == tipo for d in pref.devices): break
    except TypeError: pass
for d in pref.devices: d.use = d.type != "CPU"
cy = sc.cycles; cy.device = "GPU"; cy.samples = int(opt.get("muestras", 64)); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.max_bounces = 7
sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 1200; sc.render.resolution_percentage = int(opt.get("escala", 100))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt.get("exp", .35))
VISTAS = {  # posición, objetivo, focal, diafragma
    "Trasera": ((6.80, -3.75, 1.45), (5.95, -2.35, .78), 26, 11),
    "General": ((3.35, -4.35, 1.62), (5.52, -2.58, .84), 38, 11), "Frontal": ((3.3, -2.62, 1.36), (5.5, -2.58, .92), 42, 11),
    "Osciloscopio": ((4.50, -3.42, 1.12), (5.28, -3.215, .885), 48, 9), "Aparatos": ((4.42, -2.20, 1.14), (5.27, -1.95, .925), 46, 9),
    "Portatil": ((4.72, -2.90, 1.24), (5.50, -2.69, .90), 42, 8), "Lateral": ((4.55, -4.55, 1.42), (5.42, -3.1, .88), 42, 9), "Detalle": ((4.93, -3.36, 1.00), (5.215, -3.29, .885), 60, 9)}
for n, (p, m, f, d) in VISTAS.items():
    c = bpy.data.cameras.new(n); c.lens = f; c.clip_start = .02; c.dof.use_dof = True; c.dof.aperture_fstop = d; c.dof.focus_distance = (Vector(m) - Vector(p)).length
    o = bpy.data.objects.new("Cam_" + n, c); COL["Plató"].objects.link(o); o.location = p; o.rotation_euler = (Vector(m) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
sc.camera = bpy.data.objects["Cam_General"]
if "guardar" in opt: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "Mesa_juego.blend" if JUEGO else "Mesa.blend"), compress=True)
dg = bpy.context.evaluated_depsgraph_get(); tr = {}
for o in COL["Mesa"].objects:
    if o.type in {"MESH", "CURVE", "FONT"}:
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); r = o
        while r.parent: r = r.parent
        tr[r.name] = tr.get(r.name, 0) + len(me.loop_triangles); e.to_mesh_clear()
print("TRIANGULOS", tr)
OUT = opt.get("salida", os.path.join(AQUI, "Vistas"))
for n in VISTAS:
    if SOLO and n not in SOLO: continue
    sc.camera = bpy.data.objects["Cam_" + n]; sc.render.filepath = os.path.join(OUT, "Mesa_" + n + ".png"); bpy.ops.render.render(write_still=True); print("RENDER", n, flush=True)
