# Animaciones de trepar y saltar del explorador, construidas sobre su esqueleto.
#   blender -b Blender/Explorador_BG.blend --python-exit-code 1 -P Blender/Trepar/trepar.py -- <carpeta> [clip ...] [--cada N]
# Escribe fotogramas PNG (vista del jugador y vista exterior) en <carpeta>. No guarda el .blend.
#
# Coordenadas de las claves, en metros: x = izquierda, f = delante, z = arriba.
# h = altura del objeto, d = distancia a su cara al empezar.
import bpy, math, os, sys
from mathutils import Vector, Quaternion, Matrix

sys.path.insert(0, os.path.join(os.path.dirname(bpy.data.filepath)))
import marchas
from marchas import PADRE, X, Z

FPS = 30
Y = Vector((0, 1, 0))
R = marchas.reposo()


def P(x, f, z):
    return Vector((x, -f, z))


# ---------------------------------------------------------------- curvas
def curva(claves):
    """Hermite monótona: pasa por las claves sin rebasarlas; dos claves iguales quedan clavadas."""
    ts = [t for t, _ in claves]
    escalar = not isinstance(claves[0][1], tuple)
    vs = [(v,) if escalar else v for _, v in claves]
    n, dim = len(ts), len(vs[0])
    m = [[0.0] * dim for _ in range(n)]
    for k in range(1, n - 1):
        h0, h1 = ts[k] - ts[k - 1], ts[k + 1] - ts[k]
        for i in range(dim):
            a, b = (vs[k][i] - vs[k - 1][i]) / h0, (vs[k + 1][i] - vs[k][i]) / h1
            if a * b > 0:
                w0, w1 = 2 * h1 + h0, h1 + 2 * h0
                m[k][i] = (w0 + w1) / (w0 / a + w1 / b)

    def en(t):
        if t <= ts[0]:
            r = vs[0]
        elif t >= ts[-1]:
            r = vs[-1]
        else:
            k = max(j for j in range(n - 1) if ts[j] <= t)
            h = ts[k + 1] - ts[k]
            u = (t - ts[k]) / h
            u2, u3 = u * u, u * u * u
            r = [vs[k][i] * (2 * u3 - 3 * u2 + 1) + m[k][i] * h * (u3 - 2 * u2 + u)
                 + vs[k + 1][i] * (-2 * u3 + 3 * u2) + m[k + 1][i] * h * (u3 - u2) for i in range(dim)]
        return r[0] if escalar else tuple(r)
    return en


def montar(nombre, titulo, h, d, claves):
    base = dict(incl=[(0, 2)], pecho=[(0, 2)], giro=[(0, 0)], ladeo=[(0, 0)], mirar=[(0, 8)], roll=[(0, 0)],
                sueltaI=[(0, 1)], sueltaD=[(0, 1)], manoI=[(0, (.25, .1, .9))], manoD=[(0, (-.25, .1, .9))],
                brazoI=[(0, 0)], brazoD=[(0, 0)], alza=[(0, 0)], puntaI=[(0, 0)], puntaD=[(0, 0)],
                rodI=[(0, .12)], rodD=[(0, .12)], hombro=[(0, 0)], atras=[(0, 0)], sube=[(0, 0)])
    base.update(claves)
    fin = max(k[-1][0] for k in base.values())
    return dict(nombre=nombre, titulo=titulo, h=h, d=d, fin=fin, **{'c': {n: curva(k) for n, k in base.items()}})


DE_PIE = .975
PIE = .151      # altura del tobillo con la suela apoyada


