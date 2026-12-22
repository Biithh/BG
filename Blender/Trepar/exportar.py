# Lleva a Unity la coreografía de trepar.py.
#   blender -b Blender/Explorador_BG.blend --python-exit-code 1 -P Blender/Trepar/exportar.py
# Escribe Assets/Resources/Explorador/Trepar.json (claves: cada valor es c + ch*h + cd*d) y
# Prueba/Trepar/referencia.json (poses de Blender, ya en ejes de Unity, para comprobar el C#).
# No guarda el .blend.
import bpy, json, os, sys

aqui = os.path.join(os.path.dirname(bpy.data.filepath), 'Trepar')
sys.path.insert(0, aqui)
sys.dont_write_bytecode = True
import trepar

RAIZ = os.path.join(os.path.dirname(bpy.data.filepath), '..')
FAMILIAS = dict(escalon=trepar.escalon, mesa=trepar.mesa, alto=trepar.alto)


def crudo(funcion, *args):
    """Las claves tal cual, sin convertirlas en curva."""
    original = trepar.curva
    trepar.curva = lambda claves: claves
    try:
        return funcion(*args)
    finally:
        trepar.curva = original


def tupla(v):
    return v if isinstance(v, tuple) else (v,)


def canales(nombre):
    if nombre == 'salto':
        base = crudo(trepar.salto)
        otros = [(base, base)]
    else:
        f = FAMILIAS[nombre]
        d0 = trepar.CLIPS[nombre]
        h, d = d0['h'], d0['d']
        base = crudo(f, h, d)
        otros = [(crudo(f, h + .1, d), crudo(f, h, d + .1))]
    h, d = base['h'], base['d']
    salida = []
    for canal, claves in base['c'].items():
        dim = len(tupla(claves[0][1]))
        plano = []
        for k, (t, v) in enumerate(claves):
            plano.append(t)
            con_h, con_d = otros[0]
            th, vh = con_h['c'][canal][k]
            td, vd = con_d['c'][canal][k]
            assert abs(th - t) < 1e-9 and abs(td - t) < 1e-9, (nombre, canal, k)
            for a, b, c in zip(tupla(v), tupla(vh), tupla(vd)):
                if nombre == 'salto':
                    plano += [a, 0, 0]
                else:
                    ch, cd = (b - a) / .1, (c - a) / .1
                    plano += [a - ch * h - cd * d, ch, cd]
        salida.append(dict(n=canal, dim=dim, claves=[round(x, 7) for x in plano]))
    extra = {} if nombre == 'salto' else dict(vueloI=vuelo(base['c']['pieI'], h), vueloD=vuelo(base['c']['pieD'], h))
    return dict(nombre=nombre, h=h, d=d, fin=base['fin'], canales=salida, **extra)


def vuelo(claves, h):
    """Desde que el pie deja el suelo hasta que pisa arriba."""
    sale = 0
    while claves[sale + 1][1] == claves[0][1]:
        sale += 1
    llega = next(t for t, v in claves[sale + 1:] if abs(v[2] - (h + trepar.PIE)) < 1e-9)
    return [claves[sale][0], llega]


def comprobar_lineal():
    """Fuera de los puntos usados para sacar los coeficientes deben salir las mismas claves."""
    for nombre, f in FAMILIAS.items():
        info = canales(nombre)
        h, d = info['h'] + .17, info['d'] - .06
        real = crudo(f, h, d)
        for c in info['canales']:
            paso = 1 + 3 * c['dim']
            for k, (t, v) in enumerate(real['c'][c['n']]):
                for i, x in enumerate(tupla(v)):
                    a, ch, cd = c['claves'][k * paso + 1 + 3 * i:k * paso + 4 + 3 * i]
                    assert abs(a + ch * h + cd * d - x) < 1e-5, (nombre, c['n'], k, a + ch * h + cd * d, x)


def unity_p(p):
    return [round(-p.x, 6), round(p.z, 6), round(-p.y, 6)]


def unity_q(q):
    return [round(q.x, 6), round(-q.z, 6), round(q.y, 6), round(q.w, 6)]


def referencia():
    muestras = []
    casos = dict(escalon=[(.45, .40), (.31, .50), (.59, .38)], mesa=[(.80, .45), (.62, .39), (.98, .52)],
                 alto=[(1.20, .42), (1.02, .50), (1.31, .38)], salto=[(0, 3)])
    for nombre, lista in casos.items():
        for h, d in lista:
            clip = trepar.salto() if nombre == 'salto' else FAMILIAS[nombre](h, d)
            for i in range(13):
                t = clip['fin'] * i / 12 + (.013 if 0 < i < 12 else 0)
                pose, ojo, c = trepar.pose(clip, t)
                muestras.append(dict(clip=nombre, h=h, d=d, t=round(t, 6),
                                     pos=[v for p, _ in pose for v in unity_p(p)],
                                     rot=[v for _, q in pose for v in unity_q(q)],
                                     ojo=unity_p(ojo), mirar=round(c['mirar'], 5), roll=round(-c['roll'], 5)))
    return dict(muestras=muestras)


comprobar_lineal()
destino = os.path.join(RAIZ, 'Assets', 'Resources', 'Explorador', 'Trepar.json')
with open(destino, 'w', encoding='utf-8') as f:
    json.dump(dict(clips=[canales(n) for n in ('escalon', 'mesa', 'alto', 'salto')]), f, separators=(',', ':'))
os.makedirs(os.path.join(RAIZ, 'Prueba', 'Trepar'), exist_ok=True)
ref = referencia()
with open(os.path.join(RAIZ, 'Prueba', 'Trepar', 'referencia.json'), 'w', encoding='utf-8') as f:
    json.dump(ref, f, separators=(',', ':'))
print('EXPORTADO', os.path.getsize(destino), 'bytes y', len(ref['muestras']), 'poses de referencia')
