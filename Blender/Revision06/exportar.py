from pathlib import Path
D=Path(__file__).parent
code=(D.parent/'Revision05/conjunto.py').read_text(encoding='utf8')
code=code[:code.index("(out/'colisiones.json')")]
code=code.replace('for y in [-9,9]:enlosado(43,y,22,.22)','enlosado(43,-9,22,.22)\nenlosado(38.5,9,13,.22)').replace('enlosado(48,5.7,.25,6.6)','enlosado(48,4.35,.25,3.90)')
exec(code)
from mathutils.bvhtree import BVHTree
import struct
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
batches={}; verts=[];faces=[];total=0
for ob in list(S.objects):
 if ob.type not in ('MESH','CURVE','FONT'):continue
 e=ob.evaluated_get(dg);m=e.to_mesh()
 if not m or not m.polygons:continue
 k=m.materials[0].name
 m.calc_loop_triangles()
 def read(items,field,count=3,dtype=np.float32):
  ar=np.empty(len(items)*count,dtype);items.foreach_get(field,ar);return ar.reshape(-1,count)
 v=read(m.vertices,'co');mat4=np.array(e.matrix_world,dtype='f');v=v@mat4[:3,:3].T+mat4[:3,3]
 indices=read(m.loops,'vertex_index',1,np.int32).ravel()
 n=read(m.corner_normals,'vector')@mat4[:3,:3].T;n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
 uv=read(m.uv_layers.active.data,'uv',2) if m.uv_layers.active else np.zeros((len(indices),2),'f')
 t=read(m.loop_triangles,'loops',3,np.int32)
 if k not in ['Neon','Frio','Rejilla'] and max(ob.dimensions)>.055:
  verts.append(v);faces.append(indices[t]+total);total+=len(v)
 data=np.column_stack([v[indices][:,[0,2,1]],n[:,[0,2,1]],uv])
 batches.setdefault(k,[]).append((data,t[:,[0,2,1]]))
 e.to_mesh_clear()
print('BVH',total,flush=True)
tree=BVHTree.FromPolygons(np.vstack(verts).tolist(),np.vstack(faces).tolist(),all_triangles=True)
path=root/'Blender'/'Interior06.bin'
with path.open('wb') as file:
 def emit(x,fmt='f'):file.write(np.ascontiguousarray(x,dtype=fmt).tobytes())
 emit([len(batches)],'i')
 for k,items in batches.items():
  bs=M[k].node_tree.nodes.get('Principled BSDF')
  b=k.encode();file.write(bytes([len(b)])+b)
  emit(list(bs.inputs[0].default_value)[:3]+[bs.inputs['Roughness'].default_value,bs.inputs['Metallic'].default_value])
  start=0;idx=[]
  for ar,t in items:idx.append(t+start);start+=len(ar)
  ar=np.vstack([q[0] for q in items]);idx=np.vstack(idx)
  emit([len(ar),idx.size],'i');emit(ar);emit(idx,'i')
 emit([len(solids)],'i');emit(solids)
 lamps=[o for o in S.objects if o.type=='LIGHT']
 N=192
 emit([len(lamps),N],'i')
 emit([[l.location.x,l.location.z,l.location.y,l.data.energy*(-1 if l.data.color.b>.9 else 1)] for l in lamps])
 # Proyección parabólica del hemisferio inferior de cada luminaria
 rays=[]
 for j in range(N):
  for i in range(N):
   u=(i+.5)*2/N-1;v=(j+.5)*2/N-1;r=u*u+v*v
   if r<1:rays.append((j,i,Vector((2*u,2*v,r-1)).normalized()))
 for l in lamps:
  A=np.full((N,N),10,'f')
  p=l.location
  for j,i,d in rays:
   dist=tree.ray_cast(p,d,10)[3]
   if dist is not None:A[j,i]=dist
  emit(A)
print('Exportado',len(lamps),path.stat().st_size,flush=True)


bpy.ops.wm.open_mainfile(filepath=str(D/'Palacio.blend'),load_ui=False)
S=bpy.context.scene
M=bpy.data.materials
solids=[]
from mathutils.bvhtree import BVHTree
import struct
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
batches={}; verts=[];faces=[];total=0
for ob in list(S.objects):
 if ob.type not in ('MESH','CURVE','FONT'):continue
 e=ob.evaluated_get(dg);m=e.to_mesh()
 if not m or not m.polygons:continue
 k=m.materials[0].name
 if abs(ob.location.y-67)<.01 and abs(ob.location.z-5.67)<.001:ob.location.z-=.02
 zone=0 if ob.location.y<39.05 else (1 if ob.location.y<67 else 2)
 if k in ['Vino','Dibujo','Tulipa','Nogal','Cru','Bosque','Salida'] and ob.location.y<67.1:zone=1
 m.calc_loop_triangles()
 def read(items,field,count=3,dtype=np.float32):
  ar=np.empty(len(items)*count,dtype);items.foreach_get(field,ar);return ar.reshape(-1,count)
 v=read(m.vertices,'co');mat4=np.array(e.matrix_world,dtype='f');v=v@mat4[:3,:3].T+mat4[:3,3]
 if abs(ob.location.y-67)<.01 and abs(ob.location.z-5.65)<.001:v[:,2]-=.02
 indices=read(m.loops,'vertex_index',1,np.int32).ravel()
 n=read(m.corner_normals,'vector')@mat4[:3,:3].T;n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
 uv=read(m.uv_layers.active.data,'uv',2) if m.uv_layers.active else np.zeros((len(indices),2),'f')
 t=read(m.loop_triangles,'loops',3,np.int32)
 if k not in ['Neon','Frio','Rejilla'] and max(ob.dimensions)>.055:
  verts.append(v);faces.append(indices[t]+total);total+=len(v)
 data=np.column_stack([v[indices][:,[0,2,1]],n[:,[0,2,1]],uv])
 batches.setdefault((zone,k),[]).append((data,t[:,[0,2,1]]))
 e.to_mesh_clear()
print('BVH',total,flush=True)

path=root/'Blender'/'Anexo06.bin'
with path.open('wb') as file:
 def emit(x,fmt='f'):file.write(np.ascontiguousarray(x,dtype=fmt).tobytes())
 emit([len(batches)],'i')
 for (zone,k),items in batches.items():
  bs=M[k].node_tree.nodes.get('Principled BSDF')
  b=(str(zone)+k).encode();file.write(bytes([len(b)])+b)
  emit(list(bs.inputs[0].default_value)[:3]+[bs.inputs['Roughness'].default_value,bs.inputs['Metallic'].default_value])
  start=0;idx=[]
  for ar,t in items:idx.append(t+start);start+=len(ar)
  ar=np.vstack([q[0] for q in items]);idx=np.vstack(idx)
  emit([len(ar),idx.size],'i');emit(ar);emit(idx,'i')
 emit([len(solids)],'i');emit(solids)
