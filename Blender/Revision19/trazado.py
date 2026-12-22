# Cartógrafo · Revisión 19 · Trazado del ala norte (184 × 60 m, celdas de 2 m)
# Python puro: decide salas y huecos. La semilla es fija, así que el mapa no cambia entre partidas.
# Criterio: nada de salas temáticas ni ejes. Tamaños dispares, plantas quebradas y techos que no
# corresponden al tamaño de la sala. Unos pocos espacios se han colocado a mano; el resto rellena.
import random
NX, NY, Y0 = 92, 30, 42
VIEJOS = [(4, 5), (20, 21), (33, 34), (43, 44), (52, 53), (68, 69), (85, 86)]   # huecos hacia la revisión 17
FIJAS = {   # nombre: (rectángulos en celdas [x0,y0,x1,y1), altura, pared, suelo)
    'Llano':   ([(10, 9, 31, 18), (17, 18, 24, 24), (6, 12, 10, 14)], 2.4, 'Papel', 'Moqueta'),
    'Raya':    ([(34, 4, 35, 25), (35, 24, 45, 25), (44, 25, 45, 29)], 2.45, 'Lino', 'Moqueta'),
    'Pozo':    ([(47, 13, 50, 16)], 9.0, 'Papel', 'Moqueta'),
    'Charcos': ([(53, 7, 63, 14), (59, 14, 66, 18), (51, 11, 53, 12)], 3.6, 'Azulejo', 'Suelo'),
    'UmbralA': ([(70, 4, 75, 11)], 2.9, 'Papel', 'Moqueta'),
    'UmbralB': ([(75, 2, 80, 11), (80, 6, 83, 9)], 2.9, 'Papel', 'Moqueta'),
    'Alta':    ([(71, 16, 81, 25), (81, 21, 84, 25)], 7.4, 'Lino', 'Moqueta'),
    'Baja':    ([(1, 20, 12, 27), (12, 25, 15, 27)], 2.2, 'Rayas', 'Moqueta'),
}
def trazar(semilla=41):
    R = random.Random(semilla)
    g = [[-1] * NY for _ in range(NX)]; salas = []
    def nueva(cells, **kw):
        for i, j in cells:
            assert g[i][j] == -1, (kw, i, j); g[i][j] = len(salas)
        salas.append(dict(cells=list(cells), **kw))
    for n, (rs, h, w, f) in FIJAS.items():
        cs = sorted({(i, j) for a, b, c, d in rs for i in range(a, c) for j in range(b, d)})
        nueva(cs, nombre=n, h=h, wall=w, floor=f)
    fijas = len(salas)
    formas = [(1, 9), (1, 14), (2, 5), (2, 9), (3, 3), (3, 7), (4, 5), (5, 7), (6, 6), (6, 4), (9, 4), (8, 7), (2, 12), (11, 6)]
    while True:
        libres = [(i, j) for i in range(NX) for j in range(NY) if g[i][j] < 0]
        if not libres: break
        i, j = R.choice(libres); w, h = R.choice(formas)
        if R.random() < .5: w, h = h, w
        x0 = x1 = i; y0 = y1 = j        # crece hasta su forma o hasta chocar
        vivos = [0, 1, 2, 3]
        while vivos:
            s = R.choice(vivos)
            a, b, c, d = x0, y0, x1, y1
            if s == 0: a -= 1
            if s == 1: c += 1
            if s == 2: b -= 1
            if s == 3: d += 1
            if c - a + 1 > w or d - b + 1 > h or a < 0 or b < 0 or c >= NX or d >= NY or \
               any(g[u][v] >= 0 for u in range(a, c + 1) for v in range(b, d + 1)): vivos.remove(s); continue
            x0, y0, x1, y1 = a, b, c, d
        nueva([(u, v) for u in range(x0, x1 + 1) for v in range(y0, y1 + 1)], nombre='')
    def frontera():
        P = {}
        for i in range(NX):
            for j in range(NY):
                for o, u, v in (('v', i + 1, j), ('h', i, j + 1)):
                    if u < NX and v < NY and g[u][v] != g[i][j]:
                        P.setdefault(tuple(sorted((g[i][j], g[u][v]))), []).append((o, u, v))
        return P
    def unir(a, b):   # b pasa a formar parte de a
        for i, j in salas[b]['cells']: g[i][j] = a
        salas[a]['cells'] += salas[b]['cells']; salas[b]['cells'] = []
    # Los restos se funden con un vecino y algunas salas se unen: aparecen plantas en L, T y Z.
    for vuelta in range(400):
        P = frontera(); chicas = [r for r in range(fijas, len(salas)) if 0 < len(salas[r]['cells']) <= 8]
        if not chicas: break
        r = min(chicas, key=lambda q: (len(salas[q]['cells']), q))
        v = [(len(e), a if b == r else b) for (a, b), e in P.items() if r in (a, b) and (a if b == r else b) >= fijas]
        if not v:
            v = [(len(e), a if b == r else b) for (a, b), e in P.items() if r in (a, b) and salas[a if b == r else b]['nombre'] not in ('Pozo', 'Raya')]
        unir(max(v)[1], r)
    for _ in range(16):
        P = frontera(); c = [(a, b) for (a, b), e in sorted(P.items()) if a >= fijas and len(e) <= 4 and len(salas[a]['cells']) + len(salas[b]['cells']) < 70]
        if c: unir(*R.choice(c))
    n = 0
    for r, s in enumerate(salas):
        if r < fijas or not s['cells']: continue
        n += 1; m = len(s['cells']); s['nombre'] = 'Norte%02d' % n
        q = R.random()
        s['h'] = R.choice((2.3, 2.45, 2.6, 2.75, 2.95, 3.3))
        if q < .12 and m < 17: s['h'] = R.choice((4.6, 5.8))      # cuartos pequeños demasiado altos
        if m > 34: s['h'] = R.choice((2.3, 2.45, 3.1))           # y grandes demasiado bajos
        s['wall'] = R.choices(('Papel', 'Lino', 'Rayas', 'Lunares', 'Azulejo'), (52, 18, 14, 10, 6))[0]
        s['floor'] = R.choices(('Moqueta', 'Parquet', 'Mosaico', 'Suelo'), (84, 7, 5, 4))[0]
        if s['wall'] == 'Azulejo' and R.random() < .6: s['floor'] = 'Suelo'
    # Huecos: árbol que conecta todo y bucles sueltos.
    H = {}; P = frontera(); par = {r: r for r, s in enumerate(salas) if s['cells']}
    def raiz(a):
        while par[a] != a: a = par[a]
        return a
    orden = sorted(P.items()); R.shuffle(orden); usados = {}
    for ciclo in (0, 1):
        for (a, b), ee in orden:
            nm = (salas[a]['nombre'], salas[b]['nombre'])
            if (a, b) in usados or nm == ('UmbralA', 'UmbralB'): continue
            if 'Pozo' in nm and (ciclo or any(salas[p]['nombre'] == 'Pozo' for q in usados for p in q)): continue
            if ciclo == 0 and raiz(a) == raiz(b): continue
            if ciclo == 1 and R.random() > .27: continue
            tramos = []; es = set(ee)
            for o, u, v in sorted(ee):
                k = (lambda t: (o, u, v + t)) if o == 'v' else (lambda t: (o, u + t, v))
                if k(-1) in es: continue
                t = 0
                while k(t) in es: t += 1
                tramos.append([k(q) for q in range(t)])
            tr = R.choice([t for t in tramos if len(t) >= min(3, max(map(len, tramos)))])
            an = min(len(tr), R.choices((1, 2, 3, 9), (58, 24, 12, 6))[0])
            i0 = R.randint(0, len(tr) - an)
            tipo = 'open'
            if an == 1:
                x = R.random(); bajo = min(salas[a]['h'], salas[b]['h'])
                if x < .22: tipo = 'door'
                elif x < .30 and salas[a]['wall'] == salas[b]['wall'] and bajo > 2.5: tipo = 'arch'
            for e in tr[i0:i0 + an]: H[e] = tipo
            usados[a, b] = 1; par[raiz(a)] = raiz(b)
            # a veces, además, una ventana a la sala de al lado
            if R.random() < .16:
                l = [e for t in tramos for e in t if e not in H and all(n_ not in H for n_ in ((e[0], e[1] + 1, e[2]), (e[0], e[1] - 1, e[2]), (e[0], e[1], e[2] + 1), (e[0], e[1], e[2] - 1)))]
                if l: H[R.choice(l)] = 'window'
    # Puertas exentas: una hoja con paso libre a ambos lados.
    for j, t in ((4, 'open'), (5, 'door'), (6, 'open'), (7, 'open'), (8, 'door'), (9, 'open')): H['v', 75, j] = t
    ra, rb = [next(r for r, s in enumerate(salas) if s['nombre'] == q) for q in ('UmbralA', 'UmbralB')]
    par[raiz(ra)] = raiz(rb)
    # Entradas antiguas: solo donde no cae un tabique en medio del hueco.
    for u, v in VIEJOS:
        H['h', u, 0] = 'open'
        if g[u][0] == g[v][0]: H['h', v, 0] = 'open'
    assert len({raiz(r) for r in par}) == 1
    return g, salas, H
