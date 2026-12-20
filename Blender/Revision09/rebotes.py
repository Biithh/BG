import bpy,numpy as np,struct,math
from pathlib import Path
D=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(D/'Salas.blend'),load_ui=False)
S=bpy.context.scene
cfg=bpy.context.preferences.addons['cycles'].preferences
cfg.compute_device_type='OPTIX';cfg.get_devices()
for gpu in cfg.devices:gpu.use=gpu.type=='OPTIX'
S.cycles.device='GPU';S.cycles.samples=36;S.cycles.use_denoising=False;S.cycles.max_bounces=3;S.cycles.diffuse_bounces=2;S.cycles.sample_clamp_indirect=2
S.render.use_persistent_data=False;S.cycles.use_auto_tile=False

def I():return struct.unpack('<i',f.read(4))[0]
vs=[];ns=[];fs=[];sz=0
with (D/'Salas.bin').open('rb') as f:
 for j in range(I()):
  k=f.read(f.read(1)[0]).decode();f.read(20);n=I();m=I();ar=np.fromfile(f,'f',n*8).reshape(-1,8)
  idx=np.fromfile(f,'i',m).reshape(-1,3)
  vs.append(ar[:,[0,2,1]]);ns.append(ar[:,[3,5,4]]);fs.append(idx[:,[0,2,1]]+sz);sz+=n
v=np.vstack(vs);normal=np.vstack(ns);tri=np.vstack(fs)
del vs,ns,fs
me=bpy.data.meshes.new('Muestra')
me.vertices.add(len(v));me.vertices.foreach_set('co',(v+.0024*normal).ravel())
me.loops.add(tri.size);me.loops.foreach_set('vertex_index',tri.ravel())
me.polygons.add(len(tri));me.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype='i'));me.update(calc_edges=True)
me.polygons.foreach_set('use_smooth',np.ones(len(tri),dtype=bool))
me.normals_split_custom_set_from_vertices(normal.tolist())
ma=bpy.data.materials.new('Receptor');ma.use_nodes=True;me.materials.append(ma)
me.uv_layers.new()
S.render.bake.target='VERTEX_COLORS'
co=me.color_attributes.new(name='Rebote',type='FLOAT_COLOR',domain='POINT');me.color_attributes.active_color_index=0
proxy=bpy.data.objects.new('Receptores',me);S.collection.objects.link(proxy)
proxy.visible_shadow=False;proxy.visible_glossy=False;proxy.visible_diffuse=False;proxy.visible_transmission=False
bpy.ops.object.select_all(action='DESELECT')
proxy.select_set(True);bpy.context.view_layer.objects.active=proxy
print('CALCULANDO',sz,flush=True)
bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='VERTEX_COLORS',use_clear=True)
p=np.empty(sz*4,'f');co.data.foreach_get('color',p);p=np.clip(p.reshape(-1,4)[:,:3],0,4)
print('VALORES',np.percentile(p,[5,50,80,95,100]),flush=True)
# Filtrar sólo entre puntos cercanos con normales similares
a,b=tri.ravel(),tri[:,[1,2,0]].ravel()
sel=(np.linalg.norm(v[a]-v[b],axis=1)<.215)&(np.sum(normal[a]*normal[b],axis=1)>.72)
a=a[sel];b=b[sel];w=np.bincount(a,minlength=sz)+2
for j in range(2):
 for c in range(3):p[:,c]=(p[:,c]*2+np.bincount(a,p[b,c],minlength=sz))/w
np.rint(np.sqrt(p)*127.5).astype('uint8').tofile(D/'Vertices.bin')
del v,normal,tri,p,sel,a,b,w
import numpy as np,struct
from pathlib import Path
D=Path(__file__).parent
def I():return struct.unpack('<i',f.read(4))[0]
with (D/'Salas.bin').open('rb') as f,(D/'Vertices.bin').open('rb') as colors,(D/'Suave.bin').open('wb') as out:
 for j in range(I()):
  k=f.read(f.read(1)[0]).decode();f.read(20);n=I();m=I();ar=np.fromfile(f,'f',n*8).reshape(-1,8)
  idx=np.fromfile(f,'i',m).reshape(-1,3)
  p=np.fromfile(colors,'uint8',3*n).reshape(n,3)
  if k[1:] in ['Butaca','Merlot','Red','Piel','Vino','Oxford','Esfera','Onix','Jaspe','Teal','Pin','Terciopelo','Negro','Cine','Satin','Canto','Patina','Obsidiana','Laca']:
   # Unificar las costuras de luz de un mismo perfil
   _,ix,inv=np.unique(np.ascontiguousarray(ar[:,:6]).view('V24').ravel(),return_index=True,return_inverse=True)
   inv=inv.ravel();cnt=np.bincount(inv)
   y=np.stack([np.bincount(inv,p[:,c])/cnt for c in range(3)],axis=1)
   t=inv[idx]
   a=t.ravel();b=t[:,[1,2,0]].ravel()
   v=ar[ix,:3];nr=ar[ix,3:6]
   sel=(np.linalg.norm(v[a]-v[b],axis=1)<.7)&(np.sum(nr[a]*nr[b],axis=1)>.55)
   a=a[sel];b=b[sel];w=np.bincount(a,minlength=len(y))+3
   for step in range(4):
    for c in range(3):y[:,c]=(y[:,c]*3+np.bincount(a,y[b,c],minlength=len(y)))/w
   p=np.rint(y[inv]).astype('uint8')
  p.tofile(out)
