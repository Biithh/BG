"""Tercera ronda de arreglos: luces iguales, lámparas rotas repartidas, sillas y muebles, salas del atrio, puertas
cerradas y pasillos de verdad en lugar de teletransportes. Lo llama preparar_arreglos.py; todo en ejes del juego.
"""
import json
import re
import __main__ as P
import numpy as np
import glb

if not hasattr(P, 'cambiar'):
    import preparar_arreglos as P
E, M, A, FUENTE, RAIZ = P.E, P.M, P.A, P.FUENTE, P.RAIZ
YAW = [0, 0, -.7071068, .7071067]                 # la misma orientación para todas las luminarias
ESC = [1, 1, .55]
MEDIO = .645                                      # media luminaria, con su marco


def mundo(a, malla=None):
    m, d = P.matriz(a['t'])
    return [glb.mover(p, m, d) for p in E.malla(a['malla'] if malla is None else malla)]


def triangulos(patron, rutas=''):
    t = [q['at']['POSITION'][q['tri']] for a in M['actores'] if 'malla' in a and re.match(patron, a['nombre']) and rutas in a['ruta'] and 'Tienda' not in a['ruta']
         for q in mundo(a) if len(q['tri'])]
    return np.concatenate(t)


class Muros:
    """Paredes del mapa para medir huecos: cortes horizontales y rayos."""
    def __init__(self):
        t = triangulos(r'(\d+ )?(V_)?(Papel|Azulejo|Gresite|Yeso|Rayas|Revoco|Sala0_Solido)')
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        largo = np.linalg.norm(n, axis=1)
        t = t[(largo > 1e-9)]
        n = n[largo > 1e-9] / largo[largo > 1e-9, None]
        self.t = t[np.abs(n[:, 1]) < .5]
        self.a, self.b = self.t.min(1), self.t.max(1)

    def corte(self, y, x0, x1, z0, z1):
        """Segmentos (x,z)-(x,z) de las paredes a la altura y dentro de una zona."""
        m = (self.a[:, 1] < y) & (self.b[:, 1] > y) & (self.a[:, 0] < x1) & (self.b[:, 0] > x0) & (self.a[:, 2] < z1) & (self.b[:, 2] > z0)
        r = []
        for q in self.t[m]:
            s = q[:, 1] - y
            c = [q[i] + (q[j] - q[i]) * (s[i] / (s[i] - s[j])) for i, j in ((0, 1), (1, 2), (2, 0)) if (s[i] < 0) != (s[j] < 0)]
            if len(c) == 2:
                r.append((c[0][[0, 2]], c[1][[0, 2]]))
        return np.array(r).reshape(-1, 2, 2)

    def libre(self, y, x, z, mx, mz):
        """¿Cabe un rectángulo sin tocar ninguna pared?"""
        s = self.corte(y, x - mx, x + mx, z - mz, z + mz)
        for k in np.linspace(0, 1, 9):
            q = s[:, 0] + (s[:, 1] - s[:, 0]) * k if len(s) else np.zeros((0, 2))
            if ((np.abs(q[:, 0] - x) < mx) & (np.abs(q[:, 1] - z) < mz)).any():
                return False
        # Un muro largo puede cruzar entero sin que caiga dentro ninguno de esos puntos.
        for a, b in s:
            if cruza(a, b, x - mx, x + mx, z - mz, z + mz):
                return False
        return True

    def rayo(self, x, z, dx, dz, y=1.2, largo=12):
        """Distancia a la pared más cercana en una dirección de los ejes."""
        s = self.corte(y, min(x, x + dx * largo) - .01, max(x, x + dx * largo) + .01, min(z, z + dz * largo) - .01, max(z, z + dz * largo) + .01)
        e, o = (0, 1) if dx else (1, 0)
        p, sg = (x, z)[e], (dx, dz)[e]
        c = (x, z)[o]
        mejor = largo
        for a, b in s:
            if min(a[o], b[o]) - 1e-4 <= c <= max(a[o], b[o]) + 1e-4 and abs(a[o] - b[o]) > 1e-6:
                d = ((a[e] + (b[e] - a[e]) * (c - a[o]) / (b[o] - a[o])) - p) * sg
                if 0 < d < mejor:
                    mejor = d
        return mejor


def cruza(a, b, x0, x1, z0, z1):
    t0, t1 = 0., 1.
    for e, (l, h) in enumerate(((x0, x1), (z0, z1))):
        d = b[e] - a[e]
        if abs(d) < 1e-9:
            if a[e] <= l or a[e] >= h:
                return False
            continue
        u, v = sorted(((l - a[e]) / d, (h - a[e]) / d))
        t0, t1 = max(t0, u), min(t1, v)
    return t0 < t1 - 1e-6


class Techos:
    def __init__(self, t):
        self.t = t
        self.a, self.b = t.min(1), t.max(1)

    def alturas(self, x, z):
        m = (self.a[:, 0] <= x + 1e-4) & (self.b[:, 0] >= x - 1e-4) & (self.a[:, 2] <= z + 1e-4) & (self.b[:, 2] >= z - 1e-4)
        r = []
        for q in self.t[m]:
            u, v, w = q[:, [0, 2]]
            d = (v[0] - u[0]) * (w[1] - u[1]) - (w[0] - u[0]) * (v[1] - u[1])
            if abs(d) < 1e-9:
                continue
            k1 = ((x - u[0]) * (w[1] - u[1]) - (w[0] - u[0]) * (z - u[1])) / d
            k2 = ((v[0] - u[0]) * (z - u[1]) - (x - u[0]) * (v[1] - u[1])) / d
            if k1 >= -1e-3 and k2 >= -1e-3 and k1 + k2 <= 1.001:
                r.append(q[0, 1] + k1 * (q[1, 1] - q[0, 1]) + k2 * (q[2, 1] - q[0, 1]))
        return r

    def cubre(self, y, x, z, m):
        return all(any(abs(h - y) < .06 for h in self.alturas(x + i * m, z + k * m)) for i in (-1, 1) for k in (-1, 1))


# ------------------------------------------------------------------ Las Fosas, justo detrás de su puerta
FX, FZ = 99.75, 28.55
VERT = 48024


def mudar(p):
    """Lleva a su sitio lo que es de Las Fosas (todo lo que estaba al oeste de x = -60)."""
    v = p['at']['POSITION'].copy()
    m = v[:, 0] < -60
    v[m] += (FX, 0, FZ)
    return dict(p, at=dict(p['at'], POSITION=v))


def tapas(a, b):
    """Los cierres de los pasillos que acababan en un fundido: planos enteros en esos finales."""
    r = np.zeros(len(a), bool)
    for e, lo, hi, x0, x1, z0, z1 in ((0, -7.55, -7.45, -9, -6, 124, 127), (2, 115.05, 115.15, 26.6, 28.6, 0, 0), (2, 129.05, 129.15, 26.6, 28.6, 0, 0),
                                      (2, 139.05, 139.15, 20.6, 22.6, 0, 0)):
        m = (a[:, e] > lo) & (b[:, e] < hi)
        if e == 0:
            m &= (a[:, 2] > z0) & (b[:, 2] < z1)
        else:
            m &= (a[:, 0] > x0) & (b[:, 0] < x1)
        r |= m
    # Las cajas negras de detrás de la puerta y de las dos bocas de Las Fosas.
    r |= (a[:, 2] > 141.101) & (b[:, 2] < 141.9) & (a[:, 0] > 9.1) & (b[:, 0] < 10.7) & (b[:, 1] < 2.25)
    r |= (a[:, 0] > 9.1) & (b[:, 0] < 10.7) & (a[:, 2] >= 141.099) & (b[:, 2] < 141.9) & (b[:, 2] - a[:, 2] > .3) & (b[:, 1] < 2.25)
    for z0, z1 in ((112.3, 112.551), (149.949, 150.2)):
        r |= (a[:, 0] > -90.66) & (b[:, 0] < -89.04) & (a[:, 2] >= z0) & (b[:, 2] <= z1) & (b[:, 1] < 2.45)
    return r


