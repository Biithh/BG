"""Los científicos de la Sala 0: el cuerpo del personaje del juego, sin mochila, con bata y en varias posturas.

Lo usa modelar_arreglos.py dentro de Blender. Coordenadas del cuerpo: x derecha, y arriba, z delante (metros).
La cabeza sale aparte, con el giro en la base del cuello, para que el juego pueda hacer que siga al jugador.
"""
import struct
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

DATOS = Path(__file__).resolve().parents[1] / 'Content/Datos/Hombre.bytes'
PADRE = [-1, 0, 1, 2, 3, 0, 5, 6, 7, 0, 9, 10, 11, 12, 13, 14, 11, 16, 17, 17, 11, 20, 21, 22]
CUELLO = Vector((0, 1.47, .035))


def leer():
    d = DATOS.read_bytes()
    base = np.frombuffer(d, '<f4', 72).reshape(24, 3)
    n, nt = struct.unpack_from('<2i', d, 288)
    tipo = np.dtype([('v', '<f4', 3), ('n', '<f4', 3), ('uv', '<f4', 2), ('h', 'u1', 4), ('w', '<f4', 4)])
    v = np.frombuffer(d, tipo, n, 296)
    return base.astype(float), v, np.frombuffer(d, '<i4', nt, 296 + n * tipo.itemsize).reshape(-1, 3)


def color_piel():
    """La foto del cuerpo, sacada del propio recurso de Unreal (guarda el JPEG original)."""
    d = (DATOS.parents[1] / 'BG/Piel/Color.uasset').read_bytes()
    ruta = Path(bpy.app.tempdir) / 'Color.jpg'
    ruta.write_bytes(d[d.index(b'\xff\xd8\xff', 16000):])
    im = bpy.data.images.load(str(ruta))
    n = im.size[0]
    a = np.empty(n * n * 4, np.float32)
    im.pixels.foreach_get(a)
    return im, a.reshape(n, n, 4)[..., :3]


def tenir(foto, tono, fuerza=1.0):
    """Otra persona: el mismo retrato con el pelo de otro color (solo cambia lo pelirrojo muy saturado)."""
    a = foto[::2, ::2].copy()
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    naranja = (a[..., 1] - a[..., 2]) / np.maximum(mx - mn, 1e-4)        # la piel tira a rosa; el pelo, a naranja
    k = np.clip((sat - .56) / .14, 0, 1) * np.clip((naranja - .22) / .12, 0, 1)
    k = (k * fuerza)[..., None]
    gris = (a @ np.array([.4, .45, .15], np.float32))[..., None]
    return a * (1 - k) + np.clip(gris * np.array(tono, np.float32), 0, 1) * k


def B(p):
    """Del juego a Blender."""
    p = np.asarray(p, float)
    return p[..., [0, 2, 1]]


def malla(nombre, v, caras, mat, uv=None, suave=True):
    """`v` y `caras` en los ejes del juego, con las caras ya al derecho para Blender."""
    m = bpy.data.meshes.new(nombre)
    m.from_pydata(B(v).tolist(), [], [list(map(int, c)) for c in caras])
    o = bpy.data.objects.new(nombre, m)
    bpy.context.collection.objects.link(o)
    m.materials.append(mat)
    if uv is not None:
        capa = m.uv_layers.new(name='UVMap')
        i = np.empty(len(m.loops), np.int32)
        m.loops.foreach_get('vertex_index', i)
        capa.data.foreach_set('uv', np.asarray(uv, np.float32)[i].ravel())
    if suave:
        m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    m.update()
    return o


def aplicar(o):
    g = bpy.context.evaluated_depsgraph_get()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(g))
    o.modifiers.clear()
    o.data = m
    return o


def giro(de, a):
    return Vector(de).rotation_difference(Vector(a))


