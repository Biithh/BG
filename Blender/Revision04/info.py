import bpy
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(__file__).parent/'Civiles.blend'),load_ui=False)
for o in bpy.data.objects:
 if o.type=='ARMATURE':
  print(o.name,o.parent,[b.name for b in o.pose.bones][:32])
 if o.type=='MESH' and o.vertex_groups:
  print(o.name,len(o.data.vertices),o.parent,list(o.data.materials),len(o.data.uv_layers))
  for m in o.data.materials:
   print([(n.type,n.image.name if n.type=='TEX_IMAGE' and n.image else '') for n in m.node_tree.nodes] if m.use_nodes else m.diffuse_color)
print([(i.name,list(i.size)) for i in bpy.data.images])
