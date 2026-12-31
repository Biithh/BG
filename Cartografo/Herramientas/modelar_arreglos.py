"""Modela la sala de los científicos y el exterior de Almacenes Lucero.

    blender -b --factory-startup -P Herramientas/modelar_arreglos.py [-- --ver]

Escribe Fuente/ue/nuevas.glb, sus texturas en Fuente/ue/texturas_nuevas y Fuente/ue/nuevas.json (dónde va cada
malla, de qué material y qué luces hay). Con --ver deja además unas vistas en Saved/vistas_modelos.
Todo se escribe en los ejes del juego: x derecha, y arriba, z delante, en metros y ya en su sitio del mundo.
"""
import json
import sys
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import glb
import civiles
import personas
import modelar_muebles
import modelar_terminal

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / 'Fuente/ue'
TEX = SALIDA / 'texturas_nuevas'
TEX.mkdir(parents=True, exist_ok=True)
azar = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
piezas, luces, mats, defs = {}, [], {}, {}


# ------------------------------------------------------------------ materiales y texturas
def imagen(nombre, a, srgb=True):
    """`a`: alto × ancho × 3, de arriba abajo, en 0..1 tal como se ve en pantalla."""
    h, w = a.shape[:2]
    im = bpy.data.images.new(nombre, w, h)
    if not srgb:
        im.colorspace_settings.name = 'Non-Color'
    b = np.ones((h, w, 4), np.float32)
    b[..., :3] = np.clip(a[::-1], 0, 1)
    im.pixels.foreach_set(b.ravel())
    im.filepath_raw = str(TEX / (nombre + '.png'))
    im.file_format = 'PNG'
    im.save()
    return im


