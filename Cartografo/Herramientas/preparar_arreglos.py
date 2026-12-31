"""Prepara los cambios de geometría pedidos por Axel sobre la escena exportada. No necesita Unreal.

    python Herramientas/preparar_arreglos.py

Lee Fuente/ue/escena.glb y montaje.json y escribe Fuente/ue/arreglos.glb (las mallas recortadas) y
Fuente/ue/arreglos.json (qué actor cambia, qué se quita y qué se añade). También pone al día los lugares y
los pasos de Content/Datos/juego.json. Después, Herramientas/arreglos.py lo aplica dentro del editor.
Se puede ejecutar las veces que haga falta: siempre parte de los originales.
"""
import json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import glb
import modelar_terminal

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = RAIZ / 'Fuente' / 'ue'
E = glb.Leer(FUENTE / 'escena.glb')
M = json.loads((FUENTE / 'montaje.json').read_text(encoding='utf8'))
A = {a['id']: a for a in M['actores']}
hechas, plan = {}, dict(mallas={}, colision={}, quitar=[], recolocar={}, cajas_mover=[], cajas=[], cajas_quitar=[], materiales={}, sin_horno=[], sueltas={}, poner=[], puertas=[])


def matriz(t):
    """De local a mundo, en los ejes del juego."""
    x, y, z, w = t['q']
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(t['s'])
    # En Unreal, local = (z, x, y) del juego.
    c = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)     # juego <- Unreal
    return c @ r @ c.T, c @ np.array(t['p']) / 100


def cambiar(actor, malla, f, colision=False):
    """Aplica `f` a cada parte de la malla en el mundo y la guarda con nombre propio."""
    m, d = matriz(A[actor]['t'])
    inversa = np.linalg.inv(m)
    partes = []
    nombre = ('C%d' if colision else 'A%d') % actor
    if actor in plan['quitar'] and not colision:
        return
    for p in hechas.get(nombre) or E.malla(malla):          # si ya se había cambiado, se sigue desde ahí
        q = f(glb.mover(p, m, d))
        if q is not None and len(q['tri']):
            partes.append(glb.mover(glb.limpiar(q), inversa, -inversa @ d))
    if not partes:
        assert not colision
        plan['quitar'].append(actor)
        plan['mallas'].pop(str(actor), None)
        hechas.pop(nombre, None)
        return
    hechas[nombre] = partes
    plan['colision' if colision else 'mallas'][str(actor)] = nombre


def quitar_triangulos(p, cual):
    t = p['at']['POSITION'][p['tri']]
    return dict(p, tri=p['tri'][~cual(t.min(1), t.max(1))])


def quitar_piezas(p, lo, hi):
    """Fuera los objetos sueltos de la malla que caben enteros en la caja."""
    v, t = p['at']['POSITION'], p['tri']
    if not len(t):
        return p
    _, junto = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    j = junto.ravel()[t]
    n = j.max() + 1
    _, c = connected_components(coo_matrix((np.ones(2 * len(j)), (np.r_[j[:, 0], j[:, 1]], np.r_[j[:, 1], j[:, 2]])), (n, n)), False)
    c = c[j[:, 0]]
    a, b = np.full((n, 3), np.inf), np.full((n, 3), -np.inf)
    np.minimum.at(a, c, v[t].min(1))
    np.maximum.at(b, c, v[t].max(1))
    dentro = (a >= lo).all(1) & (b <= hi).all(1)
    return dict(p, tri=t[~dentro[c]])


# ------------------------------------------------------------------ el puente, a la mitad
PUENTE = 65974
CORTE, ESTE = 18.75, 90.05
QUITA = ESTE - CORTE                      # 71,3 de los 142,6 m


