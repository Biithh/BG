# Marchas que el modelo no trae, construidas a partir de su acción walk:
#   agachar()  -> andar agachado (mismo ritmo y reparto de peso que el andar)
#   ladear()   -> andar de lado o en diagonal: las caderas giran hacia donde se va y el pecho
#                 y la cabeza siguen mirando al frente
# Una pose es una lista de 24 (posición, giro respecto al reposo) en coordenadas de mundo de
# Blender, en el orden de HUESOS. Blender: delante = -Y, arriba = +Z, izquierda = +X.
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion, Matrix

HUESOS = ('Hips', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg',
          'RightFoot', 'RightToeBase', 'Spine02', 'Spine01', 'Spine', 'LeftShoulder', 'LeftArm',
          'LeftForeArm', 'LeftHand', 'neck', 'Head', 'head_end', 'headfront', 'RightShoulder',
          'RightArm', 'RightForeArm', 'RightHand')
PADRE = (-1, 0, 1, 2, 3, 0, 5, 6, 7, 0, 9, 10, 11, 12, 13, 14, 11, 16, 17, 17, 11, 20, 21, 22)
X, Z = Vector((1, 0, 0)), Vector((0, 0, 1))

AGACHADO_METROS = 1.16          # metros por vuelta (dos pasos) andando agachado
CADERA_MAXIMA = math.radians(65)  # lo más que giran las caderas al ir de lado


def esqueleto():
    return next(o for o in bpy.data.objects if o.type == 'ARMATURE')


def reposo():
    arm = esqueleto()
    return [arm.matrix_world @ arm.data.bones[n].head_local for n in HUESOS]