def mat(nombre, color=(1, 1, 1), rug=.7, metal=0., emite=None, tex=None, uv=1., opaco=None, brillo_tex=0.):
    """`tex`: imagen propia, o el nombre de una que ya está en Content/BG/Texturas. `uv`: repeticiones por metro."""
    m = bpy.data.materials.new('X_' + nombre)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rug, metal
    if opaco is not None:
        b.inputs['Alpha'].default_value = opaco
    if emite:
        b.inputs['Emission Color'].default_value = (*(np.array(emite) / max(emite)), 1)
        b.inputs['Emission Strength'].default_value = max(emite)
    if tex is not None:
        im = tex
        if isinstance(tex, str):
            cual = [f for f in (SALIDA / 'texturas').iterdir() if f.stem == tex]
            im = bpy.data.images.load(str(cual[0]))
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = im
        x = m.node_tree.nodes.new('ShaderNodeMix')
        x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
        x.inputs[0].default_value = 1
        m.node_tree.links.new(n.outputs[0], x.inputs[6])
        x.inputs[7].default_value = (*color, 1)
        m.node_tree.links.new(x.outputs[2], b.inputs['Base Color'])
        if brillo_tex:
            m.node_tree.links.new(x.outputs[2], b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = brillo_tex
    mats[nombre] = m
    defs['X_' + nombre] = dict(color=list(map(float, color)), rug=rug, metal=metal, emite=list(map(float, emite)) if emite else None,
                               tex=tex if isinstance(tex, str) else tex.name if tex is not None else None, uv=uv, opaco=opaco, brillo_tex=brillo_tex)
    return m


def ruido(n, celdas, semilla):
    r = np.random.default_rng(semilla)
    g = r.random((celdas, celdas))
    t = np.arange(n) * celdas / n
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    a, b = g[i], g[(i + 1) % celdas]
    f1 = f[:, None]
    q = a * (1 - f1) + b * f1
    return q[:, i] * (1 - f) + q[:, (i + 1) % celdas] * f


def cielo(w=2048, h=1024):
    """Anochecer: azul arriba, una franja cálida hacia el fondo de la calle y nubes bajas."""
    el = np.linspace(np.pi / 2, 0, h)[:, None]                     # de arriba (cenit) al horizonte
    az = np.linspace(0, 2 * np.pi, w, endpoint=False)[None]
    e = np.degrees(el)
    alto = np.array([.035, .06, .13])
    medio = np.array([.13, .20, .34])
    bajo = np.array([.62, .42, .30])
    k1 = np.exp(-e / 26)[..., None]
    k2 = np.exp(-e / 7.5)[..., None] * (.45 + .55 * (.5 + .5 * np.cos(az - np.radians(200))) ** 1.5)[..., None]
    c = alto + (medio - alto) * k1
    c = c + (bajo - c) * np.clip(k2, 0, 1)
    f = sum(ruido(2048, 6 * 2 ** i, 30 + i) * .55 ** i for i in range(6))
    f = (f - f.min()) / (f.max() - f.min())
    # Las nubes, sobre un plano a cierta altura, para que se aplasten hacia el horizonte.
    d = 1 / np.maximum(np.tan(np.maximum(el, .03)), .05)
    u = (np.cos(az) * d * 190).astype(int) % 2048
    v = (np.sin(az) * d * 190).astype(int) % 2048
    n = np.clip((f[u, v] - .52) * 3.2, 0, 1) * np.clip((e - 2) / 10, 0, 1)
    luz = c * .75 + np.array([.42, .27, .24]) * np.exp(-e / 18)[..., None]
    c = c + (luz - c) * (n * .75)[..., None]
    return np.clip(c, 0, 1) ** (1 / 1.6)


def fachada(semilla, plantas, vanos, tono, w=1024, h=1024):
    r = np.random.default_rng(semilla)
    a = np.ones((h, w, 3)) * np.array(tono)
    a *= (.86 + .2 * ruido(1024, 9, semilla))[:h, :w, None]
    e = np.zeros((h, w, 3))
    ph, pw = h // plantas, w // vanos
    for i in range(plantas):
        a[i * ph:i * ph + 5] *= .7
        for j in range(vanos):
            y0, y1 = i * ph + int(ph * .24), i * ph + int(ph * .8)
            x0, x1 = j * pw + int(pw * .2), j * pw + int(pw * .8)
            a[y0 - 5:y1 + 7, x0 - 6:x1 + 6] *= 1.22
            dentro = np.array([.045, .055, .075])
            if r.random() < .3:
                dentro = np.array([[1, .72, .38], [1, .82, .55], [.75, .85, 1]][r.integers(3)]) * r.uniform(.45, .95)
                e[y0:y1, x0:x1] = dentro * np.linspace(1.1, .7, y1 - y0)[:, None, None]
                if r.random() < .6:                                                      # cortinas
                    c = int((x1 - x0) * r.uniform(.12, .35))
                    e[y0:y1, x0:x0 + c] *= .4
                    e[y0:y1, x1 - c:x1] *= .4
            a[y0:y1, x0:x1] = dentro * .5
            e[y0:y1, (x0 + x1) // 2 - 2:(x0 + x1) // 2 + 2] = 0
            a[y0:y1, (x0 + x1) // 2 - 3:(x0 + x1) // 2 + 3] = np.array(tono) * .9
            if r.random() < .45:
                k = int((y1 - y0) * r.uniform(.2, .75))                                  # persianas
                a[y0:y0 + k, x0:x1] = np.array(tono) * .62 * (.85 + .15 * (np.arange(k) % 7 > 1))[:, None, None]
                e[y0:y0 + k, x0:x1] = 0
    return np.clip(a, 0, 1), np.clip(e, 0, 1)


# ------------------------------------------------------------------ geometría
class Pieza:
    """Una malla con varios materiales. `pos` es su origen; `cuerpo` si bloquea el paso."""
    def __init__(self, nombre, pos=(0, 0, 0), choca=False, etiqueta=None, transparente=False, sombra=True, oculta=False):
        self.v, self.f, self.m, self.uv, self.s, self.n, self.no = [], [], [], [], [], nombre, []      # `no`: normales por esquina, si se horneó
        self.d = dict(pos=list(map(float, pos)), choca=choca, etiqueta=etiqueta, transparente=transparente, sombra=sombra, oculta=oculta)
        self.o = np.array(pos, float)
        piezas[nombre] = self

    def caras(self, v, f, mat, uv=None, suave=False):
        """Caras con el derecho hacia donde giran en contra del reloj vistas en Blender (x, z, y)."""
        k = len(self.v)
        v = [tuple(map(float, p)) for p in v]
        self.v += v
        for c in f:
            self.f.append([i + k for i in c])
            self.m.append(mat)
            self.s.append(suave)
            if uv is None:
                p = np.array([v[i] for i in c])
                n = np.zeros(3)
                for i in range(len(c)):
                    n += np.cross(p[i], p[(i + 1) % len(c)])
                e = np.abs(n).argmax()
                q = p[:, [2, 1]] if e == 0 else p[:, [0, 2]] if e == 1 else p[:, [0, 1]]
                self.uv.append(q)
            else:
                self.uv.append(np.array([uv[i] for i in c]))
        return self

    def caja(self, c, s, mat, giro=0, uv=None, bisel=0):
        """Centro, tamaño y giro en grados alrededor de la vertical."""
        g = np.radians(giro)
        r = np.array([[np.cos(g), 0, np.sin(g)], [0, 1, 0], [-np.sin(g), 0, np.cos(g)]])
        if bisel:
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1)
            for x in bm.verts:
                x.co = Vector((x.co.x * s[0], x.co.y * s[2], x.co.z * s[1]))
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bisel, segments=2, affect='EDGES', profile=.5)
            for i, x in enumerate(bm.verts):
                x.index = i
            v = np.array([(x.co.x, x.co.z, x.co.y) for x in bm.verts]) @ r.T + c
            f = [[x.index for x in q.verts] for q in bm.faces]
            bm.free()
            return self.caras(v, f, mat)
        x, y, z = np.array(s) / 2
        v = np.array([(a, b, d) for a in (-x, x) for b in (-y, y) for d in (-z, z)]) @ r.T + c
        return self.caras(v, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], mat)

    def tubo(self, a, b, r0, mat, r1=None, n=12, tapas=True, suave=True):
        a, b = np.array(a, float), np.array(b, float)
        r1 = r0 if r1 is None else r1
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        g = np.linspace(0, 2 * np.pi, n, endpoint=False)
        aro = np.cos(g)[:, None] * u + np.sin(g)[:, None] * w
        v = np.concatenate([a + aro * r0, b + aro * r1])
        self.caras(v, [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)], mat, suave=suave)
        if tapas:
            self.caras(v, [list(range(n)), list(range(2 * n - 1, n - 1, -1))], mat)
        return self

    def panel(self, c, n, w, h, mat, u=1.):
        """Rectángulo con la textura entera, visto de frente desde el lado `n`; `u`: repeticiones a lo ancho."""
        c, n, y = np.array(c, float), np.array(n, float), np.array((0, 1., 0))
        d = np.cross(y, -n) * w / 2                       # la derecha de quien lo mira
        y = y * h / 2
        return self.caras([c - d - y, c + d - y, c + d + y, c - d + y], [[0, 1, 2, 3]], mat, uv=((0, 0), (u, 0), (u, 1), (0, 1)))

    def objeto(self, o):
        """Añade un objeto de Blender ya en los ejes de personas.B."""
        m = o.data
        k = len(self.v)
        self.v += [(x.co.x, x.co.z, x.co.y) for x in m.vertices]
        uv = m.uv_layers.active
        for p in m.polygons:
            self.f.append([i + k for i in p.vertices])
            self.m.append(m.materials[p.material_index].name[2:])
            self.s.append(p.use_smooth)
            self.uv.append(np.array([uv.data[i].uv[:] for i in p.loop_indices]) if uv else np.array([(m.vertices[i].co.x, m.vertices[i].co.z) for i in p.vertices]))
        bpy.data.objects.remove(o)
        return self

    def acabar(self):
        """La pasa a Blender (para las vistas) y a las partes de glb.py."""
        usados = sorted(set(self.m))
        m = bpy.data.meshes.new(self.n)
        v = np.array(self.v) - self.o
        m.from_pydata(v[:, [0, 2, 1]].tolist(), [], self.f)
        for n in usados:
            m.materials.append(mats[n])
        m.polygons.foreach_set('material_index', [usados.index(x) for x in self.m])
        m.polygons.foreach_set('use_smooth', self.s)
        capa = m.uv_layers.new(name='UVMap')
        esc = {n: defs['X_' + n]['uv'] for n in usados}
        capa.data.foreach_set('uv', np.concatenate([np.asarray(q, float) * esc[n] for q, n in zip(self.uv, self.m)]).astype(np.float32).ravel())
        m.update()
        if self.no:
            m.polygons.foreach_set('use_smooth', [True] * len(self.f))
            m.normals_split_custom_set(np.concatenate(self.no).tolist())
        o = bpy.data.objects.new(self.n, m)
        o.location = personas.B(self.o)
        bpy.context.collection.objects.link(o)
        m.calc_loop_triangles()
        nt = len(m.loop_triangles)
        lz = np.empty(nt * 3, np.int32); m.loop_triangles.foreach_get('loops', lz)
        cual = np.empty(nt, np.int32); m.loop_triangles.foreach_get('material_index', cual)
        vi = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', vi)
        no = np.empty(len(m.loops) * 3, np.float32); m.corner_normals.foreach_get('vector', no)
        uv = np.empty(len(m.loops) * 2, np.float32); m.uv_layers['UVMap'].data.foreach_get('uv', uv)      # se pide de nuevo: al poner normales propias la capa cambia de sitio
        no, uv = no.reshape(-1, 3)[:, [0, 2, 1]], uv.reshape(-1, 2) * (1, -1) + (0, 1)       # en glTF la v va hacia abajo
        partes = []
        for i, n in enumerate(usados):
            l = lz.reshape(-1, 3)[cual == i].ravel()
            a = np.c_[v[vi[l]], no[l], uv[l]].round(6)
            u, inv = np.unique(a, axis=0, return_inverse=True)
            at = dict(POSITION=u[:, :3], NORMAL=u[:, 3:6], TEXCOORD_0=u[:, 6:])
            unos = np.ones((len(u), 2))
            at['TEXCOORD_1'], at['TEXCOORD_2'] = unos, unos            # M_Base: luz propia de la textura (Horneada)
            partes.append(dict(at=at, tri=inv.reshape(-1, 3), mat='X_' + n))
        return partes


def luz(nombre, p, lumenes, color, alcance, tam=None, sombra=True, foco=None, mira=(-90, 0), etiqueta=None):
    """`tam`: (ancho, largo) de un panel que mira abajo. `foco`: grados de apertura."""
    luces.append(dict(nombre=nombre, p=list(map(float, p)), lumenes=lumenes, color=list(color), alcance=alcance, tam=tam, sombra=sombra, foco=foco, mira=list(mira), etiqueta=etiqueta))


