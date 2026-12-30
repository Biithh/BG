"""Saca a Nathan y Sophia (Renderpeople, licencia que no permite redistribuirlos) de Fuente/civiles/Civiles.blend.

    blender -b --factory-startup -P Herramientas/exportar_civiles.py

Escribe Fuente/civiles/<nombre>.npz: posiciones en los ejes del juego, UV, triángulos, color de la foto en cada
vértice y cuánto pertenece cada uno a la cabeza, al cuello y a las manos. Lo lee civiles.py.
"""
import math
from pathlib import Path
import bpy
import numpy as np

DATOS = Path(__file__).resolve().parents[1] / 'Fuente/civiles'
bpy.ops.wm.open_mainfile(filepath=str(DATOS / 'Civiles.blend'), load_ui=False)
for nombre in ('Nathan', 'Sophia'):
    raiz = bpy.data.objects[nombre]
    raiz.rotation_euler.z = math.pi
    raiz.location.x = raiz.location.y = 0
    bpy.context.view_layer.update()
    rig = next(o for o in raiz.children if o.type == 'ARMATURE')
    ob = next(o for o in rig.children if o.type == 'MESH')
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    v = np.array([ob.matrix_world @ x.co for x in me.vertices])[:, [0, 2, 1]]
    lazos = np.array([t.loops for t in me.loop_triangles])
    vi = np.array([l.vertex_index for l in me.loops])
    uv = np.array([x.uv for x in me.uv_layers.active.data])
    clave, uno, inv = np.unique(np.c_[vi, np.round(uv, 5)], axis=0, return_index=True, return_inverse=True)
    vert = vi[uno]
    grupos = {g.index: g.name.split(':')[-1] for g in ob.vertex_groups}
    peso = {k: np.zeros(len(v)) for k in ('cabeza', 'cuello', 'mano', 'brazo')}
    for i, x in enumerate(me.vertices):
        for g in x.groups:
            n = grupos.get(g.group, '')
            k = 'cabeza' if n.startswith('Head') else 'cuello' if n == 'Neck' else 'mano' if 'Hand' in n else 'brazo' if 'Arm' in n else None
            if k:
                peso[k][i] += g.weight
    im = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE')
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[..., :3]
    u = uv[uno]
    color = a[np.clip((u[:, 1] * h).astype(int), 0, h - 1), np.clip((u[:, 0] * w).astype(int), 0, w - 1)]
    huesos = {b.name.split(':')[-1]: np.array(rig.matrix_world @ b.head)[[0, 2, 1]] for b in rig.pose.bones}
    np.savez(DATOS / (nombre + '.npz'), v=v[vert], uv=u, t=inv.ravel()[lazos][:, [0, 2, 1]], c=color,
             **{k: p[vert] for k, p in peso.items()}, **{'h_' + k: p for k, p in huesos.items()})
    print('CIVIL', nombre, len(vert), len(lazos), {k: huesos[k].round(3).tolist() for k in huesos if k in ('Neck', 'Head', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightHand', 'Hips')})