def _suelas(malla):
    ev = malla.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    M = np.array(ev.matrix_world)
    z = float((co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[:, 2].min())
    ev.to_mesh_clear()
    return z


def andar():
    """Los 25 fotogramas de walk, apoyados en el suelo y empezando con el talón izquierdo."""
    arm, malla = esqueleto(), bpy.data.objects['char1']
    arm.data.pose_position = 'POSE'
    a = bpy.data.actions['walk']
    arm.animation_data_create()
    arm.animation_data.action = a
    arm.animation_data.action_slot = a.slots[0]
    W = arm.matrix_world
    cuadros, bajos = [], []
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1):
        bpy.context.scene.frame_set(f)
        pose = []
        for n in HUESOS:
            pb = arm.pose.bones[n]
            q = (W @ pb.matrix @ pb.bone.matrix_local.inverted() @ W.inverted()).to_quaternion()
            pose.append(((W @ pb.head).copy(), q))
        cuadros.append(pose)
        bajos.append(_suelas(malla))
    arm.animation_data.action = None
    suelo = sorted(bajos)[len(bajos) // 2]
    cuadros = [[(p - Z * suelo, q) for p, q in pose] for pose in cuadros]
    cero = max(range(len(cuadros)), key=lambda k: cuadros[k][7][0].y - cuadros[k][3][0].y)
    return cuadros[cero:] + cuadros[:cero]


def tomar(cuadros, fase):
    """Pose interpolada en una fase de la vuelta (0..1)."""
    f = (fase % 1.0) * len(cuadros)
    k, t = int(f) % len(cuadros), f - int(f)
    s = (k + 1) % len(cuadros)
    return [(p.lerp(cuadros[s][i][0], t), q.slerp(cuadros[s][i][1], t)) for i, (p, q) in enumerate(cuadros[k])]


def _rodilla(cadera, tobillo, polo, a, b):
    eje = tobillo - cadera
    largo = max(.001, eje.length)
    d = eje / largo
    tope = (a + b) * .995
    if largo > tope:
        largo = tope
        tobillo = cadera + d * largo
    x = (a * a - b * b + largo * largo) / (2 * largo)
    y = math.sqrt(max(0, a * a - x * x))
    lado = polo - d * polo.dot(d)
    return cadera + d * x + lado.normalized() * y, tobillo


def _apuntar(base, hueso_reposo, destino):
    return (base @ hueso_reposo).rotation_difference(destino) @ base


def _pierna(pos, giro, R, k, tobillo, polo, giro_pie, giro_dedos):
    cadera = pos[k]
    a, b = (R[k + 1] - R[k]).length, (R[k + 2] - R[k + 1]).length
    rodilla, tobillo = _rodilla(cadera, tobillo, polo, a, b)
    giro[k] = _apuntar(giro[k], R[k + 1] - R[k], rodilla - cadera)
    giro[k + 1] = _apuntar(giro[k], R[k + 2] - R[k + 1], tobillo - rodilla)
    pos[k + 1], pos[k + 2] = rodilla, tobillo
    giro[k + 2], giro[k + 3] = giro_pie, giro_dedos
    pos[k + 3] = tobillo + giro_pie @ (R[k + 3] - R[k + 2])


# Braceo al andar (grados). Positivo es hacia delante.
BRACEO = dict(centro=3, amplitud=17,            # péndulo desde el hombro: de -14 a +20
              codo=18, codo_amplitud=10,        # el codo se dobla más al ir hacia delante
              muneca=6, caida=.3,               # la mano va suelta: cuelga algo más que el antebrazo, con retraso
              separacion=9,                     # lo justo para no rozar la chaqueta
              retraso=.03)                      # el brazo llega a su tope un poco después del talón contrario


def _marco(d, delante=Vector((0, -1, 0))):
    d = d.normalized()
    r = (delante - d * delante.dot(d)).normalized()
    return Matrix((d, r, d.cross(r))).transposed()


def _colgar(flexion, separacion, signo):
    """Dirección de un segmento que cuelga, adelantado `flexion` y separado del cuerpo."""
    v = Quaternion(Vector((0, 1, 0)), -signo * math.radians(separacion)) @ Vector((0, 0, -1))
    return Quaternion(X, -math.radians(flexion)) @ v


def braceo(cuadros, **ajustes):
    """Andar con los dos brazos iguales: péndulo desde el hombro, codo que acompaña y muñeca suelta."""
    a = dict(BRACEO, **ajustes)
    R = reposo()
    n = len(cuadros)
    salida = []
    for k, c in enumerate(cuadros):
        pos, giro = [p.copy() for p, q in c], [q.copy() for p, q in c]
        # El plano del braceo gira con el pecho; la inclinación no, porque los brazos cuelgan.
        frente = c[11][1] @ Vector((0, -1, 0))
        guinada = Quaternion(Z, math.atan2(frente.x, -frente.y))
        # El brazo izquierdo va delante con el talón derecho (media vuelta) y al revés.
        for h, signo, pico in ((13, 1, .5), (21, -1, 0.0)):
            w = 2 * math.pi * (k / n - pico - a['retraso'])
            hombro = a['centro'] + a['amplitud'] * math.cos(w)
            codo = a['codo'] + a['codo_amplitud'] * math.cos(w - 2 * math.pi * .08)
            muneca = a['muneca'] * math.cos(w - 2 * math.pi * .2)
            separacion = a['separacion'] - 1.5 * math.cos(w)
            brazo = guinada @ _colgar(hombro, separacion, signo)
            ante = guinada @ _colgar(hombro + codo, separacion * .35, signo)
            mano = guinada @ _colgar((hombro + codo) * (1 - a['caida']) + muneca, separacion * .2, signo)
            reposos = ((R[h + 1] - R[h]), (R[h + 2] - R[h + 1]), (R[h + 2] - R[h + 1]))
            for j, (destino, base) in enumerate(zip((brazo, ante, mano), reposos)):
                giro[h + j] = (_marco(destino, guinada @ Vector((0, -1, 0))) @ _marco(base).transposed()).to_quaternion()
            pos[h + 1] = pos[h] + brazo * (R[h + 1] - R[h]).length
            pos[h + 2] = pos[h + 1] + ante * (R[h + 2] - R[h + 1]).length
        salida.append(list(zip(pos, giro)))
    return salida


def agachar(cuadros, metros_andar=1.50):
    """Andar agachado: cadera baja, tronco adelantado, pasos cortos y brazos por delante."""
    R = reposo()
    n = len(cuadros)
    media = sum((c[0][0] for c in cuadros), Vector()) / n
    escala = AGACHADO_METROS / metros_andar
    salida = []

    def cabeceo(pose, hueso, hijo):
        # Inclinación adelante/atrás del segmento en el andar (positiva: hacia delante).
        v = pose[hijo][0] - pose[hueso][0]
        return math.atan2(-v.y, -v.z)
    medias = {h: sum(cabeceo(c, h, h + 1) for c in cuadros) / n for h in (13, 14, 21, 22)}

    for c in cuadros:
        pos, giro = [p.copy() for p, q in c], [q.copy() for p, q in c]
        vaiven = c[0][0] - media
        # Cadera: más peso a cada lado y algo de rebote.
        pos[0] = Vector((vaiven.x * 1.7, media.y, .615 + vaiven.z * .7))
        for i, grados in ((0, 16), (9, 24), (10, 29), (11, 32), (12, 32), (20, 32), (16, 14), (17, 6), (18, 6), (19, 6)):
            giro[i] = Quaternion(X, math.radians(grados)) @ c[i][1]
        for i in (9, 10, 11, 12, 16, 17, 18, 19, 20, 13, 21, 1, 5):
            j = PADRE[i]
            pos[i] = pos[j] + giro[j] @ (R[i] - R[j])
        for k, signo in ((1, 1), (5, -1)):
            pie = c[k + 2][0]
            delante = (pie.y - c[0][0].y) * escala
            alto = R[k + 2].z + max(0, pie.z - R[k + 2].z) * .7
            tobillo = Vector((signo * .15 + vaiven.x * .2, pos[0].y + .04 + delante, alto))
            giro_pie = Quaternion(Z, math.radians(9) * signo) @ Quaternion().slerp(c[k + 2][1], .75)
            giro_dedos = Quaternion(Z, math.radians(9) * signo) @ Quaternion().slerp(c[k + 3][1], .75)
            giro[k] = giro[0].copy()
            _pierna(pos, giro, R, k, tobillo, Vector((signo * .3, -1, 0)), giro_pie, giro_dedos)
        # Brazos: codos doblados por delante, con el braceo del andar a media amplitud.
        for h, signo in ((13, 1), (21, -1)):
            pecho = giro[11]
            alto = cabeceo(c, h, h + 1) - medias[h]
            bajo = cabeceo(c, h + 1, h + 2) - medias[h + 1]
            brazo = Quaternion(X, -alto) @ Vector((signo * .24, -.20, -.95)).normalized()
            ante = Quaternion(X, -bajo * .8) @ Vector((signo * .03, -.76, -.65)).normalized()
            giro[h] = _apuntar(pecho, R[h + 1] - R[h], brazo)
            pos[h + 1] = pos[h] + brazo * (R[h + 1] - R[h]).length
            giro[h + 1] = _apuntar(giro[h], R[h + 2] - R[h + 1], ante)
            pos[h + 2] = pos[h + 1] + ante * (R[h + 2] - R[h + 1]).length
            giro[h + 2] = giro[h + 1].copy()
        salida.append(list(zip(pos, giro)))
    return salida


def ladear(pose, rumbo, cadera, zancada=1.0):
    """rumbo: hacia dónde se va (rad, 0 delante, positivo a la derecha); cadera: cuánto se giran
    las caderas, ya limitado y suavizado. Andando hacia atrás, quien llama recorre la vuelta al
    revés y pasa el rumbo opuesto."""
    R = reposo()
    # En Blender la derecha es -X: girar a la derecha es un giro negativo sobre Z.
    reparto = {0: 1, 9: .75, 10: .5, 11: .28, 12: .28, 20: .28, 13: .28, 14: .28, 15: .28, 21: .28, 22: .28, 23: .28,
               16: .12, 17: 0, 18: 0, 19: 0}
    parte = [reparto.get(i, 1) for i in range(24)]
    pos, giro = [None] * 24, [None] * 24
    for i, (p, q) in enumerate(pose):
        j = PADRE[i]
        pos[i] = p.copy() if j < 0 else pos[j] + Quaternion(Z, -cadera * parte[j]) @ (p - pose[j][0])
        giro[i] = Quaternion(Z, -cadera * parte[i]) @ q
    # Los pies avanzan hacia el rumbo aunque las caderas no lleguen a girar del todo.
    frente_cadera = Quaternion(Z, -cadera) @ Vector((0, -1, 0))
    frente = Quaternion(Z, -rumbo) @ Vector((0, -1, 0))
    tobillos, bajar = {}, 0.0
    for k in (1, 5):
        d = pos[k + 2] - pos[0]
        d.z = 0
        a_lo_largo = d.dot(frente_cadera)
        costado = d - frente_cadera * a_lo_largo
        t = pos[0] + costado + frente * (a_lo_largo * zancada)
        t.z = pos[k + 2].z
        tobillos[k] = t
        largo = ((R[k + 1] - R[k]).length + (R[k + 2] - R[k + 1]).length) * .99
        h = Vector((t.x - pos[k].x, t.y - pos[k].y)).length
        alto = pos[k].z - t.z
        if h * h + alto * alto > largo * largo:
            bajar = max(bajar, alto - math.sqrt(max(0, largo * largo - h * h)))
    for i in range(24):
        pos[i].z -= bajar
    for k in (1, 5):
        polo = pos[k + 1] - pos[k] + frente_cadera * .02
        _pierna(pos, giro, R, k, tobillos[k], polo, giro[k + 2].copy(), giro[k + 3].copy())
    return list(zip(pos, giro))


def aplicar(pose):
    """Coloca el esqueleto en una pose (para verla o renderizarla)."""
    arm = esqueleto()
    W = arm.matrix_world
    R = reposo()
    deseada = {}
    for i, n in enumerate(HUESOS):
        p, q = pose[i]
        D = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-R[i])
        deseada[n] = W.inverted() @ D @ W @ arm.data.bones[n].matrix_local
    for n in HUESOS:
        pb = arm.pose.bones[n]
        base = pb.bone.matrix_local
        if pb.parent:
            base = deseada[pb.parent.name] @ pb.parent.bone.matrix_local.inverted() @ base
        pb.matrix_basis = base.inverted() @ deseada[n]
    bpy.context.view_layer.update()