# ------------------------------------------------------------------ la sala de los científicos
def pantallas(n=512):
    y, x = np.mgrid[0:n, 0:n] / n
    a = np.ones((n, n, 3)) * (.02, .05, .055)
    a[(np.arange(n) % 64 < 1)] += .06
    a[:, (np.arange(n) % 64 < 1)] += .06
    for k, (c, col) in enumerate(((.24, (.2, 1, .55)), (.52, (1, .75, .2)), (.8, (.3, .8, 1)))):
        t = np.arange(n) / n
        s = c + .015 * np.sin(t * 60 + k) + .1 * np.exp(-((t * 5 + k * .3) % 1 - .5) ** 2 * 260) * np.where(((t * 5 + k * .3) % 1) > .5, -1, .5)
        a += np.exp(-((y - s[None]) * n / 1.6) ** 2)[..., None] * np.array(col)
    im1 = imagen('T_Lab_Monitor', a)
    # La cámara de vigilancia: el propio jugador visto desde arriba, en su cuarto.
    a = np.ones((n, n, 3)) * .06
    suelo = (y > .32 + .12 * np.abs(x - .5)) * 1.
    a += (suelo * (.32 - .18 * np.hypot(x - .5, y - .65)))[..., None] * (.8, .95, .85)
    a += ((1 - suelo) * (.22 + .1 * x))[..., None] * (.8, .95, .85)
    persona = (np.hypot((x - .5) * 1.0, (y - .5) * 1.0) < .035) | (np.hypot((x - .5) / .06, (y - .62) / .1) < 1)
    a[persona] = .05
    a *= (.9 + .1 * (np.arange(n) % 4 > 1))[:, None, None]
    a += np.random.default_rng(3).normal(0, .02, (n, n, 1))
    a[20:44, 24:120] = (.1, .1, .1)
    a[26:38, 30:42] = (1, .1, .1)
    im2 = imagen('T_Lab_Camara', a)
    a = np.ones((256, 512, 3)) * (.9, .9, .87)
    r = np.random.default_rng(5)
    for i in range(9):
        a[24 + i * 24:30 + i * 24, 26:26 + int(r.uniform(120, 300))] = (.12, .16, .3)
    g = np.arange(130)
    for i in range(130):
        yy = int(190 - 90 * np.exp(-((i - 70) / 22) ** 2) - i * .25)
        a[yy - 2:yy + 2, 350 + i] = (.7, .1, .1)
    a[60:212, 344:347] = a[210:213, 344:490] = (.1, .1, .1)
    im3 = imagen('T_Lab_Pizarra', a)
    return im1, im2, im3


ALTO = 1.45              # el suelo de la sala está a esta altura: desde abajo solo se les ve de pecho para arriba


