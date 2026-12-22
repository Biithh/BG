# Cartógrafo · Revisión 19 · Ala norte sin función reconocible
# backrooms.py la incluye con exec(). El trazado (salas y huecos) sale de trazado.py.
# Regla: cada objeto parece colocado a propósito, pero ninguno sirve para nada donde está.
import sys as _sys
_sys.path.insert(0, str(HERE))
from trazado import trazar, Y0
TRAZA, SALAS, HUECOS = trazar(23)
NORTE = {}          # nombre -> índice de sala
PAREDES = ('Papel', 'Rayas', 'Lunares', 'Azulejo', 'Lino')

def _zonas():
    M.update({'Taquilla': mat_plain('Taquilla', (.42, .47, .45), .38, .55),
              'Linea': mat_plain('Linea', (.74, .66, .28), .6),
              'Gondola': mat_plain('Gondola', (.83, .82, .78), .35, .2),
              'Producto1': mat_plain('Producto1', (.62, .12, .08), .5)})
    FLAT.update(('Taquilla', 'Linea', 'Gondola', 'Producto1'))
    for s in SALAS:
        if not s['cells']: continue
        cs = [(i, j + Y0) for i, j in s['cells']]
        assert all(cell_room[i][j] == -1 for i, j in cs)
        rid[s['nombre']] = NORTE[s['nombre']] = new_room(cs, s['h'], s['floor'], s['wall'], s['nombre'])
        surfaces(rooms[-1])

def _pasos():
    for (o, i, j), t in HUECOS.items():
        e = (o, i, j + Y0)
        assert nuevas.get(e) == 'wall' and min(ends(e)) >= 0, e
        nuevas[e] = t

# ---------------------------------------------------------------- colocación
atr = random.Random(1919)
def caja(F, p, s):
    """Colisión de una pieza girada en múltiplos de 90°."""
    c = F @ Vector(p); w, d = (s[0], s[1]) if abs(F[0][0]) > .5 else (s[1], s[0])
    COLL.append([c.x, c.y, c.z, w, d, s[2]])

_paso = []
def _preparar():
    for (o, i, j), t in nuevas.items():
        if t == 'wall' or max(i * C, 0) < 0 or j < Y0 - 1: continue
        r = .55 if t == 'window' else 1.35
        if o == 'v': _paso.append((i * C - r, j * C - .1, i * C + r, j * C + 2.1))
        else: _paso.append((i * C - .1, j * C - r, i * C + 2.1, j * C + r))