if __name__ == '__main__':
    import sys
    from PIL import Image, ImageDraw
    g, salas, H = trazar(int(sys.argv[1])); S = 16
    im = Image.new('RGB', (NX * S, NY * S)); d = ImageDraw.Draw(im); C = random.Random(3)
    col = [tuple(C.randint(60, 190) for _ in range(3)) for _ in salas]
    for i in range(NX):
        for j in range(NY):
            y = NY - 1 - j; d.rectangle([i * S, y * S, i * S + S, y * S + S], fill=col[g[i][j]])
    for i in range(NX + 1):
        for j in range(NY + 1):
            for o in 'vh':
                a = g[i - 1][j] if o == 'v' and 0 < i and j < NY else g[i][j - 1] if o == 'h' and 0 < j and i < NX else -1
                if (o == 'v' and j == NY) or (o == 'h' and i == NX): continue
                b = g[i][j] if i < NX and j < NY else -1
                if a == b: continue
                c = {'open': None, 'door': (255, 150, 0), 'window': (0, 255, 255), 'arch': (255, 0, 255), None: (255, 255, 255)}[H.get((o, i, j))]
                if c: d.line([i * S, (NY - j) * S, i * S + (0 if o == 'v' else S), (NY - j - (o == 'v')) * S], fill=c, width=3)
    im.save(sys.argv[2]); t = sorted(len(s['cells']) for s in salas if s['cells']); print(len(t), t)