def laboratorio():
    """Se modela con el suelo a cero y al final se sube entera, menos el papel de fuera."""
    x0, x1, z0, z1 = 31.3, 38.5, -43.3, -40.0
    vx0, vx1, vy0, vy1 = 32.75, 38.15, 1.0, 2.40
    techo = 2.6
    im1, im2, im3 = pantallas()
    mat('lab_pared', (.62, .67, .66), .55)
    mat('lab_zocalo', (.25, .32, .33), .5)
    mat('lab_suelo', (.42, .46, .47), .28)
    mat('lab_techo', (.8, .82, .82), .85)
    mat('lab_panel', (1, 1, 1), .5, emite=(6.5, 7.6, 8.2))
    mat('lab_acero', (.55, .57, .58), .32, 1.)
    mat('lab_blanco', (.78, .8, .8), .38)
    mat('lab_oscuro', (.035, .038, .042), .45)
    mat('lab_marco', (.10, .105, .11), .4, .8)
    mat('lab_monitor', (1, 1, 1), .25, tex=im1, brillo_tex=2.6)
    mat('lab_camara', (1, 1, 1), .25, tex=im2, brillo_tex=2.6)
    mat('lab_pizarra', (1, 1, 1), .4, tex=im3)
    mat('lab_rojo', (.5, .02, .015), .4, emite=(9, .4, .2))
    mat('lab_verde', (.02, .4, .06), .4, emite=(.3, 6, 1))
    mat('lab_ambar', (.5, .25, .02), .4, emite=(6, 2.6, .2))
    mat('lab_vidrio', (.86, .95, .94), .03, opaco=.07)
    mat('lab_frasco', (.55, .75, .8), .05, opaco=.3)
    mat('lab_carpeta1', (.04, .10, .22), .6)
    mat('lab_carpeta2', (.35, .05, .04), .6)
    mat('lab_carpeta3', (.08, .2, .12), .6)
    mat('papel', papel := (1, 1, 1), .65)                       # lo cambia arreglos.py por el del Nivel 0
    fuera = Pieza('LabFuera', (34.9, 0, -41.6), choca=True)
    s = Pieza('LabSala', (34.9, 0, -41.6), choca=True)
    # Suelo, techo y paredes por dentro; papel por fuera hasta el techo del Nivel 0.
    s.caja((34.9, -.02, -41.6), (x1 - x0 - .06, .06, z1 - z0), 'lab_suelo')      # sin asomar por el papel de fuera
    s.caja((34.9, techo + .05, -41.6), (x1 - x0 - .1, .1, z1 - z0), 'lab_techo')
    for x, lado in ((x0, 1), (x1, -1)):
        fuera.caja((x + lado * .03, 2.1, -41.65), (.06, 4.26, z1 - z0 - .04), 'papel')
        s.caja((x + lado * .10, 1.98, -41.65), (.08, 1.78, 3.2), 'lab_pared')
        s.caja((x + lado * .10, .55, -41.65), (.085, 1.1, 3.2), 'lab_zocalo')
    fuera.caja((34.9, 2.1, z0 + .03), (x1 - x0, 4.26, .06), 'papel')
    s.caja((34.9, 1.98, z0 + .10), (x1 - x0 - .2, 1.78, .08), 'lab_pared')
    s.caja((34.9, .55, z0 + .10), (x1 - x0 - .2, 1.1, .085), 'lab_zocalo')
    # La pared de la ventana, por el lado de la sala.
    for cx, sx in (((x0 + vx0) / 2, vx0 - x0), ((x1 + vx1) / 2, x1 - vx1)):
        s.caja((cx, 1.45, -40.03), (sx, 2.9, .05), 'lab_pared')
    s.caja((35.45, vy0 / 2, -40.03), (vx1 - vx0, vy0, .05), 'lab_zocalo')
    s.caja((35.45, (vy1 + techo) / 2, -40.03), (vx1 - vx0, techo - vy1, .05), 'lab_pared')
    # Marco de acero con dos montantes.
    m = Pieza('LabMarco', (35.45, 0, -39.85))
    for y in (vy0, vy1):
        m.caja((35.45, y, -39.85), (vx1 - vx0 + .12, .06, .40), 'lab_marco', bisel=.006)
    for x in (vx0, vx1):
        m.caja((x, (vy0 + vy1) / 2, -39.85), (.06, vy1 - vy0, .40), 'lab_marco', bisel=.006)
    for x in (vx0 + 1.8, vx0 + 3.6):
        m.caja((x, (vy0 + vy1) / 2, -39.85), (.045, vy1 - vy0, .09), 'lab_marco', bisel=.004)
    for x in np.arange(vx0 + .1, vx1, .3):
        for y in (vy0, vy1):
            m.tubo((x, y, -39.655), (x, y, -39.645), .008, 'lab_acero', n=8)
    v = Pieza('LabCristal', (35.45, 1.70, -39.85), choca=True, transparente=True, sombra=False)
    v.caja((35.45, (vy0 + vy1) / 2, -39.85), (vx1 - vx0 - .04, vy1 - vy0 - .04, .02), 'lab_vidrio')
    # Dos hileras de paneles.
    for x in (32.9, 34.9, 36.9):
        s.caja((x, techo - .005, -41.55), (1.24, .03, .64), 'lab_blanco')
        s.caja((x, techo - .022, -41.55), (1.16, .02, .56), 'lab_panel')
        luz('Lab', (x, techo - .06, -41.55), 760, (.86, .95, 1), 7, tam=(1.1, .52))
    # La luz que sale por el cristal hacia el cuarto del jugador.
    luz('LabDerrame', (35.45, 1.7, -39.62), 480, (.86, .95, 1), 9, tam=(5.2, 1.3), mira=(-28, 0))
    # Encimera del fondo con armarios, aparatos y estantes.
    e = Pieza('LabEquipo', (34.9, 0, -42.8))
    zb = -42.86
    e.caja((34.2, .89, zb), (5.2, .045, .66), 'lab_acero', bisel=.006)
    e.caja((34.2, .45, zb - .03), (5.16, .80, .56), 'lab_blanco')
    for i in range(9):
        x = 31.9 + i * .575
        e.caja((x, .48, zb + .258), (.55, .68, .02), 'lab_blanco', bisel=.004)
        e.tubo((x + .2, .42, zb + .29), (x + .2, .56, zb + .29), .007, 'lab_acero', n=8)
    for i, x in enumerate((32.15, 32.85)):
        e.caja((x, 1.16, zb - .06), (.52, .40, .34), 'lab_oscuro', bisel=.02)
        e.panel((x, 1.16, zb + .115), (0, 0, 1), .44, .32, 'lab_monitor' if i else 'lab_camara')
        e.caja((x, .935, zb - .02), (.3, .05, .26), 'lab_oscuro')
    e.caja((32.5, .925, zb + .2), (.46, .022, .16), 'lab_oscuro')
    e.caja((33.75, 1.08, zb - .03), (.5, .34, .42), 'lab_blanco', bisel=.015)               # osciloscopio
    e.panel((33.67, 1.1, zb + .183), (0, 0, 1), .26, .2, 'lab_monitor')
    for i in range(3):
        for j in range(3):
            e.tubo((33.85 + i * .05, 1.02 + j * .07, zb + .18), (33.85 + i * .05, 1.02 + j * .07, zb + .2), .014, 'lab_oscuro', n=10)
    e.tubo((34.5, .912, zb), (34.5, 1.13, zb), .19, 'lab_blanco', r1=.17, n=28)                # centrifugadora
    e.tubo((34.5, 1.13, zb), (34.5, 1.17, zb), .165, 'lab_acero', r1=.12, n=28)
    e.caja((34.5, .98, zb + .185), (.12, .06, .02), 'lab_oscuro')
    for i, x in enumerate((35.0, 35.14, 35.3, 35.42)):
        h = (.2, .14, .24, .12)[i]
        e.tubo((x, .912, zb + .02), (x, .912 + h, zb + .02), .05 - .006 * i, 'lab_frasco', n=16)
        e.tubo((x, .916, zb + .02), (x, .912 + h * .55, zb + .02), .045 - .006 * i, ('lab_ambar', 'lab_carpeta1', 'lab_verde', 'lab_carpeta2')[i], n=16)
    e.caja((35.95, 1.02, zb - .02), (.4, .22, .3), 'lab_blanco', bisel=.012)                  # báscula
    e.caja((36.0, 1.06, zb + .135), (.16, .05, .006), 'lab_verde')
    e.caja((34.2, 1.62, -43.05), (4.9, .03, .30), 'lab_acero')
    e.caja((34.2, 2.05, -43.05), (4.9, .03, .30), 'lab_acero')
    for y in (1.635, 2.065):
        x = 31.85
        while x < 36.5:
            if azar.random() < .16:
                x += azar.uniform(.12, .35)
                continue
            w, h = azar.uniform(.045, .075), azar.uniform(.27, .32)
            e.caja((x, y + h / 2, -43.04), (w, h, .22), str(azar.choice(['lab_carpeta1', 'lab_carpeta2', 'lab_carpeta3', 'lab_oscuro', 'lab_blanco'])))
            e.caja((x, y + h * .66, -42.928), (w * .7, .07, .003), 'lab_blanco')
            x += w + .004
    # Armario de registro con pilotos y la pizarra, a los lados.
    e.caja((37.55, 1.02, -42.78), (1.1, 2.04, .62), 'lab_blanco', bisel=.012)
    for j in range(5):
        y = .35 + j * .34
        e.caja((37.55, y, -42.465), (1.0, .3, .02), 'lab_oscuro', bisel=.004)
        for i in range(8):
            e.caja((37.2 + i * .06, y + .06, -42.452), (.022, .022, .01), str(azar.choice(['lab_verde', 'lab_verde', 'lab_ambar', 'lab_rojo', 'lab_oscuro', 'lab_oscuro'])))
        for i in range(2):
            e.tubo((37.76 + i * .16, y, -42.46), (37.76 + i * .16, y, -42.445), .055, 'lab_acero', n=20)
    e.caja((31.465, 1.65, -41.5), (.03, 1.0, 1.7), 'lab_marco')
    e.panel((31.483, 1.65, -41.5), (1, 0, 0), 1.64, .94, 'lab_pizarra')
    # Puerta lateral y reloj.
    e.caja((38.33, 1.05, -41.1), (.04, 2.1, .95), 'lab_blanco')
    e.caja((38.31, 1.55, -41.1), (.03, .5, .3), 'lab_oscuro')
    e.tubo((38.29, 1.0, -41.48), (38.22, 1.0, -41.48), .02, 'lab_acero')
    e.tubo((36.0, 2.40, -43.16), (36.0, 2.40, -43.12), .17, 'lab_oscuro', n=32)
    e.tubo((36.0, 2.40, -43.13), (36.0, 2.40, -43.115), .155, 'lab_blanco', n=32)
    e.caja((36.0, 2.45, -43.11), (.012, .11, .006), 'lab_oscuro')
    e.caja((36.04, 2.40, -43.11), (.09, .012, .006), 'lab_oscuro')
    # Mesa de control bajo el cristal: micrófono, grabadora, luces.
    c = Pieza('LabControl', (35.4, 0, -40.35))
    c.caja((33.3, .76, -40.31), (1.0, .04, .5), 'lab_acero', bisel=.006)
    c.caja((33.3, .38, -40.27), (.96, .74, .4), 'lab_blanco')
    c.caja((33.2, .81, -40.33), (.62, .07, .3), 'lab_oscuro', bisel=.01)
    for i in range(6):
        c.caja((32.97 + i * .09, .85, -40.36), (.03, .012, .03), ('lab_rojo', 'lab_verde', 'lab_ambar', 'lab_blanco', 'lab_blanco', 'lab_verde')[i])
    c.tubo((33.62, .78, -40.3), (33.62, .80, -40.3), .05, 'lab_oscuro', n=20)
    c.tubo((33.62, .8, -40.3), (33.60, 1.08, -40.36), .006, 'lab_oscuro', n=8)
    c.tubo((33.60, 1.08, -40.36), (33.59, 1.12, -40.42), .014, 'lab_acero', n=12)
    # Piloto de grabación sobre la ventana, por el lado del jugador.
    c.caja((35.45, 2.56, -39.675), (.22, .12, .05), 'lab_marco', bisel=.006)
    c.tubo((35.45, 2.56, -39.652), (35.45, 2.56, -39.63), .022, 'lab_rojo', n=16)
    for p in piezas.values():
        if p is not fuera:
            p.v = [(x, y + ALTO, z) for x, y, z in p.v]
            p.o[1] += ALTO
            p.d['pos'][1] += ALTO
    for l in luces:
        l['p'][1] += ALTO