def posar(base, destinos, giros_extra=None):
    """Matrices de cada hueso. `destinos`: hueso -> dirección que debe tener hacia su hijo (ejes del juego)."""
    hijo = {13: 14, 14: 15, 21: 22, 22: 23, 1: 2, 2: 3, 5: 6, 6: 7}
    q = [None] * 24
    p = [None] * 24
    for i in range(24):
        a = PADRE[i]
        if a < 0:
            q[i], p[i] = Quaternion(), Vector(base[i])
            continue
        p[i] = p[a] + q[a] @ Vector(base[i] - base[a])
        q[i] = q[a].copy()
        if i in destinos:
            if i in hijo:
                de = Vector(base[hijo[i]] - base[i])
            else:                                    # la mano, a lo largo del antebrazo en reposo
                de = Vector(base[i] - base[a])
            q[i] = giro(de, destinos[i])
        if giros_extra and i in giros_extra:
            eje, grados = giros_extra[i]
            q[i] = Quaternion(Vector(eje).normalized(), np.radians(grados)) @ q[i]
    return [(Matrix.Translation(p[i]) @ q[i].to_matrix().to_4x4() @ Matrix.Translation(-Vector(base[i]))) for i in range(24)]


def deformar(v, h, w, m):
    m = np.array([np.array(x) for x in m])
    v4 = np.c_[v, np.ones(len(v))]
    return np.einsum('nk,nkij,nj->ni', w / w.sum(1, keepdims=True), m[h], v4)[:, :3]