# ---------------------------------------------------------------- los movimientos
def escalon(h=.45, d=.40):
    """Objeto bajo: se sube con una zancada, sin manos."""
    s = h + PIE
    return montar('escalon', 'Caja de 0,45 m: subir de una zancada', h, d, dict(
        cad=[(0, (0, .06, DE_PIE)), (.22, (-.05, .07, .93)), (.42, (-.07, .11, .92)), (.60, (-.03, .21, .94)),
             (.82, (.03, d + .06, DE_PIE + h * .36)), (1.03, (.05, d + .18, h + .87)), (1.19, (.02, d + .22, h + .89)),
             (1.42, (0, d + .26, h + .955)), (1.62, (0, d + .26, h + DE_PIE))],
        pieI=[(0, (.15, .06, PIE)), (.20, (.15, .06, PIE)), (.34, (.16, .14, h * .75 + PIE)),
              (.47, (.15, d + .04, h + .29)), (.60, (.15, d + .22, s)), (1.62, (.15, d + .22, s))],
        pieD=[(0, (-.15, .06, PIE)), (.62, (-.15, .06, PIE)), (.76, (-.15, .10, .22)), (.97, (-.18, .20, h * .8 + .23)),
              (1.13, (-.18, d + .08, h + .31)), (1.32, (-.15, d + .28, s)), (1.62, (-.15, d + .28, s))],
        puntaI=[(0, 0), (.20, 0), (.34, 22), (.48, -10), (.60, 0)],
        puntaD=[(0, 0), (.54, 0), (.70, 32), (.80, 40), (.97, 46), (1.13, 12), (1.32, 0)],
        incl=[(0, 2), (.22, 8), (.60, 17), (.82, 24), (1.03, 18), (1.42, 6), (1.62, 2)],
        pecho=[(0, 2), (.22, 9), (.60, 21), (.82, 30), (1.03, 21), (1.42, 8), (1.62, 3)],
        ladeo=[(0, 0), (.40, 3), (.82, -2), (1.18, 0)],
        mirar=[(0, 8), (.24, 34), (.60, 42), (1.03, 27), (1.62, 9)],
        roll=[(0, 0), (.42, -1.8), (.86, 1.6), (1.38, 0)],
        brazoI=[(0, 0), (.42, -.15), (.82, .10), (1.18, -.02), (1.62, 0)],
        brazoD=[(0, 0), (.42, .17), (.82, -.04), (1.18, .08), (1.62, 0)],
        alza=[(0, 0), (.60, .05), (.96, .04), (1.62, 0)],
        atras=[(0, 0), (.24, .08), (.60, .12), (1.03, .08), (1.42, 0)]))