def cientificos():
    for n, c, r in (('bata', (.70, .73, .73), .9), ('pantalon', (.03, .032, .04), .85), ('boton', (.02, .02, .02), .3), ('azul', (.02, .05, .3), .3),
                    ('tarjeta', (.8, .8, .78), .35), ('rojo', (.45, .02, .02), .5), ('mascarilla', (.36, .56, .64), .9)):
        mat('cien_' + n, c, r)
    mat('cien_gafas', (.8, .9, .9), .02, opaco=.10)
    quienes = (('1', 'Nathan', (1, 1, 1), (33.6, ALTO, -40.95), 6, {}),
               ('2', 'Sophia', (1, 1, 1), (35.45, ALTO, -40.75), 0, dict(gafas=True, mascarilla=True)),
               ('3', 'Nathan', (.84, .80, .77), (37.2, ALTO, -40.95), -8, dict(espejo=True, mascarilla=True, gorro=True)))
    for k, quien, tono, p, giro, ropa in quienes:
        mat('cien_piel' + k, (1, 1, 1), .58, tex=imagen('T_Cientifico' + k, civiles.foto(quien, tono)))
        mm = {n[5:]: mats[n] for n in mats if n.startswith('cien_')}
        mm['piel'], mm['cristal_gafas'] = mats['cien_piel' + k], mats['cien_gafas']
        cu, ca, eje = civiles.cientifico('c' + k, quien, mm, **ropa)
        g = np.radians(giro)
        r = np.array([[np.cos(g), 0, np.sin(g)], [0, 1, 0], [-np.sin(g), 0, np.cos(g)]])
        for lista, nombre, pos, et in ((cu, 'Cientifico' + k, p, None), (ca, 'CientificoCabeza' + k, r @ eje + p, 'cabeza')):
            z = Pieza(nombre, pos, etiqueta=et)
            for o in lista:
                z.objeto(o)
            z.v = [tuple(x) for x in np.array(z.v) @ r.T + p]


# ------------------------------------------------------------------ el exterior de la tienda
CX = -220.0


def coche(p, cx, cz, giro, pintura):
    """Turismo de los noventa, 4,3 m. Se levanta por secciones a lo largo (u) y se le abren los pasos de rueda."""
    #        u      medio ancho, bajo, cintura, techo, medio ancho del techo
    sec = [(-2.13, .60, .42, .62, .62, .55), (-2.08, .74, .30, .80, .80, .66), (-1.85, .80, .24, .88, .92, .70), (-1.45, .835, .22, .90, .945, .70), (-1.30, .84, .22, .905, .96, .69),
           (-.78, .845, .21, .91, 1.35, .57), (-.45, .85, .21, .91, 1.41, .575), (.15, .85, .21, .905, 1.415, .575), (.42, .85, .21, .90, 1.38, .57),
           (1.02, .845, .21, .885, .925, .68), (1.35, .835, .22, .86, .885, .70), (1.80, .80, .24, .79, .81, .68), (2.05, .73, .30, .71, .71, .62), (2.12, .60, .40, .58, .58, .52)]
    us = np.array([s[0] for s in sec])
    fino = np.unique(np.concatenate([us, np.linspace(-2.13, 2.12, 44)]))
    d = np.array([[np.interp(u, us, [s[i] for s in sec]) for i in range(1, 6)] for u in fino])
    filas = []
    for u, (a, y0, y1, y2, at) in zip(fino, d):
        filas.append([(-a * .93, y0), (-a, y0 + .1), (-a * 1.012, (y0 + y1) / 2), (-a * .985, y1 - .03), (-a * .95, y1), (-at, max(y1 + .012, y2 - .035)), (-at * .86, y2 + .012), (0, y2 + .03),
                      (at * .86, y2 + .012), (at, max(y1 + .012, y2 - .035)), (a * .95, y1), (a * .985, y1 - .03), (a * 1.012, (y0 + y1) / 2), (a, y0 + .1), (a * .93, y0)])
    g = np.radians(giro)
    r = np.array([[np.cos(g), 0, np.sin(g)], [0, 1, 0], [-np.sin(g), 0, np.cos(g)]])
    L = lambda v: np.asarray(v, float) @ r.T + (cx, 0, cz)
    n = 15
    v = [(x, y, u) for u, f in zip(fino, filas) for x, y in f]
    ruedas = ((-1.28, .31), (1.30, .31))
    caras, lunas, vanos = [], [], []
    for i in range(len(fino) - 1):
        um = (fino[i] + fino[i + 1]) / 2
        for j in range(n - 1):
            c = [i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j]
            q = np.array([v[k] for k in c]).mean(0)
            if j in (0, 1, 12, 13) and any(np.hypot(q[2] - w, q[1] - .3) < .37 for w, _ in ruedas):
                vanos.append(c)
                continue
            lateral = j in (4, 9) and -1.22 < um < .92 and v[c[1]][1] - v[c[0]][1] > .12
            pilar = any(abs(um - w) < .035 for w in (-.80, -.02))
            luna = j in (6, 7, 5, 8) and (-1.27 < um < -.80 or .44 < um < .99)
            (lunas if (lateral and not pilar) or luna else caras).append(c)
    p.caras(L(v), caras, pintura, suave=True)
    p.caras(L(v), lunas, 'ext_luna', suave=True)
    p.caras(L(np.array(v) * (.9, 1, 1)), vanos, 'ext_negro')
    for i, giro_t in ((0, 1), (len(fino) - 1, -1)):                      # tapas de los extremos
        c = list(range(i * n, i * n + n))
        p.caras(L(v), [c if giro_t < 0 else c[::-1]], pintura)
    for u, ry in ruedas:
        for s in (-1, 1):
            a, b = L([(s * .62, ry, u), (s * .83, ry, u)])
            p.tubo(a, b, ry, 'ext_goma', n=26)
            a, b = L([(s * .80, ry, u), (s * .838, ry, u)])
            p.tubo(a, b, .20, 'ext_llanta', r1=.185, n=20)
            a, b = L([(s * .83, ry, u), (s * .85, ry, u)])
            p.tubo(a, b, .055, 'ext_negro', n=14)
    def bulto(c, t, m, b=.012):
        p.caja(L([c])[0], t, m, giro=giro, bisel=b)
    bulto((0, .43, 2.09), (1.50, .17, .16), 'ext_plastico', .04)
    bulto((0, .43, -2.10), (1.50, .18, .16), 'ext_plastico', .04)
    for s in (-1, 1):
        bulto((s * .53, .63, 2.045), (.30, .12, .10), 'ext_faro')
        bulto((s * .59, .72, -2.055), (.24, .15, .09), 'ext_piloto')
        bulto((s * .93, .96, .72), (.15, .11, .08), pintura, .02)
        for u in (-.16, .52):
            bulto((s * .862, .78, u - .5), (.03, .025, .15), 'ext_plastico', .006)
    bulto((0, .62, 2.075), (.68, .09, .05), 'ext_negro', .006)
    bulto((0, .58, -2.115), (.50, .11, .02), 'ext_matricula', .003)
    bulto((0, .43, 2.18), (.50, .11, .015), 'ext_matricula', .003)


