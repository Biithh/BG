"""Las placas aprobadas, como mallas para el juego. En un Blender sin ventana:
blender -b --factory-startup -P exportar_juego.py   ->   Assets/Placas/placas.bytes

Por variante: nv, ni; posición3, normal3, uv2, color4 (a = 1: cara vista, con la textura del techo; .75: además
empapada); índices.
Origen en el centro de la casilla y a la altura del techo, con los ejes de Unity."""
import math, struct
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

AQUI = Path(__file__).resolve().parent
DESTINO = AQUI.parents[1] / 'Assets' / 'Placas'
ESCALA = .5 / .6                     # se modelaron con casilla de 60 cm y la del juego es de 50
bpy.context.scene.name = 'BG_Placas'
fuente = AQUI / 'placas.py'
m = {'__file__': str(fuente), 'PASO': 'montar'}
exec(compile(fuente.read_text(encoding='utf-8'), str(fuente), 'exec'), m)
H = m['H']
objetos = bpy.data.scenes['BG_Placas'].collection.all_objects

PLANOS = dict(Dorso=(.17, .15, .11), Canto=(.36, .32, .23), Roto=(.52, .47, .35), CableNegro=(.008, .008, .008),
              CableGris=(.30, .29, .25), CableRojo=(.22, .012, .006), Cobre=(.55, .24, .09))
VARIANTES = [   # nombre, centro de su casilla en la escena, piezas
    ('colgando', (-.9, .3), ['colgando']),
    ('corrida', (-.3, -.3), ['corrida']),
    ('esquina', (.9, -.3), ['esquina']),
    ('partida', (.9, .3), ['partida_colgando', 'partida_puesta'] + [f'esquirla{k}' for k in range(9)]),
    ('hundida', (-.9, 1.5), ['hundida']),
    ('abierta', (.3, .9), ['cable_negro', 'cable_gris'] + [f'{n}{k}' for n in ('hilo', 'cobre') for k in range(3)]),
]


class Malla:
    def __init__(self):
        self.v, self.i, self.vistos = [], [], {}

    def vertice(self, p, n, uv, color):
        clave = tuple(round(x, 4) for x in (*p, *n, *uv, *color))
        if clave not in self.vistos:
            self.vistos[clave] = len(self.v)
            self.v.append((p, n, uv, color))
        return self.vistos[clave]

    def triangulo(self, tres):
        """tres = [(p, n, uv, color)] en ejes de Blender; al pasar a los de Unity se invierte el giro."""
        ids = [self.vertice((p[0], p[2], p[1]), (n[0], n[2], n[1]), uv, c) for p, n, uv, c in tres]
        self.i += ids[::-1]


def pieza(malla, o, centro):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mundo = o.matrix_world
    giro = mundo.to_3x3().inverted_safe().transposed()
    normales = [Vector(n.vector) for n in me.corner_normals]
    uv = me.uv_layers.active.data if me.uv_layers else None
    for t in me.loop_triangles:
        nombre = me.materials[t.material_index].name.split('.')[0].removeprefix('PLA_')
        vista = nombre.startswith('Frente')
        color = (1., 1., 1., .75 if 'Humeda' in nombre else 1.) if vista else (*PLANOS[nombre], 0.)
        panza = 1.6 if o.name == 'hundida' else 1.            # en el juego, con menos luz, la comba se ve poco
        tres = []
        for lp, v in zip(t.loops, t.vertices):
            p = mundo @ me.vertices[v].co
            z = (p.z - H) * ESCALA
            p = ((p.x - centro[0]) * ESCALA, (p.y - centro[1]) * ESCALA, z * panza if z < 0 else z)
            n = (giro @ normales[lp]).normalized()
            tres.append((p, tuple(n), tuple(uv[lp].uv) if vista and uv else (0., 0.), color))
        malla.triangulo(tres)
    ev.to_mesh_clear()


def cuadro(malla, esquinas, color):
    """Cara plana mirando según el orden de sus esquinas."""
    a, b, c, d = map(Vector, esquinas)
    n = tuple((b - a).cross(c - a).normalized())
    for tres in ((a, b, c), (a, c, d)):
        malla.triangulo([(tuple(p), n, (0., 0.), color) for p in tres])


def tubo(malla, a, z, radio, color, lados):
    a, z = Vector(a), Vector(z)
    d = (z - a).normalized()
    u = d.orthogonal().normalized()
    w = d.cross(u)
    for k in range(lados):
        n0, n1 = (u * math.cos(t) + w * math.sin(t) for t in (2 * math.pi * k / lados, 2 * math.pi * (k + 1) / lados))
        p = [(a + n0 * radio, n0), (a + n1 * radio, n1), (z + n1 * radio, n1), (z + n0 * radio, n0)]
        for tres in ((0, 1, 2), (0, 2, 3)):
            malla.triangulo([(tuple(p[i][0]), tuple(p[i][1]), (0., 0.), color) for i in tres])


def falso_techo(malla):
    """Lo que se ve por el hueco: caja cerrada mirando hacia dentro, un conducto, una tubería y un tirante."""
    L, A, B = .60, .012, .42
    losa = (.10, .095, .085, 0.)
    cuadro(malla, [(-L, -L, B), (-L, L, B), (L, L, B), (L, -L, B)], losa)                  # forjado, mira abajo
    for x, y, x2, y2 in ((-L, -L, -L, L), (-L, L, L, L), (L, L, L, -L), (L, -L, -L, -L)):
        cuadro(malla, [(x, y, A), (x2, y2, A), (x2, y2, B), (x, y, B)], losa)
    galva = (.30, .31, .31, 0.)
    tubo(malla, (.17, -L, .23), (.17, L, .23), .095, galva, 18)
    for y in (-.3, .1, .45):
        tubo(malla, (.17, y, .23), (.17, y + .012, .23), .100, galva, 18)
    tubo(malla, (-L, .16, .11), (L, .16, .11), .013, galva, 8)
    tubo(malla, (-L, -.19, .15), (L, -.17, .15), .007, (.008, .008, .008, 0.), 8)
    tubo(malla, (-.245, -.245, 0), (-.235, -.24, B), .0018, galva, 5)


DESTINO.mkdir(exist_ok=True)
with open(DESTINO / 'placas.bytes', 'wb') as f:
    f.write(struct.pack('<i', len(VARIANTES)))
    for nombre, centro, piezas in VARIANTES:
        malla = Malla()
        for p in piezas:
            pieza(malla, objetos[p], centro)
        falso_techo(malla)
        f.write(struct.pack('<ii', len(malla.v), len(malla.i)))
        for k in range(4):
            for v in malla.v:
                f.write(struct.pack(f'<{len(v[k])}f', *v[k]))
        f.write(struct.pack(f'<{len(malla.i)}i', *malla.i))
        zs = [v[0][1] for v in malla.v]
        print(f'{nombre}: {len(malla.v)} vértices, {len(malla.i) // 3} triángulos, baja {-min(zs):.3f} m')
