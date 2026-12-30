"""Traduce Fuente/escena (salida de ExportarEscena.cs) a lo que importa Unreal.

    python Herramientas/convertir_escena.py

Escribe Fuente/ue/escena.glb, Fuente/ue/texturas/, Fuente/ue/montaje.json (actores, materiales, luces) y
Content/Datos/juego.json (lo que lee el código del juego). Unity (x, y, z) m -> Unreal (z, x, y) cm; en el
glb se escribe (z, y, x) y se invierten los triángulos porque el importador intercambia Y y Z.
"""
import json, struct, shutil, math
from pathlib import Path
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
ENT = RAIZ / 'Fuente' / 'escena'
SAL = RAIZ / 'Fuente' / 'ue'
TEX = SAL / 'texturas'
DATOS = RAIZ / 'Content' / 'Datos'
# El sombreador de cada familia que no se traduce a un material: se trata aparte.
APARTE = {'BG/Luminaria'}


def leer_malla(n):
    d = (ENT / 'mallas' / f'{n}.bin').read_bytes()
    nv = struct.unpack_from('<i', d)[0]
    hay_n, hay_uv, hay_c = d[4], d[5], d[6]
    o = 7

    def F(c):
        nonlocal o
        a = np.frombuffer(d, '<f4', nv * c, o).reshape(nv, c)
        o += nv * c * 4
        return a

    p = F(3)
    nor = F(3) if hay_n else None
    uv = F(2) if hay_uv else np.zeros((nv, 2), '<f4')
    col = F(4) if hay_c else None
    ns = struct.unpack_from('<i', d, o)[0]
    o += 4
    subs = []
    for _ in range(ns):
        nt = struct.unpack_from('<i', d, o)[0]
        o += 4
        subs.append(np.frombuffer(d, '<i4', nt, o).reshape(-1, 3))
        o += nt * 4
    luz = None
    if o < len(d):
        o += 1
        if d[o - 1]:
            luz = F(3)
    if nor is None:
        nor = np.zeros_like(p)
        for t in subs:
            caras = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
            for k in range(3):
                np.add.at(nor, t[:, k], caras)
    largo = np.linalg.norm(nor, axis=1, keepdims=True)
    nor = np.where(largo > 1e-9, nor / np.maximum(largo, 1e-9), [0, 1, 0])
    return p, nor, uv, col, subs, luz


def escribir_glb(ruta, nombres_malla):
    vistas, accesores, meshes, nodos, trozos, largo = [], [], [], [], [], 0
    max_sub = 1

    def meter(datos, destino, tipo, comp, cuenta, extra=None):
        nonlocal largo
        crudo = datos.tobytes()
        vistas.append({'buffer': 0, 'byteOffset': largo, 'byteLength': len(crudo), 'target': destino})
        relleno = (4 - len(crudo) % 4) % 4
        trozos.append(crudo + b'\0' * relleno)
        largo += len(crudo) + relleno
        a = {'bufferView': len(vistas) - 1, 'componentType': comp, 'count': cuenta, 'type': tipo}
        a.update(extra or {})
        accesores.append(a)
        return len(accesores) - 1

    for n in nombres_malla:
        p, nor, uv, col, subs, luz = leer_malla(n)
        p = p[:, [2, 1, 0]].astype('<f4')
        nor = nor[:, [2, 1, 0]].astype('<f4')
        uvg = np.stack([uv[:, 0], 1 - uv[:, 1]], 1).astype('<f4')
        atrib = {'POSITION': meter(p, 34962, 'VEC3', 5126, len(p), {'min': p.min(0).tolist(), 'max': p.max(0).tolist()}),
                 'NORMAL': meter(nor, 34962, 'VEC3', 5126, len(nor)),
                 'TEXCOORD_0': meter(uvg, 34962, 'VEC2', 5126, len(uvg))}
        if col is not None:
            atrib['COLOR_0'] = meter(col.astype('<f4'), 34962, 'VEC4', 5126, len(col))
        if luz is not None:                                 # luz horneada: (r, g) y (b, 0)
            a1 = luz[:, :2].astype('<f4')
            a2 = np.stack([luz[:, 2], np.zeros(len(luz))], 1).astype('<f4')
            atrib['TEXCOORD_1'] = meter(a1, 34962, 'VEC2', 5126, len(a1))
            atrib['TEXCOORD_2'] = meter(a2, 34962, 'VEC2', 5126, len(a2))
        prims = []
        for s, t in enumerate(subs):
            if len(t):
                idx = t[:, ::-1].reshape(-1).astype('<u4')
                prims.append({'attributes': atrib, 'material': s, 'indices': meter(idx, 34963, 'SCALAR', 5125, len(idx))})
        max_sub = max(max_sub, len(subs))
        if not prims:                   # malla sin triángulos (restos de las lámparas viejas): no se escribe
            continue
        meshes.append({'name': f'G{n:04d}', 'primitives': prims})
        nodos.append({'name': f'G{n:04d}', 'mesh': len(meshes) - 1})

    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodos)))}], 'nodes': nodos,
           'meshes': meshes, 'accessors': accesores, 'bufferViews': vistas, 'buffers': [{'byteLength': largo}],
           'materials': [{'name': f'S{i}'} for i in range(max_sub)]}
    j = json.dumps(doc, separators=(',', ':')).encode()
    j += b' ' * ((4 - len(j) % 4) % 4)
    with open(ruta, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(j) + 8 + largo))
        f.write(struct.pack('<II', len(j), 0x4E4F534A) + j)
        f.write(struct.pack('<II', largo, 0x004E4942))
        for t in trozos:
            f.write(t)