def arbol(p, x, z, alto, semilla):
    r = np.random.default_rng(semilla)
    tronco = [np.array((x, 0, z), float)]
    for i in range(4):
        tronco.append(tronco[-1] + (r.uniform(-.12, .12), alto * .13, r.uniform(-.12, .12)))
    for i in range(4):
        p.tubo(tronco[i], tronco[i + 1], .15 - i * .025, 'ext_corteza', r1=.125 - i * .025, n=9, tapas=False)
    centros = []
    for i in range(9):
        g, e = r.uniform(0, 2 * np.pi), r.uniform(.1, 1)
        c = tronco[-1] + np.array((np.cos(g) * alto * .22 * e, r.uniform(.02, .42) * alto, np.sin(g) * alto * .22 * e))
        p.tubo(tronco[-1] - (0, .1, 0), c, .05, 'ext_corteza', r1=.012, n=6, tapas=False)
        centros.append((c, alto * r.uniform(.10, .17)))
    # Copa: hojas sueltas, cada una una cara doblada, agrupadas en masas.
    v, f = [], []
    for c, rad in centros:
        for _ in range(330):
            d = r.normal(size=3)
            d /= np.linalg.norm(d)
            q = c + d * rad * r.uniform(.55, 1.1) * (1, .8, 1)
            a = r.normal(size=3); a /= np.linalg.norm(a)
            b = np.cross(a, d + r.normal(size=3) * .5); b /= np.linalg.norm(b) + 1e-6
            t = r.uniform(.07, .13)
            k = len(v)
            v += [q - a * t, q + b * t * .5, q + a * t, q - b * t * .5]
            f += [[k, k + 1, k + 2, k + 3], [k + 3, k + 2, k + 1, k]]
    p.caras(v, f, 'ext_hoja')


def farola(p, x, z, alto=7.2, brazo=1, luz_n=34000):
    p.tubo((x, 0, z), (x, .5, z), .11, 'ext_poste', r1=.09, n=14)
    p.tubo((x, .5, z), (x, alto, z), .07, 'ext_poste', r1=.045, n=14)
    p.tubo((x, alto - .1, z), (x, alto + .15, z + brazo * 1.1), .035, 'ext_poste', n=10)
    p.caja((x, alto + .13, z + brazo * 1.35), (.28, .11, .62), 'ext_poste', bisel=.03)
    p.caja((x, alto + .07, z + brazo * 1.38), (.2, .03, .44), 'ext_sodio')
    luz('Farola', (x, alto - .05, z + brazo * 1.38), luz_n, (1, .66, .34), 19, foco=150)


