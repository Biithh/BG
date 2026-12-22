# Exporta a Assets/Resources/Explorador/Marcha.bytes las acciones walk y run de Explorador_BG.blend
# y el andar agachado que marchas.py construye a partir de walk. No guarda el .blend.
#   blender -b Blender/Explorador_BG.blend --python-exit-code 1 -P Blender/exportar_marcha.py
#
# Formato: por cada clip (walk, run, agachado): float segundos, float metros_por_vuelta, int fotogramas y,
# por fotograma, 24 huesos con posición (3 float) y giro respecto al reposo (cuaternión x y z w).
# Ejes de Unity: x = -x, y = z, z = -y de Blender. El fotograma 0 es el apoyo del talón izquierdo.
import bpy, os, struct, sys, mathutils
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import marchas

HUESOS = ('Hips', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg',
          'RightFoot', 'RightToeBase', 'Spine02', 'Spine01', 'Spine', 'LeftShoulder', 'LeftArm',
          'LeftForeArm', 'LeftHand', 'neck', 'Head', 'head_end', 'headfront', 'RightShoulder',
          'RightArm', 'RightForeArm', 'RightHand')
# MARCHA_SALIDA: escribir en otro sitio para ver una propuesta sin tocar la del juego.
SALIDA = os.environ.get('MARCHA_SALIDA') or os.path.join(os.path.dirname(bpy.data.filepath), '..', 'Assets', 'Resources', 'Explorador', 'Marcha.bytes')

sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
arm.data.pose_position = 'POSE'
W = arm.matrix_world
FPS = sc.render.fps / sc.render.fps_base


def punto(v):
    return (-v.x, v.z, -v.y)


malla = bpy.data.objects['char1']


def suelas():
    """Punto más bajo del pie izquierdo y del derecho en la malla deformada."""
    ev = malla.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    M = np.array(ev.matrix_world)
    w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    r = (float(w[w[:, 0] > .02, 2].min()), float(w[w[:, 0] < -.02, 2].min()))
    ev.to_mesh_clear()
    return r


