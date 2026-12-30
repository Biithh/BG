"""Traza la Entrada al vacío como un dibujo que se repite cada 18 m de altura y escribe Content/Datos/vacio.json.

    python Herramientas/vacio_infinito.py

No necesita Unreal. Infinito.cpp coloca las copias. Comprueba que ningún tramo choca con otro, que se
puede subir y bajar una vuelta entera andando y que todas las plataformas están comunicadas.
Todo en metros, con los ejes del juego: x derecha, z delante, y arriba.
"""
import json
import random
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
P = 18                                   # altura de una vuelta
CABEZA = 2.12                            # hueco libre mínimo por encima de cada pisada
XS, ZS, HS = (-18, -9, 0, 9, 18), (206, 215, 224, 233, 242), (-6, -3, 0, 3, 6, 9)
PAPEL, CREMA, ZOCALO = 0, 1, 2
MATERIALES = ['/Game/BG/Materiales/M_PapelNivel0.M_PapelNivel0', '/Game/BG/Materiales/MI_LumCaja.MI_LumCaja',
              '/Game/BG/Materiales/M_ZocaloNivel0.M_ZocaloNivel0']
PILARES = [(-14, 211, 2, 2), (-5, 219, 2, 2.6), (5, 211, 1.8, 2), (14, 219, 2.5, 2),
           (-14, 229, 1.7, 2), (5, 229, 2, 2), (-5, 238, 2, 2), (14, 238, 2, 2.7)]

# Los recorridos de la sala original. Donde el nivel 12 coincide con el -6 de la vuelta siguiente, sigue.
RUTAS = [
    [(0,206,0),(0,215,3),(9,215,6),(9,224,6),(0,224,3),(0,233,0),(0,242,0)],
    [(0,206,0),(-9,206,0),(-9,215,-3),(-9,224,-6)],
    [(-9,206,0),(-18,206,3),(-18,215,6),(-18,224,6),(-9,224,9)],
    [(0,215,3),(-9,215,3),(-9,224,0),(-18,224,0),(-18,233,3),(-9,233,6)],
    [(0,233,0),(-9,233,-3),(-9,242,-6)],
    [(0,242,0),(-9,242,3),(-18,242,6)],
    [(0,206,0),(9,206,-3),(18,206,-6)],
    [(9,215,6),(18,215,9),(18,224,9)],
    [(9,224,6),(9,233,9),(0,233,9)],
    [(0,242,0),(9,242,3),(18,242,6),(18,233,6)],
    [(0,233,0),(9,233,-3),(18,233,-3),(18,224,0),(9,224,0),(9,215,-3),(0,215,-6)],
    [(0,233,9),(0,215,3)], [(9,224,0),(9,242,6)], [(-9,224,9),(-9,206,3)], [(9,206,-3),(9,224,3)],
    [(9,242,3),(9,224,-3)], [(18,233,6),(18,215,0)], [(-9,206,3),(9,206,9)], [(-9,242,3),(-9,224,-3)],
    [(9,215,6),(9,206,9)], [(9,233,9),(18,233,6)], [(18,215,0),(9,215,-3)], [(-9,233,6),(-9,224,9)],
    [(0,233,9),(-9,233,6)], [(0,224,3),(-9,224,0)], [(-18,233,3),(-18,242,6)], [(-18,215,6),(-9,215,3)],
    [(9,233,-3),(9,242,0)], [(-9,215,-3),(-18,215,0)], [(-18,215,0),(-18,224,3)], [(9,242,0),(18,242,-3)],
    [(18,242,-3),(18,233,0)], [(-18,224,6),(-18,233,9)], [(18,215,9),(18,206,6)], [(18,206,6),(9,206,9)],
    [(-9,224,-3),(0,224,0)], [(-9,233,-3),(-18,233,0)], [(-9,233,6),(-9,242,9)], [(-18,215,-3),(-18,206,0)],
]


def modulo(n):
    x, z, h = n
    v = (h + 6) // P
    return (x, z, h - v * P), v


def orden(a, b):
    """El enlace con el extremo bajo primero y ese extremo dentro de la vuelta base."""
    a, b = sorted((a, b), key=lambda n: (n[2], n))
    _, v = modulo(a)
    return (a[0], a[1], a[2] - v * P), (b[0], b[1], b[2] - v * P)


def piezas(a, b):
    """Cajas (x, z, arriba, ancho, fondo, alto) de un enlace, sin las plataformas de sus extremos."""
    (x, z, h), (u, v, t) = a, b
    largo = abs(u - x) + abs(v - z)
    dx, dz = (u - x) / largo, (v - z) / largo
    if h == t:
        return [((x + u) / 2, (z + v) / 2, h, largo - 3 if dx else 2.65, largo - 3 if dz else 2.65, .435)]
    n = (largo - 3) * 3
    return [(x + (1.5 + (i + .5) / 3) * dx, z + (1.5 + (i + .5) / 3) * dz, h + (i + 1) * (t - h) / n,
             1 / 3 if dx else 2.65, 1 / 3 if dz else 2.65, .46) for i in range(int(n))]