def exterior():
    # --- texturas
    n = 1024
    f = sum(ruido(n, 5 * 2 ** i, 60 + i) * .6 ** i for i in range(8))
    f = (f - f.mean()) / f.std()
    grano = azar.random((n, n))
    asf = .165 + .020 * f + .055 * (grano > .93) - .035 * (grano < .10)
    grieta = np.abs(sum((ruido(n, 4 * 2 ** i, 80 + i) - .5) * .55 ** i for i in range(5)))
    asf -= .09 * np.clip(1 - grieta / .006, 0, 1) * (ruido(n, 3, 91) > .45)
    asfalto = imagen('T_Asfalto_Lucero', np.repeat(asf[..., None], 3, 2) * (1, 1, 1.03))
    celo = imagen('T_Cielo_Lucero', cielo())
    casas = [fachada(11, 5, 6, (.50, .40, .32)), fachada(12, 4, 5, (.46, .45, .42)), fachada(13, 6, 6, (.42, .33, .28))]
    # --- materiales
    mat('ext_asfalto', (1, 1, 1), .82, tex=asfalto, uv=.22)
    mat('ext_pintura', (.62, .62, .58), .7)
    mat('ext_bordillo', (.36, .35, .33), .85)
    mat('ext_acera', (.30, .29, .275), .85, tex=asfalto, uv=.5)
    defs['X_ext_acera']['color'] = [2.2, 2.1, 2.0]
    mat('ext_cesped', (.030, .055, .018), .95)
    mat('ext_hoja', (.035, .075, .022), .75)
    mat('ext_corteza', (.075, .055, .04), .95)
    mat('ext_poste', (.09, .095, .10), .45, .7)
    mat('ext_sodio', (1, .7, .4), .5, emite=(48, 30, 13))
    mat('ext_goma', (.018, .018, .018), .85)
    mat('ext_llanta', (.42, .43, .44), .35, .9)
    mat('ext_negro', (.012, .012, .013), .7)
    mat('ext_plastico', (.035, .036, .038), .55)
    mat('ext_luna', (.012, .016, .018), .06)
    mat('ext_faro', (.62, .64, .66), .12, .2)
    mat('ext_piloto', (.32, .012, .01), .2)
    mat('ext_matricula', (.7, .7, .68), .4)
    for i, c in enumerate(((.30, .31, .32), (.16, .02, .02), (.02, .045, .10), (.55, .55, .52), (.03, .07, .05))):
        mat('ext_chapa%d' % i, c, .24, .35)
    mat('ext_tejado', (.10, .085, .08), .9)
    mat('ext_cielo', (1, 1, 1), 1., tex=celo, brillo_tex=10.)
    for i, (a, e) in enumerate(casas):
        mat('ext_casa%d' % i, (1, 1, 1), .85, tex=imagen('T_Casa%d_Lucero' % i, np.clip(a * .55 + e, 0, 1) ** .8), brillo_tex=2.4)
    mat('ext_aluminio', (.05, .048, .045), .35, .8)
    mat('ext_cristal', (.75, .85, .82), .03, opaco=.08)
    mat('ext_cartel', (.75, .73, .66), .6, tex=cartel())
    mat('ext_candado', (.12, .10, .03), .35, .8)

    # --- suelo: aparcamiento, calle y aceras
    s = Pieza('LuceroSuelo', (CX, 0, -10), sombra=False)
    def plano(xa, xb, za, zb, y, m, paso=12.):
        for a in np.arange(xa, xb - 1e-6, paso):
            for b in np.arange(za, zb - 1e-6, paso):
                c, e = min(a + paso, xb), min(b + paso, zb)
                s.caras([(a, y, b), (a, y, e), (c, y, e), (c, y, b)], [[0, 1, 2, 3][::-1]], m)
    plano(CX - 88, CX + 88, -26, 18.3, 0, 'ext_asfalto')
    plano(CX - 88, CX + 88, -78, -26, -.02, 'ext_asfalto')
    for xa, xb in ((CX - 88, CX - 18.05), (CX + 18.05, CX + 88)):                                 # a los lados de la tienda
        plano(xa, xb, 18.3, 60, .02, 'ext_acera')
    def linea(xa, za, xb, zb, ancho=.12):
        d = np.array((xb - xa, zb - za), float)
        l = np.linalg.norm(d)
        s.caja(((xa + xb) / 2, .004, (za + zb) / 2), (ancho, .008, l), 'ext_pintura', giro=np.degrees(np.arctan2(d[0], d[1])))
    for i in range(-15, 16):
        x = CX + i * 2.6
        linea(x, -8.6, x, 1.4)
        if abs(i) > 5:
            linea(x, 10.2, x, 15.2)
    linea(CX - 39, -3.6, CX + 39, -3.6)
    for x in np.arange(CX - 86, CX + 86, 5.):                                                       # eje de la calle
        s.caja((x, -.014, -33), (2.4, .012, .13), 'ext_pintura')
    for z0, z1 in ((-22.6, -19.2), (-46.5, -42.6)):
        s.caja((CX, .06, (z0 + z1) / 2), (176, .16, z1 - z0), 'ext_acera')
        for z in (z0, z1):
            s.caja((CX, .075, z), (176, .17, .16), 'ext_bordillo')
    s.caja((CX, .07, -17.6), (80, .2, 1.7), 'ext_bordillo')
    s.caja((CX, .16, -17.6), (79.7, .06, 1.4), 'ext_cesped')
    for i in range(4):                                                                              # paso de peatones a la puerta
        s.caja((CX - 1.35 + i * .9, .004, 6), (.45, .008, 3.4), 'ext_pintura')

    # --- vegetación, farolas, coches
    v = Pieza('LuceroVerde', (CX, 0, -17))
    for i in range(11):
        arbol(v, CX - 37 + i * 7.4 + azar.uniform(-.8, .8), -17.6, azar.uniform(5.2, 7.2), 200 + i)
    for i in range(12):
        arbol(v, CX - 80 + i * 14.5, -44.4, azar.uniform(5.5, 7.5), 300 + i)
    p = Pieza('LuceroFarolas', (CX, 0, -5))
    for x in (-26, -9, 9, 26):
        farola(p, CX + x, -3.6, brazo=1 if x in (-26, 9) else -1)
    for x in (-60, -30, 0, 30, 60):
        farola(p, CX + x, -42.9, 7.8, 1, 26000)
    c = Pieza('LuceroCoches', (CX, 0, 0))
    for x, z, g, m in ((-14.3, -1.1, 180, 0), (-3.9, -1.0, 2, 3), (6.5, -1.2, 179, 1), (9.1, -1.1, 1, 4), (22.1, -1.0, 181, 2), (-6.5, -6.1, 0, 2), (14.3, -6.2, 178, 0),
                       (-19.5, -6.1, 1, 1), (-31, -28.6, 90, 3), (12, -28.5, 91, 4), (27, -37.6, -90, 0), (-12, -37.5, -91, 2)):
        coche(c, CX + x, z, g, 'ext_chapa%d' % m)

    # --- edificios al otro lado de la calle y cerrando los lados
    b = Pieza('LuceroCasas', (CX, 0, -55))
    def casa(xa, xb, z, fondo, alto, i, repite):
        b.panel(((xa + xb) / 2, alto / 2, z), (0, 0, 1), xb - xa, alto, 'ext_casa%d' % i, repite)
        for x, k in ((xa, -1), (xb, 1)):
            b.panel((x, alto / 2, z - fondo / 2), (k, 0, 0), fondo, alto, 'ext_casa%d' % i, repite * .5)
        b.caja(((xa + xb) / 2, alto + .2, z - fondo / 2), (xb - xa + .5, .4, fondo + .5), 'ext_tejado')
        for _ in range(3):
            xx = azar.uniform(xa + 1, xb - 1)
            b.caja((xx, alto + .9, z - fondo * azar.uniform(.3, .7)), (azar.uniform(.5, 1.2), 1.4, .7), 'ext_tejado')
    x = CX - 74
    for i, (w, h, t) in enumerate(((17, 15.5, 0), (14, 12.5, 1), (19, 18.6, 2), (13, 12.6, 1), (18, 15.6, 0), (15, 18.4, 2), (17, 12.4, 1), (16, 15.3, 0), (14, 18.5, 2))):
        casa(x, x + w, -47.5 - (i % 3) * .4, 11, h, t, max(1, round(w / 15)))
        x += w + (1.2 if i % 4 != 2 else 5)

    # --- el cielo: media esfera que mira hacia dentro
    d = Pieza('LuceroCielo', (CX, 0, -5), sombra=False)
    R, na, ne = 88., 96, 28
    vs, uv, fs = [], [], []
    for j in range(ne + 1):
        e = np.pi / 2 * j / ne
        for i in range(na + 1):
            a = 2 * np.pi * i / na
            vs.append((CX + R * np.cos(e) * np.sin(a), -1.5 + R * np.sin(e), -5 + R * np.cos(e) * np.cos(a)))
            uv.append((i / na, j / ne))
    for j in range(ne):
        for i in range(na):
            k = j * (na + 1) + i
            fs.append([k, k + 1, k + na + 2, k + na + 1])
    d.caras(vs, fs, 'ext_cielo', uv=uv, suave=True)

    # --- la puerta, cerrada: dos hojas de aluminio, tiradores y cadena
    p = Pieza('LuceroPuerta', (CX, 0, 19.77), choca=False)
    for s_ in (-1, 1):
        c_ = CX + s_ * .6
        for x in (c_ - .565, c_ + .565):
            p.caja((x, 1.3, 19.77), (.065, 2.6, .05), 'ext_aluminio', bisel=.004)
        for y, h in ((.07, .14), (1.02, .07), (2.55, .10)):
            p.caja((c_, y, 19.77), (1.07, h, .046), 'ext_aluminio', bisel=.004)
        for z in (-1, 1):
            xt = CX + s_ * .13
            p.tubo((xt, .86, 19.77 + z * .075), (xt, 1.42, 19.77 + z * .075), .014, 'lab_acero', n=12)
            for y in (.92, 1.36):
                p.tubo((xt - s_ * .06, y, 19.77 + z * .03), (xt, y, 19.77 + z * .075), .009, 'lab_acero', n=8)
    # Cadena entre los tiradores de dentro, con candado.
    for k in range(3):
        pts = [np.array((CX + .16 * np.cos(t), 1.13 + .055 * np.sin(t) + (k - 1) * .028 - .03 * np.cos(t) ** 2, 19.845 + .032 * np.sin(t * 2 + k))) for t in np.linspace(0, 2 * np.pi, 27)]
        for a, b2 in zip(pts, pts[1:]):
            p.tubo(a, b2, .0062, 'lab_acero', n=6)
    p.caja((CX + .01, 1.03, 19.885), (.055, .05, .022), 'ext_candado', bisel=.005)
    for x in (-.015, .035):
        p.tubo((CX + x, 1.05, 19.885), (CX + x, 1.09, 19.885), .005, 'lab_acero', n=8)
    p.tubo((CX - .015, 1.09, 19.885), (CX + .035, 1.09, 19.885), .005, 'lab_acero', n=8)
    # Cartel de horario, por dentro: CERRADO hacia la calle no se ve; hacia la tienda, sí.
    p.panel((CX + .62, 1.59, 19.80), (0, 0, 1), .4, .28, 'ext_cartel')
    p.panel((CX + .62, 1.59, 19.798), (0, 0, -1), .4, .28, 'ext_cartel')
    q = Pieza('LuceroPuertaCristal', (CX, 1.3, 19.77), transparente=True, sombra=False)
    for s_ in (-1, 1):
        for y, h in ((.555, .84), (1.775, 1.45)):
            q.caja((CX + s_ * .6, y, 19.77), (1.07, h, .012), 'ext_cristal')