def libre(rid_, x0, y0, x1, y1):
    cel = [(i, j) for i in range(int(x0 // C), int(x1 // C) + 1) for j in range(int(y0 // C), int(y1 // C) + 1)]
    if any(not (0 <= i < W and 0 <= j < H) or cell_room[i][j] != rid_ for i, j in cel): return False
    if any(a < x1 and c > x0 and b < y1 and d > y0 for a, b, c, d in _paso): return False
    return not any(cx - w / 2 < x1 and cx + w / 2 > x0 and cy_ - d / 2 < y1 and cy_ + d / 2 > y0 and cz + h / 2 > .05
                   for cx, cy_, cz, w, d, h in COLL)

def suelto(r, w, d, m=.75):
    """Centro de un hueco de w × d con margen m alrededor, lejos de los pasos."""
    cs = rooms[r]['cells']
    for _ in range(160):
        i, j = atr.choice(cs); x = i * C + atr.uniform(0, 2); y = j * C + atr.uniform(0, 2)
        if libre(r, x - w / 2 - m, y - d / 2 - m, x + w / 2 + m, y + d / 2 + m): return x, y

def contra(r, w, d, normales=None):
    """Tramo de pared libre: devuelve el marco cuyo +Y entra en la sala, con origen en la cara de la pared."""
    cs = rooms[r]['cells']
    for _ in range(260):
        i, j = atr.choice(cs); n = atr.choice(normales or (0, 1, 2, 3)); t = atr.uniform(.0, 2)
        if n == 0: e = ('h', i, j); x, y, a = i * C + t, j * C + .1, 0
        elif n == 1: e = ('h', i, j + 1); x, y, a = i * C + t, j * C + 1.9, math.pi
        elif n == 2: e = ('v', i, j); x, y, a = i * C + .1, j * C + t, -math.pi / 2
        else: e = ('v', i + 1, j); x, y, a = i * C + 1.9, j * C + t, math.pi / 2
        if nuevas.get(e) != 'wall': continue
        F = frame(x, y, 0, a); q = [F @ Vector((s * w / 2, v, 0)) for s in (-1, 1) for v in (.03, d)]
        # toda la anchura debe apoyarse en pared maciza
        ok = True
        for s in (-.5, -.25, 0, .25, .5):
            b = F @ Vector((s * w, -.1, 0))
            k = ('h', int(b.x // C), round(b.y / C)) if n < 2 else ('v', round(b.x / C), int(b.y // C))
            ok &= nuevas.get(k) == 'wall'
        if ok and libre(r, min(p.x for p in q), min(p.y for p in q), max(p.x for p in q), max(p.y for p in q)): return F, a

def en(F, x, y): v = F @ Vector((x, y, 0)); return v.x, v.y

# ------------------------------------------------------------------- gestos
def g_silla_rincon(r):
    q = contra(r, 1.0, 1.5)
    if q: F, a = q; silla(*en(F, 0, .62), a + math.pi + .05); return True
def g_fila(r):
    q = contra(r, 5.0, 1.9)
    if not q: return
    F, a = q
    for k, x in enumerate((-2.1, -1.35, -.6, .15, 2.0)): silla(*en(F, x, 1.0), a + math.pi if k != 3 else a)
    return True
def g_mostrador_pegado(r):       # el lado de atender mira a la pared: no cabe nadie
    q = contra(r, 3.4, 1.7, (1,))
    if q: F, a = q; mostrador(*en(F, 0, .92), 3.0); return True
def g_mostrador_suelto(r):
    p = suelto(r, 2.0, 1.4)
    if p: mostrador(p[0], p[1], 1.7); return True
def g_telefono_alto(r):
    q = contra(r, .9, .8)
    if q and rooms[r]['h'] > 2.7:
        F, a = q; x, y = en(F, 0, .12); ph('korean_public_payphone_01', x, y, a, z=1.95, s=.01, coll=False); return True
def g_telefono(r):
    q = contra(r, .9, .8)
    if q: F, a = q; x, y = en(F, 0, .12); ph('korean_public_payphone_01', x, y, a, z=1.15, s=.01, coll=False); return True
def g_relojes(r):
    q = contra(r, 3.0, .5)
    if q:
        F, a = q
        for x, z in ((-1.1, 1.9), (-.45, 1.9), (.9, 1.25)): reloj(*en(F, x, .0), z, a)
        return True
def g_reloj_suelo(r):
    q = contra(r, .9, .5)
    if q: F, a = q; reloj(*en(F, 0, 0), .27, a); return True
def g_coche(r):
    if rooms[r]['h'] < 2.3: return
    p = suelto(r, 5.6, 5.6, .5)
    if p: ph('covered_car', p[0], p[1], atr.uniform(.2, 1.2)); return True
def g_escalera(r):               # sube hasta la pared y termina
    n = 8; q = contra(r, 1.9, n * .3 + 1.2)
    if not q or rooms[r]['h'] < 2.6: return
    F, a = q
    for i in range(n):
        z = (n - i) * .165; y = (i + .5) * .3
        part('Madera', F, (0, y, z / 2 - .02), (1.7, .3, z - .04)); part('Barniz', F, (0, y + .01, z - .02), (1.76, .32, .04), .008)
        caja(F, (0, y, z / 2), (1.76, .3, z))
    return True
def g_tarima(r):
    p = suelto(r, 3.1, 2.1)
    if not p: return
    F = frame(*p); part('Barniz', F, (0, 0, .14), (3.0, 2.0, .28), .01); caja(F, (0, 0, .14), (3.0, 2.0, .28))
    part('Moqueta', F, (0, 0, .285), (2.8, 1.8, .012)); floor_lamp_en(p[0] + 1.05, p[1] - .5, .29); return True
def floor_lamp_en(x, y, z):
    ph('potted_plant_02', x, y, 1.1, z=z, coll=False)
def g_columnas_cortas(r):        # pilares que no llegan al techo
    h = rooms[r]['h'] - .45; n = 0
    for _ in range(3):
        p = suelto(r, .6, .6, 1.0)
        if p: w = atr.choice((.21, .3, .38)); tab(p[0] - w, p[1] - .3, p[0] + w, p[1] + .3, h); n += 1
    return n > 0
def g_muretes(r):
    n = 0
    for _ in range(3):
        l = atr.choice((1.6, 2.8, 4.2)); v = atr.random() < .5
        p = suelto(r, *((.2, l) if v else (l, .2)), .95)
        if not p: continue
        w, d = (.1, l / 2) if v else (l / 2, .1)
        tab(p[0] - w, p[1] - d, p[0] + w, p[1] + d, 1.1); box('Barniz', p[0] - w - .03, p[1] - d - .03, 1.1, p[0] + w + .03, p[1] + d + .03, 1.14); n += 1
    return n > 0
def g_parche(r):                 # rectángulo de otro suelo, sin relación con la sala
    w, d = atr.choice(((3.1, 2.3), (1.3, 4.7), (4.3, 1.9))); p = suelto(r, w, d, .1)
    if not p: return
    F = frame(*p); k = 'Parquet' if rooms[r]['floor'] != 'Parquet' else 'Mosaico'
    part(k, F, (0, 0, .005), (w, d, .014)); part('Laton', F, (0, 0, .003), (w + .05, d + .05, .012))
    silla(p[0] + w / 2, p[1] - d * .3, atr.uniform(0, 6.2)); return True
def g_lamparas(r):
    q = contra(r, 1.8, 1.5)
    if q:
        F, a = q
        for x, y in ((-.5, .4), (.1, .45), (.45, .95)): lampara(*en(F, x, y))
        return True
def g_tele(r):
    q = contra(r, 1.0, 1.4)
    if q: F, a = q; ph('television_02', *en(F, 0, .55), a + math.pi); return True
def g_cama(r):
    p = suelto(r, 1.2, 2.2, .9)
    if p: bed(p[0], p[1], atr.choice((0, math.pi))); return True
def g_taquillas(r):
    p = suelto(r, 1.3, .6, .9)
    if not p: return
    f = frame(p[0], p[1], 0, 0)
    for i in (-1, 0, 1):
        g = f @ frame(i * .4, 0)
        part('Taquilla', g, (0, 0, 1.02), (.388, .48, 1.85), .006); part('Grafito', g, (0, .242, 1.02), (.365, .006, 1.81))
        part('Taquilla', g, (0, .246, 1.02), (.355, .01, 1.795), .004); part('Acero', g, (.13, .256, .97), (.02, .02, .11), .006)
        for v in range(5): part('Grafito', g, (0, .252, 1.73 - v * .035), (.2, .004, .012))
    part('Grafito', f, (0, 0, .05), (1.2, .46, .1)); caja(f, (0, 0, .97), (1.2, .5, 1.95)); return True
def g_senal(r):
    p = suelto(r, .6, .6)
    if p: ph('WetFloorSign_01', p[0], p[1], atr.uniform(0, 6), coll=False); return True
def g_barandilla(r):             # protege un cuadrado de suelo vacío
    p = suelto(r, 2.0, 1.45, .8)
    if not p: return
    x, y = p; X, Y = x + 1.0, y + .72; x -= 1.0; y -= .72
    for a in ((x, y, X, y), (X, y, X, Y), (X, Y, x, Y), (x, Y, x, y)): barra(*a, 0, 0)
    COLL.append([(x + X) / 2, (y + Y) / 2, .55, X - x + .1, Y - y + .1, 1.1]); return True
def g_caja(r):
    p = suelto(r, 1.2, 1.2)
    if p: cafe(p[0], p[1], 0, False); ph('CashRegister_01', p[0], p[1], atr.uniform(0, 6), z=.76, coll=False); return True
def g_gondola(r):                # estantería de tienda con un solo producto
    p = suelto(r, 1.1, 4.0, .8)
    if not p: return
    f = frame(*p); part('Gondola', f, (0, 0, .87), (.06, 4, 1.75)); part('Gondola', f, (0, 0, .08), (1.0, 4, .16), .01)
    for z in (.45, .85, 1.25, 1.62):
        for s in (-1, 1): part('Gondola', f, (s * .26, 0, z), (.46, 4, .025))
    part('Producto1', f, (.3, .7, .95), (.2, .14, .18), .004); caja(f, (0, 0, .87), (1.02, 4, 1.75)); return True
def g_rendija(r):                # dos tabiques a 45 cm con una lámpara encerrada
    p = suelto(r, 1.0, 2.6, .9)
    if not p or rooms[r]['h'] < 2.4: return
    x, y = p; h = rooms[r]['h']
    tab(x - .5, y - 1.3, x - .3, y + 1.3, h); tab(x + .3, y - 1.3, x + .5, y + 1.3, h); lampara(x, y + .3); return True
def g_planta(r):
    p = suelto(r, .7, .7)
    if p: ph(atr.choice(('potted_plant_01', 'potted_plant_02')), p[0], p[1], atr.uniform(0, 6)); return True
def g_sofa(r):                   # sofá de cara a la pared
    q = contra(r, 2.3, 2.1, (0, 1))
    if q: F, a = q; sofa(*en(F, 0, 1.25), a + math.pi, k='TerciopeloOcre', seats=2); return True
def g_pupitre(r):
    p = suelto(r, .9, 1.7, .7)
    if p: ph('SchoolDesk_01', p[0], p[1], 0); ph('SchoolChair_01', p[0], p[1] - 1.05, math.pi, coll=False); return True
def g_cartelera(r):
    q = contra(r, 2.8, .5)
    if q: F, a = q; cartelera(*en(F, 0, 0), .66, a); return True
def g_mesa(r):
    p = suelto(r, 5.2, 2.4, .6)
    if p: mesa(p[0], p[1], 5.0, .8); silla(p[0] + 1.9, p[1] - 1.1, 1.3); return True
def g_cerco(r):                  # cerco de puerta en una pared maciza
    q = contra(r, 1.7, .5)
    if q: F, a = q; doorway(F @ frame(0, -.1), None); FRAMES.pop(); return True
def g_bancos(r):
    p = suelto(r, 1.7, 1.3)
    if p: ph('painted_wooden_bench', p[0], p[1] - .38, 0); ph('painted_wooden_bench', p[0], p[1] + .38, math.pi); return True
def g_butaca(r):
    p = suelto(r, 1.1, 1.1)
    if p: ph(atr.choice(('mid_century_lounge_chair', 'modern_arm_chair_01')), p[0], p[1], atr.uniform(0, 6)); return True
def g_bidon(r):
    p = suelto(r, .7, .7)
    if p: T, lo, hi = ph('Barrel_01', p[0], p[1], 0); taza(p[0] + .08, p[1], hi.z); return True
def g_archivador(r):
    p = suelto(r, .8, .8)
    if p: ph('drawer_cabinet', p[0], p[1], atr.uniform(0, 6)); return True
def g_fuente(r):
    q = contra(r, .9, 1.4, (2,))
    if q: F, a = q; fuente(*en(F, 0, .3)); return True
def g_carro(r):
    p = suelto(r, 1.3, 1.3)
    if p: ph('CoffeeCart_01', p[0], p[1], atr.uniform(0, 6)); return True
def g_barrera(r):
    p = suelto(r, 2.6, 2.6, .5)
    if p: ph('concrete_road_barrier', p[0], p[1], atr.uniform(.2, 1.3)); return True

def alberca(x0, y0, x1, y1, h, agua):
    t = .25
    for a, b, c, d in ((x0 - t, y0 - t, x1 + t, y0), (x0 - t, y1, x1 + t, y1 + t), (x0 - t, y0, x0, y1), (x1, y0, x1 + t, y1)):
        box('Azulejo', a, b, 0, c, d, h); box('Blanco', a - .03, b - .03, h, c + .03, d + .03, h + .04)
        COLL.append([(a + c) / 2, (b + d) / 2, h / 2, c - a, d - b, h + .04])
    if agua:
        box('AguaReal', x0, y0, .03, x1, y1, h - .07); COLL.append([(x0 + x1) / 2, (y0 + y1) / 2, h / 2, x1 - x0, y1 - y0, h])

def _objetos():
    _preparar()
    N = NORTE; HITOS.update(N)
    # --- Llano: 42 m de techo a 2,4 m. Casi nada, y nada alineado.
    r = N['Llano']; h = 2.4
    for x, y, a, b in ((27.2, 105.7, .3, .3), (33.9, 113.1, .55, .2), (44.6, 106.4, .3, .3), (46.1, 106.9, .2, .45),
                       (52.3, 114.7, .3, .3), (38.7, 124.9, .22, .8), (57.8, 109.2, .8, .22)):
        if libre(r, x - a, y - b, x + a, y + b): tab(x - a, y - b, x + a, y + b, h)
    for x, y, a in ((41.2, 110.3, 0), (41.9, 110.5, 1.2), (40.9, 111.2, 2.8)): silla(x, y, a)
    box('Linea', 30.0, 108.55, -.002, 38.6, 108.65, .004); box('Linea', 38.5, 108.55, -.002, 38.6, 112.1, .004)
    ph('covered_car', 50.2, 110.8, .52)
    # --- Pozo: 6 × 6 m y nueve de alto, con una mesa puesta para nadie.
    mesa(97.3, 113.6, 1.3, .7); silla(97.2, 112.7, math.pi); taza(97.6, 113.6)
    # --- Charcos: tres vasos de agua sin tamaño útil.
    alberca(109.0, 100.3, 112.6, 104.2, .42, True); alberca(118.4, 99.2, 119.6, 107.5, .62, True); alberca(121.8, 114.9, 128.1, 116.6, .3, False)
    silla(114.4, 107.6, 2.2)
    # --- Alta: un pilar que se queda a media altura y una farola sin calle.
    tab(149.1, 123.3, 150.0, 124.6, 4.1); tab(155.6, 127.9, 156.1, 128.4, 7.4); street_lamp(146.3, 129.7, .8, 3.6)
    sofa(158.2, 119.4, math.pi / 2, k='Pana', seats=3)
    # --- Baja
    for x, y in ((8.4, 129.3), (9.1, 129.6), (17.7, 134.9)): lampara(x, y)
    # --- Resto: menos de la mitad de las salas tiene algo. Cada gesto se gasta antes de repetirse.
    todos = [v for k, v in sorted(globals().items()) if k.startswith('g_') and callable(v)]
    bolsa = []; vacias = 0; log = []
    otras = [n for n in N if n.startswith('Norte')]; atr.shuffle(otras)
    for n in ['Llano', 'UmbralA', 'UmbralB', 'Baja', 'Raya'] + otras:
        r = N[n]; m = len(rooms[r]['cells'])
        k = 1 if n in ('Raya', 'UmbralA', 'UmbralB', 'Baja') else 2 if n == 'Llano' else atr.choices((0, 1, 2 if m > 24 else 1), (38, 44, 18))[0]
        if not k: vacias += 1
        for _ in range(k):
            if len(bolsa) < 6: q = todos[:]; atr.shuffle(q); bolsa += q
            for g in list(bolsa):
                if g(r): bolsa.remove(g); log.append((n, g.__name__[2:])); GESTOS.setdefault(g.__name__[2:], (n, len(COLL))); break
    print('Norte:', len(N), 'salas,', vacias, 'vacías,', len(log), 'gestos', log)

HITOS = {}; GESTOS = {}
def luces_norte(r, h):
    """Luminarias sin retícula: salas escasas, filas pegadas a un lado, grupos y huecos a oscuras."""
    cs = sorted(r['cells']); q = random.Random(r['kind']); pw = 74 if h < 3 else 84 if h < 4 else 130 if h < 7 else 190
    modo = q.choices(('suelta', 'fila', 'grupo'), (62, 22, 16))[0]
    n0 = len(LIGHTS); xs = sorted({i for i, j in cs}); ys = sorted({j for i, j in cs}); largo = len(xs) < len(ys)
    if r['kind'] == 'Pozo': return panel(97.0, 113.25, h, False, 210, True)
    cand = []
    if modo == 'fila':
        k = q.choice(ys if not largo else xs); cand = [c for c in cs if (c[1] if not largo else c[0]) == k][::2]
    if modo == 'grupo':
        a = q.choice(cs); cand = [c for c in cs if abs(c[0] - a[0]) <= 2 and abs(c[1] - a[1]) <= 1]
    # Cobertura: toda celda queda a menos de unos 6 m de una luz.
    puesta = []
    def pon(c, on=True):
        rot = q.random() < .3
        x, y = c[0] * C + 1, c[1] * C + 1
        n = len(LIGHTS); panel(x + (.25 if rot else 0), y + (0 if rot else .25), h, rot, pw, on)
        if len(LIGHTS) > n and on: puesta.append(c)
    for c in cand: pon(c, q.random() > .12)
    resto = cs[:]; q.shuffle(resto); alc = 2.6 if h < 4 else 3.4
    for c in resto:
        if all(math.hypot(c[0] - a, c[1] - b) > alc for a, b in puesta): pon(c)
        elif q.random() < .02: pon(c, False)