def puente():
    def acortar(p):
        oeste = glb.recortar(p, 0, hasta=CORTE)
        este = glb.recortar(p, 0, desde=ESTE - .02)
        este = glb.mover(glb.limpiar(este), np.eye(3), (-QUITA, 0, 0)) if len(este['tri']) else este
        return glb.unir([q for q in (oeste, este) if len(q['tri'])])
    for a in M['actores']:
        if a['padre'] == PUENTE and 'malla' in a:
            cambiar(a['id'], a['malla'], acortar)
    for k in A[PUENTE]['colisiones']:
        t = k['caja']
        x, ancho = t['p'][1] / 100, t['s'][0]
        if x > 89:
            nueva = [t['p'][0], t['p'][1] - QUITA * 100, t['p'][2]], t['s']
        elif abs(x - CORTE) < .1:                                    # las que recorren todo el foso
            nueva = [t['p'][0], (x - QUITA / 2) * 100, t['p'][2]], [ancho - QUITA, *t['s'][1:]]
        else:
            continue
        assert x > 89 or abs(ancho - 142.6) < .1, ancho
        plan['cajas_mover'].append(dict(actor=PUENTE, de=t['p'], p=nueva[0], s=nueva[1]))
    # La salida este da ahora al patio: puerta en su pared y cierre de la antigua.
    x0, x1 = 92.7 - QUITA, 94.3 - QUITA
    for actor in (63276, 73194):
        a = A[actor]
        cambiar(actor, a['malla'], lambda p: glb.restar(p, (x0, -.01, -92.75), (x1, 2.7, -92.45)))
    for nombre, c, s in (('Suelo', ((x0 + x1) / 2, -.11, -92.75), (x1 - x0, .22, .32)), ('Techo', ((x0 + x1) / 2, 2.76, -92.76), (x1 - x0 + .2, .12, .3)),
                         ('Jamba', (x0 - .05, 1.4, -92.76), (.1, 2.8, .3)), ('Jamba', (x1 + .05, 1.4, -92.76), (.1, 2.8, .3))):
        plan['cajas'].append(dict(nombre='PuenteSalida_' + nombre, c=c, s=s, mat={'Suelo': 'MI_0088', 'Techo': 'MI_LumCaja'}.get(nombre, 'M_PapelNivel0')))
    plan['cajas'].append(dict(nombre='PuenteCierre', c=(93.5, 1.4, -93.0), s=(2, 2.8, .2), mat='M_PapelNivel0'))
    plan['cajas'].append(dict(nombre='PuenteCierre_Rodapie', c=(93.5, .045, -92.894), s=(1.6, .09, .012), mat='M_ZocaloNivel0'))


# ------------------------------------------------------------------ Almacenes Lucero
CINTA, VELO, COLISION_TIENDA = 68834, 68788, 51234
X_CINTA, Z_CINTA = -221.6, 43.6           # en la pared del fondo, al final del pasillo central


def tienda():
    def fuera(actor):
        def f(p):
            muros = lambda a, b: (b[:, 2] < 19) & ((b[:, 0] < -237.8) | (a[:, 0] > -202.2) | (b[:, 2] < 6.8))
            p = quitar_triangulos(p, muros)
            if actor in (62954, 45980, 48296, 45018, COLISION_TIENDA):           # techo del aparcamiento y sus luces
                p = quitar_triangulos(p, lambda a, b: (a[:, 1] > 7.2) & (b[:, 2] < 19.55))
            if actor == 76336:                                                     # el asfalto se hace nuevo, más grande
                p = glb.partir(p, 2, 18.3)[1]
            if actor == COLISION_TIENDA:
                p = quitar_triangulos(p, lambda a, b: (a[:, 0] > -222.83) & (b[:, 0] < -220.36) & (b[:, 1] > .02) & (b[:, 1] < 2.25) & (a[:, 2] > 42.3) & (b[:, 2] < 43.59))
            return p
        return f
    for actor in (62954, 46890, 61534, 54186, 76336, 45980, 48296, 45018, 51458, 58304, 62806, 54730, 67028, 69786):
        cambiar(actor, A[actor]['malla'], fuera(actor))
    cambiar(COLISION_TIENDA, 2272, fuera(COLISION_TIENDA), True)
    # Las puertas cerradas: nada pasa entre las hojas (invisible, dentro del grueso del cristal).
    plan['cajas'].append(dict(nombre='LuceroPuertaCierre', c=(-220, 1.6, 19.77), s=(2.5, 3.2, .06), mat=None))
    # Sitio para la cinta en la pared del fondo: fuera los aparatos apilados que quedarían delante.
    for actor, a, b in ((64356, -221.05, -220.36), (80026, -222.83, -220.41)):
        cambiar(actor, A[actor]['malla'], lambda p: quitar_piezas(p, (a, -.05, 42.3), (b, 2.25, 43.59)))
    plan['quitar'] += [79778, 72396]                                              # lo que chocaba de esos aparatos
    # La cinta y su velo dan media vuelta: de mirar a +z en (-220, 6,6) a mirar a -z en la pared del fondo.
    for actor in (CINTA, VELO):
        t = A[actor]['t']
        assert np.allclose(t['q'], [0, 0, 0, 1]), t
        x, z = t['p'][1] / 100, t['p'][0] / 100
        plan['recolocar'][str(actor)] = dict(p=[(Z_CINTA - (z - 6.6) - .004) * 100, (X_CINTA - (x + 220)) * 100, t['p'][2]], gira=180)


# ------------------------------------------------------------------ menos cosas atravesadas
QUEDAN = ('Silla en la pared 2', 'Cama en la pared 2', 'Estantería en la pared 2')


def raros():
    grupos = [a for a in M['actores'] if a['ruta'].startswith('Mapa22/Raros/') and a['ruta'].count('/') == 2 and 'entanal' not in a['nombre']]
    faltan = [a['id'] for a in grupos if a['nombre'] not in QUEDAN]
    assert len(grupos) == 19 and len(faltan) == 19 - len(QUEDAN), (len(grupos), len(faltan), [g['nombre'] for g in grupos])
    plan['quitar'] += faltan


