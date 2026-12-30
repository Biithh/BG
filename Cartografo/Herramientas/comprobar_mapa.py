"""Comprueba lo que prepara preparar_arreglos.py: luces iguales, lámparas rotas separadas y nada que se atraviese."""
import json
import re
import numpy as np
from scipy.spatial import cKDTree
import ordenar_mapa as O
import preparar_arreglos as P

plan = json.loads((O.FUENTE / 'arreglos.json').read_text(encoding='utf8'))
G = O.glb.Leer(O.FUENTE / 'arreglos.glb')
luz = json.loads((O.RAIZ / 'Content/Datos/luminarias.json').read_text(encoding='utf8'))
fuera = [l for l in luz if (not np.allclose(l['q'], O.YAW, atol=1e-4) or l['s'] != O.ESC) and not l['rota']]
print('luminarias', len(luz), '| con otra orientación o tamaño:', len(fuera))
p = np.array([l['p'] for l in luz]) / 100
d, i = cKDTree(p).query(p, k=2)
print('lámparas encimadas:', int((d[:, 1] < 1.2).sum()), [luz[k]['p'] for k in np.flatnonzero(d[:, 1] < 1.2)][:6])
r = np.array([o['p'] for o in json.loads((O.FUENTE / 'rotas.json').read_text(encoding='utf8'))])
print('rotas', len(r), 'separación mínima %.1f m' % cKDTree(r).query(r, k=2)[0][:, 1].min())


def partes(a):
    n = plan['mallas'].get(str(a['id']))
    m, t = P.matriz(a['t'])
    if n is None:
        return O.mundo(a)
    j = next(q for q in G.j['meshes'] if q['name'] == n)
    s = []
    for q in j['primitives']:
        s.append(dict(at={'POSITION': G.accesor(q['attributes']['POSITION'])[:, ::-1].astype(float) @ np.asarray(m).T + t}, tri=G.accesor(q['indices']).reshape(-1, 3)))
    return s


quitados = set(plan['quitar'])
P.plan, P.hechas = dict(plan, sueltas={}, poner=[], cajas=[]), {}
O.moldes()
objetos = []                                     # (nombre, puntos) de lo que queda por debajo de 1,4 m
for a in O.M['actores']:
    if 'malla' not in a or a['id'] in quitados or not (a['nombre'].startswith('V_') or a['ruta'].startswith('Mapa22/Verticalidad/Salas/')) or \
            re.match(r'(V_|\d+ )(Rodapie|Papel|Yeso|Gresite|Columna|Boveda|Bordillo|Moqueta|Techo|Negro|Marco|Tubo)', a['nombre']):
        continue
    for q in partes(a):
        for v in O.piezas(q):
            objetos.append((a['nombre'], v))
puestos = [(o['modelo'], o['p'], O.planta(o['modelo'], o['p'][0], o['p'][2], o['yaw'])) for o in plan['poner'] if not o['modelo'].startswith('puerta')]
malos = []
for n, c, q in puestos:
    lo, hi = q.min(0), q.max(0)
    alto = O.medidas[n][1][1]
    for m, v in objetos:
        if v[:, 0].max() < lo[0] or v[:, 0].min() > hi[0] or v[:, 2].max() < lo[1] or v[:, 2].min() > hi[1] or v[:, 1].min() > c[1] + alto or v[:, 1].max() < c[1] + .02:
            continue
        s = np.array([[v[:, 0].min(), v[:, 2].min()], [v[:, 0].max(), v[:, 2].min()], [v[:, 0].max(), v[:, 2].max()], [v[:, 0].min(), v[:, 2].max()]])
        if not O.separadas(q, s):
            malos.append((n, np.round(c, 1).tolist(), m, np.round(v.min(0), 2).tolist(), np.round(v.max(0), 2).tolist()))
print('muebles puestos', len(puestos), '| tocan algo de antes:', len(malos))
for m in malos[:20]:
    print('  ', m)
sillas = [v for n, v in objetos if 'plastic_mono' in n or 'Silla' in n]
c = [(v.min(0), v.max(0)) for v in sillas if np.ptp(v[:, 1]) > .5]
print('sillas de plástico que quedan', len(c), '| pares que se tocan:',
      [np.round(a[0], 1).tolist() for i, a in enumerate(c) for b in c[i + 1:] if (a[0] < b[1] - .03).all() and (a[1] > b[0] + .03).all()])