def cartel():
    """CERRADO, compuesto con la tipografía que trae Blender."""
    w, h = 512, 360
    a = np.ones((h, w, 3)) * (.93, .9, .82)
    a[12:18, 12:-12] = a[-18:-12, 12:-12] = a[12:-12, 12:18] = a[12:-12, -18:-12] = (.55, .05, .04)
    def texto(t, y, tam, col):
        c = bpy.data.curves.new('t', 'FONT')
        c.body, c.align_x, c.align_y, c.size = t, 'CENTER', 'CENTER', tam
        o = bpy.data.objects.new('t', c)
        bpy.context.collection.objects.link(o)
        bpy.context.view_layer.update()
        m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        m.calc_loop_triangles()
        p = np.array([(x.co.x + w / 2, h - (x.co.y + (h - y))) for x in m.vertices])
        for tr in m.loop_triangles:
            q = p[list(tr.vertices)]
            lo, hi = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int) + 1
            yy, xx = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]
            e = [(q[(i + 1) % 3][0] - q[i][0]) * (yy - q[i][1]) - (q[(i + 1) % 3][1] - q[i][1]) * (xx - q[i][0]) for i in range(3)]
            d = np.all([k >= -.5 for k in e], 0) | np.all([k <= .5 for k in e], 0)
            a[yy[d], xx[d]] = col
        bpy.data.objects.remove(o)
    texto('CERRADO', 130, 104, (.6, .05, .04))
    texto('Disculpen las molestias', 236, 40, (.12, .12, .12))
    texto('Almacenes Lucero', 296, 34, (.12, .12, .12))
    return imagen('T_Cerrado_Lucero', a)


laboratorio()
cientificos()
exterior()
# Para que la puerta de cinta de la pared del fondo se vea desde lejos.
luz('Cinta', (-221.6, 3.6, 41.2), 1100, (1, .9, .72), 5.5, sombra=False, foco=100, mira=(-48, 0))
sillas = modelar_muebles.sillas(Pieza, mat)
modelar_muebles.rotas(Pieza, mat, SALIDA / 'rotas.json')
modelar_terminal.terminal(bpy, Pieza, mat, imagen, luz, ruido, defs)
partes = {n: p.acabar() for n, p in piezas.items()}
(SALIDA / 'muebles_medidas.json').write_text(json.dumps({n: [np.min(p.v, 0).tolist(), np.max(p.v, 0).tolist()] for n, p in sillas.items()}), encoding='utf8')
glb.escribir(SALIDA / 'nuevas.glb', partes)
(SALIDA / 'nuevas.json').write_text(json.dumps(dict(
    materiales={k: v for k, v in defs.items() if any(q['mat'] == k for p in partes.values() for q in p)},
    piezas={n: p.d for n, p in piezas.items()}, luces=luces), ensure_ascii=False, indent=1), encoding='utf8')
for n, p in partes.items():
    print('PIEZA', n, sum(len(q['tri']) for q in p), 'triángulos')

if '--ver' in sys.argv:
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'
    pr.get_devices()
    for d in pr.devices:
        d.use = True
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'GPU', 48, True
    s.cycles.sample_clamp_indirect = 6
    s.world = bpy.data.worlds.new('w')
    for l in luces:
        k = 'AREA' if l['tam'] else 'SPOT' if l['foco'] else 'POINT'
        d = bpy.data.lights.new('l', k)
        d.energy, d.color = l['lumenes'] / 683 * 6, l['color']
        if k == 'AREA':
            d.shape, d.size, d.size_y = 'RECTANGLE', *l['tam']
        if k == 'SPOT':
            d.spot_size, d.spot_blend = np.radians(l['foco']), .5
        o = bpy.data.objects.new('l', d)
        o.location = personas.B(np.array(l['p']))
        bpy.context.collection.objects.link(o)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    bpy.context.collection.objects.link(cam)
    s.camera = cam
    s.view_settings.view_transform = 'AgX'
    s.render.resolution_x, s.render.resolution_y = 1280, 720
    (RAIZ / 'Saved/vistas_modelos').mkdir(parents=True, exist_ok=True)
    # Las sillas, en fila y lejos de lo demás.
    for i, n in enumerate(sillas):
        o = next(o for o in bpy.data.objects if o.name.startswith('Mueble_' + n))
        o.location = (300 + i * .9, 300, 0)
        o.rotation_euler.z = .5
    for x, e in ((299.5, 260), (304, 160)):
        d = bpy.data.lights.new('k', 'AREA')
        d.energy, d.size = e, 2
        o = bpy.data.objects.new('k', d)
        o.location = (x, 303, 3)
        o.rotation_euler = (Vector((301.3, 300, .3)) - o.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.collection.objects.link(o)
    for n, a, b, f, ev in (('terminal_mando', (39.0, 1.52, -38.1), (39.13, 1.40, -38.7), 26, 1.8), ('terminal_teclado', (37.3, 1.25, -38.45), (37.3, .78, -38.95), 26, 1.5), ('terminal_detras', (38.35, 1.45, -39.25), (37.4, .95, -39.5), 22, 1.8),
                           ('terminal_tunel', (39.9, 1.55, -37.75), (40.05, 1.25, -39.5), 24, 1.8), ('terminal', (38.0, 1.65, -35.6), (38.75, 1.35, -39.7), 24, 1.5), ('terminal_mesa', (37.75, 1.5, -38.1), (37.35, 1.0, -39.3), 26, 1.5),
                           ('terminal_maquina', (39.2, 1.6, -37.4), (39.95, 1.35, -39.2), 24, 1.5), ('terminal_lado', (36.6, 1.5, -38.0), (39.3, 1.4, -39.4), 26, 1.5),
                           ('sillas', (301.3, 1.3, 303.6), (301.35, .42, 300), 40, 0), ('lab', (35.5, 1.62, -36.2), (35.45, 2.9, -41), 24, 1.2), ('lab_cerca', (34.4, 1.62, -38.2), (34.0, 2.9, -41.2), 30, 1.2),
                           ('tienda_puerta', (CX, 1.62, 23.4), (CX, 1.7, 0), 24, 1.6), ('tienda_calle', (CX - 9, 1.62, 21.5), (CX + 4, 1.8, -10), 24, 1.6),
                           ('coche', (CX + 3.5, 1.5, 4.5), (CX + 7.6, .7, -1), 35, 1.6)):
        if '--solo' in sys.argv and sys.argv[sys.argv.index('--solo') + 1] not in n:
            continue
        for o in bpy.data.objects:
            if o.name.startswith('TermLama'):
                o.hide_render = 'tunel' in n
            if o.name.startswith('TermPaquete'):
                o.location.y = -38.75 if 'tunel' in n else -41.5
            if o.name.startswith('TermTapa'):
                o.hide_render = True
        cam.location = personas.B(np.array(a))
        cam.rotation_euler = (Vector(personas.B(np.array(b))) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = f
        s.view_settings.exposure = ev
        s.render.filepath = str(RAIZ / f'Saved/vistas_modelos/{n}.png')
        bpy.ops.render.render(write_still=True)