# ------------------------------------------------------------------ el hueco para los científicos
# Detrás de la pared, dentro de lo que era un rincón del Nivel 0. Ver modelar_arreglos.py.
SALA = dict(x0=31.3, x1=38.5, z0=-43.3, z1=-40.0)
VENTANA = dict(x0=32.75, x1=38.15, y0=2.45, y1=3.85)


def cientificos():
    v, s = VENTANA, SALA
    for actor in (67906, 67894):
        cambiar(actor, A[actor]['malla'], lambda p: glb.restar(p, (v['x0'], v['y0'], -40.1), (v['x1'], v['y1'], -39.6)))
    lo, hi = (s['x0'], -.05, s['z0']), (s['x1'], 4.3, -39.99)
    for actor in (60412, 50076, 53962, 69250):                                   # pared del fondo, pilar, tabique y rodapié
        cambiar(actor, A[actor]['malla'], lambda p: glb.restar(p, lo, hi))
    # El túnel de la máquina de entrega atraviesa la pared por detrás de ella.
    t = modelar_terminal
    lo, hi = (t.XM - t.U1 - .06, .86, -41.), (t.XM - t.U0 + .06, 1.90, -39.6)
    for actor in (67894, 67882, 60412):
        cambiar(actor, A[actor]['malla'], lambda p: glb.restar(p, lo, hi))


# ------------------------------------------------------------------ datos del juego
def datos():
    ruta = RAIZ / 'Content/Datos/juego.json'
    j = json.loads(ruta.read_text(encoding='utf8'))
    v = j['Verticalidad'][0]['campos']
    v['pozoPuente'] = dict(centro=[CORTE - QUITA / 2, -16, -111.5], tam=[142.65 - QUITA, 38, 36.2])
    j['PruebaPuente'][0]['campos']['longitud'] = round(142.6 - QUITA, 2)
    # La tienda tiene su propia lista de pasos, distinta de la del resto de salas.
    pasos = {p['nombre']: p for c in j['Verticalidad'] for p in c['campos']['pasos']}
    pasos['entrar_tienda'].update(destino=[X_CINTA, .05, Z_CINTA - .8], rumbo=180)
    pasos['salir_tienda'].update(muro=[X_CINTA, 0, Z_CINTA], normal=[0, 0, -1])
    lugares = j['PanelTP'][0]['campos']['lugares']
    def queda(l):
        if l['grupo'] == 'Cosas atravesadas':
            return l['nombre'] in QUEDAN
        return not (l['nivel'] == 'Almacenes Lucero' and l['nombre'] in ('La fachada', 'El coche', 'La puerta de cinta (salida)', 'El aparcamiento, desde dentro')) and l['nombre'] not in ('Los científicos', 'El ordenador de la tienda')
    lugares[:] = [l for l in lugares if queda(l)]
    for l in lugares:
        if l['nivel'] == 'El Puente' and l['pie'][0] > 89:
            l['pie'][0] = round(l['pie'][0] - QUITA, 2)
    i = next(i for i, l in enumerate(lugares) if l['nivel'] == 'Almacenes Lucero' and l['nombre'] == 'La entrada') + 1
    lugares[i:i] = [dict(nivel='Almacenes Lucero', grupo='Dentro', nombre='La puerta de cinta (salida)', pie=[X_CINTA, .003, Z_CINTA - 3], rumbo=0, cabeceo=4),
                    dict(nivel='Almacenes Lucero', grupo='Dentro', nombre='El aparcamiento, desde dentro', pie=[-220, .003, 22.2], rumbo=180, cabeceo=-2)]
    i = next(i for i, l in enumerate(lugares) if l['grupo'] == 'Sala 0') + 1
    lugares.insert(i, dict(nivel=lugares[i - 1]['nivel'], grupo='Sala 0', nombre='Los científicos', pie=[35.6, 0, -36.4], rumbo=180, cabeceo=-14))
    lugares.insert(i + 1, dict(nivel=lugares[i - 1]['nivel'], grupo='Sala 0', nombre='El ordenador de la tienda', pie=[38.2, 0, -36.9], rumbo=180, cabeceo=8))
    j['Tienda'] = [dict(id=0, nombre='Tienda', p=[0, 0, 0], q=[0, 0, 0, 1], s=[1, 1, 1], campos=modelar_terminal.datos())]
    ruta.write_text(json.dumps(j, ensure_ascii=False), encoding='utf8')


if __name__ == '__main__':
    puente()
    tienda()
    raros()
    cientificos()
    datos()
    import ordenar_mapa
    ordenar_mapa.todo(plan, hechas)
    glb.escribir(FUENTE / 'arreglos.glb', hechas)
    (FUENTE / 'arreglos.json').write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding='utf8')
    print(len(hechas), 'mallas;', len(plan['quitar']), 'grupos fuera;', len(plan['cajas_mover']), 'cajas movidas')