class Bata:
    """La bata en reposo, con los pesos copiados del cuerpo; se deforma con cada postura."""
    def __init__(self, base, V, T):
        v = V['v'].astype(float).copy()
        h, w = V['h'].astype(int), V['w'].astype(float)
        jefe = h[np.arange(len(h)), w.argmax(1)]
        torso = np.isin(jefe, (0, 9, 10, 11, 12, 20, 16))
        brazo = np.isin(jefe, (13, 14, 21, 22))
        r = np.hypot(v[:, 0], v[:, 2] - .04)
        # Fuera la mochila y la capucha: lo que sobresale por detrás o por encima de los hombros se aplana.
        atras = np.interp(v[:, 1], [.9, 1.1, 1.35, 1.5], [-.105, -.09, -.115, -.05])
        t = torso | (jefe >= 16) & (jefe <= 19)
        v[t, 2] = np.maximum(v[t, 2], atras[t])
        techo = np.interp(np.abs(v[:, 0]), [0, .07, .13, .22, .3], [1.485, 1.48, 1.452, 1.425, 1.36])
        v[t, 1] = np.minimum(v[t, 1], techo[t])
        for a, b, c in ((13, 14, 15), (21, 22, 23)):
            pa = (((h == a) | (h == b)) * w).sum(1)[:, None]
            cerca, lejos = None, None
            for i, j in ((a, b), (b, c)):
                d = base[j] - base[i]
                t = np.clip(((v - base[i]) @ d) / (d @ d), 0, 1)[:, None]
                q = base[i] + d * t
                e = np.linalg.norm(v - q, axis=1)
                if cerca is None:
                    cerca, lejos = q, e
                else:
                    m2 = e < lejos
                    cerca = np.where(m2[:, None], q, cerca)
            v += (cerca - v) * .2 * pa
        dentro = torso & (v[:, 1] > 1.13) | brazo & (np.abs(v[:, 0]) < .505)
        tri = T[dentro[T].all(1)]
        m = bpy.data.meshes.new('b')
        m.from_pydata(B(v).tolist(), [], tri[:, [0, 2, 1]].tolist())
        bm = bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context='VERTS')
        # Los faldones, hasta la rodilla: secciones ovaladas que se abren un poco hacia abajo.
        n = 48
        filas = []
        tv = v[torso & (v[:, 1] > 1.1) & (v[:, 1] < 1.24)]
        ang = np.arctan2(tv[:, 2] - .03, tv[:, 0])
        rad = np.hypot(tv[:, 0], tv[:, 2] - .03)
        justo = np.array([rad[np.abs((ang - 2 * np.pi * i / n + np.pi) % (2 * np.pi) - np.pi) < .16].max() for i in range(n)])
        justo = np.convolve(np.r_[justo[-3:], justo, justo[:3]], np.ones(7) / 7, 'valid') + .006
        for y, a, b, c in ((1.22, .168, .118, .03), (1.12, .172, .122, .03), (1.03, .178, .13, .03), (.95, .19, .145, .032), (.8, .207, .165, .036), (.62, .224, .186, .042), (.52, .232, .196, .045)):
            fila = []
            for i in range(n):
                g = 2 * np.pi * i / n
                onda = 1 + (.02 * np.sin(g * 7 + 1) + .014 * np.sin(g * 11)) * (1.1 - y) / .5 * (y < 1.1)
                k = np.interp(y, [.9, 1.1], [0, 1])
                x0, z0 = a * onda * np.cos(g), c + b * onda * np.sin(g)
                fila.append(bm.verts.new((x0 + (justo[i] * np.cos(g) - x0) * k, z0 + (.03 + justo[i] * np.sin(g) - z0) * k, y)))
            filas.append(fila)
        for f, k in zip(filas, filas[1:]):
            for i in range(n):
                bm.faces.new((f[i], k[i], k[(i + 1) % n], f[(i + 1) % n]))
        bm.faces.new(filas[0])
        bm.faces.new(filas[-1][::-1])
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new('bata', m)
        bpy.context.collection.objects.link(o)
        so = o.modifiers.new('g', 'SOLIDIFY'); so.thickness = .012; so.offset = 0
        rm = o.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0085
        sm = o.modifiers.new('s', 'SMOOTH'); sm.factor = .5; sm.iterations = 18
        de = o.modifiers.new('d', 'DECIMATE'); de.ratio = .42
        aplicar(o)
        me = o.data
        # Solo la cáscara de fuera.
        bm = bmesh.new()
        bm.from_mesh(me)
        islas, vistos = [], set()
        for x in bm.verts:
            if x in vistos:
                continue
            pila, isla = [x], []
            vistos.add(x)
            while pila:
                y = pila.pop()
                isla.append(y)
                for e in y.link_edges:
                    z = e.other_vert(y)
                    if z not in vistos:
                        vistos.add(z)
                        pila.append(z)
            islas.append(isla)
        mayor = max(islas, key=len)
        bmesh.ops.delete(bm, geom=[x for i in islas if i is not mayor for x in i], context='VERTS')
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(me)
        self.arbol = BVHTree.FromBMesh(bm)
        bm.free()
        p = np.array([x.co for x in me.vertices])[:, [0, 2, 1]]
        self.caras = np.array([x.vertices for x in me.polygons])
        bpy.data.objects.remove(o)
        # Pesos: los del punto más cercano del cuerpo, suavizados; por debajo de la cintura manda la cadera.
        sirve = np.where((torso | brazo) & (np.abs(v[:, 0]) < .52))[0]
        kd = KDTree(len(sirve))
        for k, i in enumerate(sirve):
            kd.insert(v[i], k)
        kd.balance()
        W = np.zeros((len(p), 24))
        for i, x in enumerate(p):
            for _, k, d in kd.find_n(x, 6):
                k = sirve[k]
                np.add.at(W[i], h[k], w[k] / (d + .004))
        baja = np.clip((1.02 - p[:, 1]) / .1, 0, 1) * (np.abs(p[:, 0]) < .3)
        W /= W.sum(1, keepdims=True)
        W = W * (1 - baja[:, None])
        W[:, 0] += baja
        lados = np.concatenate([self.caras[:, [0, 1]], self.caras[:, [1, 2]], self.caras[:, [2, 0]]])
        for _ in range(10):
            s, c = W.copy(), np.ones(len(p))
            np.add.at(s, lados[:, 0], W[lados[:, 1]]); np.add.at(s, lados[:, 1], W[lados[:, 0]])
            np.add.at(c, lados[:, 0], 1); np.add.at(c, lados[:, 1], 1)
            W = s / c[:, None]
        self.W, self.p = W, p

    def pesos_en(self, q):
        kd = getattr(self, 'kd', None)
        if kd is None:
            kd = self.kd = KDTree(len(self.p))
            for i, x in enumerate(self.p):
                kd.insert(x, i)
            kd.balance()
        W = np.zeros((len(q), 24))
        for i, x in enumerate(q):
            for _, k, d in kd.find_n(Vector(x), 4):
                W[i] += self.W[k] / (d + .003)
        return W / W.sum(1, keepdims=True)

    def delante(self, x, y):
        """Punto de la bata que se ve de frente en (x, y)."""
        g = self.arbol.ray_cast(Vector((x, 1.0, y)), Vector((0, -1, 0)))
        return None if g[0] is None else (g[0].y, Vector((g[1].x, g[1].z, g[1].y)))

    def parche(self, borde, alza, paso=.012, grueso=.004):
        """Pieza de tela cosida encima: el polígono `borde` (x, y) proyectado sobre la bata."""
        bm = bmesh.new()
        bm.faces.new([bm.verts.new((x, y, 0)) for x, y in borde])
        for eje, k in ((0, 0), (1, 1)):
            a = [p[k] for p in borde]
            c = min(a) + paso
            while c < max(a):
                n = Vector((1, 0, 0)) if eje == 0 else Vector((0, 1, 0))
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * c, plane_no=n)
                c += paso
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        plano = [tuple(x.co[:2]) for x in bm.verts]
        for i, x in enumerate(bm.verts):
            x.index = i
        caras = [[x.index for x in f.verts] for f in bm.faces]
        filo = [[x.index for x in e.verts] for e in bm.edges if e.is_boundary]
        bm.free()
        zs = []
        for x, y in plano:
            g = self.delante(x, y)
            zs.append(g[0] if g else 0)
        arriba = np.array([(x, y, z + alza + grueso) for (x, y), z in zip(plano, zs)])
        abajo = np.array([(x, y, z + alza - .004) for (x, y), z in zip(plano, zs)])
        n = len(plano)
        v = np.concatenate([arriba, abajo])
        c = []
        for f in caras:                              # de cara a +z del juego (+y de Blender)
            a, b, d = (arriba[i] for i in f)
            if np.cross((b - a)[[0, 2, 1]], (d - a)[[0, 2, 1]])[1] < 0:
                f = f[::-1]
            c.append(f)
        for a, b in filo:
            c += [[a, b, b + n], [a, b + n, a + n], [b, a, b + n], [a, a + n, b + n]][:2]
        return v, c


