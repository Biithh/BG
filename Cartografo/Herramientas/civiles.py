"""Los científicos de la Sala 0: personas escaneadas (Fuente/civiles, ver exportar_civiles.py) con bata.

Lo usa modelar_arreglos.py dentro de Blender. Coordenadas del cuerpo: x derecha, y arriba, z delante (metros).
La bata se saca del propio cuerpo, así que conserva sus proporciones. La cabeza sale aparte, con el giro en la
base del cuello, para que el juego pueda hacer que siga al jugador.
"""
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import personas

DATOS = Path(__file__).resolve().parents[1] / 'Fuente/civiles'


def foto(quien, tono=(1, 1, 1)):
    """La foto de la persona, de arriba abajo, con otro tono si hace falta."""
    im = bpy.data.images.load(str(DATOS / (quien + '.png')))
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3] * np.array(tono, np.float32)


def _malla_bata(v, t, dentro, cuello, k, brazo):
    """Cáscara lisa alrededor del torso y los brazos, con los faldones hasta la rodilla."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in personas.B(v).tolist()]
    for c in t[dentro[t].all(1)]:
        try:
            bm.faces.new([vs[i] for i in c[[0, 2, 1]]])
        except ValueError:
            pass
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context='VERTS')
    n = 48
    torso = dentro & (brazo < .2)
    filas = []
    ys = [cuello - .33 * k, cuello - .42 * k, cuello - .55 * k, cuello - .75 * k, cuello - .98 * k]
    base = None
    for j, y in enumerate(ys):
        if j < 2:
            q = v[torso & (np.abs(v[:, 1] - y) < .03)]
            a, r = np.arctan2(q[:, 2] - .02, q[:, 0]), np.hypot(q[:, 0], q[:, 2] - .02)
            r = np.array([np.r_[r[np.abs((a - 2 * np.pi * i / n + np.pi) % (2 * np.pi) - np.pi) < .2], .1].max() for i in range(n)])
            base = np.convolve(np.r_[r[-3:], r, r[:3]], np.ones(7) / 7, 'valid')
            r = base
        else:
            g = 2 * np.pi * np.arange(n) / n
            r = base * (1 + .07 * (j - 1)) + (.004 * np.sin(g * 7 + 1) + .003 * np.sin(g * 11)) * (j - 1)
        filas.append([bm.verts.new((r[i] * np.cos(2 * np.pi * i / n), .02 + r[i] * np.sin(2 * np.pi * i / n), y)) for i in range(n)])
    for f, g in zip(filas, filas[1:]):
        for i in range(n):
            bm.faces.new((f[i], g[i], g[(i + 1) % n], f[(i + 1) % n]))
    m = bpy.data.meshes.new('b')
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new('b', m)
    bpy.context.collection.objects.link(o)
    s = o.modifiers.new('g', 'SOLIDIFY'); s.thickness, s.offset = .016, 0
    r = o.modifiers.new('r', 'REMESH'); r.mode, r.voxel_size = 'VOXEL', .007
    s = o.modifiers.new('s', 'SMOOTH'); s.factor, s.iterations = .5, 7
    personas.aplicar(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bpy.data.objects.remove(o)
    # Solo la cáscara de fuera, un poco holgada: más en las mangas que en los hombros.
    resto, islas = set(bm.verts), []
    while resto:
        pila = [resto.pop()]
        isla = list(pila)
        while pila:
            for e in pila.pop().link_edges:
                for x in e.verts:
                    if x in resto:
                        resto.discard(x)
                        pila.append(x)
                        isla.append(x)
        islas.append(isla)
    mayor = max(islas, key=lambda i: max(x.co.x for x in i) - min(x.co.x for x in i) + len(i) * 1e-6)
    bmesh.ops.delete(bm, geom=[x for i in islas if i is not mayor for x in i], context='VERTS')
    bm.normal_update()
    lejos = [(x, x.normal.copy()) for x in bm.verts]
    for x, no in lejos:
        manga = np.clip((abs(x.co.x) - .19 * k) / .06, 0, 1) * np.clip((cuello - .05 - x.co.z) / .15, 0, 1)
        x.co += no * float(.006 + .007 * manga)
    return bm


def cientifico(nombre, quien, mats, espejo=False, mascarilla=False, gafas=False, gorro=False):
    """Devuelve ([cuerpo...], [cabeza...], base del cuello)."""
    d = np.load(DATOS / (quien + '.npz'))
    v, t, uv, c = d['v'].astype(float).copy(), d['t'], d['uv'], d['c']
    hcuello, hcabeza = d['h_Neck'], d['h_Head']
    cuello, k = float(hcuello[1]), (1.0 if quien == 'Nathan' else .93)
    es_cabeza = d['cabeza'] + d['cuello'] > .5
    suave = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
    # El escaneo mira a un lado y tiene los hombros encogidos: de frente y relajado.
    cx, cz = float(hcabeza[0]), float(hcabeza[2])
    cara = d['cabeza'] > .9
    nariz = v[cara & (np.abs(v[:, 1] - (v[cara, 1].max() - .155 * k)) < .03)]
    nariz = nariz[np.hypot(nariz[:, 0] - cx, nariz[:, 2] - cz).argmax()]
    vuelta = -np.arctan2(nariz[0] - cx, nariz[2] - cz) * np.where(d['cabeza'] + d['cuello'] > .5, suave(v[:, 1], cuello - .02, float(hcabeza[1]) + .02), 0)
    x, z = v[:, 0] - cx, v[:, 2] - cz
    v[:, 0], v[:, 2] = cx + x * np.cos(vuelta) + z * np.sin(vuelta), cz - x * np.sin(vuelta) + z * np.cos(vuelta)
    baja = suave(np.abs(v[:, 0]), .055 * k, .175 * k) * np.maximum(suave(d['brazo'] + d['mano'], .1, .8), suave(v[:, 1], cuello - .22 * k, cuello - .06 * k)) * ~es_cabeza
    v[:, 1] -= .055 * k * baja
    v[:, 0] -= np.sign(v[:, 0]) * .012 * k * baja
    pelo = np.zeros(len(v), bool)
    if quien == 'Sophia':
        pelo = (c.max(1) < .60) & (d['brazo'] + d['mano'] < .3) & (v[:, 1] > 1.10) & (c[:, 0] > c[:, 2] * 1.12) & ~es_cabeza
        # La melena cae por encima de la bata.
        baja = np.clip((cuello + .03 - v[:, 1]) / .08, 0, 1) * (pelo | es_cabeza)
        v[:, 2] += np.where(v[:, 2] > .02, .034, -.03) * baja
        es_cabeza |= pelo
    if espejo:
        v[:, 0] *= -1
        t = t[:, [0, 2, 1]]
    cuerpo, cabeza = [], []

    def trozo(cual, lista, caras, mat):
        usados, i = np.unique(caras, return_inverse=True)
        o = personas.malla(f'{nombre}_{cual}', v[usados], i.reshape(-1, 3)[:, [0, 2, 1]], mat, uv[usados])
        lista.append(o)
    de_cabeza = es_cabeza[t].any(1)
    trozo('cabeza', cabeza, t[de_cabeza], mats['piel'])
    mano = d['mano'] > .5
    antebrazo = (d['brazo'] > .3) & (v[:, 1] < v[mano, 1].max() + .12)
    pecho = (v[:, 1] > cuello - .40 * k) & (np.abs(v[:, 0]) < .13) & ~pelo
    trozo('cuerpo', cuerpo, t[~de_cabeza & (mano[t].any(1) | antebrazo[t].all(1) | pecho[t].all(1) | (v[t][:, :, 1].max(1) < cuello - .85 * k))], mats['piel'])

    dentro = ~es_cabeza & ~mano & (v[:, 1] > cuello - .5 * k)
    bm = _malla_bata(v, t, dentro, cuello, k, d['brazo'])
    entera = personas.Tela(BVHTree.FromBMesh(bm))
    alto = cuello - .035
    P = lambda x, y: (x * k, alto + (y - 1.47) * k)                 # medidas de la bata, con el cuello a 1,47
    abre = lambda y: np.interp((y - alto) / k + 1.47, [1.225, 1.375, 1.468, 1.6], [.006, .055, .073, .09]) * k
    # El escote en pico y el hueco del cuello.
    quita = [x for x in bm.verts if (x.co.y > .0 and x.co.z > P(0, 1.232)[1] and abs(x.co.x) < abre(x.co.z)) or
             (x.co.z > alto - .01 and np.hypot(x.co.x, x.co.y - hcuello[2]) < .078 * k)]
    bmesh.ops.delete(bm, geom=quita, context='VERTS')
    m = bpy.data.meshes.new('b')
    bm.to_mesh(m)
    bm.free()
    m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    m.materials.append(mats['bata'])
    o = bpy.data.objects.new(nombre + '_bata', m)
    bpy.context.collection.objects.link(o)
    s = o.modifiers.new('g', 'SOLIDIFY'); s.thickness, s.offset = .003, -1
    s = o.modifiers.new('d', 'DECIMATE'); s.ratio = .45
    cuerpo.append(personas.aplicar(o))

    def parche(cual, borde, alza, mat, **q):
        p, f = entera.parche([P(*b) for b in borde], alza, **q)
        cuerpo.append(personas.malla(f'{nombre}_{cual}', p, f, mat))
    for l in (-1, 1):
        solapa = [(l * .062, 1.478), (l * .108, 1.44), (l * .094, 1.385), (l * .110, 1.368), (l * .012, 1.205), (l * .002, 1.215), (l * .040, 1.375)]
        parche('solapa', solapa if l > 0 else solapa[::-1], .007, mats['bata'], grueso=.004)
    parche('bolsillo', [(.062, 1.29), (.137, 1.29), (.137, 1.19), (.0995, 1.18), (.062, 1.19)], .001, mats['bata'], grueso=.003)
    parche('tapeta', [(-.018, 1.215), (.018, 1.215), (.018, .62), (-.018, .62)], .0005, mats['bata'], grueso=.003)
    parche('tarjeta', [(-.135, 1.27), (-.080, 1.27), (-.080, 1.19), (-.135, 1.19)], .005, mats['tarjeta'], grueso=.0015)
    parche('tarjeta_foto', [(-.129, 1.262), (-.109, 1.262), (-.109, 1.236), (-.129, 1.236)], .0072, mats['pantalon'], grueso=.0006)
    parche('tarjeta_banda', [(-.135, 1.206), (-.080, 1.206), (-.080, 1.198), (-.135, 1.198)], .0072, mats['rojo'], grueso=.0006)
    for y in (1.17, 1.06, .95, .84, .73):
        parche('boton', [(np.cos(a) * .008, y + np.sin(a) * .008) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], .004, mats['boton'], paso=.02, grueso=.003)
    for x in (.082, .096):
        z = entera.delante(*P(x, 1.29))[0] + .01
        a = np.linspace(0, 2 * np.pi, 9)[:-1]
        q = np.array([(*P(x + np.cos(g) * .0035, y), z + np.sin(g) * .0035) for y in (1.26, 1.315) for g in a])
        cuerpo.append(personas.malla(nombre + '_boli', q, [[i, 8 + i, 8 + (i + 1) % 8, (i + 1) % 8] for i in range(8)] + [list(range(8, 16))[::-1]], mats['azul' if x > .09 else 'boton']))
    # El cuello de la bata, vuelto por detrás de la nuca.
    a = np.linspace(np.radians(38), np.radians(322), 41)
    aro = np.array([(np.sin(g) * r * k, alto + (h - .006) * k - .018 * np.cos(g) * k, hcuello[2] + np.cos(g) * r * k * 1.02) for r, h in ((.080, .0), (.079, .034), (.086, .040), (.108, -.002)) for g in a])
    n = len(a)
    f = [[j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1][::-1] for j in range(3) for i in range(n - 1)]
    cuerpo.append(personas.malla(nombre + '_cuello', aro, f + [q[::-1] for q in f], mats['bata']))

    # ---------------- sobre la cabeza
    cara = t[(d['cabeza'][t] > .5).all(1)]
    arbol = BVHTree.FromPolygons([Vector(x) for x in v], [tuple(map(int, q)) for q in cara])
    alto_cabeza = float(v[es_cabeza & ~pelo, 1].max())
    ojos = alto_cabeza - .112 * k
    if mascarilla:
        n, m2, filas = 33, 15, []
        for j in range(m2):
            s = j / (m2 - 1)
            for i in range(n):
                u = i / (n - 1) * 2 - 1
                az = u * .95
                y = np.interp(s, [0, 1], [ojos - .128 + .028 * u * u, ojos - .024 - .02 * u * u])
                q, dr = Vector((0, y, .02)), Vector((np.sin(az), 0, np.cos(az)))
                g = arbol.ray_cast(q + dr * .3, -dr)
                r = (g[0] - q).length if g[0] is not None else .09
                r = max(r, np.interp(abs(u), [0, .3, .65, 1], [.128, .106, .085, .07]) * np.interp(s, [0, .4, .85, 1], [.93, 1, .98, .90]))
                filas.append(q + dr * (min(r, .16) + .006 + .0018 * np.sin(s * 6 * np.pi) * (1 - abs(u))))
        f = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i][::-1] for j in range(m2 - 1) for i in range(n - 1)]
        cabeza.append(personas.malla(nombre + '_mascarilla', filas, f, mats['mascarilla']))
        for i, l in ((0, -1), (n - 1, 1)):
            for j in (1, m2 - 2):
                p0 = filas[j * n + i]
                g = arbol.ray_cast(Vector((l * .3, ojos - .03, -.005)), Vector((-l, 0, 0)))
                p1 = Vector((g[0].x + l * .004 if g[0] else l * .08, ojos - (.02 if j > 2 else .055), -.005))
                q = [x + Vector((0, dy, 0)) for x in (p0, (p0 + p1) / 2 + Vector((l * .008, 0, 0)), p1) for dy in (-.0016, .0016)]
                f = [[0, 1, 3, 2], [2, 3, 5, 4]]
                cabeza.append(personas.malla(nombre + '_goma', q, f + [x[::-1] for x in f], mats['mascarilla'], suave=False))
    if gafas:
        g = arbol.ray_cast(Vector((0, ojos - .006, .5)), Vector((0, 0, -1)))
        zp = g[0].z + .006
        aros, m2 = np.linspace(0, 2 * np.pi, 29)[:-1], 28
        for l in (-1, 1):
            q0 = Vector((l * .033, ojos - .004, zp))
            forma = lambda a, e: Vector((np.sign(np.cos(a)) * abs(np.cos(a)) ** .75 * (.0255 + e), np.sign(np.sin(a)) * abs(np.sin(a)) ** .75 * (.019 + e), -abs(.033 + l * np.cos(a) * .0255) * .22))
            p = [q0 + forma(a, e) + Vector((0, 0, z)) for e, z in ((0, .0015), (.0024, .0015), (.0024, -.0015), (0, -.0015)) for a in aros]
            f = [[a * m2 + i, a * m2 + (i + 1) % m2, ((a + 1) % 4) * m2 + (i + 1) % m2, ((a + 1) % 4) * m2 + i] for a in range(4) for i in range(m2)]
            cabeza.append(personas.malla(nombre + '_montura', p, f, mats['boton']))
            cabeza.append(personas.malla(nombre + '_cristal', [q0 + forma(a, .001) for a in aros], [list(range(m2))[::-1]], mats['cristal_gafas']))
            pat = [Vector((l * x, ojos + dy, z)) for x, z in ((.0605, zp - .013), (.079, -.005)) for dy in (-.0018, .0018)]
            cabeza.append(personas.malla(nombre + '_patilla', pat + [x + Vector((l * .002, 0, 0)) for x in pat], [[0, 1, 3, 2], [4, 6, 7, 5], [1, 5, 7, 3], [0, 2, 6, 4]], mats['boton'], suave=False))
        pu = [Vector((x, ojos + .002 + y, zp + z)) for x in (-.0085, .0085) for y, z in ((-.0014, -.0014), (.0014, -.0014), (.0014, .0014), (-.0014, .0014))]
        cabeza.append(personas.malla(nombre + '_puente', pu, [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], mats['boton'], suave=False))
    if gorro:
        # Gorro de quirófano: la propia cabeza de la frente para arriba, algo inflada y con arrugas.
        n, filas = 48, []
        medio = Vector((0, ojos + .02, float(np.mean(v[es_cabeza & (v[:, 1] > ojos)], 0)[2])))
        for j in range(14):
            for i in range(n):
                az, e = 2 * np.pi * i / n, np.radians(np.interp(j, [0, 13], [4, 89]))
                e += np.radians(10) * (1 - j / 13) * (.5 + .5 * np.cos(az))
                dr = Vector((np.sin(az) * np.cos(e), np.sin(e), np.cos(az) * np.cos(e)))
                g = arbol.ray_cast(medio + dr * .4, -dr)
                r = (g[0] - medio).length if g[0] is not None else .1
                filas.append(medio + dr * (r + .006 + .007 * np.sin(np.pi * j / 13) + .0025 * np.sin(az * 14 + 2 * np.sin(az * 3)) * (1 - j / 13)))
        f = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i][::-1] for j in range(13) for i in range(n)]
        cabeza.append(personas.malla(nombre + '_gorro', filas, f, mats['mascarilla']))
    return cuerpo, cabeza, np.array([0, cuello - .02, hcuello[2]])