def mesa(h=.80, d=.45):
    """Altura de mesa: manos al borde, impulso, pierna por un lado y arriba."""
    s = h + PIE
    return montar('mesa', 'Mesa de 0,80 m: apoyar manos e impulsarse', h, d, dict(
        cad=[(0, (0, .06, DE_PIE)), (.17, (0, .04, .83)), (.31, (0, .08, .82)), (.47, (0, .14, .97)),
             (.63, (.02, .18, h + .21)), (.83, (.07, .27, h + .23)), (1.01, (.10, d + .01, h + .34)),
             (1.20, (.05, d + .17, h + .45)), (1.39, (.02, d + .28, h + .68)), (1.62, (0, d + .35, h + .945)),
             (1.80, (0, d + .36, h + DE_PIE))],
        sueltaI=[(0, 1), (.05, 1), (.29, 0), (.86, 0), (1.14, 1)],
        sueltaD=[(0, 1), (.08, 1), (.32, 0), (.94, 0), (1.22, 1)],
        manoI=[(0, (.25, d - .10, h + .20)), (.20, (.25, d - .06, h + .15)), (.29, (.27, d + .09, h + .04)),
               (.86, (.27, d + .09, h + .04)), (1.02, (.29, d + .06, h + .14))],
        manoD=[(0, (-.25, d - .10, h + .20)), (.22, (-.25, d - .06, h + .15)), (.32, (-.27, d + .10, h + .04)),
               (.94, (-.27, d + .10, h + .04)), (1.10, (-.29, d + .07, h + .14))],
        hombro=[(0, 0), (.31, -.015), (.66, .03), (.9, .02), (1.2, 0)],
        pieI=[(0, (.15, .06, PIE)), (.42, (.15, .06, PIE)), (.54, (.17, .10, .28)), (.69, (.36, .24, h + .01)),
              (.80, (.43, d - .02, h + .25)), (.93, (.41, d + .12, s)), (1.25, (.41, d + .12, s)),
              (1.38, (.29, d + .24, h + .27)), (1.54, (.16, d + .36, s)), (1.80, (.16, d + .36, s))],
        pieD=[(0, (-.15, .06, PIE)), (.47, (-.15, .06, PIE)), (.57, (-.16, .10, .26)), (.73, (-.17, .13, .47)),
              (.91, (-.19, .21, h * .8 + .08)), (1.10, (-.20, d - .06, h + .26)), (1.24, (-.17, d + .15, h + .28)),
              (1.37, (-.14, d + .33, s)), (1.80, (-.14, d + .33, s))],
        puntaI=[(0, 0), (.38, 0), (.54, 46), (.69, 30), (.80, -5), (.93, 0), (1.30, 12), (1.45, -8), (1.54, 0)],
        puntaD=[(0, 0), (.40, 0), (.57, 50), (.91, 40), (1.10, 45), (1.24, 10), (1.37, 0)],
        rodI=[(0, .12), (.55, .4), (.80, .95), (1.25, .65), (1.55, .12)],
        rodD=[(0, .12), (1.0, .25), (1.4, .12)],
        incl=[(0, 2), (.17, 22), (.31, 33), (.47, 41), (.65, 45), (.83, 41), (1.01, 40), (1.20, 37), (1.39, 24),
              (1.62, 6), (1.80, 2)],
        pecho=[(0, 2), (.17, 28), (.31, 41), (.47, 50), (.65, 52), (.83, 46), (1.01, 44), (1.20, 40), (1.39, 27),
               (1.62, 6), (1.80, 3)],
        ladeo=[(0, 0), (.65, -4), (.85, -8), (1.05, -5), (1.40, 0)],
        mirar=[(0, 8), (.17, 36), (.32, 44), (.66, 46), (1.01, 44), (1.39, 30), (1.62, 12), (1.80, 8)],
        roll=[(0, 0), (.60, -1.5), (.85, -4.5), (1.05, -3), (1.40, .5), (1.65, 0)],
        atras=[(0, 0), (.17, .16), (.31, .30), (.65, .33), (1.01, .26), (1.39, .08), (1.62, 0)],
        sube=[(0, 0), (.31, .12), (.65, .15), (1.01, .11), (1.39, 0)]))


