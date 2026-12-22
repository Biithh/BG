"""Traslada los encargos del mapa anterior (misiones_origen.json) a las salas del laberinto.
    python Blender/Nivel0Laberinto/misiones.py
Las coordenadas salen en metros de Unity (x, z) para Assets/Resources/Misiones/Nivel0.json.
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
D = json.load(open(AQUI / 'plano.json', encoding='utf-8'))
M = json.load(open(AQUI / 'misiones_origen.json', encoding='utf-8'))
OX, OY = D['origen']
PZ = D['piezas']


def mover(nombre):
    dx, dy = PZ[nombre]['delta']
    return dx + OX, dy + OY


def punto(nombre, x, y, z=0.):
    dx, dy = mover(nombre)
    return [round(x + dx, 2), round(y + dy, 2), z]


def zona(nombre, x0, y0, x1, y1):
    dx, dy = mover(nombre)
    return [round(x0 + dx, 2), round(y0 + dy, 2), round(x1 + dx, 2), round(y1 + dy, 2)]


def plano(x, y, z=0.):
    return [round(x + OX, 2), round(y + OY, 2), z]


def zplano(x0, y0, x1, y1):
    return [*plano(x0, y0)[:2], *plano(x1, y1)[:2]]


ms = {m['id']: m for m in M['misiones']}


def pasos(i, **kw):
    for k, v in kw.items():
        ms[i]['pasos'][int(k[1:])].update(v)


i, j = D['enchufe']
ex, ey = (i + 1) * 2 - .06, j * 2 + .9           # el enchufe, en la pared junto a la entrada

ms['N0-01']['briefing'] = 'La cámara de la entrada registró, hacia el suroeste, una sala mucho más alta que el resto. Confirma que existe y vuelve.'
pasos('N0-01', p0=dict(zona=zplano(16, 12, 24, 20)))
pasos('N0-02', p0=dict(punto=punto('nave', 28.35, 31.0, .9)))
ms['N0-02']['briefing'] = 'Un micrófono captó agua corriendo en la sala de los pilares, muy al norte. No hay tuberías en los planos. Míralo de cerca.'
ms['N0-03']['briefing'] = 'En la grabación hay un detalle a ras de suelo, en el pasillo de la entrada, que nadie supo identificar. Agáchate y míralo.'
pasos('N0-03', p0=dict(punto=plano(ex, ey, .33), texto='Examinar el detalle junto al suelo, cerca de la puerta', distancia=1.8))
pasos('N0-04', p0=dict(punto=punto('radio', 54.6, 14.6, .15)))
pasos('N0-05', p0=dict(zona=zona('sillas', 56, 4, 66, 12)), p1=dict(punto=punto('sillas', 61, 8, .95)))      # por encima de su colisión
pasos('N0-06', p0=dict(zona=zona('archivo', 18.2, 26, 25, 34), punto=punto('archivo', 18, 29.6, 1.4)),
      p1=dict(zona=zona('archivo', 8, 24, 17.8, 32), punto=punto('archivo', 18, 29.6, 1.4)))
ms['N0-07']['briefing'] = 'En una sala sin luz, lejos al suroeste, brilla un televisor. Acércate con la linterna y documenta la pantalla.'
pasos('N0-07', p0=dict(punto=punto('tele', 13, 7.45, .8)))
ms['N0-08']['briefing'] = 'Hay una silla sola en la sala de los pilares. Queremos una vista suya desde arriba.'
pasos('N0-08', p0=dict(zona=zona('nave', 28, 20, 52, 42)), p1=dict(punto=punto('nave', 40.6, 31.3, .55)))
ms['N0-10']['briefing'] = 'Lejos, al este de la entrada, hay una máquina que nadie supo apagar. Quédate quieto a su lado y registra su ciclo.'
pasos('N0-10', p0=dict(punto=punto('maquina', 35, 45.02, 1.1)), p1=dict(punto=punto('maquina', 35, 45.02, 1.1)))
ms['N0-11'].update(titulo='El pasillo que vuelve', briefing='El pasillo de la puerta parece no acabar. Camina en línea recta, sin correr, hasta volver a la puerta por el otro lado.')
pasos('N0-11', p0=dict(punto=plano(135, 29), radio=3.0, texto='Alejarse por el pasillo recto'),
      p1=dict(punto=plano(60, 29), radio=3.0, texto='Seguir recto, sin correr, hasta la puerta'))
ms['N0-12']['briefing'] = 'Al este hay un almacén de techo alto. Documenta las estanterías y la puerta doble.'
pasos('N0-12', p0=dict(zona=zona('almacen', 0, 34, 14, 44)), p1=dict(punto=punto('almacen', 7.7, 36.57, 1.02)), p2=dict(punto=punto('almacen', 3.8, 37.28, 1.0)))
ms['N0-14']['briefing'] = 'Alguien vio parquet y papel de rayas al oeste de la entrada, como el salón de una casa. Documéntalo y vuelve caminando.'
pasos('N0-14', p0=dict(zona=zona('casa', 52, 24, 60, 32)), p1=dict(punto=punto('casa', 56, 26.6, .6)))
ms['N0-15']['briefing'] = 'En un dormitorio a oscuras, lejos al este, hay una figura. Documéntala de cerca y sin encender la linterna.'
pasos('N0-15', p0=dict(zona=zona('dormitorio', 18, 4, 26, 12)), p1=dict(punto=punto('dormitorio', 25.3, 11.3, .98)))
pasos('N0-16', p0=dict(zona=zona('azulejo', 62, 42, 72, 48)), p1=dict(punto=punto('rejilla', 69, 55.88, .3)))
ms['N0-17']['briefing'] = 'La sala del televisor está sin luz. Entra y llega hasta la pantalla sin usar la linterna.'
pasos('N0-17', p0=dict(punto=punto('tele', 13, 1.5), texto='Entrar en la sala oscura'), p1=dict(punto=punto('tele', 13, 7.45)))
ms['N0-18']['briefing'] = 'Necesitamos un registro largo de la sala de los pilares sin ruido del explorador. Agáchate, apaga la luz y no te muevas.'
pasos('N0-18', p0=dict(zona=zona('nave', 28, 20, 52, 40), texto='Registrar la sala de los pilares agachado y quieto'))
for z in ms['N0-19']['pasos'][0]['zonas']:
    pieza, caja = {'sala grande': ('nave', (28, 20, 52, 40)), 'archivo': ('archivo', (8, 24, 18, 32)), 'almacén': ('almacen', (0, 34, 14, 44)),
                   'sofás': ('sofas', (40, 8, 50, 16)), 'sillas': ('sillas', (56, 4, 66, 12)), 'azulejos': ('azulejo', (62, 42, 72, 48))}[z['nombre']]
    z['zona'] = zona(pieza, *caja)
ms['N0-20'].update(titulo='Al fondo de los azulejos', briefing='Hay una sala de azulejos muy al este y, detrás, una rejilla. Llega hasta ella sin correr y regresa a la entrada.')
ms['N0-20']['pasos'] = [
    dict(tipo='Llegar', texto='Encontrar la sala de azulejos', zona=zona('azulejo', 62, 42, 72, 48)),
    dict(tipo='Llegar', texto='Llegar a la rejilla', zona=zona('rejilla', 66, 48, 72, 56))]

M['nota'] = 'Coordenadas en metros de Unity: x, z en planta y altura. zona = [x0, z0, x1, z1]; el mapa se repite cada 150 m. Generado por Blender/Nivel0Laberinto/misiones.py. postura: -1 cualquiera, 0 de pie, 1 agachado, 2 tumbado. linterna: -1 da igual, 0 apagada, 1 encendida.'
M['inicio'] = [32, -38, 40, -26]                  # dentro de la Sala 0
json.dump(M, open(RAIZ / 'Assets' / 'Resources' / 'Misiones' / 'Nivel0.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('misiones', len(M['misiones']))
