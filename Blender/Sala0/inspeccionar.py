import bpy, glob, os
from mathutils import Vector
base=os.path.join(os.path.dirname(bpy.data.filepath) if bpy.data.filepath else os.getcwd(),"Fuentes","mod")
import sys
sel=sys.argv[sys.argv.index("--")+1:]
for g in [os.path.join(os.getcwd(),"Fuentes","mod",n,n+"_2k.gltf") for n in sel]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=g)
    print("==",os.path.basename(g))
    for o in bpy.data.objects:
        if o.type!='MESH':continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        mn=Vector((min(v.x for v in bb),min(v.y for v in bb),min(v.z for v in bb)));mx=Vector((max(v.x for v in bb),max(v.y for v in bb),max(v.z for v in bb)))
        print("  %-40s size %.2f %.2f %.2f  min %.2f %.2f %.2f"%(o.name[:40],*(mx-mn),*mn))