# ------------------------------------------------------------------ transformaciones
def cuaternion(m):
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        return [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]]))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(max(0, 1 + m[i, i] - m[j, j] - m[k, k])) * 2
    q = [0, 0, 0, (m[k, j] - m[j, k]) / s]
    q[i] = s / 4
    q[j] = (m[j, i] + m[i, j]) / s
    q[k] = (m[k, i] + m[i, k]) / s
    return q


def descomponer(matriz):
    """Matriz mundial de Unity (16, por filas) -> posición, cuaternión y escala (en ejes de Unity)."""
    m = np.array(matriz, float).reshape(4, 4)
    ejes = m[:3, :3].copy()
    escala = np.linalg.norm(ejes, axis=0)
    escala[escala < 1e-9] = 1e-9
    r = ejes / escala
    if np.linalg.det(r) < 0:
        r[:, 0] *= -1
        escala[0] *= -1
    u, _, vt = np.linalg.svd(r)
    return m[:3, 3], cuaternion(u @ vt), escala


def a_ue(p, q, s):
    return {'p': [round(p[2] * 100, 3), round(p[0] * 100, 3), round(p[1] * 100, 3)],
            'q': [round(q[2], 7), round(q[0], 7), round(q[1], 7), round(q[3], 7)],
            's': [round(float(s[2]), 6), round(float(s[0]), 6), round(float(s[1]), 6)]}


# ------------------------------------------------------------------ texturas y materiales
class Texturas:
    def __init__(self):
        self.hechas = {}

    def usar(self, fichero, clase='color'):
        """clase: color, normal (admite mapa de alturas) o dato. Devuelve el nombre del asset."""
        clave = (fichero, clase)
        if clave in self.hechas:
            return self.hechas[clave]
        origen = ENT / 'texturas' / fichero
        base = 'T_' + Path(fichero).stem.replace('.', '_')
        if clase == 'normal':
            a = np.asarray(Image.open(origen).convert('RGB'), np.float32) / 255
            gris = np.abs(a[..., 0] - a[..., 2]).mean() < .02 and np.abs(a[..., 0] - a[..., 1]).mean() < .02
            nombre = base + '_N'
            if gris:                                        # alturas: se derivan las normales
                h = a[..., 0]
                dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 2.2
                dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 2.2
                n = np.stack([-dx, dy, np.ones_like(h)], 2)
                n /= np.linalg.norm(n, axis=2, keepdims=True)
                Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(TEX / (nombre + '.png'))
            else:
                shutil.copyfile(origen, TEX / (nombre + origen.suffix))
        else:
            nombre = base + ('_X' if clase == 'dato' else '_D')
            shutil.copyfile(origen, TEX / (nombre + origen.suffix))
        self.hechas[clave] = nombre
        return nombre


def lineal(c):
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c[:3]]


ASPERO = {'Moqueta': .96, 'Alfombra': .95, 'Pana': .92, 'Lana': .94, 'Papel': .6, 'Techo': .92, 'Rayas': .78,
          'Revoco': .9, 'Asfalto': .9, 'TerciopeloOcre': .9}