def atrio_y_fosas():
    def igual(nombre):
        def f(p):
            p = mudar(P.quitar_triangulos(p, tapas))
            if nombre == 'Techo' or nombre == 'Moqueta':          # las mismas losetas y la misma moqueta, sin cortes con las del mapa
                v, n = p['at']['POSITION'], p['at']['NORMAL']
                uv = p['at']['TEXCOORD_0'].copy()
                m = np.abs(n[:, 1]) > .9
                uv[m] = np.c_[v[m, 0] + 58, -(v[m, 2] + 92.4)]
                p = dict(p, at=dict(p['at'], TEXCOORD_0=uv))
            return p
        return f
    por = {a['nombre'].split(' ', 1)[-1]: a for a in M['actores'] if a['ruta'].startswith('Mapa22/Verticalidad/Salas/') and a['ruta'].count('/') == 3 and re.match(r'\d+ ', a['nombre'])}
    marcos = mundo(por['Marco'])[0]
    for n, mi in (('Papel', 'MI_0090'), ('Moqueta', 'MI_0086'), ('Techo', 'MI_0094'), ('Rodapie', 'MI_0098')):
        P.cambiar(por[n]['id'], por[n]['malla'], igual(n))
        P.plan['materiales'][str(por[n]['id'])] = mi
    # Por debajo, las galerías llevaban papel de pared: placas de techo, como en todas partes.
    papel = P.hechas['A%d' % por['Papel']['id']]                       # guardado en los ejes de su actor
    m_, d_ = P.matriz(por['Papel']['t'])
    bajo = []
    for i, q in enumerate(papel):
        t = q['tri']
        v = glb.mover(q, m_, d_)['at']['POSITION'][t]
        m = (np.abs(v[:, :, 1] - 3.15).max(1) < .02) | (np.abs(v[:, :, 1] - 6.55).max(1) < .02)
        if m.any():
            g = glb.mover(glb.limpiar(dict(q, tri=t[m], mat='S0')), m_, d_)
            w = g['at']['POSITION']
            g['at']['TEXCOORD_0'] = np.c_[w[:, 0] + 58, -(w[:, 2] + 92.4)]
            bajo.append(g)
            papel[i] = glb.limpiar(dict(q, tri=t[~m]))
    suelta('TechoGalerias', bajo, ['MI_0094'])
    P.cambiar(por['Negro']['id'], por['Negro']['malla'], lambda p: mudar(P.quitar_triangulos(p, lambda a, b: b[:, 1] > -5)))
    P.cambiar(VERT, 2037, igual('col'), True)
    P.plan['quitar'] += [por[n]['id'] for n in ('Marco', 'Tubo', 'TuboFlojo')]
    P.plan['sin_horno'] = sorted({m for a in por.values() for m in a['mats']})
    # El canto que queda entre la puerta y la boca de Las Fosas, algo más ancha.
    for c, s in (((9.14, 1.2, 141.1), (.10, 2.4, .05)), ((10.66, 1.2, 141.1), (.10, 2.4, .05)), ((9.9, 2.30, 141.1), (1.62, .22, .05))):
        P.plan['cajas'].append(dict(nombre='BocaFosas', c=c, s=s, mat='M_PapelNivel0'))
    # Dónde estaba cada lámpara pintada: ahí va una de las de verdad.
    v, t = marcos['at']['POSITION'], marcos['tri']
    _, j = np.unique(v.round(3), axis=0, return_inverse=True)
    j = j.ravel()[t]
    n = j.max() + 1
    _, c = P.connected_components(P.coo_matrix((np.ones(2 * len(j)), (np.r_[j[:, 0], j[:, 1]], np.r_[j[:, 1], j[:, 2]])), (n, n)), False)
    c = c[j[:, 0]]
    q = v[t]
    return [((q[c == k].min((0, 1)) + q[c == k].max((0, 1))) / 2).tolist() for k in np.unique(c)]


# ------------------------------------------------------------------ pasillos nuevos
def pasillos(nombre, zonas, abierto=()):
    """`zonas`: (x0, x1, z0, z1, alto). `abierto`: tramos (eje, valor, desde, hasta) donde se une con lo que ya hay."""
    xs = sorted({v for z in zonas for v in z[:2]} | {v for e, p, a, b in abierto for v in ((p,) if e == 0 else (a, b))})
    zs = sorted({v for z in zonas for v in z[2:4]} | {v for e, p, a, b in abierto for v in ((p,) if e == 1 else (a, b))})
    def alto(x, z):
        return max([h for x0, x1, z0, z1, h in zonas if x0 < x < x1 and z0 < z < z1], default=0)
    caras = dict(papel=[], suelo=[], techo=[], zocalo=[])
    def cara(k, a, b, c, d, n):
        caras[k].append((np.array([a, b, c, d], float), np.array(n, float)))
    H = np.array([[alto((a + b) / 2, (c + d) / 2) for c, d in zip(zs, zs[1:])] for a, b in zip(xs, xs[1:])])
    def unido(e, p, a, b):
        return any(e == k and abs(p - v) < 1e-6 and a >= d - 1e-6 and b <= h + 1e-6 for k, v, d, h in abierto)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for k, (c, d) in enumerate(zip(zs, zs[1:])):
            h = H[i, k]
            if not h:
                continue
            cara('suelo', (a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), (0, 1, 0))
            cara('techo', (a, h, c), (b, h, c), (b, h, d), (a, h, d), (0, -1, 0))
            for e, p, u, v, di, dk, s in ((0, a, c, d, -1, 0, 1), (0, b, c, d, 1, 0, -1), (1, c, a, b, 0, -1, 1), (1, d, a, b, 0, 1, -1)):
                ii, kk = i + di, k + dk
                otro = H[ii, kk] if 0 <= ii < H.shape[0] and 0 <= kk < H.shape[1] else 0
                if otro >= h or not otro and unido(e, p, u, v):
                    continue
                n = (s, 0, 0) if e == 0 else (0, 0, s)
                w = (lambda t, y, m=0: (p + s * m, y, t)) if e == 0 else (lambda t, y, m=0: (t, y, p + s * m))
                cara('papel', w(u, otro), w(v, otro), w(v, h), w(u, h), n)
                if not otro:
                    cara('zocalo', w(u, 0, .012), w(v, 0, .012), w(v, .09, .012), w(u, .09, .012), n)
                    cara('zocalo', w(u, .09), w(v, .09), w(v, .09, .012), w(u, .09, .012), (0, 1, 0))
    for k, mi in (('papel', 'MI_0090'), ('suelo', 'MI_0086'), ('techo', 'MI_0094'), ('zocalo', 'MI_0098')):
        pos, nor, tri, uv = [], [], [], []
        for q, n in caras[k]:
            j = len(pos)
            pos += q.tolist()
            nor += [n] * 4
            uv += [(x + 58, -(z + 92.4)) if abs(n[1]) > .5 else (x + z + 151.4, 1 - y) for x, y, z in q]
            g = np.cross(q[1] - q[0], q[2] - q[0])
            o = [(0, 1, 2), (0, 2, 3)] if np.dot(g, n) * SENTIDO > 0 else [(0, 2, 1), (0, 3, 2)]
            tri += [[j + t for t in c] for c in o]
        at = dict(POSITION=np.array(pos), NORMAL=np.array(nor), TEXCOORD_0=np.array(uv, float))
        at['TEXCOORD_1'], at['TEXCOORD_2'] = np.full((len(pos), 2), .5), np.zeros((len(pos), 2))
        suelta('%s_%s' % (nombre, k), [dict(at=at, tri=np.array(tri), mat='S0')], [mi], choca=k != 'zocalo')