def plataforma(n):
    return (n[0], n[1], n[2], 3.035, 3.035, .435)


def choca(p, q):
    """La pisada `p` con su hueco para la cabeza contra el sólido `q`, repetido cada vuelta."""
    if abs(p[0] - q[0]) >= (p[3] + q[3]) / 2 - .06 or abs(p[1] - q[1]) >= (p[4] + q[4]) / 2 - .06:
        return False
    for v in (-P, 0, P):
        arriba, abajo = q[2] + v, q[2] + v - q[5]
        if abajo < p[2] + CABEZA - .001 and arriba > p[2] + .24:
            return True
    return False


class Red:
    def __init__(self):
        self.nodos, self.enlaces = {}, {}

    def solidos(self):
        for n, c in self.nodos.items():
            yield n, c
        for e, cs in self.enlaces.items():
            for c in cs:
                yield e, c

    def cabe(self, a, b):
        a, b = orden(a, b)
        if (a, b) in self.enlaces:
            return False
        (x, z, _), (u, v, _) = a, b
        cx, cz = (x + u) / 2, (z + v) / 2
        w, d = abs(u - x) + 2.65, abs(v - z) + 2.65
        if any(abs(cx - px) < (w + pw) / 2 and abs(cz - pz) < (d + pd) / 2 for px, pz, pw, pd in PILARES):
            return False
        ea, eb = modulo(a)[0], modulo(b)[0]
        nuevas = [(None, c) for c in piezas(a, b)]
        nuevas += [(n, plataforma(n)) for n in (ea, eb) if n not in self.nodos]
        for quien, c in nuevas:
            for otro, q in self.solidos():
                if choca(c, q) or choca(q, c):
                    return False
        # Dentro del propio enlace: un tramo largo pasa por encima o por debajo de sus plataformas.
        for c in piezas(a, b):
            for n in (ea, eb):
                q = plataforma(n)
                if choca(c, q) or choca(q, c):
                    return False
        return True

    def unir(self, a, b):
        a, b = orden(a, b)
        for n in (modulo(a)[0], modulo(b)[0]):
            self.nodos.setdefault(n, plataforma(n))
        self.enlaces[a, b] = piezas(a, b)

    def vecinos(self):
        r = defaultdict(list)
        for a, b in self.enlaces:
            (na, va), (nb, vb) = modulo(a), modulo(b)
            r[na].append((nb, vb - va))
            r[nb].append((na, va - vb))
        return r

    def alcance(self, inicio, vueltas=2):
        """Plataformas a las que se llega andando, con la vuelta en la que están."""
        r, visto, cola = self.vecinos(), {(inicio, 0)}, [(inicio, 0)]
        while cola:
            n, v = cola.pop()
            for m, d in r[n]:
                if abs(v + d) <= vueltas and (m, v + d) not in visto:
                    visto.add((m, v + d))
                    cola.append((m, v + d))
        return visto


def trazar():
    red = Red()
    fuera = []
    for ruta in RUTAS:
        for a, b in zip(ruta, ruta[1:]):
            if red.cabe(a, b):
                red.unir(a, b)
            elif orden(a, b) not in red.enlaces:
                fuera.append((a, b))
    originales = len(red.enlaces)
    # Lo que falta para que el dibujo continúe por arriba y por abajo: primero subidas que crucen la costura.
    azar = random.Random(18)
    candidatos = []
    for x in XS:
        for z in ZS:
            for h in HS:
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    for s, t in ((9, 3), (18, 6), (9, 0)):
                        u, v = x + dx * s, z + dz * s
                        if u in XS and v in ZS and (t or (u, v) > (x, z)):
                            candidatos.append(((x, z, h), (u, v, h + t)))
    azar.shuffle(candidatos)
    def interes(e):
        (_, _, h), (_, _, t) = e
        sueltos = sum(modulo(n)[0] not in red.nodos for n in e)
        return (0 if t > 9 else 1 if t != h else 2, sueltos)
    candidatos.sort(key=interes)
    tope = 96
    for a, b in candidatos:
        if len(red.enlaces) >= tope:
            break
        sueltos = sum(modulo(n)[0] not in red.nodos for n in (a, b))
        if a[2] == b[2] and sum(1 for p, q in red.enlaces if p[2] == q[2]) >= 14:
            continue
        if sueltos < 2 and red.cabe(a, b):
            red.unir(a, b)
    # Nada aislado: se quita lo que no se alcanza desde la entrada.
    vivos = {n for n, _ in red.alcance((0, 206, 0))}
    for e in [e for e in red.enlaces if modulo(e[0])[0] not in vivos]:
        del red.enlaces[e]
    for n in [n for n in red.nodos if n not in vivos]:
        del red.nodos[n]
    return red, originales, fuera