def material(m, tex):
    p = m['props']
    s = m['sombreador']

    def T(nombre, clase='color'):
        v = p.get(nombre)
        return tex.usar(v['textura'], clase) if v and v['textura'] else None

    def escala(nombre):
        v = p.get(nombre)
        return (v['escala'], v['despl']) if v else ([1, 1], [0, 0])

    e = {'padre': 'base', 'tex': {}, 'esc': {}, 'vec': {}, 'uv': [1, 1, 0, 0]}
    if s == 'BG/Mapa22':
        nombre = m['nombre'].split('_')[1] if m['nombre'].startswith('M_') else m['nombre']
        e['tex'] = {'BaseTex': T('_BaseMap')}
        e['vec']['Tint'] = lineal(p['_Tinte'])
        if nombre in ('Moqueta', 'Papel'):
            e['vec']['Tint'] = [c * k for c, k in zip(e['vec']['Tint'], (.80, .81, .88) if nombre == 'Moqueta' else (1.02, .99, 1.09))]
        t = p.get('_Tile', 1)
        e['uv'] = [t, t, 0, 1 - t]
        e['esc'] = {'Roughness': ASPERO.get(nombre, p.get('_Rugoso', .8)), 'Metallic': p.get('_Metal', 0),
                    'NormalStrength': p.get('_Relieve', 0)}
        if p.get('_Relieve', 0) > 0 and T('_BumpMap', 'normal'):
            e['tex']['NormalTex'] = T('_BumpMap', 'normal')
        if p.get('_AO') and int(p.get('_Clase', 2)) == 0:
            e['tex']['AOTex'] = T('_AO', 'dato')
            e['esc']['AOStrength'] = .6
        if any(p.get('_Emision', [0, 0, 0])[:3]):
            e['vec']['Emission'] = [c * 12 for c in p['_Emision'][:3]]
        if p.get('_Corte', 0) > 0:
            e['padre'] = 'recortada'
        if p.get('_Alfa', 1) < 1:
            e['padre'] = 'vidrio'
            e['esc']['Opacity'] = p['_Alfa']
        e['clase'] = int(p.get('_Clase', 2))
    elif s == 'BG/Sala':
        k = p.get('_Escala', 1)
        e['uv'] = [k, k, 0, 1 - k]
        e['tex'] = {'BaseTex': T('_BaseMap')}
        color = lineal(p.get('_Tinte', [1, 1, 1, 1]))
        e['vec']['Tint'] = color
        e['esc'] = {'Roughness': .8, 'Horneada': round(8 * p.get('_Exposicion', 1.25), 3)}
        if p.get('_Emision', 0) > 0:
            e['vec']['Emission'] = [c * p['_Emision'] * 6 for c in color]
            e['esc']['Horneada'] = 0
    elif s == 'BG/Puerta':
        e['padre'] = 'puerta'
        e['tex'] = {'BaseTex': T('_BaseMap'), 'NormalTex': T('_BumpMap', 'normal'), 'MaskTex': T('_Mascara', 'dato')}
        e['esc'] = {'Realce': p.get('_Realce', 1)}
    elif s == 'Universal Render Pipeline/Lit':
        esc, desp = escala('_BaseMap')
        e['uv'] = [esc[0], esc[1], desp[0], 1 - esc[1] - desp[1]]
        e['tex'] = {'BaseTex': T('_BaseMap'), 'NormalTex': T('_BumpMap', 'normal')}
        e['vec']['Tint'] = lineal(p.get('_BaseColor', [1, 1, 1, 1]))
        e['esc'] = {'Roughness': 1 - p.get('_Smoothness', .5), 'Metallic': p.get('_Metallic', 0),
                    'NormalStrength': p.get('_BumpScale', 1)}
        if '_EMISSION' in m['claves']:
            e['vec']['Emission'] = [c * 4 for c in p.get('_EmissionColor', [0, 0, 0])[:3]]
        if p.get('_AlphaClip', 0):
            e['padre'] = 'recortada'
        if p.get('_Surface', 0):
            e['padre'] = 'vidrio'
            e['esc']['Opacity'] = p['_BaseColor'][3]
    elif s == 'Universal Render Pipeline/Unlit':
        e['padre'] = 'base'
        e['vec']['Tint'] = [0, 0, 0]
        e['vec']['Emission'] = [c * 2 for c in lineal(p.get('_BaseColor', [1, 1, 1, 1]))]
        e['tex'] = {'BaseTex': T('_BaseMap')}
    elif s == 'BG/Vidrio':
        e['padre'] = 'vidrio'
        e['vec']['Tint'] = lineal(p['_Color'])
        e['esc'] = {'Opacity': max(.08, p['_Color'][3]), 'Roughness': .05}
    elif s == 'Cartografo/Agua20':
        e['padre'] = 'agua'
    elif s == 'BG/Placa':
        e['tex'] = {'BaseTex': T('_BaseMap')}
        e['vec']['Tint'] = lineal(p.get('_Tinte', [1, 1, 1, 1]))
        e['esc'] = {'Roughness': .92}
    elif s == 'BG/Ventanal':
        e['padre'] = 'ventanal'
        e['tex'] = {'Papel': T('_Papel'), 'Moqueta': T('_Moqueta'), 'Placas': T('_Placas')}
        e['esc'] = {'Semilla': p.get('_Semilla', 0), 'Fuerza': p.get('_Fuerza', 1)}
    elif s == 'BG/Mapa22Lampara':
        e['padre'] = 'lampara'
    elif s in ('BG/Portal', 'BG/Remolino'):
        e['padre'] = 'portal'
    else:
        e['vec']['Tint'] = lineal(p.get('_BaseColor', p.get('_Color', [.5, .5, .5, 1])))
        e['tex'] = {'BaseTex': T('_BaseMap')}
    e['tex'] = {k: v for k, v in e['tex'].items() if v}
    return e