def sentido():
    """Hacia dónde giran los triángulos de la escena respecto a su normal."""
    q = mundo(next(a for a in M['actores'] if a['nombre'].startswith('Moqueta_3_9')))[0]
    t = q['at']['POSITION'][q['tri']]
    g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return float(np.sign((g * q['at']['NORMAL'][q['tri'][:, 0]]).sum(1).mean()))


SENTIDO = sentido()


def suelta(nombre, partes, mats, choca=False, molde=False):
    P.hechas['N_' + nombre] = partes
    P.plan['sueltas']['N_' + nombre] = dict(mats=mats, choca=choca, molde=molde)


def abrir(lo, hi, cual=r'(V_)?(Papel|Rodapie)'):
    """Un hueco en las paredes del mapa: se cortan el papel y el rodapié (y con ellos, lo que choca)."""
    n = 0
    for a in M['actores']:
        if 'malla' not in a or not re.match(cual, a['nombre']) or 'Tienda' in a['ruta']:
            continue
        q = np.concatenate([p['at']['POSITION'] for p in mundo(a)])
        if (q.min(0) < hi).all() and (q.max(0) > lo).all():
            antes = [0]
            def f(p):
                r = glb.restar(p, lo, hi)
                antes[0] += len(r['tri']) != len(p['tri'])
                return r
            P.cambiar(a['id'], a['malla'], f)
            n += antes[0]
    assert n, ('nada que abrir', lo, hi)


lamparas = []


def lampara(x, y, z, lumenes, radio, **k):
    lamparas.append(dict(p=[round(z * 100, 2), round(x * 100, 2), round(y * 100, 2)], q=YAW, s=ESC, e=[0, 0, 0, 0], g=0, potencia=1, rota=0, zona=1,
                         lumenes=lumenes, radio=radio, nueva=True, **k))


def conexiones():
    # Del final del pasillo oeste, al sur, hasta el Nivel 0.
    pasillos('PasoOeste', [(-9.3, -7.5, 106.1, 126.1, 2.7)], [(0, -7.5, 124.3, 126.1), (1, 106.1, -9.3, -7.5)])
    abrir((-9.3, -.05, 106.0), (-7.5, 2.7, 106.2))
    for z in (109.5, 115.5, 121.5):
        lampara(-8.4, 2.7, z, 1700, 700)
    # Y el pasillo este, por el sur.
    pasillos('PasoEste', [(26.7, 28.5, 106.1, 115.1, 2.7)], [(1, 115.1, 26.7, 28.5), (1, 106.1, 26.7, 28.5)])
    abrir((26.7, -.05, 106.0), (28.5, 2.7, 106.2))
    lampara(27.6, 2.7, 110.6, 1700, 700)
    # Por el norte rodea Las Fosas: el zigzag y el pasillo este se juntan, pasan por dos salas y llegan a un vestíbulo
    # que comparten con la salida de Las Fosas y la Entrada al vacío.
    norte = 112.55 + FZ + 37.4                                  # la boca norte de Las Fosas
    pasillos('PasoNorte', [
        (20.7, 28.5, 139.1, 140.9, 2.7), (26.7, 28.5, 129.1, 145.5, 2.7),
        (26.7, 36.3, 145.5, 153.5, 3.4), (32.1, 33.9, 153.5, 162.0, 2.7),
        (26.9, 34.4, 162.0, 169.0, 4.2), (28.2, 30.0, 169.0, 182.0, 2.7),
        (-1.5, 30.0, 182.0, 185.2, 3.0), (9.1, 10.7, norte, 182.0, 2.4), (-1.5, 1.5, 185.2, 194.4, 3.0)],
        [(1, 139.1, 20.7, 22.5), (1, 129.1, 26.7, 28.5), (1, norte, 9.1, 10.7), (1, 194.4, -1.5, 1.5)])
    for x, y, z, l, r in ((24.6, 2.7, 140, 1700, 700), (27.6, 2.7, 135, 1700, 700), (27.6, 2.7, 142.6, 1500, 700), (29, 3.4, 149.5, 2600, 900), (34, 3.4, 149.5, 2600, 900),
                          (33, 2.7, 157.7, 1700, 700), (30.6, 4.2, 165.5, 3400, 1000), (29.1, 2.7, 172, 1700, 700), (29.1, 2.7, 178.5, 1700, 700),
                          (25, 3, 183.6, 1900, 800), (17.5, 3, 183.6, 1900, 800), (9.9, 3, 183.6, 1900, 800), (3, 3, 183.6, 1900, 800), (0, 3, 189.8, 1900, 800)):
        lampara(x, y, z, l, r)


# ------------------------------------------------------------------ luces
def luces(marcos, muros, techos):
    base = FUENTE / 'luminarias_base.json'
    ruta = RAIZ / 'Content/Datos/luminarias.json'
    ahora = json.loads(ruta.read_text(encoding='utf8'))
    if not base.exists():
        base.write_text(json.dumps([l for l in ahora if not l.get('vacio')]), encoding='utf8')
    mapa = json.loads(base.read_text(encoding='utf8'))
    movidas = fuera = justas = 0
    sitios, buenas = [], []
    for l in mapa:
        x, y, z = l['p'][1] / 100, l['p'][2] / 100, l['p'][0] / 100
        if l['rota']:                                              # se arreglan todas; las rotas nuevas se eligen aparte
            hs = [h for h in techos.alturas(x, z) if h > y - .1]
            if not hs:
                fuera += 1
                continue
            y = min(hs)
            l.update(e=[0, 0, 0, 0], rota=0, potencia=1)
        l.update(q=YAW, s=ESC)
        cabe = None
        pasos = sorted(((i * .5, k * .5) for i in range(-4, 5) for k in range(-4, 5)), key=lambda d: (round(d[0] ** 2 + d[1] ** 2, 3), d))
        for dx, dz in pasos:
            if muros.libre(y - .15, x + dx, z + dz, MEDIO, MEDIO) and techos.cubre(y, x + dx, z + dz, MEDIO) and \
                    all(abs(s[1] - y) > 1 or max(abs(s[0] - x - dx), abs(s[2] - z - dz)) > 1.45 for s in sitios):
                cabe = dx, dz
                break
        if cabe is None:
            # Claraboyas y pasos justos: se queda donde estaba, con el marco metido en la pared, y se ve igual que las demás.
            if any(abs(s[1] - y) < 1 and max(abs(s[0] - x), abs(s[2] - z)) < 1.29 for s in sitios):
                fuera += 1
                continue
            cabe, justas = (0, 0), justas + 1
        movidas += cabe != (0, 0)
        x, z = x + cabe[0], z + cabe[1]
        l['p'] = [round(z * 100, 2), round(x * 100, 2), round(y * 100, 2)]
        sitios.append((x, y, z))
        buenas.append(l)
    print('luces del mapa:', len(buenas), 'movidas', movidas, 'justas', justas, 'fuera', fuera)
    for x, y, z in marcos:
        if x < -60:
            x, z = x + FX, z + FZ
        y = min((h for h in ATRIO.alturas(x, z) if h > y - .2), default=None)
        assert y, ('lámpara sin techo', x, z)
        fosa = z > 141.6 and y > 4
        lum, r = (1700, 700) if y < 3 else (2300, 800) if y < 3.5 else (2100, 800) if fosa else (3600, 1000) if y < 7 else (15000, 1800)
        lampara(x, y, z, lum, r)
    return buenas, ahora