def alto(h=1.20, d=.42):
    """Altura del pecho: salto para agarrarse, trepar a pulso, rodilla arriba e incorporarse."""
    s = h + PIE
    return montar('alto', 'Mueble de 1,20 m: saltar, agarrarse y trepar', h, d, dict(
        cad=[(0, (0, .06, DE_PIE)), (.21, (0, .02, .78)), (.37, (0, .11, 1.02)), (.48, (0, .17, 1.15)),
             (.62, (0, .16, 1.06)), (.80, (0, .17, 1.19)), (1.06, (0, .20, h + .21)), (1.24, (.06, .27, h + .25)),
             (1.47, (.06, d + .12, h + .40)), (1.67, (.02, d + .23, h + .42)), (1.87, (0, d + .28, h + .62)),
             (2.13, (0, d + .35, h + .95)), (2.32, (0, d + .36, h + DE_PIE))],
        sueltaI=[(0, 1), (.10, 1), (.46, 0), (1.14, 0), (1.44, 1)],
        sueltaD=[(0, 1), (.12, 1), (.49, 0), (1.24, 0), (1.54, 1)],
        manoI=[(0, (.22, d - .12, h + .12)), (.34, (.23, d - .08, h + .17)), (.44, (.27, d + .09, h + .04)),
               (1.14, (.27, d + .09, h + .04)), (1.30, (.29, d + .06, h + .14))],
        manoD=[(0, (-.22, d - .12, h + .12)), (.37, (-.23, d - .08, h + .17)), (.47, (-.27, d + .10, h + .04)),
               (1.24, (-.27, d + .10, h + .04)), (1.40, (-.29, d + .07, h + .14))],
        brazoI=[(0, 0), (.21, -.14), (.33, .16), (1.7, .05), (2.32, 0)],
        brazoD=[(0, 0), (.21, -.14), (.35, .16), (1.8, .05), (2.32, 0)],
        alza=[(0, 0), (.21, .02), (.34, .24), (.6, .2), (1.7, 0)],
        hombro=[(0, 0), (.46, .045), (.62, .05), (1.06, -.03), (1.3, -.02), (1.7, 0)],
        pieI=[(0, (.15, .06, PIE)), (.37, (.15, .07, PIE)), (.47, (.15, .14, .36)), (.63, (.16, d - .20, .56)),
              (.82, (.18, d - .18, .70)), (1.03, (.23, d - .21, h - .30)), (1.24, (.33, d - .15, h + .14)),
              (1.52, (.27, d - .09, h + .12)), (1.72, (.24, d + .10, h + .33)), (1.87, (.17, d + .42, s)),
              (2.32, (.17, d + .42, s))],
        pieD=[(0, (-.15, .06, PIE)), (.39, (-.15, .07, PIE)), (.49, (-.15, .12, .34)), (.63, (-.16, d - .24, .42)),
              (.92, (-.17, d - .22, .62)), (1.27, (-.18, d - .25, h - .30)), (1.52, (-.21, d - .17, h + .07)),
              (1.70, (-.19, d - .08, h + .12)), (1.97, (-.15, d + .28, h + .24)), (2.12, (-.14, d + .34, s)),
              (2.32, (-.14, d + .34, s))],
        puntaI=[(0, 0), (.34, 0), (.47, 50), (.63, 10), (1.03, 28), (1.24, 55), (1.52, 55), (1.72, 10), (1.87, 0)],
        puntaD=[(0, 0), (.36, 0), (.49, 55), (.63, 20), (1.27, 35), (1.52, 55), (1.70, 55), (1.97, 8), (2.12, 0)],
        rodI=[(0, .12), (1.0, .3), (1.22, .9), (1.6, .7), (1.9, .12)],
        rodD=[(0, .12), (1.3, .2), (1.55, .7), (2.0, .12)],
        incl=[(0, 2), (.21, 30), (.35, 14), (.46, 8), (.62, 12), (.80, 20), (1.06, 34), (1.24, 38), (1.47, 36),
              (1.67, 26), (1.87, 18), (2.13, 6), (2.32, 2)],
        pecho=[(0, 2), (.21, 35), (.35, 14), (.46, 10), (.62, 18), (.80, 28), (1.06, 46), (1.24, 46), (1.47, 40),
               (1.67, 28), (1.87, 20), (2.13, 6), (2.32, 3)],
        ladeo=[(0, 0), (1.05, -2), (1.28, -9), (1.55, 2), (1.9, 0)],
        mirar=[(0, 8), (.21, -6), (.46, 22), (.62, 34), (.85, 40), (1.06, 46), (1.47, 49), (1.87, 33), (2.13, 13),
               (2.32, 8)],
        atras=[(0, 0), (.46, .12), (.62, .16), (1.06, .30), (1.47, .26), (1.87, .08), (2.13, 0)],
        sube=[(0, 0), (.62, .05), (1.06, .15), (1.47, .12), (1.87, 0)],
        roll=[(0, 0), (.62, 1), (.85, -1.5), (1.28, -5), (1.55, -2), (1.75, 2), (2.0, 0)]))


