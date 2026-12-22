# Coloca el atrezo CC0 en una COPIA del Nivel 0 (Atrezo15.blend) y renderiza vistas de revisión.
# Uso: blender -b ../Backrooms.blend -P colocar.py -- [final] [vista ...]
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector, Matrix
AQ = Path(__file__).resolve().parent; PH = AQ.parents[1] / 'Recursos' / 'PolyHaven'
OUT = AQ / 'Vistas'; OUT.mkdir(exist_ok=True)
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
S = bpy.context.scene; L = json.loads((AQ.parent / 'layout.json').read_text(encoding='utf-8'))
dg = bpy.context.evaluated_depsgraph_get(); dg.update()
COL = bpy.data.collections.new('Atrezo15')
TPL = {}
HOJAS = [h[:2] for h in json.loads((AQ.parent / 'Intercambio' / 'Nivel15.json').read_text(encoding='utf-8'))['leaves']]
def modelo(name, sel):
    if name not in TPL:
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(PH / name / f'{name}.gltf'))
        nuevos = [o for o in bpy.data.objects if o not in antes]
        bpy.context.view_layer.update()
        TPL[name] = [(o.name, o.data, o.matrix_world.copy()) for o in nuevos if o.type == 'MESH']
        for o in nuevos: bpy.data.objects.remove(o)
    return [t for t in TPL[name] if sel(t[0])]
def ray(p, d, m=30):
    h, loc, n, *_ = S.ray_cast(dg, Vector(p), Vector(d), distance=m)
    return (loc - Vector(p)).length if h else None
def luz(q, n=None, z=1.0):
    """Distancia a la lámpara encendida más próxima con visión directa (99 si no hay)."""
    b = 99
    for l in L['lights']:
        d = Vector((l['x'], l['y'], l['z'] - .12)) - Vector((*q, z)); m = d.length
        if l['state'] != 'on' or m > 7 or (n and d.x * n[0] + d.y * n[1] < .5) or m >= b: continue
        if ray((*q, z), d.normalized(), m) is None: b = m
    return b
def pared(sala, cerca, ancho, zs, lejos=1.7, puerta=0):
    """Tramo de pared plano y libre, el más próximo a `cerca`. Devuelve punto y normal hacia la sala."""
    mejor = None
    celdas = L['rooms'][sala]['cells']
    for cx, cy in celdas:
        for ox in (.5, 1, 1.5):
            for oy in (.5, 1, 1.5):
                p = (cx * 2 + ox, cy * 2 + oy)
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    t = (-d[1], d[0]); hits = []
                    for k in (-.5, -.25, 0, .25, .5):
                        for z in zs:
                            hits.append(ray((p[0] + t[0] * k * ancho, p[1] + t[1] * k * ancho, z), (*d, 0), lejos))
                    if None in hits or max(hits) - min(hits) > .035: continue
                    q = (p[0] + d[0] * min(hits), p[1] + d[1] * min(hits))
                    if puerta and min(math.dist(q, h) for h in HOJAS) < puerta: continue
                    s = math.dist(q, cerca) + 2 * luz((q[0] - d[0] * .3, q[1] - d[1] * .3), (-d[0], -d[1]))
                    if mejor is None or s < mejor[0] - 1e-4: mejor = (s, q, (-d[0], -d[1]))
    assert mejor, ('sin pared', sala); return mejor[1], mejor[2]