def luminarias(objetos, mats, es_luminaria):
    """Las lámparas del techo no van como actores: el juego las crea (cuentan con apagado tubo a tubo)."""
    mapa = json.loads((RAIZ.parent / 'BG' / 'Assets' / 'Mapa' / 'mapa22.json').read_text(encoding='utf-8'))
    ox, oz = mapa['origen']
    zonas = np.fromfile(RAIZ.parent / 'BG' / 'Assets' / 'Resources' / 'Ambiente22.bytes', np.uint8).reshape(800, 880, 4) / 255
    lista = []
    for o in objetos:
        if not es_luminaria(o) or not (o['activo'] and o['visible']):
            continue
        p, q, s = descomponer(o['matriz'])
        props = mats[o['materiales'][0]]['props']
        u, v = (p[0] - ox) / 220, (p[2] - oz) / 200
        zona = 1.0
        if 0 <= u < 1 and 0 <= v < 1:
            canal = 1 if p[1] > 4.8 else 2 if p[1] < -.6 else 0
            zona = max(.045, float(zonas[int(v * 800), int(u * 880), canal]))
        t = a_ue(p, q, s)
        t.update(e=[int(round(x)) for x in props['_Estado']], g=int(props['_Grupo']), potencia=props['_Potencia'],
                 rota=int(props['_Rota']), zona=round(zona, 3))
        lista.append(t)
    (DATOS / 'luminarias.json').write_text(json.dumps(lista), encoding='utf-8')
    return len(lista)