def persona(nombre, base, V, T, bata, postura, mats, extra=None, giros=None, gafas=True, gorro=False, mascarilla=True, carpeta=None):
    """Crea los objetos del cuerpo y de la cabeza. Devuelve ([cuerpo...], [cabeza...]) sin colocar."""
    h, w = V['h'].astype(int), V['w'].astype(float)
    v = V['v'].astype(float)
    uv = V['uv']
    M = posar(base, postura, giros)
    jefe = h[np.arange(len(h)), w.argmax(1)]
    cuerpo, cabeza = [], []
    pv = deformar(v, h, w, M)

    def trozo(cual, mat, lista, que):
        tri = T[que[T].all(1)]
        usados, i = np.unique(tri, return_inverse=True)
        o = malla(f'{nombre}_{cual}', pv[usados], i.reshape(-1, 3)[:, [0, 2, 1]], mat, uv[usados])
        lista.append(o)
        return o
    trozo('piernas', mats['pantalon'], cuerpo, np.isin(jefe, (1, 2, 5, 6)) & (v[:, 1] < .56) & (v[:, 1] > .11))
    trozo('zapatos', mats['zapato'], cuerpo, np.isin(jefe, (2, 3, 4, 6, 7, 8)) & (v[:, 1] < .15))
    r = np.hypot(v[:, 0], v[:, 2] - .04)
    lim = np.interp(v[:, 1], [1.44, 1.5, 1.55, 1.6], [.075, .1, .19, .25])
    # La chaqueta es roja y su forro, negro: así se separan del cuello.
    im = color_piel.foto
    px = im[np.clip((uv[:, 1] * len(im)).astype(int), 0, len(im) - 1), np.clip((uv[:, 0] * len(im)).astype(int), 0, len(im) - 1)]
    px = np.where(px > .04045, ((px + .055) / 1.055) ** 2.4, px / 12.92)
    tela = (px[:, 0] / (px[:, 1] + .005) > 3.0) | (px.max(1) < .045)
    mano = np.isin(jefe, (15, 23)) & (np.abs(v[:, 0]) > .47)
    muneca = np.minimum(np.linalg.norm(v - base[15], axis=1), np.linalg.norm(v - base[23], axis=1)) < .06
    puno = mano & tela & muneca
    trozo('manos', mats['piel'], cuerpo, mano)
    # El puño rojo de la chaqueta pasa a ser el de la camisa.
    quita = puno[T].any(1) & mano[T].all(1)
    m = cuerpo[-1].data
    cual = np.zeros(len(m.polygons), np.int32)
    cual[quita[mano[T].all(1)]] = 1
    m.materials.append(mats['camisa'])
    m.polygons.foreach_set('material_index', cual)
    # Un anillo más de margen alrededor de la tela, y nada de jirones por detrás de la mandíbula.
    bajo = v[:, 1] < 1.605
    toca = tela & bajo
    crece = np.zeros(len(v), bool)
    crece[T[toca[T].any(1)].ravel()] = True
    tela = tela | crece & bajo & (r > .058)
    tela |= (px.max(1) < .05) & (v[:, 1] < 1.68) & (np.abs(v[:, 0]) > .055)
    tela |= bajo & (r > .068) & (v[:, 2] < .06)
    que = np.isin(jefe, (11, 16, 17, 18, 19)) & (v[:, 1] > 1.455) & (r < lim) & (v[:, 2] > np.interp(v[:, 1], [1.5, 1.6], [-.045, -.3])) & ~(tela & (v[:, 1] < 1.62) & ((v[:, 1] < 1.53) | (np.abs(v[:, 0]) > .06)))
    tri = T[que[T].all(1)]
    raiz = np.arange(len(v))
    _, junto = np.unique(np.round(v, 5), axis=0, return_inverse=True)     # los vértices partidos por el UV
    junto = junto.ravel()
    raiz = junto.copy()
    while True:
        m = raiz[junto[tri]].min(1)
        nueva = raiz.copy()
        np.minimum.at(nueva, junto[tri].ravel(), np.repeat(m, 3))
        if (nueva == raiz).all():
            break
        raiz = nueva
    isla = raiz[junto]
    for i in np.unique(isla[tri]):
        q = (isla == i) & que
        if q.sum() < 4000 and v[q, 1].mean() < 1.62:
            que &= ~q
    if gorro:
        az = np.arctan2(v[:, 0], v[:, 2] - .03)
        y0 = 1.704 + .02 * np.cos(az)
        e = np.clip((v[:, 1] - y0) / .108, 0, .97)
        lim2 = (1 - e * e) ** .375 * .97
        rr = np.hypot(v[:, 0] / .108, (v[:, 2] - .03) / .134)
        f = np.where(que & (v[:, 1] > y0), np.minimum(1, lim2 / np.maximum(rr, 1e-6)), 1)
        alto = np.where(que & (v[:, 1] > y0), np.minimum(v[:, 1], y0 + .101), v[:, 1])
        pv = pv.copy()
        # La cabeza no se deforma en ninguna postura: basta con mover lo mismo que en reposo.
        pv[que] += np.c_[v[:, 0] * (f - 1), alto - v[:, 1], (v[:, 2] - .03) * (f - 1)][que]
    trozo('cabeza', mats['piel'], cabeza, que)

    def pieza(cual, p, c, mat, lista=cuerpo, suave=True):
        q = bata.pesos_en(p)
        orden = np.argsort(-q, axis=1)[:, :4]
        pw = np.take_along_axis(q, orden, 1)
        o = malla(f'{nombre}_{cual}', deformar(np.asarray(p, float), orden, pw, M), c, mat, suave=suave)
        lista.append(o)
        return o
    pieza('bata', bata.p, bata.caras, mats['bata'])
    # El pico de la camisa, la corbata, las solapas, la tapeta con sus botones, los bolsillos y la tarjeta.
    def parche(cual, borde, alza, mat, **k):
        p, c = bata.parche(borde, alza, **k)
        return pieza(cual, p, c, mat)
    a = np.linspace(0, 2 * np.pi, 33)[:-1]
    aro = np.array([(np.sin(t) * rr, y - .012 * np.cos(t), .03 + np.cos(t) * rr * 1.08) for y, rr in ((1.435, .082), (1.508, .066), (1.511, .062), (1.45, .06)) for t in a])
    pieza('cuello', aro, [[k * 32 + i, (k + 1) * 32 + i, (k + 1) * 32 + (i + 1) % 32, k * 32 + (i + 1) % 32][::-1] for k in range(3) for i in range(32)], mats['camisa'])
    parche('camisa', [(-.062, 1.462), (.062, 1.462), (.045, 1.38), (.006, 1.235), (-.006, 1.235), (-.045, 1.38)], .0015, mats['camisa'])
    parche('corbata', [(-.017, 1.45), (.017, 1.45), (.013, 1.425), (.024, 1.27), (0, 1.243), (-.024, 1.27), (-.013, 1.425)], .006, mats['corbata'])
    for s in (-1, 1):
        solapa = [(s * .058, 1.468), (s * .1, 1.43), (s * .088, 1.375), (s * .102, 1.36), (s * .012, 1.215), (s * .004, 1.225), (s * .044, 1.375)]
        parche('solapa', solapa if s > 0 else solapa[::-1], .005, mats['bata'], grueso=.006)
        parche('bolsillo', [(s * .075, .93), (s * .175, .93), (s * .18, .8), (s * .075, .79)][::s], .002, mats['bata'], grueso=.005)
    parche('bolsillo_pecho', [(.06, 1.3), (.135, 1.3), (.135, 1.2), (.0975, 1.19), (.06, 1.2)], .002, mats['bata'], grueso=.004)
    parche('tapeta', [(-.022, 1.225), (.022, 1.225), (.022, .56), (-.022, .56)], .001, mats['bata'], grueso=.004)
    for y in (1.17, 1.06, .95, .84, .73):
        g = bata.delante(0, y)
        a = np.linspace(0, 2 * np.pi, 13)[:-1]
        p = np.array([(np.cos(t) * .0075, y + np.sin(t) * .0075, g[0] + .009) for t in a] + [(np.cos(t) * .0085, y + np.sin(t) * .0085, g[0] + .003) for t in a])
        pieza('boton', p, [list(range(12))[::-1]] + [[i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i] for i in range(12)], mats['boton'], suave=False)
    for k, x in enumerate((.082, .096)):
        z = bata.delante(x, 1.3)[0] + .012
        a = np.linspace(0, 2 * np.pi, 9)[:-1]
        p = np.array([(x + np.cos(t) * .004, y, z + np.sin(t) * .004) for y in (1.27, 1.325) for t in a])
        pieza('boli', p, [[i, 8 + i, 8 + (i + 1) % 8, (i + 1) % 8] for i in range(8)] + [list(range(8, 16))[::-1]], mats['azul' if k else 'boton'])
    parche('tarjeta', [(-.13, 1.27), (-.075, 1.27), (-.075, 1.19), (-.13, 1.19)], .006, mats['tarjeta'], grueso=.002)
    parche('tarjeta_foto', [(-.124, 1.262), (-.104, 1.262), (-.104, 1.236), (-.124, 1.236)], .0085, mats['pantalon'], grueso=.001)
    parche('tarjeta_banda', [(-.13, 1.206), (-.075, 1.206), (-.075, 1.198), (-.13, 1.198)], .0085, mats['rojo'], grueso=.001)

    # ---------------- sobre la cabeza
    tri = T[que[T].all(1)]
    arbol = BVHTree.FromPolygons([Vector(x) for x in v], [tuple(map(int, t)) for t in tri])
    eje = Vector((0, 1.60, .045))
    def fuera(d, lejos=.4):
        g = arbol.ray_cast(eje + d * lejos, -d)
        return None if g[0] is None else g[0]
    if mascarilla:
        filas, n = [], 33
        alto = 15
        for j in range(alto):
            t = j / (alto - 1)
            fila = []
            for i in range(n):
                u = i / (n - 1) * 2 - 1
                az = u * .84
                y = np.interp(t, [0, 1], [1.548 + .03 * u * u, 1.655 - .022 * u * u])
                d = Vector((np.sin(az), 0, np.cos(az)))
                c = Vector((0, y, .045))
                g = arbol.ray_cast(c + d * .3, -d)
                q = g[0] if g[0] is not None else c + d * .08
                # Tela tensa: une la nariz con la barbilla en vez de seguir cada hueco.
                rad = max((q - c).length, np.interp(abs(u), [0, .25, .6, 1], [.120, .100, .080, .074]) * np.interp(t, [0, .35, .8, 1], [.90, 1, 1.0, .92]))
                pliegue = .0022 * np.sin(t * 6 * np.pi) * (1 - abs(u))
                fila.append(c + d * (min(rad, np.interp(abs(u), [0, .3, .5, 1], [.19, .15, .12, .092])) + .007 + pliegue))
            filas.append(fila)
        p = np.array([q for f in filas for q in f])
        c = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(alto - 1) for i in range(n - 1)]
        c = [q[::-1] for q in c]
        cabeza.append(malla(f'{nombre}_mascarilla', p, c, mats['mascarilla']))
        for lado in (0, n - 1):                          # las gomas, hasta detrás de las orejas
            s = -1 if lado == 0 else 1
            for j in (1, alto - 2):
                a, b = filas[j][lado], Vector((s * .092, 1.645 if j > 2 else 1.61, .03))
                g = [q + Vector((0, dy, 0)) for q in (a, (a + b) / 2 + Vector((s * .006, 0, 0)), b) for dy in (-.0018, .0018)]
                t = [[0, 1, 3, 2], [2, 3, 5, 4]]
                cabeza.append(malla(f'{nombre}_goma', g, t + [q[::-1] for q in t], mats['mascarilla'], suave=False))
    if gafas:
        for s in (-1, 1):
            g = arbol.ray_cast(Vector((s * .033, 1.683, .5)), Vector((0, 0, -1)))
            ojo = g[0].z
            c = Vector((s * .033, 1.675, ojo + .024))
            a = np.linspace(0, 2 * np.pi, 25)[:-1]
            forma = lambda t, k: Vector((np.sign(np.cos(t)) * abs(np.cos(t)) ** .7 * (.026 + k), np.sign(np.sin(t)) * abs(np.sin(t)) ** .7 * (.019 + k), -abs(s * .033 + np.cos(t) * .026) * .28))
            p = [c + forma(t, k) + Vector((0, 0, z)) for k, z in ((0, .002), (.004, .002), (.004, -.002), (0, -.002)) for t in a]
            m = 24
            q = [[k * m + i, k * m + (i + 1) % m, ((k + 1) % 4) * m + (i + 1) % m, ((k + 1) % 4) * m + i] for k in range(4) for i in range(m)]
            cabeza.append(malla(f'{nombre}_montura', p, q, mats['boton']))
            cabeza.append(malla(f'{nombre}_cristal', [c + forma(t, .001) for t in a], [list(range(m))[::-1]], mats['cristal_gafas']))
            pat = [Vector((s * (.063 + .012 * k), 1.680 + dy, ojo + .012 - .1 * k)) for k in (0, 1) for dy in (-.002, .002)]
            cabeza.append(malla(f'{nombre}_patilla', pat + [x + Vector((s * .002, 0, 0)) for x in pat], [[0, 1, 3, 2], [4, 6, 7, 5], [1, 5, 7, 3], [0, 2, 6, 4]], mats['boton'], suave=False))
        pu = [Vector((x, 1.682 + y, ojo + .022 + z)) for x in (-.009, .009) for y, z in ((-.002, -.002), (.002, -.002), (.002, .002), (-.002, .002))]
        cabeza.append(malla(f'{nombre}_puente', pu, [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], mats['boton'], suave=False))
    if gorro:
        n, filas = 40, []
        for j in range(12):
            t = j / 11
            for i in range(n):
                az = 2 * np.pi * i / n
                e = np.radians(np.interp(t, [0, 1], [0, 88]))
                frente = np.cos(az)
                y0 = 1.704 + .02 * frente
                rx, rz = .108, .134
                arruga = 1 + .022 * np.sin(az * 13 + 2 * np.sin(az * 3)) * (1 - t) ** 2 + .015 * np.sin(az * 5 + j * .8)
                filas.append((np.sin(az) * rx * np.cos(e) ** .75 * arruga, y0 + .108 * np.sin(e) * arruga, .03 + np.cos(az) * rz * np.cos(e) ** .75 * arruga))
        c = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i][::-1] for j in range(11) for i in range(n)]
        cabeza.append(malla(f'{nombre}_gorro', filas, c, mats['mascarilla']))
    if carpeta:
        # La carpeta, apoyada en el antebrazo izquierdo, con sus hojas.
        q = Matrix.Translation(Vector(carpeta)) @ Matrix.Rotation(np.radians(-52), 4, 'X') @ Matrix.Rotation(np.radians(6), 4, 'Y')
        for cual, a, b, g, alza, mat in (('tabla', .115, .16, .003, 0, 'carpeta'), ('hojas', .105, .143, .002, .005, 'tarjeta'), ('pinza', .03, .012, .006, .01, 'boton')):
            dy = .145 if cual == 'pinza' else 0
            p = [q @ Vector((x * a, y * b + dy, z * g + alza)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
            cuerpo.append(malla(f'{nombre}_{cual}', p, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], mats[mat], suave=False))
    return cuerpo, cabeza, M