def datos(red):
    per, ciegas, cero, lamparas, lamparas_ciegas = [], [], [], [], []
    def caja(lista, m, x, z, top, w, d, h):
        lista.append([m] + [round(float(v), 4) for v in (x, z, top, w, d, h)])
    def losa(lista, x, z, y, w, d):
        caja(lista, PAPEL, x, z, y - .055, w, d, .38)
        caja(lista, CREMA, x, z, y, w + .035, d + .035, .055)
    for x, z, h in red.nodos:
        losa(per, x, z, h, 3, 3)
    for (a, b), cs in red.enlaces.items():
        if a[2] == b[2]:
            c = cs[0]
            losa(per, c[0], c[1], c[2], c[3], c[4])
        else:
            for c in cs:
                caja(per, CREMA, *c)
    base = -6
    for x, z, w, d in PILARES:
        caja(per, PAPEL, x, z, base + P, w, d, P)
    # Paredes con sus cuatro puertas. En la planta de verdad dan a los pasillos del mapa; en las copias, a unos
    # iguales y ciegos al fondo: así todas las plantas son la misma y no se nota en cuál se está.
    for s in (-1, 1):
        for k in (-1, 1):
            caja(cero, PAPEL, 24.2 * s, 224 + k * 12.95, base + P, .4, 22.9, P)
            caja(cero, PAPEL, k * 12.75, 224 + 24.2 * s, base + P, 22.5, .4, P)
        caja(cero, PAPEL, 24.2 * s, 224, base + P, .4, 3, base + P - 3)
        caja(cero, PAPEL, 24.2 * s, 224, -.435, .4, 3, -.435 - base)
        caja(cero, PAPEL, 0, 224 + 24.2 * s, base + P, 3, .4, base + P - 3)
        caja(cero, PAPEL, 0, 224 + 24.2 * s, -.435, 3, .4, -.435 - base)
        losa(cero, 21.95 * s, 224, 0, 4.9, 3)
        losa(cero, 0, 224 + 21.95 * s, 0, 3, 4.9)
        losa(ciegas, 30.05 * s, 224, 0, 11.3, 3)
        caja(ciegas, CREMA, 30.05 * s, 224, 3.3, 11.3, 3, .3)
        caja(ciegas, PAPEL, 35.6 * s, 224, 3, .2, 3, 3)
        losa(ciegas, 0, 224 + 27 * s, 0, 3, 5.2)
        caja(ciegas, CREMA, 0, 224 + 27 * s, 3.3, 3, 5.2, .3)
        caja(ciegas, PAPEL, 0, 224 + 29.75 * s, 3, 3, .3, 3)
        for k in (-1, 1):
            caja(ciegas, PAPEL, 30.05 * s, 224 + k * 1.65, 3, 11.3, .3, 3)
            caja(ciegas, PAPEL, 1.65 * k, 224 + 27 * s, 3, .3, 5.2, 3)
        lamparas_ciegas += [[26 * s, 224, 3, 1550, 4], [34 * s, 224, 3, 1550, 4], [0, 224 + 27 * s, 3, 1450, 4]]
    ciegas += cero
    # Un fluorescente bajo parte de las plataformas: ilumina la de debajo y nunca llega a todo.
    por_celda = defaultdict(list)
    for n in sorted(red.nodos):
        por_celda[n[0], n[1]].append(n)
    for (x, z), ns in por_celda.items():
        for i, (x, z, h) in enumerate(ns):
            if (x // 9 + z // 9 + i) % 3 != 1:
                lamparas.append([x, z, round(h - .435, 3), 5200, 13])
    return dict(x=0, z=224, periodo=P, base=base, materiales=MATERIALES, periodicas=per, ciegas=ciegas, cero=cero, lamparas=lamparas, lamparas_ciegas=lamparas_ciegas)


def comprobar(red):
    visto = red.alcance((0, 206, 0), 3)
    for puerta in ((0, 206, 0), (0, 242, 0), (18, 224, 0), (-18, 224, 0)):
        assert puerta in red.nodos, puerta
        assert (puerta, 0) in visto, ('sin camino', puerta)
        assert (puerta, 1) in visto and (puerta, -1) in visto, ('no sube o no baja una vuelta', puerta)
    todos = list(red.solidos())
    for i, (qi, c) in enumerate(todos):
        for qj, q in todos:
            if qi != qj and choca(c, q):
                raise AssertionError(('choca', qi, qj))
    # Columnas sin nada en toda la vuelta: por ahí se cae sin fin.
    libres = 0
    for i in range(-46, 47):
        for j in range(-46, 47):
            x, z = i * .5, 224 + j * .5
            if not any(abs(x - c[0]) < c[3] / 2 + .3 and abs(z - c[1]) < c[4] / 2 + .3 for _, c in todos) and \
               not any(abs(x - p[0]) < p[2] / 2 + .3 and abs(z - p[1]) < p[3] / 2 + .3 for p in PILARES):
                libres += 1
    return libres / 93 ** 2


if __name__ == '__main__':
    red, originales, fuera = trazar()
    hueco = comprobar(red)
    d = datos(red)
    (RAIZ / 'Content/Datos/vacio.json').write_text(json.dumps(d), encoding='utf8')
    print(f'{len(red.nodos)} plataformas, {len(red.enlaces)} enlaces ({originales} de la sala original, {len(fuera)} no caben al repetirse), '
          f'{len(d["periodicas"])} cajas, {len(d["lamparas"])} luces; {hueco:.0%} de la planta cae sin fin')
