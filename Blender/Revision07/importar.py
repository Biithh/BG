import bpy, pathlib, numpy as np
from collections import Counter
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(pathlib.Path.home()/'Downloads/oldest_view_mall_fully_textured.glb'))
obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
v=np.array([o.matrix_world@__import__('mathutils').Vector(p) for o in obs for p in o.bound_box])
print('DATOS',len(obs),v.min(0),v.max(0),len(bpy.data.materials),len(bpy.data.images))
print('NOMBRES',[o.name for o in obs[:12]],[m.name for m in list(bpy.data.materials)[:10]])
print('GRANDES',[(o.name,tuple(round(x,1) for x in o.dimensions)) for o in sorted(obs,key=lambda o:-len(o.data.polygons))[:10]])
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(pathlib.Path.cwd()/'Valley.blend'))