def main():
    TEX.mkdir(parents=True, exist_ok=True)
    DATOS.mkdir(parents=True, exist_ok=True)
    d = json.loads((ENT / 'escena.json').read_text(encoding='utf-8'))
    objetos, mats = d['objetos'], {m['n']: m for m in d['materiales']}
    por_id = {o['id']: o for o in objetos}
    rutas = {}
    for o in objetos:
        rutas.setdefault(o['ruta'], o['id'])

    def es_luminaria(o):
        return 'malla' in o and o['materiales'] and o['materiales'][0] >= 0 and mats[o['materiales'][0]]['sombreador'] in APARTE

    interesa = set()
    for o in objetos:
        if o['ruta'].split('/')[0] in ('Jugador', 'Postprocesado') or es_luminaria(o):
            continue
        if any(k in o for k in ('malla', 'colisiones', 'guiones', 'luz')):
            partes = o['ruta'].split('/')
            for k in range(1, len(partes) + 1):
                interesa.add(rutas.get('/'.join(partes[:k]), o['id']))
            interesa.add(o['id'])

    # Cada objeto cuelga del anterior con su misma ruta madre (la lista va en orden de jerarquía).
    ultimo, padre = {}, {}
    for o in objetos:
        madre = o['ruta'].rsplit('/', 1)[0] if '/' in o['ruta'] else None
        padre[o['id']] = ultimo.get(madre)
        ultimo[o['ruta']] = o['id']

    mallas, usados, actores, luces = set(), set(), [], []
    for o in objetos:
        if o['id'] not in interesa:
            continue
        p, q, s = descomponer(o['matriz'])
        a = {'id': o['id'], 'padre': padre[o['id']] if padre[o['id']] in interesa else None,
             'nombre': o['ruta'].split('/')[-1], 'ruta': o['ruta'], 'activo': o['activo'], 't': a_ue(p, q, s)}
        if 'malla' in o:
            a['malla'] = o['malla']
            a['mats'] = o['materiales']
            a['visible'] = o['visible'] and o['activo']
            mallas.add(o['malla'])
            usados.update(m for m in o['materiales'] if m >= 0)
        cols = []
        for c in o.get('colisiones', []):
            if not c['activo'] or c['disparador'] or not o['activo'] or c['tipo'] == 'CharacterController':
                continue
            if c['tipo'] == 'BoxCollider':
                centro = np.array(o['matriz'], float).reshape(4, 4) @ np.array(c['centro'] + [1])
                lado = np.abs(np.array(c['tam']) * s)
                cols.append({'caja': a_ue(centro[:3], q, lado)})
            elif c['tipo'] == 'MeshCollider' and 'malla' in c:
                mallas.add(c['malla'])
                cols.append({'malla': c['malla']})
        if cols:
            a['colisiones'] = cols
        if o.get('guiones'):
            a['guiones'] = [g['tipo'] for g in o['guiones']]
        if 'luz' in o and o['luz']['activa'] and o['activo']:
            luces.append(dict(o['luz'], nombre=a['nombre'], t=a['t']))
        actores.append(a)

    print('luminarias del juego', luminarias(objetos, mats, es_luminaria))
    tex = Texturas()
    materiales = {n: material(mats[n], tex) for n in sorted(usados)}
    escribir_glb(SAL / 'escena.glb', sorted(mallas))

    # Lo que necesita el código del juego: los campos de los componentes, con las referencias resueltas.
    juego = {}
    for o in objetos:
        for g in o.get('guiones', []):
            if g['tipo'].startswith('Universal') or g['tipo'] == 'Volume':
                continue
            p, q, s = descomponer(o['matriz'])
            juego.setdefault(g['tipo'], []).append({'id': o['id'], 'nombre': o['ruta'].split('/')[-1],
                                                    'p': list(p), 'q': list(q), 's': list(s), 'campos': g['campos']})
    ident = {o['id']: {'nombre': o['ruta'].split('/')[-1], 'p': list(descomponer(o['matriz'])[0]),
                       'q': list(descomponer(o['matriz'])[1])} for o in objetos}

    def referencias(v, fuera):
        if isinstance(v, dict):
            if set(v) == {'objeto'}:
                fuera[str(v['objeto'])] = ident.get(v['objeto'])
            for x in v.values():
                referencias(x, fuera)
        elif isinstance(v, list):
            for x in v:
                referencias(x, fuera)

    refs = {}
    referencias(juego, refs)
    juego['_objetos'] = refs
    jugador = next(o for o in objetos if o['ruta'] == 'Jugador')
    p, q, _ = descomponer(jugador['matriz'])
    juego['_inicio'] = {'p': list(p), 'q': list(q)}
    linterna = next((o['luz'] for o in objetos if o['ruta'].startswith('Jugador') and 'luz' in o), None)
    juego['_linterna'] = linterna
    (DATOS / 'juego.json').write_text(json.dumps(juego, default=float), encoding='utf-8')

    (SAL / 'montaje.json').write_text(json.dumps({'actores': actores, 'materiales': materiales, 'luces': luces,
                                                  'mallas': sorted(mallas)}, default=float), encoding='utf-8')
    print('actores', len(actores), 'mallas', len(mallas), 'materiales', len(materiales), 'texturas', len(tex.hechas),
          'luces', len(luces), 'luminarias aparte', sum(1 for o in objetos if es_luminaria(o)))
    print('padres de material', {k: sum(1 for m in materiales.values() if m['padre'] == k) for k in {m['padre'] for m in materiales.values()}})


main()
