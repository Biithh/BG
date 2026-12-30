"""Pasa la Sala 0 (FBX del proyecto de Unity) a glb con los ejes que espera el conversor.

    blender -b --factory-startup --python-exit-code 1 -P Herramientas/sala0.py

El FBX lleva los vértices en su sitio del mapa. Se gira -90º en Z para que, tras exportar a glTF e
importar en Unreal, cada punto quede donde quedan los del mapa. La mesa y el tablero van aparte.
"""
import math
from pathlib import Path
import bpy
from mathutils import Matrix

RAIZ = Path(__file__).resolve().parents[1]
ORIGEN = RAIZ.parent / 'BG' / 'Assets' / 'Sala0' / 'Sala0.fbx'

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(ORIGEN))
mallas = [o for o in bpy.data.objects if o.type == 'MESH']
for o in mallas:
    mundo = o.matrix_world.copy()
    o.parent = None
    o.data = o.data.copy()
    o.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'Z') @ mundo)
    o.matrix_world = Matrix.Identity(4)
for o in list(bpy.data.objects):
    if o.type != 'MESH':
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=str(RAIZ / 'Fuente' / 'sala0.glb'), export_format='GLB', export_apply=False)

pts = [v.co for o in mallas for v in o.data.vertices]
print('SALA0', len(mallas), 'objetos; caja',
      [round(min(p[i] for p in pts), 2) for i in range(3)], [round(max(p[i] for p in pts), 2) for i in range(3)])
print('MATERIALES', sorted({s.material.name for o in mallas for s in o.material_slots if s.material}))
print('IMAGENES', sorted(i.name for i in bpy.data.images))