def salto(alto_salto=.32):
    """Salto sin objeto: flexión, vuelo balístico y amortiguación."""
    g = 9.81
    v = math.sqrt(2 * g * alto_salto)
    t0, aire = .33, 2 * v / g
    t1 = t0 + aire
    z0 = .99
    cad = [(0, (0, .06, DE_PIE)), (.16, (0, .05, .81)), (t0, (0, .07, z0))]
    pies = {1: [(0, (.15, .06, PIE)), (t0 - .06, (.15, .06, PIE)), (t0, (.15, .06, PIE))],
            -1: [(0, (-.15, .06, PIE)), (t0 - .05, (-.15, .06, PIE)), (t0, (-.15, .06, PIE))]}
    for i in range(1, 10):
        u = i / 10
        t = aire * u
        sube = v * t - g * t * t / 2
        cad.append((t0 + t, (0, .07, z0 + sube)))
        for lado, k in pies.items():
            encoger = .12 * math.sin(math.pi * u) * (1 if lado > 0 else .7)
            k.append((t0 + t, (lado * .15, .07, PIE + sube + encoger)))
    cad += [(t1, (0, .08, z0 - .03)), (t1 + .14, (0, .08, .82)), (t1 + .42, (0, .06, DE_PIE))]
    for lado, k in pies.items():
        k += [(t1, (lado * .16, .07, PIE)), (t1 + .42, (lado * .16, .07, PIE))]
    return montar('salto', 'Sin nada delante: salto corto', 0, 3, dict(
        cad=cad, pieI=pies[1], pieD=pies[-1],
        puntaI=[(0, 0), (.20, 0), (t0, 32), (t0 + aire * .4, 34), (t1 - .05, -6), (t1 + .06, 0)],
        puntaD=[(0, 0), (.21, 0), (t0, 34), (t0 + aire * .5, 26), (t1 - .04, -4), (t1 + .07, 0)],
        incl=[(0, 2), (.16, 17), (t0, 5), (t0 + aire * .5, 7), (t1, 6), (t1 + .14, 17), (t1 + .42, 2)],
        pecho=[(0, 2), (.16, 20), (t0, 4), (t0 + aire * .5, 9), (t1, 8), (t1 + .14, 23), (t1 + .42, 3)],
        mirar=[(0, 6), (.16, 12), (t0, 0), (t0 + aire * .5, 7), (t1, 12), (t1 + .14, 17), (t1 + .42, 6)],
        brazoI=[(0, 0), (.16, -.18), (t0, .14), (t0 + aire * .5, .16), (t1 + .14, .10), (t1 + .42, 0)],
        brazoD=[(0, 0), (.16, -.18), (t0, .11), (t0 + aire * .5, .19), (t1 + .14, .07), (t1 + .42, 0)],
        alza=[(0, 0), (t0, .10), (t0 + aire * .5, .17), (t1 + .14, .03), (t1 + .42, 0)]))


CLIPS = {c['nombre']: c for c in (escalon(), mesa(), alto(), salto())}


