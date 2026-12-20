import bpy,struct,math
from pathlib import Path
out=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(out/'Civiles.blend'),load_ui=False)
for name in ['Nathan','Sophia']:
 root=bpy.data.objects[name]
 root.rotation_euler.z=math.pi;root.location.x=root.location.y=0
 bpy.context.view_layer.update()
 rig=next(o for o in root.children if o.type=='ARMATURE')
 ob=next(o for o in rig.children if o.type=='MESH')
 mesh=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
 mesh.calc_loop_triangles()
 W=ob.matrix_world
 img=next(n.image for n in mesh.materials[0].node_tree.nodes if n.type=='TEX_IMAGE')
 img.filepath_raw=str(out.parents[1]/'Assets'/(name+'.png'));img.file_format='PNG';img.save()
 bones=list(rig.pose.bones)
 names=[b.name for b in bones]
 with open(out/(name+'.bin'),'wb') as f:
  def write(fmt,*args):f.write(struct.pack('<'+fmt,*args))
  def vec(p):write('3f',p.x,p.z,p.y)
  write('i',len(bones))
  for b in bones:
   key=b.name[4:].encode();write('B',len(key));f.write(key)
   write('i',names.index(b.parent.name) if b.parent else -1)
   vec(rig.matrix_world@b.head)
  write('ii',len(mesh.loops),3*len(mesh.loop_triangles))
  for i,l in enumerate(mesh.loops):
   v=mesh.vertices[l.vertex_index]
   vec(W@v.co);vec((W.to_3x3()@v.normal).normalized());write('2f',*mesh.uv_layers.active.data[i].uv)
   weights=sorted([(g.weight,names.index(ob.vertex_groups[g.group].name)) for g in v.groups if ob.vertex_groups[g.group].name in names],reverse=True)[:4]
   tot=sum(w for w,k in weights)
   if not tot:weights=[(1,0)];tot=1
   for w,k in (weights+[(0,0)]*4)[:4]:write('if',k,w/tot)
  for t in mesh.loop_triangles:
   a,b,c=t.loops;write('iii',a,c,b)
  print(name,len(mesh.loops),names[-18:])