def a_la_vista(muros, x0, z0, x1, z1, y=2.4):
    if np.hypot(x1 - x0, z1 - z0) < .01:
        return True
    a, b = np.array([x0, z0]), np.array([x1, z1])
    s = muros.corte(y, min(x0, x1) - .01, max(x0, x1) + .01, min(z0, z1) - .01, max(z0, z1) + .01)
    d, e = b - a, s[:, 1] - s[:, 0]
    c = d[0] * e[:, 1] - d[1] * e[:, 0]
    w = s[:, 0] - a
    with np.errstate(divide='ignore', invalid='ignore'):
        t, u = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / c, (w[:, 0] * d[1] - w[:, 1] * d[0]) / c
    return not ((t > 0) & (t < 1) & (u >= 0) & (u <= 1)).any()


def rotas(buenas, muros, objetos):
    """Catorce en todo el Nivel 0, lejos unas de otras y ninguna igual. Las modela modelar_arreglos.py."""
    p = np.array([[l['p'][1], l['p'][2], l['p'][0]] for l in buenas]) / 100
    viva = np.array([l['e'] == [0, 0, 0, 0] and l['g'] == 0 for l in buenas])
    suelo = Techos(triangulos('(V_)?Moqueta'))
    c = []
    for i, (x, y, z) in enumerate(p):
        if not (3 < y < 4.6 and -55 < x < 158 and -90 < z < 104) or (28 < x < 45 and -45 < z < -5):
            continue
        d = np.hypot(p[viva][:, 0] - x, p[viva][:, 2] - z)
        d = np.sort(d[d > .1])[0]
        if not 2.5 < d < 7 or not muros.libre(1, x, z, 1.15, 1.15) or not muros.libre(3.4, x, z, .9, .9):
            continue
        if not all(any(abs(h) < .02 for h in suelo.alturas(x + a, z + b)) for a in (-.9, .9) for b in (-.9, .9)):
            continue
        if any(a[0] - 1.6 < x < b[0] + 1.6 and a[2] - 1.6 < z < b[2] + 1.6 and b[1] > 0 for a, b in objetos):
            continue
        # Que otra lámpara encendida, cerca y a la vista, deje ver el destrozo.
        otras = p[viva][(np.hypot(p[viva][:, 0] - x, p[viva][:, 2] - z) < 5.2) & (np.abs(p[viva][:, 1] - y) < .3)]
        if sum(a_la_vista(muros, x, z, o[0], o[2]) for o in otras) < 2:                    # ella misma cuenta una
            continue
        c.append(i)
    elegidas = [min(c, key=lambda i: np.hypot(p[i][0] - 54.7, p[i][2] + 27))]
    while len(elegidas) < 14:
        d = {i: min(np.hypot(*(p[i] - p[k])[[0, 2]]) for k in elegidas) for i in c}
        i = max(d, key=d.get)
        assert d[i] > 20, d[i]
        elegidas.append(i)
    # Las que están en pie de avería solo se ven así: orden pensado para que dos parecidas no caigan cerca.
    clases = ['cuelga', 'sin_tubos', 'suelo', 'tubo_suelto', 'cables', 'tubo_colgando', 'parpadea', 'cuelga', 'barrida', 'suelo', 'tubo_suelto', 'cables', 'cuelga', 'sin_tubos']
    lista = []
    for n, (i, clase) in enumerate(zip(elegidas, clases)):
        l, r = buenas[i], np.random.default_rng(500 + n)
        x, y, z = p[i]
        l.update(rota=1, potencia=0, g=0, e=[4, 4, 4, 4])
        l.pop('fallo', None)
        o = dict(n=n, clase=clase, p=[x, y, z], semilla=500 + n)
        def girada(eje, grados, giro=0):
            q = multiplica(cuarto(eje, grados), multiplica(cuarto((0, 1, 0), giro), [0, -.7071068, 0, .7071067]))
            l['q'] = [q[2], q[0], q[1], q[3]]                         # del juego a Unreal
        if clase == 'cuelga':
            lado, g = (1, -1, 1)[n % 3], [24, 38, 52][[0, 7, 12].index(n)]
            eje = [(0, 0, 1), (1, 0, 0), (0, 0, 1)][[0, 7, 12].index(n)]
            girada(eje, g * lado)
            a = np.radians(g)
            if eje[2]:                                                # baja el lado de -x (o +x) y el otro queda sujeto
                l['p'] = [z * 100, (x + lado * .63 * (1 - np.cos(a))) * 100, (y - .02 - .63 * np.sin(a)) * 100]
            else:
                l['p'] = [(z - lado * .63 * (1 - np.cos(a))) * 100, x * 100, (y - .02 - .63 * np.sin(a)) * 100]
            l['e'] = [[4, 3, 4, 4], [3, 3, 4, 3], [4, 4, 3, 4]][[0, 7, 12].index(n)]
            o.update(lado=lado, grados=g, eje=0 if eje[2] else 2)
        elif clase == 'suelo':
            g = float(r.uniform(18, 40) * r.choice([-1, 1]))
            boca = n == 2                                             # una boca arriba, la otra boca abajo
            girada((1, 0, 0), 180 if boca else 0, g)
            fx, fz = x + r.uniform(-.25, .25), z + r.uniform(-.25, .25)
            l['p'] = [fz * 100, fx * 100, .4 if boca else 7]
            l['e'] = [4, 3, 3, 4] if boca else [3, 3, 3, 3]
            o.update(giro=g, cae=[fx, fz], boca=boca)
        elif clase == 'cables':
            l['fuera'] = True
        elif clase == 'sin_tubos':
            l['e'] = [3, 3, 3, 3] if n == 1 else [3, 4, 3, 3]
        elif clase == 'tubo_suelto':
            l['e'] = [4, 3, 4, 4] if n == 3 else [4, 4, 3, 3]
        elif clase == 'tubo_colgando':
            l['e'] = [4, 4, 3, 4]
        elif clase == 'barrida':
            l['e'] = [3, 4, 4, 3]
            d = {k: muros.rayo(x, z, *k) for k in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            k = min(d, key=d.get)
            o.update(monton=[x + k[0] * (d[k] - .28), z + k[1] * (d[k] - .28)])
        elif clase == 'parpadea':
            l.update(e=[3, 0, 3, 1], fallo=1, potencia=1, zona=max(.4, l['zona']))
        lista.append(o)
    for o in lista:
        x, y, z = o['p']
        if o['clase'] in ('cuelga', 'suelo', 'cables'):             # ahí la luminaria deja ver el hueco del techo
            abrir((x - .58, y - .05, z - .58), (x + .58, y + .05, z + .58), r'(V_)?(Techo|Boveda)')
        if o['clase'] == 'suelo':
            P.plan['cajas'].append(dict(nombre='Choca_rota', c=(o['cae'][0], .035, o['cae'][1]), s=[1.2, .07, 1.2], yaw=o['giro'], mat=None))
    (FUENTE / 'rotas.json').write_text(json.dumps(lista), encoding='utf8')
    print('rotas en', [(o['clase'], np.round(o['p'], 1).tolist()) for o in lista])
    return [l for l in buenas if not l.pop('fuera', False)], lista


def cuarto(eje, grados):
    a = np.radians(grados) / 2
    return [*(np.array(eje, float) * np.sin(a)), np.cos(a)]


def multiplica(a, b):
    x, y, z, w = a
    X, Y, Z, W = b
    return [float(v) for v in (w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W, w * W - x * X - y * Y - z * Z)]


# ------------------------------------------------------------------ muebles
def caja_ue(k):
    p, s = k['caja']['p'], k['caja']['s']
    return np.array([p[1], p[2], p[0]]) / 100, s


def quita_objetos(lo, hi, patron='V_'):
    """Fuera los objetos que caben enteros en la caja, y lo que chocaba de ellos."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = [0]
    for a in M['actores']:
        if 'malla' not in a or not re.match(patron, a['nombre']) or re.match(r'V_(Rodapie|Papel|Yeso|Gresite|Columna|Boveda|Bordillo)', a['nombre']):
            continue
        q = np.concatenate([p['at']['POSITION'] for p in mundo(a)])
        if (q.min(0) > hi).any() or (q.max(0) < lo).any():
            continue
        def f(p):
            r = P.quitar_piezas(p, lo, hi)
            n[0] += len(p['tri']) - len(r['tri'])
            return r
        P.cambiar(a['id'], a['malla'], f)
    assert n[0], ('nada que quitar', lo, hi)
    c = 0
    for a in M['actores']:
        if 'Tienda' in a['ruta'] or a['nombre'] not in ('Colision', 'Mueble') and not a['nombre'].startswith('plastic_monobloc'):
            continue
        for k in a.get('colisiones') or []:
            if 'caja' in k and ((caja_ue(k)[0] > lo) & (caja_ue(k)[0] < hi)).all():
                P.plan['cajas_quitar'].append(dict(actor=a['id'], p=k['caja']['p']))
                c += 1
    return c


MODELOS = dict(comedor=(['dining_chair_02'], (-207.9, 33.4), None), butaca=(['modern_arm_chair_01_legs', 'modern_arm_chair_01_pillow'], (-209.08, 27.17), None),
               tumbona=(['mid_century_lounge_chair'], (-212.2, 27.25), None), puf=(['Ottoman_01'], (-206.1, 27.5), 0), mesita=(['modern_coffee_table_01'], (-207.6, 27.7), 0),
               mesa=(['CoffeeTable_01'], (-214.0, 27.6), 0), reloj=(['vintage_grandfather_clock_01'], (-203.1, 25.1), 90), armario=(['painted_wooden_cabinet'], (-202.55, 30.15), 90),
               vitrina=(['GothicCabinet_01'], (-202.55, 28.6), 90), mesilla=(['ClassicNightstand_01'], (-216.1, 35.2), 0), carretilla=(['hand_truck'], (-229.65, 37.86), 0),
               cajon=(['wooden_crate_02'], (-232.6, 38.3), 0), sillon=(['Armchair_01'], (-215.66, 27.16), None))
medidas = {}


def moldes():
    """Un ejemplar de cada mueble de la tienda, con el frente hacia +z y sin la luz pintada."""
    for n, (piezas, (cx, cz), giro) in MODELOS.items():
        partes, mats = [], []
        for pieza in piezas:
            a = next(a for a in M['actores'] if 'Tienda' in a['ruta'] and 'malla' in a and re.match(r'\d+ %s$' % re.escape(pieza), a['nombre']))
            for q in mundo(a):
                t = q['at']['POSITION'][q['tri']]
                m = P.quitar_piezas(q, (cx - 1.2, -1, cz - 1.2), (cx + 1.2, 4, cz + 1.2))['tri']
                resto = {tuple(x) for x in m.tolist()}
                tri = np.array([x for x in q['tri'].tolist() if tuple(x) not in resto])
                # Puede haber un vecino en la misma caja: se quedan las piezas cuyo centro está más cerca de este.
                otros = [c for c in CENTROS.get(pieza, []) if np.hypot(c[0] - cx, c[1] - cz) > .1]
                g = q['at']['POSITION'][tri].mean(1)
                for o in otros:
                    cerca = np.hypot(g[:, 0] - cx, g[:, 2] - cz) < np.hypot(g[:, 0] - o[0], g[:, 2] - o[1])
                    tri, g = tri[cerca], g[cerca]
                partes.append(glb.limpiar(dict(q, tri=tri, mat='S%d' % len(mats))))
                mats.append(a['mats'][int(q['mat'][1:])] if q['mat'][1:].isdigit() else a['mats'][0])
        v = np.concatenate([p['at']['POSITION'] for p in partes])
        lo, hi = v.min(0), v.max(0)
        c = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
        if giro is None:                                            # el respaldo es lo que queda alto
            alto = v[v[:, 1] > lo[1] + (hi[1] - lo[1]) * .8] - c
            giro = -np.degrees(np.arctan2(-alto[:, 0].mean(), -alto[:, 2].mean()))
            giro = round(giro / 5) * 5
        a = np.radians(giro)
        r = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        partes = [glb.mover(p, r, -r @ c) for p in partes]
        v = np.concatenate([p['at']['POSITION'] for p in partes])
        medidas[n] = v.min(0), v.max(0)
        suelta('Mueble_' + n, partes, ['L_%04d' % m for m in mats], molde=True)
        print('molde', n, 'giro', giro, np.round(v.max(0) - v.min(0), 2).tolist(), sum(len(p['tri']) for p in partes))


def moldes_puertas():
    for n, ids in MODELO.items():
        partes, mats = [], []
        for i in ids:
            for q in mundo(A[i]):
                partes.append(dict(q, mat='S%d' % len(mats)))
                mats.append(A[i]['mats'][int(q['mat'][1:])])
        v = np.concatenate([q['at']['POSITION'] for q in mundo(A[ids[2]])])          # el cerco da el centro
        lo, hi = v.min(0), v.max(0)
        c = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
        r = np.eye(3) if hi[0] - lo[0] > hi[2] - lo[2] else np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]])
        suelta('Mueble_puerta_' + n, [glb.mover(p, r, -r @ c) for p in partes], ['MI_%04d' % m for m in mats], molde=True)


CENTROS = {'dining_chair_02': [(-207.9, 33.4), (-207.4, 34.15), (-207.3, 32.65)], 'vintage_grandfather_clock_01': [(-203.1, z) for z in (24.2, 25.1, 26., 26.9)],
           'modern_arm_chair_01_legs': [], 'Ottoman_01': []}
# Las que se modelan en Blender (modelar_muebles.py), con sus medidas de la última vez.
medidas.update({n: (np.array(a), np.array(b)) for n, (a, b) in json.loads((FUENTE / 'muebles_medidas.json').read_text(encoding='utf8')).items()} if (FUENTE / 'muebles_medidas.json').exists() else
               dict(escolar=(np.array([-.21, 0, -.25]), np.array([.21, .80, .23])), sala=(np.array([-.27, 0, -.29]), np.array([.27, .83, .27])),
                    plegable=(np.array([-.23, 0, -.25]), np.array([.23, .79, .25])), oficina=(np.array([-.32, 0, -.32]), np.array([.32, .98, .32]))))
puestos = []


def planta(modelo, x, z, yaw):
    lo, hi = medidas[modelo]
    a = np.radians(yaw)
    r = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    return np.array([(x, z) + r @ q for q in ((lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2]))])


def separadas(a, b):
    for p in (a, b):
        for i in range(4):
            d = p[(i + 1) % 4] - p[i]
            n = np.array([-d[1], d[0]])
            u, v = a @ n, b @ n
            if u.max() <= v.min() + 1e-6 or v.max() <= u.min() + 1e-6:
                return True
    return False


def poner_cerca(modelo, x, z, yaw, y, muros):
    """En ese sitio o, si no cabe, en el más próximo donde quepa."""
    for d in sorted(((i * .25, k * .25) for i in range(-8, 9) for k in range(-8, 9)), key=lambda d: (d[0] ** 2 + d[1] ** 2, d)):
        try:
            return poner(modelo, x + d[0], z + d[1], yaw, y, muros)
        except AssertionError:
            pass
    raise AssertionError(('no cabe', modelo, x, z))


def poner(modelo, x, z, yaw, y=0, muros=None):
    q = planta(modelo, x, z, yaw)
    lo, hi = medidas[modelo]
    for otro, qo, yo in puestos:
        assert abs(yo - y) > 1.5 or separadas(q, qo), ('se atraviesan', modelo, x, z, otro)
    if muros:
        c = q.mean(0)
        for a, b in muros.corte(y + .3, q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()):
            s = np.array([a, b, b + 1e-4, a + 1e-4])
            assert separadas(q * .985 + c * .015, s), ('en la pared', modelo, x, z)
    puestos.append((modelo, q, y))
    P.plan['poner'].append(dict(modelo=modelo, p=[float(x), float(y), float(z)], yaw=float(yaw)))
    a = np.radians(yaw)
    m = (lo + hi) / 2
    P.plan['cajas'].append(dict(nombre='Choca_' + modelo, c=(float(x + np.cos(a) * m[0] + np.sin(a) * m[2]), float(y + hi[1] * .5), float(z - np.sin(a) * m[0] + np.cos(a) * m[2])),
                                s=[float(v) for v in (hi - lo) * (.92, 1, .92)], yaw=float(yaw), mat=None))


def contra_pared(modelo, x, z, dx, dz, muros, y=0):
    """De espaldas a la pared que hay en esa dirección."""
    d = muros.rayo(x, z, dx, dz, y + .5)
    assert d < 8, ('sin pared', modelo, x, z)
    f = d + medidas[modelo][0][2] - .02
    poner(modelo, x + dx * f, z + dz * f, np.degrees(np.arctan2(-dx, -dz)), y, muros)


def muebles(muros):
    m = dict(muros=muros)
    quita = quita_objetos
    # Las dos montoneras de sillas de plástico.
    quita((-15.5, -.1, .8), (-8.5, 2, 7.5))
    quita((36.6, -.1, 87.4), (43.2, 2, 94.2))
    # Un corro de sillas distintas, como si alguien hubiera convocado una reunión. Una mira hacia fuera.
    for i, s in enumerate(('comedor', 'escolar', 'sala', 'plegable', 'escolar', 'comedor', 'oficina', 'plegable', 'sala', 'escolar')):
        a = np.radians(36 * i + 11)
        r = 2.1 + (.12 if i % 3 else -.05)
        poner(s, -16 + r * np.sin(a), 6 + r * np.cos(a), 36 * i + 11 + (180 if i != 4 else 0) + (-6, 4, 0, 8, 2)[i % 5], **m)
    # Una sala de espera: tres filas iguales mirando a una pared vacía. Falta una y otra es de otro sitio.
    for f in range(3):
        for c in range(5):
            if (f, c) != (1, 3):
                poner('plegable' if (f, c) == (2, 0) else 'sala', 38.6 + c * .66, 89.2 + f * 1.25, 0, **m)
    # Las sillas sueltas dejan de ser todas la misma.
    def cambia(x, z, modelo, yaw, y=0):
        quita((x - .75, y - .1, z - .75), (x + .75, y + 1.4, z + .75), 'V_plastic')
        poner_cerca(modelo, x, z, yaw, y, muros)
    cambia(-37.4, 3.4, 'escolar', 200)
    cambia(-15.1, 22.8, 'tumbona', 135)
    cambia(43.3, -82.3, 'oficina', 40)
    cambia(46.7, 51.6, 'comedor', 290)
    cambia(125.5, -9.9, 'plegable', 15)
    cambia(-35.0, 90.8, 'comedor', 180, medir_suelo(-35, 90.8))
    # Cuatro sillas ante un televisor en el suelo eran la misma escena repetida.
    quita((117.3, -.1, -71.8), (119.3, 1.3, -69.4))
    poner('butaca', 118.3, -70.6, 210, **m)
    quita((143.4, -.1, 4.6), (145.4, 1.3, 7.0))
    poner('escolar', 144.4, 5.5, 0, **m)
    poner('escolar', 144.4, 6.7, 180, **m)
    # El segundo tresillo, idéntico al primero.
    quita((119, -.1, 1), (124.6, 2, 7))
    poner('butaca', 121.0, 2.6, 60, **m)
    poner('butaca', 123.4, 4.0, 240, **m)
    poner('mesita', 122.2, 3.3, 60, **m)
    # Parejas de cubos, cajas y maletas repetidas por medio mapa.
    quita((-50.6, -.1, -10.4), (-47.8, 1.5, -8.6))
    contra_pared('armario', -49.2, -9.5, *cerca(muros, -49.2, -9.5), muros)
    quita((-9.9, -.1, 82.9), (-7.9, 1.5, 85.6))
    poner('carretilla', -8.9, 84.8, 25, **m)
    poner('cajon', -8.8, 83.4, 80, **m)
    quita((-1.5, -.1, 33.7), (1.1, 1.5, 36))
    contra_pared('reloj', -.2, 34.8, *cerca(muros, -.2, 34.8), muros)
    quita((20.2, -.1, 73.9), (22, 1.5, 75.8))
    poner('mesa', 21.1, 74.8, 90, **m)
    quita((88.8, -.1, 5.5), (90.2, 1.5, 7.5))
    poner('tumbona', 89.4, 6.0, 90, **m)
    contra_pared('mesilla', 89.5, 7.6, *cerca(muros, 89.5, 7.6), muros)
    # Lámparas de pie hundidas en el suelo o en el aire.
    for x, y, z in ((142.4, .2, 41), (148.2, -.1, 46.4), (139.6, 2.2, 48.2), (132.5, 1.2, 39.6)):
        quita((x - 1, y - 1.1, z - .9), (x + 1, y + 1.1, z + .9), 'V_(Metal|Negro|Tulipa)')
    # En la sala del rodeo norte, una silla sola.
    poner('oficina', 28.9, 151.4, 150)


def cerca(muros, x, z):
    d = {k: muros.rayo(x, z, *k, y=.5) for k in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    return min(d, key=d.get)


def medir_suelo(x, z):
    h = [v for v in SUELOS.alturas(x, z) if v < 2]
    return float(max(h)) if h else 0.


def salas_atrio():
    """Seis salas: una vacía, tres con casi nada, una a medias y una completa."""
    def deja(x0, x1, z0, z1, queda):
        for a in M['actores']:
            if not a['ruta'].startswith('Mapa22/Verticalidad/Salas/') or a['ruta'].count('/') != 3:
                continue
            c = re.match(r'(\d+ )?(.*)', a['nombre'])[2]
            if 'malla' in a and re.match(r'\d+ |salas', a['nombre']) and not re.match(r'(Papel|Moqueta|Techo|Rodapie|Marco|Tubo|Negro|Cerco|Hoja)', c):
                if not (queda and re.match(queda, c)):
                    P.cambiar(a['id'], a['malla'], lambda p: P.quitar_piezas(p, (x0, 3.3, z0), (x1, 6.2, z1)))
            for k in (a.get('colisiones') or []) if a['nombre'] == 'Mueble' else []:
                p, _ = caja_ue(k)
                if x0 < p[0] < x1 and z0 < p[2] < z1 and not any(np.hypot(p[0] - q[0], p[2] - q[1]) < q[2] for q in MUEBLES_QUEDAN):
                    P.plan['quitar'].append(a['id'])
    deja(-.7, 4.6, 113.5, 119.7, r'(sofa_03|Television|Mio_(Nogal|Roble)\.001|Mio_Hueco|Mio_LatonViejo\.001)')      # salón: sofá y tele
    deja(-.7, 4.6, 121.5, 127.4, 'wooden_ladder')                                                                    # trastero: una escalera
    quedan = r'(ClassicNightstand|alarm_clock|Mio_(Nogal|Roble)\.002|Mio_Lino$|Mio_MantaRoja|Mio_AlfombraOliva|Mio_Fleco\.001|hanging_picture|old_bed)'
    deja(19.4, 24.8, 115.9, 122.2, quedan)                                                                            # dormitorio, completo
    deja(5.2, 10.05, 127.5, 133, None)                                                                                # oficina: vacía
    deja(10.05, 14.4, 127.5, 133, 'wall_clock')                                                                    # sala de espera: tres sillas y un reloj
    for z in (129.1, 129.8, 130.5):
        poner('sala', 13.99, z, 270, 3.4)
    deja(16, 19.9, 127.5, 133, 'power_box')                                                                          # enfermería: una cama
    deja(14.4, 16, 127.5, 130.2, None)
    poner('comedor', 23.6, 120.4, 200, 3.4)


MUEBLES_QUEDAN = [(-.02, 116.5, .3), (1.9, 119.17, .3), (3.64, 122.29, .3), (24.49, 116.93, .3), (22.41, 116.93, .3), (23.45, 116.93, .3), (24.3, 117.9, .3),
                  (15.28, 131.65, .3)]


# ------------------------------------------------------------------ puertas que no se abren
MODELO = dict(nogal=(58206, 50796, 81116), moho=(80100, 57814, 52974))


def puerta_cerrada(x, y, z, nx, nz, modelo, muros=None, abre=True):
    """En una pared que pasa por (x, z) y mira hacia (nx, nz)."""
    yaw = np.degrees(np.arctan2(nx, nz))
    hondo = .11
    c = np.array([x - nx * hondo, y, z - nz * hondo])
    if muros:
        lado = np.array([nz, -nx])
        for k in (-1, -.5, 0, .5, 1):
            for alto in (.3, 1.2, 2.5):
                d = muros.rayo(x + nx * .5 + lado[0] * k, z + nz * .5 + lado[1] * k, -nx, -nz, y + alto)
                assert abs(d - .5) < .02, ('la pared no es lisa', x, z, k, alto, d)
                d = muros.rayo(x - nx * .05 + lado[0] * k, z - nz * .05 + lado[1] * k, -nx, -nz, y + alto)
                assert d > .22, ('la pared no es lisa: es muy fina', x, z, d)
    if abre:
        t, u = np.array([abs(nz), 0, abs(nx)]), np.array([abs(nx), 0, abs(nz)])
        p = np.array([x, y, z])
        lo, hi = p - t * .74 - u * .05 - (0, .02, 0), p + t * .74 + u * .05 + (0, 2.14, 0)
        if abre is True:
            abrir(lo, hi)
        else:
            for k in ('papel', 'zocalo'):
                k = 'N_%s_%s' % (abre, k)
                antes = len(P.hechas[k][0]['tri'])
                P.hechas[k] = [glb.restar(q, lo, hi) for q in P.hechas[k]]
                assert len(P.hechas[k][0]['tri']) != antes, k
    P.plan['poner'].append(dict(modelo='puerta_' + modelo, p=c.tolist(), yaw=float(yaw)))
    a = abs(nx) > .5
    P.plan['cajas'].append(dict(nombre='Cerrada', c=(c[0], y + 1.1, c[2]), s=(.14, 2.2, 1.58) if a else (1.58, 2.2, .14), mat=None))
    cerradas.append(dict(centro=[float(x), float(y + 1.08), float(z)], normal=[float(nx), 0., float(nz)]))


cerradas = []


def cierres(muros):
    for x, z, dx, dz, modelo in ((-54, 21, -1, 0, 'nogal'), (61.5, 103, 0, 1, 'moho'), (158, 9, 1, 0, 'nogal'), (72.5, -89, 0, -1, 'moho'), (4.5, -23, 1, 0, 'nogal'),
                                 (25.5, -33, 1, 0, 'moho'), (29.5, 88, 0, 1, 'nogal'), (-29.5, 101.9, 0, 1, 'moho'), (96, 33, 0, 1, 'nogal'), (-54, -40, -1, 0, 'moho')):
        # Se busca a lo largo de la pared el primer trozo liso donde quepa.
        for k in (0, .5, -.5, 1, -1, 1.5, -1.5, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -8):
            px, pz = x + k * abs(dz), z + k * abs(dx)
            d = muros.rayo(px, pz, dx, dz)
            if not .9 < d < 7:
                continue
            try:
                n = len(cerradas)
                puerta_cerrada(px + dx * d, 0, pz + dz * d, -dx, -dz, modelo, muros)
                break
            except AssertionError as e:
                assert len(cerradas) == n and 'lisa' in str(e), e
        else:
            raise AssertionError(('sin sitio para la puerta', x, z))
    # En el rodeo del norte y al final de la Entrada al vacío (allí el muro es de cajas: la puerta va por delante).
    puerta_cerrada(36.3, 0, 148.2, -1, 0, 'nogal', abre='PasoNorte')
    puerta_cerrada(26.9, 0, 166.2, 1, 0, 'moho', abre='PasoNorte')
    puerta_cerrada(0, 0, 253.35, 0, -1, 'nogal', abre=False)
    # Las de la galería de arriba del atrio eran un dibujo con la textura mal puesta, y una estaba a medio abrir:
    # ahora son como las demás. La octava queda sobre la escalera, sin suelo delante.
    P.plan['quitar'] += [a['id'] for a in M['actores'] if re.match(r'\d+ (Hoja|Cerco)_(Nogal|Moho)$', a['nombre'])]
    for x, z, nx, nz, modelo in ((5, 115.9, 1, 0, 'nogal'), (5, 120.1, 1, 0, 'moho'), (5, 124.7, 1, 0, 'nogal'), (19, 117.3, -1, 0, 'nogal'), (19, 123.5, -1, 0, 'moho'),
                                 (10, 127.1, 0, -1, 'nogal'), (14.2, 127.1, 0, -1, 'moho')):
        puerta_cerrada(x, 6.8, z, nx, nz, modelo, abre=False)
    puerta_cerrada(8.6, 6.8, 113.1, 0, 1, 'nogal', abre=False)
    cerradas.pop()                                                    # da al hueco de la escalera: se ve, pero no se llega


# ------------------------------------------------------------------ datos del juego
def datos(rotas_):
    ruta = RAIZ / 'Content/Datos/juego.json'
    j = json.loads(ruta.read_text(encoding='utf8'))
    v = j['Verticalidad'][0]['campos']
    v['pasos'] = []
    v['lamparas'] = []
    v['pozos']['centro'] = [-89.85 + FX, -6, 131.25 + FZ]
    v['reinicioPozos'] = [9.9, .05, 143.0]
    j['PuertasCerradas'] = [dict(id=0, nombre='PuertasCerradas', p=[0, 0, 0], q=[0, 0, 0, 1], s=[1, 1, 1], campos=dict(puertas=cerradas))]
    for c in j['Nivel0Sonido'][0]['campos']['ambiente']:
        if c['clip']['nombre'] == 'fluorescent_hum':
            c['volumen'] = .012
    j['HuecosTecho'][0]['campos']['huecos'] = [p.tolist() for p in PLACAS]
    lugares = j['PanelTP'][0]['campos']['lugares']
    cerca_ = lambda l: min(np.hypot(l['pie'][0] - p[0], l['pie'][2] - p[2]) for p in PLACAS) < 3.2
    lugares[:] = [l for l in lugares if not re.match(r'Placa \d+$', l['nombre']) or cerca_(l)]
    fosas = {'Entrada': (9.9, 142.6, 0), 'En el centro': (9.9, 159.75, 0), 'Al borde de un pozo': (9.9, 147.05, 0), 'Salida norte': (9.9, 176.45, 0), 'Esquina': (-4.75, 142.05, 45)}
    lugares[:] = [l for l in lugares if l['grupo'] not in ('Entre el Atrio y el vacío', 'Lámparas rotas', 'Puertas cerradas') and l['nombre'] != 'Lámpara rota' and
                  not (l['grupo'] == 'Cosas atravesadas' and l['nombre'] not in P.QUEDAN)]
    for l in lugares:
        if l['nivel'] == 'Las Fosas':
            l['pie'][0], l['pie'][2] = fosas[l['nombre']][:2]
    i = max(i for i, l in enumerate(lugares) if l['nivel'] == 'Las Fosas') + 1
    lugares[i:i] = [dict(nivel='Las Fosas', grupo='Entre el Atrio y el vacío', nombre=n, pie=[x, 0, z], rumbo=r, cabeceo=2)
                    for n, x, z, r in (('Sala de la silla', 27.9, 146.6, 60), ('Sala vacía', 33.2, 163, -45), ('Vestíbulo del norte', 24, 183.6, -90), ('Camino al vacío', 0, 186.5, 0),
                                       ('Pasillo oeste al Nivel 0', -8.4, 120, 180), ('Pasillo este al Nivel 0', 27.6, 113.5, 180))]
    n0 = max(i for i, l in enumerate(lugares) if l['nivel'] == 'Nivel 0') + 1
    lugares[n0:n0] = [dict(nivel='Nivel 0', grupo='Lámparas rotas', nombre='Lámpara rota %d' % (o['n'] + 1), pie=[round(o['mira'][0], 2), 0, round(o['mira'][1], 2)],
                           rumbo=round(o['mira'][2], 1), cabeceo=2) for o in rotas_] + \
                     [dict(nivel='Nivel 0', grupo='Puertas cerradas', nombre='Cerrada %d' % (k + 1), pie=[c['centro'][0] + c['normal'][0] * 1.4, 0, c['centro'][2] + c['normal'][2] * 1.4],
                           rumbo=round(float(np.degrees(np.arctan2(-c['normal'][0], -c['normal'][2]))), 1), cabeceo=4) for k, c in enumerate(cerradas[:10])]
    ruta.write_text(json.dumps(j, ensure_ascii=False), encoding='utf8')


def todo(plan, hechas):
    global ATRIO, SUELOS
    P.plan, P.hechas = plan, hechas
    muros = Muros()
    techos = Techos(triangulos(r'(V_)?(Techo|Boveda|Yeso)'))
    SUELOS = Techos(triangulos(r'(V_)?(Moqueta|Azulejo|Gresite|Suelo|Parquet)_'))
    marcos = atrio_y_fosas()
    t = P.hechas['A78148']
    m, d = P.matriz(A[78148]['t'])
    ATRIO = Techos(np.concatenate([q['at']['POSITION'][q['tri']] for q in [glb.mover(p, m, d) for p in t] + P.hechas['N_TechoGalerias']]))
    conexiones()
    moldes()
    moldes_puertas()
    muebles(muros)
    salas_atrio()
    cierres(muros)
    buenas, ahora = luces(marcos, muros, techos)
    objetos = [(q.min(0), q.max(0)) for a in M['actores'] if 'malla' in a and a['nombre'].startswith('V_') and not re.match(r'V_(Rodapie|Papel|Yeso|Boveda)', a['nombre'])
               for p in mundo(a) for q in piezas(p)]
    objetos += [(np.array([q[:, 0].min(), 0, q[:, 1].min()]), np.array([q[:, 0].max(), 1, q[:, 1].max()])) for _, q, y in puestos if y < 1]
    buenas, rotas_ = rotas(buenas, muros, objetos)
    # Desde dónde se mira cada una: en el lado con más sitio.
    for o in rotas_:
        x, _, z = o['p']
        d = {k: muros.rayo(x, z, *k) for k in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        k = max(d, key=d.get)
        s = min(4.8, d[k] - .5)
        o['mira'] = [x + k[0] * s, z + k[1] * s, float(np.degrees(np.arctan2(-k[0], -k[1])))]
    (RAIZ / 'Content/Datos/luminarias.json').write_text(json.dumps(buenas + lamparas + [l for l in ahora if l.get('vacio')]), encoding='utf8')
    placas(rotas_, buenas)
    P.plan['quitar'] += [a['id'] for a in M['actores'] if re.match(r'Lamparas_\d+_\d+$', a['nombre'])]     # los restos repetidos de antes
    datos(rotas_)


def placas(rotas_, buenas):
    """Las placas sueltas del techo, a la mitad y sin juntarse entre ellas ni con las lámparas rotas."""
    global PLACAS
    luz = np.array([[l['p'][1], l['p'][2], l['p'][0]] for l in buenas]) / 100
    PLACAS = []
    for a in M['actores']:
        if not re.match(r'Placa \d+ ', a['nombre']):
            continue
        p = P.matriz(a['t'])[1]
        d = np.abs(luz - p)
        if len(PLACAS) >= 30 or any(np.hypot(*(p - q)[[0, 2]]) < 14 for q in PLACAS) or any(np.hypot(p[0] - o['p'][0], p[2] - o['p'][2]) < 9 for o in rotas_) or \
                (np.maximum(d[:, 0], d[:, 2])[d[:, 1] < .5] < .95).any():
            P.plan['quitar'].append(a['id'])
        else:
            PLACAS.append(p)
    print('placas del techo', len(PLACAS))



def piezas(p):
    v, t = p['at']['POSITION'], p['tri']
    if not len(t):
        return
    _, j = np.unique(v.round(3), axis=0, return_inverse=True)
    j = j.ravel()[t]
    n = j.max() + 1
    _, c = P.connected_components(P.coo_matrix((np.ones(2 * len(j)), (np.r_[j[:, 0], j[:, 1]], np.r_[j[:, 1], j[:, 2]])), (n, n)), False)
    c = c[j[:, 0]]
    o = np.argsort(c, kind='stable')
    for g in np.split(o, np.flatnonzero(np.diff(c[o])) + 1):
        yield v[t[g]].reshape(-1, 3)