# ---------------------------------------------------------------- pose
def _marco(dedos, dorso):
    a = dedos.normalized()
    b = (dorso - a * dorso.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


def _bisagra(base, medio, fin, i, polo, polo_reposo):
    """Giro de los dos huesos de una extremidad que respeta el plano en que dobla la articulación
    (sin esto el hueso se retuerce sobre sí mismo y arrastra la ropa)."""
    reposo_n = (R[i + 2] - R[i]).cross(polo_reposo)
    eje = fin - base
    n = eje.cross(polo)
    return [(_marco(b - a, n) @ _marco(R[i + j + 1] - R[i + j], reposo_n).transposed()).to_quaternion()
            for j, (a, b) in enumerate(((base, medio), (medio, fin)))]


def pose(clip, t):
    c = {n: f(t) for n, f in clip['c'].items()}
    pos, giro = [Vector() for _ in range(24)], [Quaternion() for _ in range(24)]
    rumbo = Quaternion(Z, math.radians(c['giro']))
    cadera = rumbo @ Quaternion(Y, math.radians(c['ladeo'])) @ Quaternion(X, math.radians(c['incl']))
    pecho = rumbo @ Quaternion(Y, math.radians(c['ladeo']) * .5) @ Quaternion(X, math.radians(c['pecho']))
    cabeza = rumbo @ Quaternion(X, math.radians(c['mirar'] * .6 + c['pecho'] * .2))
    pos[0], giro[0] = P(*c['cad']), cadera
    for i in (9, 10, 11):
        j = PADRE[i]
        pos[i] = pos[j] + giro[j] @ (R[i] - R[j])
        giro[i] = cadera.slerp(pecho, (i - 8) / 3)
    for i in (12, 20):
        pos[i] = pos[11] + pecho @ (R[i] - R[11])
        giro[i] = pecho
        pos[i + 1] = pos[i] + pecho @ (R[i + 1] - R[i]) + Z * c['hombro']
    pos[16] = pos[11] + pecho @ (R[16] - R[11])
    giro[16] = pecho.slerp(cabeza, .5)
    pos[17] = pos[16] + giro[16] @ (R[17] - R[16])
    for i in (17, 18, 19):
        giro[i] = cabeza
    for i in (18, 19):
        pos[i] = pos[17] + cabeza @ (R[i] - R[17])

    brazo_largo = (R[14] - R[13]).length + (R[15] - R[14]).length
    for _ in range(3):
        for k, n in ((13, 'I'), (21, 'D')):
            v = P(*c['mano' + n]) - pos[k]
            apoyada = 1 - max(0.0, min(1.0, c['suelta' + n]))
            sobra = v.length - brazo_largo * .985
            if sobra > 0 and apoyada > 0:
                tiron = v.normalized() * sobra * apoyada ** 2
                for i in (0, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21, 22):
                    pos[i] = pos[i] + tiron

    # piernas
    for k, lado, n in ((1, 1, 'I'), (5, -1, 'D')):
        pos[k] = pos[0] + cadera @ (R[k] - R[0])
        giro[k] = cadera
        tobillo = P(*c['pie' + n])
        inclina = math.radians(c['punta' + n])
        abre = Quaternion(Z, math.radians(7) * lado)
        pie = abre @ Quaternion(X, inclina)
        # Apoyado, el talón sube girando sobre los dedos, que se quedan planos.
        suelo = min(abs(tobillo.z - PIE), abs(tobillo.z - (clip['h'] + PIE)))
        apoyado = max(0.0, min(1.0, 1 - (suelo - .04) / .12))
        if inclina > 0:
            v = abre @ (R[k + 3] - R[k + 2])
            tobillo = tobillo + (v - pie @ (abre.inverted() @ v)) * apoyado
        dedos = pie @ Quaternion(X, -max(0.0, inclina) * apoyado)
        polo = rumbo @ Vector((lado * c['rod' + n], -1, c['rod' + n] * .75))
        marchas._pierna(pos, giro, R, k, tobillo, polo, pie, dedos)
        giro[k], giro[k + 1] = _bisagra(pos[k], pos[k + 1], pos[k + 2], k, polo, Vector((0, -1, 0)))

    # brazos
    for k, lado, n in ((13, 1, 'I'), (21, -1, 'D')):
        hombro = pos[k]
        a, b = (R[k + 1] - R[k]).length, (R[k + 2] - R[k + 1]).length
        suelta = max(0.0, min(1.0, c['suelta' + n]))
        colgando = hombro + rumbo @ Quaternion(X, math.radians(c['pecho'] * .12)) @ P(lado * .085, .035 + c['brazo' + n],
                                                                                      -.495 + c['alza'])
        muneca = P(*c['mano' + n]).lerp(colgando, suelta)
        polo = rumbo @ Vector((lado * .95, .65, .05)).lerp(Vector((lado * .25, 1, 0)), suelta)
        codo, muneca = marchas._rodilla(hombro, muneca, polo, a, b)
        g0, g1 = _bisagra(hombro, codo, muneca, k, polo, Vector((0, 1, 0)))
        # Palma sobre el borde: dedos al frente, dorso arriba.
        reposo = _marco(R[k + 2] - R[k + 1], Vector((lado, 0, 0)))
        apoyo = (_marco(P(-lado * .18, 1, -.04), Z) @ reposo.transposed()).to_quaternion()
        mano = apoyo.slerp(g1, suelta)
        # La torsión de la muñeca se reparte con el antebrazo.
        eje = (muneca - codo).normalized()
        d = mano @ g1.inverted()
        proy = eje * Vector((d.x, d.y, d.z)).dot(eje)
        torsion = Quaternion((d.w, proy.x, proy.y, proy.z))
        if torsion.magnitude > 1e-6:
            torsion.normalize()
            if torsion.w < 0:
                torsion.negate()
            g1 = Quaternion().slerp(torsion, .6) @ g1
        giro[k], giro[k + 1], giro[k + 2] = g0, g1, mano
        pos[k + 1], pos[k + 2] = codo, muneca

    # La cámara se retrasa sobre la cabeza real para que las manos y las rodillas entren en plano.
    ojo = pos[17] + cabeza @ P(0, .125, .07) + rumbo @ P(0, -c['atras'], c['sube'])
    return list(zip(pos, giro)), ojo, c


# ---------------------------------------------------------------- escena
def material(nombre, color, rugoso=.85):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    n = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value = (*color, 1)
    n.inputs['Roughness'].default_value = rugoso
    return m


def caja(nombre, centro, medida, mat, bisel=.012):
    me = bpy.data.meshes.new(nombre)
    x, y, z = (v / 2 for v in medida)
    v = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    caras = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], caras)
    me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me)
    o.location = centro
    bpy.context.scene.collection.objects.link(o)
    if bisel:
        md = o.modifiers.new('Canto', 'BEVEL')
        md.width, md.segments = bisel, 2
    return o