def muestrear(nombre):
    a = bpy.data.actions[nombre]
    arm.animation_data_create()
    arm.animation_data.action = a
    arm.animation_data.action_slot = a.slots[0]
    ini, fin = (int(round(x)) for x in a.frame_range)
    # En run el último fotograma repite el primero; en walk los 25 son distintos.
    if nombre == 'run':
        fin -= 1
    cuadros, apoyos, escala = [], [], 0.0
    for f in range(ini, fin + 1):
        sc.frame_set(f)
        pose = []
        for n in HUESOS:
            pb = arm.pose.bones[n]
            M = W @ pb.matrix @ pb.bone.matrix_local.inverted() @ W.inverted()
            _, q, s = M.decompose()
            escala = max(escala, max(abs(c - 1) for c in s))
            pose.append((punto(W @ pb.head), (q.x, -q.z, q.y, q.w)))
        cuadros.append(pose)
        apoyos.append(suelas())
    n = len(cuadros)
    saltos = [max((mathutils.Vector(a[0]) - mathutils.Vector(b[0])).length for a, b in zip(cuadros[k], cuadros[(k + 1) % n]))
              for k in range(n)]
    print(f'CLIP {nombre}: {n} fotogramas, salto al cerrar la vuelta {saltos[-1]:.3f} m, mayor salto normal {max(saltos[:-1]):.3f} m, escala máx {escala:.4f}')
    assert saltos[-1] <= max(saltos[:-1]) * 1.1 and escala < .01
    # Las acciones quedan algo por encima del suelo: se bajan hasta apoyar.
    bajos = sorted(min(a) for a in apoyos)
    suelo = bajos[n // 2] if nombre == 'walk' else bajos[1]
    print(f'  altura sobre el suelo corregida: {suelo * 100:.1f} cm')
    cuadros = [[((p[0], p[1] - suelo, p[2]), q) for p, q in pose] for pose in cuadros]
    apoyos = [(a - suelo, b - suelo) for a, b in apoyos]
    return cuadros, apoyos


datos = b''
for nombre in ('walk', 'run'):
    cuadros, apoyos = muestrear(nombre)
    n = len(cuadros)
    I, D = HUESOS.index('LeftFoot'), HUESOS.index('RightFoot')
    # Talón izquierdo: instante de máxima separación con el pie izquierdo delante.
    cero = max(range(n), key=lambda k: cuadros[k][I][0][2] - cuadros[k][D][0][2])
    cuadros = cuadros[cero:] + cuadros[:cero]
    apoyos = apoyos[cero:] + apoyos[:cero]
    segundos = n / FPS

    if nombre == 'walk':
        # El braceo de la acción es asimétrico y separa mucho las manos: se usa el de marchas.braceo.
        base = marchas.andar()
        nuevo = marchas.braceo(base)
        assert max((mathutils.Vector(punto(base[k][i][0])) - mathutils.Vector(cuadros[k][i][0])).length for k in range(n) for i in (3, 7)) < .02
        for k in range(n):
            for hombro in (13, 21):
                h = cuadros[k][hombro][0]
                for i in (hombro, hombro + 1, hombro + 2):
                    d, q = punto(nuevo[k][i][0] - nuevo[k][hombro][0]), nuevo[k][i][1]
                    cuadros[k][i] = ((h[0] + d[0], h[1] + d[1], h[2] + d[2]), (q.x, -q.z, q.y, q.w))

    # Velocidad de suelo: cuánto retrocede respecto al cuerpo el pie que está apoyado.
    retroceso = []
    for k in range(n):
        for lado, col in (('Left', 0), ('Right', 1)):
            if apoyos[k][col] > .012 or apoyos[(k + 1) % n][col] > .012:
                continue
            d = [cuadros[k][HUESOS.index(lado + h)][0][2] - cuadros[(k + 1) % n][HUESOS.index(lado + h)][0][2]
                 for h in ('Foot', 'ToeBase')]
            retroceso.append(sum(d) / 2 * FPS)
    retroceso.sort()
    velocidad = retroceso[len(retroceso) // 2]
    metros = velocidad * segundos
    print(f'  inicio en el fotograma {cero}; {segundos:.3f} s; suelo {velocidad:.2f} m/s; {metros:.2f} m por vuelta; {len(retroceso)} muestras')

    def rango(h, eje):
        v = [c[HUESOS.index(h)][0][eje] for c in cuadros]
        return f'{min(v):+.3f}..{max(v):+.3f}'
    for h in ('Hips', 'neck', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'LeftHand', 'RightHand'):
        print(f'  {h:12s} x {rango(h, 0)}  y {rango(h, 1)}  z {rango(h, 2)}')

    datos += struct.pack('<ffi', segundos, metros, n)
    for pose in cuadros:
        for p, q in pose:
            datos += struct.pack('<7f', *p, *q)

# Agachado: las mismas poses que se aprobaron en el vídeo, apoyadas en el suelo.
poses = marchas.agachar(marchas.andar())
apoyos = []
for pose in poses:
    marchas.aplicar(pose)
    apoyos.append(suelas())
suelo = sorted(min(a) for a in apoyos)[len(apoyos) // 2]
apoyos = [(a - suelo, b - suelo) for a, b in apoyos]
n = len(poses)
segundos = marchas.AGACHADO_METROS / 1.1
saltos = [max((a[0] - b[0]).length for a, b in zip(poses[k], poses[(k + 1) % n])) for k in range(n)]
print(f'CLIP agachado: {n} fotogramas, salto al cerrar la vuelta {saltos[-1]:.3f} m, mayor salto normal {max(saltos[:-1]):.3f} m')
assert saltos[-1] <= max(saltos[:-1]) * 1.1
print(f'  altura sobre el suelo corregida: {suelo * 100:.1f} cm; suela más baja {min(map(min, apoyos)) * 100:.1f} cm, '
      f'pie apoyado más alto {max(map(min, apoyos)) * 100:.1f} cm')
for h in ('Hips', 'neck', 'LeftFoot', 'RightFoot', 'LeftHand'):
    v = [punto(c[HUESOS.index(h)][0]) for c in poses]
    print(f'  {h:12s} ' + '  '.join(f'{e} {min(p[i] for p in v):+.3f}..{max(p[i] for p in v):+.3f}' for i, e in enumerate('xyz')))
datos += struct.pack('<ffi', segundos, marchas.AGACHADO_METROS, n)
for pose in poses:
    for p, q in pose:
        x, y, z = punto(p)
        datos += struct.pack('<7f', x, y - suelo, z, q.x, -q.z, q.y, q.w)

open(SALIDA, 'wb').write(datos)
print('ESCRITO', os.path.abspath(SALIDA), len(datos), 'bytes')
