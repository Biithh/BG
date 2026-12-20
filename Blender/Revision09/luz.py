import bpy,numpy as np,struct,math
from pathlib import Path
D=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(D/'Salas.blend'),load_ui=False)
S=bpy.context.scene
cfg=bpy.context.preferences.addons['cycles'].preferences
cfg.compute_device_type='OPTIX';cfg.get_devices()
for gpu in cfg.devices:gpu.use=gpu.type=='OPTIX'
S.cycles.device='GPU';S.cycles.samples=112;S.cycles.use_denoising=False;S.cycles.max_bounces=3;S.cycles.diffuse_bounces=2;S.cycles.sample_clamp_indirect=2
S.render.use_persistent_data=False
# Tapas planas sobre el metal torneado y el visor
for ob in S.objects:
 if ob.type=='MESH' and ob.data.materials[0].name in ('Satin','Canto','Patina','Obsidiana'):
  for f in ob.data.polygons:
   if len(f.vertices)>=16:f.use_smooth=False
 if ob.type=='CURVE' and ob.data.materials[0].name in ['Oro','Oxford']:ob.data.bevel_resolution=7
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Salas.blend'))
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
M=bpy.data.materials
batches={}; patches=[]
def read(items,field,count=3,dtype=np.float32):
 ar=np.empty(len(items)*count,dtype);items.foreach_get(field,ar);return ar.reshape(-1,count)
for ob in list(S.objects):
 if ob.type not in ['MESH','CURVE','FONT']:continue
 e=ob.evaluated_get(dg);m=e.to_mesh()
 if not m or not m.polygons:continue
 k=m.materials[0].name
 m.calc_loop_triangles()
 v=read(m.vertices,'co');mat4=np.array(e.matrix_world,dtype='f');v=v@mat4[:3,:3].T+mat4[:3,3]
 indices=read(m.loops,'vertex_index',1,np.int32).ravel()
 n=read(m.corner_normals,'vector')@mat4[:3,:3].T;n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
 t=read(m.loop_triangles,'loops',3,np.int32)
 x,y,z=v.mean(0)
 zone=3 if x>65.12 or k in ['Teal','Bone','Rug','Ash','Iron','Chrome','Red','Amber','Ice','Pin','Blue','Stripe','Piel','Esfera','Jaspe','Onix'] else 2 if y>=66.99 else 1 if y>39.04 else 0
 if k=='Terciopelo':zone=2
 if k=='Nogal' and y<67.1:zone=1
 if k=='Muro':zone=2
 ar=np.column_stack([v[indices][:,[0,2,1]],n[:,[0,2,1]],np.full((len(n),2),-1,'f')])
 if k not in ['Agua','Cielo','Guia','Pantalla','Tulipa','Luz','Amber','Ice','Lector','Salida'] and ob.type=='MESH':
  for j in np.flatnonzero(read(m.polygons,'area',1).ravel()>.013):
   pol=m.polygons[int(j)]
   if pol.loop_total!=4:continue
   a=pol.loop_start;pts=v[indices[a:a+4]];normal=np.array(pol.normal)@mat4[:3,:3].T
   if normal[2]<-.9 and pts[:,2].max()<.01:continue
   if normal[2]>.9 and pts[:,2].min()>4.29:continue
   axes=np.argsort(np.abs(normal))[:2]
   uv=pts[:,axes];uv=uv-uv.min(0);w,h=uv.max(0)
   if min(w,h)<.007:continue
   if w<h:w,h=h,w;uv=uv[:,::-1]
   if w*h>pol.area*3:continue
   patches.append((float(h),float(w),uv.copy(),pts+normal*.002,ar[a:a+4,6:]))
 batches.setdefault(str(zone)+k,[]).append((ar,t[:,[0,2,1]]))
 e.to_mesh_clear()
N=4096
patches.sort(key=lambda t:-t[0])
def pack(scale):
 x=0;y=0;high=0
 for h,w,uv,p,trg in patches:
  W=math.ceil(w*scale)+8;H=math.ceil(h*scale)+8
  if x+W>N:x=0;y+=high;high=0
  if y+H>N:return False
  trg[:]=(uv*scale+[x+4,y+4])/N
  x+=W;high=max(high,H)
 return True
scale=52
while not pack(scale):
 scale-=2
 if scale<8:raise ValueError('Atlas')
print('ATLAS',len(patches),scale,len(batches),flush=True)
with (D/'Salas.bin').open('wb') as file:
 def emit(x,fmt='f'):file.write(np.ascontiguousarray(x,dtype=fmt).tobytes())
 emit([len(batches)],'i')
 for k,items in batches.items():
  bs=M[k[1:]].node_tree.nodes.get('Principled BSDF')
  b=k.encode();file.write(bytes([len(b)])+b)
  emit(list(bs.inputs[0].default_value)[:3]+[bs.inputs['Roughness'].default_value,bs.inputs['Metallic'].default_value])
  start=0;idx=[]
  for ar,t in items:idx.append(t+start);start+=len(ar)
  ar=np.vstack([q[0] for q in items]);idx=np.vstack(idx)
  ar[:,3:6]=np.round(ar[:,3:6],4)
  _,ix,inv=np.unique(ar.view('V32').ravel(),return_index=True,return_inverse=True)
  ar=ar[ix];idx=inv.reshape(-1)[idx]
  emit([len(ar),idx.size],'i');emit(ar);emit(idx,'i')
print('EXPORTADO',flush=True)
batches.clear()
# Una copia de las caras receptoras, invisible a todos los rayos secundarios
ma=bpy.data.materials.new('Irradiancia');ma.use_nodes=True
ma.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=1
tex=ma.node_tree.nodes.new('ShaderNodeTexImage')
img=bpy.data.images.new('Luz',width=N,height=N,float_buffer=True,alpha=False)
img.colorspace_settings.name='Non-Color';tex.image=img;ma.node_tree.nodes.active=tex
me=bpy.data.meshes.new('Receptores')
me.from_pydata(np.vstack([t[3] for t in patches]).tolist(),[],np.arange(4*len(patches)).reshape(-1,4).tolist());me.update()
me.materials.append(ma)
uv=me.uv_layers.new();uv.data.foreach_set('uv',np.vstack([t[4] for t in patches]).astype('f').ravel())
proxy=bpy.data.objects.new('Receptores',me);S.collection.objects.link(proxy)
proxy.visible_shadow=False;proxy.visible_glossy=False;proxy.visible_diffuse=False;proxy.visible_transmission=False
bpy.ops.object.select_all(action='DESELECT')
proxy.select_set(True);bpy.context.view_layer.objects.active=proxy
S.render.bake.margin=3
print('CALCULANDO',flush=True)
bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='IMAGE_TEXTURES',margin=3,margin_type='EXTEND',use_clear=True)
pixels=np.empty(N*N*4,'f');img.pixels.foreach_get(pixels);pixels=pixels.reshape(N,N,4)[:,:,:3]
print('LUMINANCIA',np.percentile(pixels[::6,::6],[25,50,80,95,99,100]),flush=True)
# Suavizar las muestras manteniendo las islas separadas
for axis in [0,1,0,1]:
 pixels=.375*pixels+.25*(np.roll(pixels,1,axis)+np.roll(pixels,-1,axis))+.0625*(np.roll(pixels,2,axis)+np.roll(pixels,-2,axis))
np.rint(np.sqrt(np.clip(pixels,0,4))*127.5).astype('uint8').tofile(D/'Luz128.bin')