def preparar():
    sc = bpy.context.scene
    arm = marchas.esqueleto()
    arm.data.pose_position = 'POSE'
    if arm.animation_data:
        arm.animation_data.action = None
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or o.name in ('Plane.002', 'Icosphere'):
            bpy.data.objects.remove(o)
    moqueta = material('Moqueta', (.23, .17, .07))
    pared = material('Pared', (.42, .33, .12))
    zocalo = material('Zocalo', (.16, .12, .06))
    madera = material('Madera', (.13, .065, .025), .55)
    caja('Suelo', (0, 0, -.05), (14, 14, .1), moqueta, 0)
    caja('Fondo', (0, -3.4, 2.5), (14, .1, 5), pared, 0)
    caja('Zocalo', (0, -3.33, .06), (14, .04, .12), zocalo, 0)
    caja('Lado', (-3.2, 0, 2.5), (.1, 14, 5), pared, 0)
    objeto = caja('Objeto', (0, 0, 0), (1, 1, 1), madera, 0)
    canto = caja('Canto', (0, 0, 0), (1, 1, 1), zocalo, 0)

    mundo = sc.world or bpy.data.worlds.new('Mundo')
    sc.world = mundo
    mundo.use_nodes = True
    fondo = next(x for x in mundo.node_tree.nodes if x.type == 'BACKGROUND')
    fondo.inputs['Color'].default_value = (.55, .5, .38, 1)
    fondo.inputs['Strength'].default_value = .55

    def luz(nombre, pos, energia, tam):
        d = bpy.data.lights.new(nombre, 'AREA')
        d.energy, d.size, d.color = energia, tam, (1, .93, .76)
        o = bpy.data.objects.new(nombre, d)
        o.location = pos
        o.rotation_euler = (Vector((0, -.5, .8)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)
    luz('Techo', (0, -.3, 2.95), 45, 1.2)
    luz('Lateral', (2.6, 1.2, 2.4), 35, .8)
    luz('Atras', (-1.8, 1.8, 2.2), 20, .8)

    def camara(nombre):
        d = bpy.data.cameras.new(nombre)
        o = bpy.data.objects.new(nombre, d)
        sc.collection.objects.link(o)
        d.clip_start = .05
        return o
    ojos, fuera = camara('Ojos'), camara('Fuera')
    ojos.data.sensor_fit = 'VERTICAL'
    ojos.data.angle_y = math.radians(69)
    fuera.data.lens = 46

    # En primera persona no se ve la cabeza propia.
    malla = bpy.data.objects['char1']
    nombres = [g.name for g in malla.vertex_groups]
    brazo = {'LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm', 'RightHand'}
    cabeza = []
    for v in malla.data.vertices:
        alto_v = (malla.matrix_world @ v.co).z
        pesos = {nombres[g.group]: g.weight for g in v.groups}
        principal = max(pesos, key=pesos.get)
        de_brazo = principal in brazo
        propia = sum(pesos.get(n, 0) for n in ('Head', 'head_end', 'headfront', 'neck')) > .4
        if propia or (alto_v > 1.33 if de_brazo else alto_v > 1.23):
            cabeza.append(v.index)
    malla.vertex_groups.new(name='cabeza').add(cabeza, 1, 'REPLACE')
    mascara = malla.modifiers.new('Sin cabeza', 'MASK')
    mascara.vertex_group, mascara.invert_vertex_group = 'cabeza', True

    try:
        sc.render.engine = 'BLENDER_EEVEE'
    except TypeError:
        sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.eevee.taa_render_samples = 16
    sc.render.image_settings.file_format = 'PNG'
    sc.render.resolution_percentage = 100
    cabello = [o for o in bpy.data.objects if o.name.startswith('BG ')]
    return sc, objeto, canto, ojos, fuera, mascara, cabello


def renderizar(carpeta, nombres, cada):
    sc, objeto, canto, ojos, fuera, mascara, cabello = preparar()
    for nombre in nombres:
        clip = CLIPS[nombre]
        h, d = clip['h'], clip['d']
        for o, medida, centro in ((objeto, (1.3, .9, h), P(0, d + .45, h / 2)),
                                  (canto, (1.32, .92, .045), P(0, d + .45, h - .0225))):
            o.hide_render = h == 0
            o.scale = (medida[0], medida[1], max(.001, medida[2]))
            o.location = centro
        canto.scale.z = .045
        cima = max(2.15, h + 1.9)     # hasta dónde llega la cabeza
        foco = P(0, .45 if h else .1, cima * .5)
        fuera.location = foco + Vector((1.0, .32, .12)).normalized() * cima * 1.42
        fuera.rotation_euler = (foco - fuera.location).to_track_quat('-Z', 'Y').to_euler()
        total = int(math.ceil((clip['fin'] + .45) * FPS))
        for f in range(0, total, cada):
            t = max(0.0, f / FPS - .2)
            p, ojo, c = pose(clip, t)
            marchas.aplicar(p)
            vista = Quaternion(X, math.radians(c['mirar'])) @ Vector((0, -1, 0))
            q = vista.to_track_quat('-Z', 'Y')
            ojos.location = ojo
            ojos.rotation_euler = (Quaternion(vista, math.radians(c['roll'])) @ q).to_euler()
            for cam, suf, ancho, altura, primera in ((ojos, 'ojos', 960, 540, True), (fuera, 'fuera', 540, 540, False)):
                sc.camera = cam
                sc.render.resolution_x, sc.render.resolution_y = ancho, altura
                mascara.show_render = mascara.show_viewport = primera
                for o in cabello:
                    o.hide_render = primera
                sc.render.filepath = os.path.join(carpeta, f'{nombre}_{f:04d}_{suf}.png')
                bpy.ops.render.render(write_still=True)
        print('CLIP', nombre, total, 'fotogramas')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    cada = 1
    if '--cada' in args:
        i = args.index('--cada')
        cada = int(args[i + 1])
        del args[i:i + 2]
    os.makedirs(args[0], exist_ok=True)
    renderizar(args[0], args[1:] or list(CLIPS), cada)