PUESTOS = []
def poner(id_, name, x, y, z, a, sel=lambda n: True, centro=True, fondo=None, solido=True):
    """Gira `a`, centra en planta y apoya en z. fondo=(normal): pega la espalda (+Y) a x,y."""
    ms = modelo(name, sel); R = Matrix.Rotation(a, 4, 'Z')
    pts = [m @ v.co for _, me, m in ms for v in me.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    piv = Vector(((lo.x + hi.x) / 2, hi.y + .004 if fondo else (lo.y + hi.y) / 2, lo.z))
    T = Matrix.Translation((x, y, z)) @ R @ Matrix.Translation(-piv)
    w = [T @ p for p in pts]
    mn = [min(p[i] for p in w) for i in range(3)]; mx = [max(p[i] for p in w) for i in range(3)]
    for n, me, m in ms:
        o = bpy.data.objects.new(f'Atrezo_{id_}_{n}', me); o.matrix_world = T @ m; COL.objects.link(o)
    choque = [c for c in L['colliders'] if all(abs((mn[i] + mx[i]) / 2 - c[i]) < (mx[i] - mn[i]) / 2 + c[i + 3] / 2 - .03 for i in range(3))]
    choque += [p['id'] for p in PUESTOS if p['id'].split('#')[0] != id_.split('#')[0] and all(mn[i] < p['max'][i] and mx[i] > p['min'][i] for i in range(3))]
    PUESTOS.append(dict(id=id_, modelo=name, partes=[n for n, *_ in ms], matriz=[list(r) for r in T], min=mn, max=mx, solido=solido))
    print('PUESTO', id_, 'puerta', round(min(math.dist(((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2), h) for h in HOJAS), 1), [round(v, 2) for v in mn], [round(v, 2) for v in mx], 'CHOQUE' if choque else 'ok', [[round(v,2) for v in c] if isinstance(c, list) else c for c in choque][:3])
    return Vector([(mn[i] + mx[i]) / 2 for i in range(3)])
def ang(n): return math.atan2(n[1], n[0]) + math.pi / 2
VISTAS = {}
def vista(id_, c, n, dist, lado=.5, alto=1.5):
    """Cámara delante del objeto; se acerca si algo la tapa."""
    t = Vector((-n[1], n[0], 0)); v = (Vector((n[0], n[1], 0)) + t * lado).normalized() * dist
    v.z = alto - c.z; r = ray(c + v.normalized() * .75, v.normalized(), v.length - .75)
    if r: v = v.normalized() * (.75 + r - .15); print('acercada', id_, round(v.length, 2))
    VISTAS[id_] = (c + v, c)
def en_pared(id_, name, sala, cerca, ancho, zs, z=0, dist=3, lado=.5, solido=True, puerta=0, **k):
    q, n = pared(sala, cerca, ancho, zs, puerta=puerta)
    c = poner(id_, name, q[0], q[1], z, ang(n), fondo=n, solido=solido, **k); vista(id_, c, n, dist, lado); return q, n
# ------------------------------------------------------------------ colocación
en_pared('Telefono', 'korean_public_payphone_01', 2, (26, 46), 1.0, (.4, 1.2, 1.9), z=1.0, dist=2.2, solido=False)
en_pared('Extintor', 'korean_fire_extinguisher_01', 2, (8, 48), .8, (.3, 1.0, 1.8), dist=2.2)
limpio = lambda n: 'rust' not in n
# papelera arrimada a un pilar de la nave
pil = [c for c in L['colliders'] if 30 < c[0] < 50 and 22 < c[1] < 35 and .5 < c[3] < 1.6 and .5 < c[4] < 1.6 and c[5] > 4]
print('PILARES', [[round(v, 2) for v in p] for p in pil][:20])
p = min(pil, key=lambda c: math.dist(c[:2], (44, 27)))
c = poner('Papelera', 'metal_trash_can', p[0] - .1, p[1] - p[4] / 2 - .36, 0, .5, sel=limpio); vista('Papelera', c, (0, -1), 3, .6)
c = poner('Senal', 'WetFloorSign_01', 29.7, 30.1, 0, .7); vista('Senal', c, (1, 0), 2.8, -.5)
en_pared('Maleta', 'vintage_suitcase', 74, (49, 55), .9, (.3, 1.0), dist=2.6, sel=lambda n: '_01_' in n)
en_pared('Archivador', 'drawer_cabinet', 4, (13, 24), 1.7, (.3, 1.0, 1.8), dist=3, puerta=1.7)
libre = [(x / 4, y / 4) for x in range(35, 70) for y in range(98, 126)
         if ray((x / 4, y / 4, 2.3), (0, 0, -1)) and all(abs(ray((x / 4 + a, y / 4 + b, 2.3), (0, 0, -1)) - 2.3) < .03 for a in (-.5, 0, .5) for b in (-.5, 0, .5))]
bx, by = min(libre, key=lambda q: luz(q, z=.1) + .1 * math.dist(q, (15, 28)))
c = poner('Carpeta', 'binder_notebook', bx, by, .002, .6, sel=lambda n: 'closed' not in n, solido=False); vista('Carpeta', c, (0, 1), .8, .3, 1.35)
q, n = pared(8, (10, 43), 1.3, (.2, .7, 1.3)); t = (-n[1], n[0])
poner('Cajas#1', 'cardboard_box_01', q[0] + n[0] * .32, q[1] + n[1] * .32, 0, ang(n) + .08)
c = poner('Cajas#2', 'cardboard_box_01', q[0] + n[0] * .34, q[1] + n[1] * .34, .35, ang(n) - .2)
poner('Cajas#3', 'cardboard_box_01', q[0] + n[0] * .38 + t[0] * .5, q[1] + n[1] * .38 + t[1] * .5, 0, ang(n) + .35); vista('Cajas', c, n, 2.8)
c = poner('SillaRuedas', 'wheelchair_01', 8.6, 50.2, 0, 2.2); vista('SillaRuedas', c, (-1, 0), 2.8, .3)
en_pared('Cuadro', 'power_box_01', 47, (37.4, 46), .9, (.9, 1.3, 1.8), z=1.25, dist=2.0, solido=False)
q, n = pared(6, (66, 52), 1.0, (.3, 1.0, 1.9, 2.3)); t = (-n[1], n[0])
for i, (k, z) in enumerate(((-.17, 0), (.17, 0), (-.17, 1.95), (.17, 1.95))):
    c = poner(f'Tuberias#{i}', 'modular_industrial_pipes_01', q[0] + t[0] * k, q[1] + t[1] * k, z, ang(n), sel=lambda s: 'pipe02' in s, fondo=n)
c.z = 1.2; vista('Tuberias', c, n, 2.8)
off = [l for l in L['lights'] if l['state'] == 'off' and l['room'] in ('nave', 'almacen')]
print('APAGADAS', [(l['x'], l['y'], l['room']) for l in off])
cand = [l for l in off if l['room'] == 'nave' and l['y'] < 34 and min(math.dist((l['x'], l['y']), p[:2]) for p in pil) > 1.2] or off
l = cand[0]; c = poner('Escalera', 'wooden_ladder_02', l['x'], l['y'], 0, .5); vista('Escalera', c, (0, -1), 4, .6)
# ------------------------------------------------- segunda tanda: 10 puestos más
P = 1.5
en_pared('Telefono2', 'korean_public_payphone_01', 62, (62, 18), 1.0, (.4, 1.2, 1.9), z=1.0, dist=2.2, puerta=P)
en_pared('Extintor2', 'korean_fire_extinguisher_01', 83, (68, 36), .8, (.3, 1.0, 1.8), dist=2.2, puerta=P)
en_pared('Papelera2', 'metal_trash_can', 48, (30, 50), 1.1, (.3, 1.0), dist=2.6, sel=lambda n: 'rust' in n, puerta=P)
en_pared('Senal2', 'WetFloorSign_01', 5, (67, 45), .8, (.3, 1.0), dist=2.4, puerta=P)
en_pared('Maleta2', 'vintage_suitcase', 59, (71, 2), .9, (.3, 1.0), dist=2.4, sel=lambda n: '_02_' in n, puerta=P)
q, n = pared(13, (26, 2), 1.0, (.2, .7, 1.3), puerta=P)
poner('Cajas2#1', 'cardboard_box_01', q[0] + n[0] * .32, q[1] + n[1] * .32, 0, ang(n) + .12)
c = poner('Cajas2#2', 'cardboard_box_01', q[0] + n[0] * .34, q[1] + n[1] * .34, .35, ang(n) - .25); vista('Cajas2', c, n, 2.6)
en_pared('Escalera2', 'wooden_ladder_02', 53, (37, 52), 1.3, (.3, 1.0, 1.7), dist=3, puerta=P)
en_pared('Cuadro2', 'power_box_01', 50, (14, 54), .9, (.9, 1.3, 1.8), z=1.25, dist=2, puerta=P)
q, n = pared(46, (28, 46), 1.0, (.3, 1.0, 1.9, 2.3), puerta=P); t = (-n[1], n[0])
for i, (k, z) in enumerate(((-.17, 0), (.17, 0), (-.17, 1.95), (.17, 1.95))):
    c = poner(f'Tuberias2#{i}', 'modular_industrial_pipes_01', q[0] + t[0] * k, q[1] + t[1] * k, z, ang(n), sel=lambda s: 'pipe02' in s, fondo=n)
c.z = 1.2; vista('Tuberias2', c, n, 2.8)
q, n = pared(70, (56, 36), .8, (.2, 1.0), puerta=P)
c = poner('Carpeta2', 'binder_notebook', q[0] + n[0] * .45, q[1] + n[1] * .45, .002, ang(n) + .5, sel=lambda s: 'closed' in s, solido=False); vista('Carpeta2', c, n, .9, .3, 1.35)
S.collection.children.link(COL)
if 'exportar' in ARGS:   # un objeto por puesto, en metros y con materiales según su textura
    import shutil
    SAL = AQ.parents[2] / 'Assets' / 'Backrooms15' / 'Atrezo'; SAL.mkdir(exist_ok=True); grupos = {}
    for p in PUESTOS: grupos.setdefault(p['id'].split('#')[0], []).append(p)
    bpy.ops.object.select_all(action='DESELECT'); datos = []; hechos = set()
    for gid, ps in grupos.items():
        mn = [min(p['min'][i] for p in ps) for i in range(3)]; mx = [max(p['max'][i] for p in ps) for i in range(3)]
        o0 = Vector(((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2])); obs = []
        for o in COL.objects:
            if o.name.startswith(f'Atrezo_{gid}_') or o.name.startswith(f'Atrezo_{gid}#'):
                me = o.data.copy(); me.transform(Matrix.Translation(-o0) @ o.matrix_world)
                for i, m in enumerate(me.materials):
                    im = [n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and '_diff' in n.image.filepath]
                    base = Path(im[0].filepath.replace('\\', '/')).name.split('_diff')[0]
                    if 'AT_' + base not in bpy.data.materials: bpy.data.materials.new('AT_' + base)
                    me.materials[i] = bpy.data.materials['AT_' + base]
                    if base not in hechos:
                        hechos.add(base)
                        for f in PH.glob(f"{ps[0]['modelo']}/textures/{base}_*_2k.jpg"): shutil.copy(f, SAL)
                obs.append(bpy.data.objects.new('tmp', me))
        assert obs, gid
        for o in obs: S.collection.objects.link(o); o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1: bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active; o.name = 'AT_' + gid; o.location = o0; o.select_set(False)
        o.data.calc_loop_triangles(); datos.append(dict(id=gid, min=mn, max=mx, solido=ps[0]['modelo'] != 'binder_notebook', tri=len(o.data.loop_triangles)))
    for d in datos: bpy.data.objects['AT_' + d['id']].select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(SAL / 'Atrezo15.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', use_tspace=False, path_mode='STRIP',
        axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, add_leaf_bones=False, colors_type='NONE')
    vs = [dict(id=k, ojo=list(a), mira=list(b)) for k, (a, b) in VISTAS.items()]
    (SAL / 'atrezo.json').write_text(json.dumps(dict(puestos=datos, vistas=vs), indent=1), encoding='utf-8')
    print('EXPORTADO', len(datos), 'puestos', sum(d['tri'] for d in datos), 'triángulos', sorted(hechos))
    for d in datos: bpy.data.objects.remove(bpy.data.objects['AT_' + d['id']])
if 'soloVistas' not in ARGS: (AQ / 'atrezo.json').write_text(json.dumps(PUESTOS, indent=1), encoding='utf-8')
if 'soloVistas' not in ARGS: bpy.ops.wm.save_as_mainfile(filepath=str(AQ / 'Atrezo15.blend'), relative_remap=True)
# -------------------------------------------------------------------- vistas
final = 'final' in ARGS; want = [a for a in ARGS if a not in ('final', 'soloVistas', 'exportar')] or list(VISTAS)
pr = bpy.context.preferences.addons['cycles'].preferences
for dev in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = dev; pr.get_devices()
        if any(d.type == dev for d in pr.devices):
            for d in pr.devices: d.use = d.type == dev
            S.cycles.device = 'GPU'; print('GPU', dev); break
    except TypeError: pass
S.render.resolution_x, S.render.resolution_y = (1600, 900) if final else (800, 450)
S.cycles.samples = 128 if final else 24; S.cycles.use_denoising = True; S.render.use_persistent_data = True
cam = S.camera
if not cam:
    cam = bpy.data.objects.new('Ojo', bpy.data.cameras.new('Ojo')); S.collection.objects.link(cam); S.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.angle_y = math.radians(55); cam.data.dof.use_dof = False
ld = bpy.data.lights.new('Linterna', 'SPOT'); ld.energy = 90; ld.spot_size = math.radians(48); ld.spot_blend = .7; ld.shadow_soft_size = .03
linterna = bpy.data.objects.new('Linterna', ld); S.collection.objects.link(linterna)   # solo para la vista, no se guarda
for k in want:
    a, b = VISTAS[k]; cam.location = a; cam.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()
    linterna.hide_render = k not in ('SillaRuedas', 'Cuadro', 'Archivador', 'Cuadro2', 'Tuberias2'); linterna.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    S.render.filepath = str(OUT / f'{k}.png'); bpy.ops.render.render(write_still=True); print('VISTA', k, flush=True)
