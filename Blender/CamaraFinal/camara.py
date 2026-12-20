import bpy,math,numpy as np
from math import sin,cos,pi
from mathutils import Vector
from pathlib import Path
out=Path(__file__).parent
root=out.parents[1]
res=root/'Assets/Resources'
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
M={}
def mat(k,h,rough=.52,metal=0,emit=0):
 m=bpy.data.materials.new(k);M[k]=m;m.use_nodes=True
 n=m.node_tree.nodes;link=m.node_tree.links.new
 bs=n.get('Principled BSDF');rgb=[(v/255)**2.2 for v in bytes.fromhex(h)]+[1]
 bs.inputs['Base Color'].default_value=rgb;bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 if emit:
  bs.inputs['Emission Color'].default_value=rgb;bs.inputs['Emission Strength'].default_value=emit
  m.cycles.emission_sampling='NONE'
 if (res/'Textures'/(k+'.png')).exists() or k in ['Roble','Terrazo','Baquelita','Yeso']:
  coord=n.new('ShaderNodeTexCoord');mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY'
  mapping.inputs[1].default_value=(.85,13,16) if k=='Roble' else (1,1,1)
  link(coord.outputs['Object'],mapping.inputs[0])
  noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value={'Roble':5,'Terrazo':95,'Baquelita':260}.get(k,55)
  link(mapping.outputs[0],noise.inputs[0])
  if (res/'Textures'/(k+'.png')).exists():
   tex=n.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(res/'Textures'/(k+'.png')));link(tex.outputs[0],bs.inputs[0])
  else:
   ramp=n.new('ShaderNodeValToRGB');a,b=ramp.color_ramp.elements;a.position=.35;b.position=.67
   a.color=[v*(.8 if k=="Yeso" else .32) for v in rgb[:3]]+[1];b.color=rgb
   link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs[0])
  bump=n.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.002;bump.inputs['Strength'].default_value=.25
  link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
 return m
for k,h in dict(Papel='ffffff',Techo='ffffff',Moqueta='ffffff',Goma='ffffff',Verde='43605a',Marfil='f6e8cc',Tinta='191915',Zocalo='553824',Remate='94784c',Balda='aaa99a',Caja='ac926a',Rejilla='b5b194',Yeso='efe1b9',Apagada='827f70',Rojo='942918').items():mat(k,h,.88 if k in ['Papel','Techo','Moqueta'] else .5)
mat('Metal','54544d',.29,.75);mat('Cromo','bdbcb0',.24,.84);mat('Roble','ae6538',.36);mat('Terrazo','a69c88',.27);mat('Baquelita','442521',.29)
mat('Neon','ffebba',.4,0,7);mat('Frio','ceefff',.4,0,8)
for key,col in [('Azulejo','c2d6c9'),('Cenefa','275958'),('Baldosa','81948e'),('Esmalte','457570'),('EsmalteClaro','759691')]:mat(key,col,.32)
def obj(k,mesh,r=0):
 o=bpy.data.objects.new(k,mesh);S.collection.objects.link(o);mesh.materials.append(M[k])
 if r:
  mod=o.modifiers.new('Canto','BEVEL');mod.width=r;mod.segments=3;mod.harden_normals=True
  o.modifiers.new('Normales','WEIGHTED_NORMAL')
 return o
def cube(k,x,y,z,w,d,h,r=.004):
 pts=[(i*w/2,j*d/2,l*h/2) for i in [-1,1] for j in [-1,1] for l in [-1,1]]
 if k=='Roble' and abs(w-.394)<.0001:pts=[(i,j,l-math.copysign(1,x)*i*2.7/7) for i,j,l in pts]
 m=bpy.data.meshes.new(k);m.from_pydata(pts,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);m.update()
 uv=m.uv_layers.new()
 for f in m.polygons:
  a,b=[i for i in range(3) if abs(f.normal[i])<.7][:2]
  for j in f.loop_indices:
   p=m.vertices[m.loops[j].vertex_index].co+Vector((x,y,z));uv.data[j].uv=(p[a]/2.4,p[b]/2.4)
 o=obj(k,m,min(r,min(w,d,h)*.47));o.location=(x,y,z);return o
def rod(k,a,b,r):
 p,q=Vector(a),Vector(b)
 n=96 if r>.069 else 32
 pts=[(r*cos(t*2*pi/n),r*sin(t*2*pi/n),h*(q-p).length/2) for h in [-1,1] for t in range(n)]
 m=bpy.data.meshes.new(k);m.from_pydata(pts,[],[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))]);m.update()
 o=obj(k,m);o.location=(p+q)/2;o.rotation_euler=(q-p).to_track_quat('Z','Y').to_euler()
 for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
 m=o.modifiers.new('Borde','BEVEL');m.width=min(.003,r*.18);m.segments=3
 return o
def pipe(k,pts,r):
 c=bpy.data.curves.new(k,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=4;c.use_fill_caps=True
 s=c.splines.new('POLY');s.points.add(len(pts)-1)
 for p,v in zip(s.points,pts):p.co=(*v,1)
 return obj(k,c)
def text(t,x,y,z,size,k='Tinta'):
 c=bpy.data.curves.new(t,'FONT');c.body=t;c.align_x='CENTER';c.align_y='CENTER';c.size=size;c.extrude=.00035
 o=obj(k,c);o.location=(x,y,z);o.rotation_euler.x=pi/2

def finish(k,h,r,met,scale=3,wear=.12):
 m=mat(k,h,r,met);nt=m.node_tree;link=nt.links.new
 bs=nt.nodes.get('Principled BSDF');base=list(bs.inputs[0].default_value)
 def node(t):return nt.nodes.new('ShaderNode'+t)
 coord=node('TexCoord')
 def noise(f):
  a=node('TexNoise');a.inputs['Scale'].default_value=f;a.inputs['Detail'].default_value=5
  link(coord.outputs['Object'],a.inputs[0]);return a.outputs[0]
 n=noise(scale)
 ramp=node('ValToRGB');a,b=ramp.color_ramp.elements;a.position=.28;b.position=.7
 a.color=[v*.55 for v in base[:3]]+[1];b.color=base;link(n,ramp.inputs[0])
 edge=node('NewGeometry');mix=node('MixRGB');mix.inputs[2].default_value=(.32,.31,.26,1)
 link(ramp.outputs[0],mix.inputs[1]);thresh=node('Math');thresh.operation='GREATER_THAN';thresh.inputs[1].default_value=.57
 link(edge.outputs['Pointiness'],thresh.inputs[0]);link(thresh.outputs[0],mix.inputs[0]);link(mix.outputs[0],bs.inputs[0])
 rng=node('MapRange');rng.inputs['To Min'].default_value=max(.08,r-wear);rng.inputs['To Max'].default_value=r+wear
 link(noise(13),rng.inputs[0]);link(rng.outputs[0],bs.inputs['Roughness'])
 bump=node('Bump');bump.inputs['Distance'].default_value=.0007;bump.inputs['Strength'].default_value=wear
 link(noise(182),bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
finish('Esmalte','9eaeb0',.38,.46)
finish('Pizarra','495458',.37,.63)
finish('Perfil','20282b',.36,.71)
finish('Níquel','acada5',.26,.91)
finish('Solera','767675',.32,.12,1.8,.29)
finish('Azufre','e6aa33',.52,.23)
finish('Cobre','a35b36',.35,.67)
mat('LED','74cfff',.3,0,9);mat('Ámbar','ff7c15',.3,0,8);mat('Fósforo','86ffc2',.3,0,3)
mat('Vidrio','133833',.18,.36);mat('Sello','101213',.63);mat('Etiqueta','d8d0b6',.55)
def area(p,q,w,h,col,power):
 a=bpy.data.lights.new('Luminaria','AREA');a.shape='RECTANGLE';a.size=w;a.size_y=h;a.energy=power;a.color=col
 o=bpy.data.objects.new('Luminaria',a);S.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def perno(x,y,z,r=.019):
 rod('Perfil',(x,y+.003,z),(x,y-.005,z),r*1.35)
 rod('Níquel',(x,y-.005,z),(x,y-.015,z),r)
 cube('Sello',x,y-.0155,z,1.33*r,.0015,.004,.0003).rotation_euler.y=sin(x*15+z)*1.8
def placa(k,x,y,z,w,h):
 cube(k,x,y+.033,z,w,.066,h,.014)
 for u in [-1,1]:
  for v in [-1,1]:perno(x+u*(w/2-.055),y,z+v*(h/2-.055),.013)
for j in range(7):
 for i in range(-3,4):
  cube('Solera',i*1.46,-.69-j*1.38,-.08,1.457,1.377,.16,.005)
cube('Solera',0,.1,-.08,2.4,.2,.16)
cube('Perfil',0,-4,4.89,10,9.5,.18)
cube('Perfil',0,-8.6,2.4,10,.2,4.8)
cube('Perfil',0,-.045,3.8,10,.24,2.18)
for s in [-1,1]:
 cube('Pizarra',s*4.8,-4.25,2.4,.2,8.5,4.9)
 cube('Sello',s*3.05,.05,1.4,3.7,.26,2.8)
 cube('Azufre',s*1.58,-4,.002,.058,6.9,.003)
 fijo=set(S.objects)
 for j in range(5):
  x=s*(1.68+j*.684)
  for z,h in [(1.42,2.73),(3.85,1.98)]:
   placa('Esmalte' if j%3!=1 else 'Pizarra',x,-.44,z,.675,h)
  for z in [.41,1.4,2.42]:
   cube('Perfil',x,-.452,z,.087,.038,.129)
   perno(x,-.475,z)
 for x,w in [(1.24,.13),(1.39,.12),(2.81,.12)]:
  cube('Perfil',s*x,-.5,1.42,w,.28,2.84,.022)
  cube('Níquel',s*x,-.647,1.42,w*.34,.02,2.78)
 cube('Pizarra',s*1.61,-.58,1.43,.284,.28,2.86,.024)
 for j in range(15):
  z=.32+j*.158
  cube('Sello',s*1.61,-.725,z,.169,.026,.097,.012)
  cube('Ámbar' if j<3 else 'Vidrio',s*1.61,-.742,z,.12,.012,.055)
 for j in range(5):
  x=s*(.39+j*.82);z=4.26-.16*(j%2)
  rod('Pizarra',(x,-8.6,z),(x,-.65,z),.135)
  for y in [-.98,-1.06,-3,-5,-7]:
   rod('Níquel',(x,y-.034,z),(x,y+.034,z),.168)
  pipe('Pizarra',[(x,-.65+.37*sin(t),z-.37+.37*cos(t)) for t in np.linspace(0,pi/2,36)]+[(x,-.28,3.51)],.135)
 for j in range(4):
  y=-1.52-1.92*j
  cube('Perfil',s*3.24,y,3.74,.34,1.62,.11)
  for d in [-.074,.074]:rod('LED',(s*3.24+d,y-.75,3.677),(s*3.24+d,y+.75,3.677),.023)
  area((s*3.24,y,3.62),(s*2,y,0),.32,1.5,(.19,.55,1),57)
 for j in range(7):
  x=s*(1.94+j*.078)
  pipe('Cobre' if j==3 else 'Perfil',[(x,-.52,2.81),(x,-.52,1.22)]+[(x+s*.105*(1-cos(t)),-.52,1.22-.48*t/pi) for t in np.linspace(0,pi,36)]+[(x+s*.21,-.52,.16)],.027)
 for z in [.61,1.63,2.47]:cube('Níquel',s*2.36,-.558,z,.99,.038,.051)
 for j in range(3):
  rod('Pizarra',(s*4.49,-8,.42+j*.32),(s*4.49,-.48,.42+j*.32),.117)
 for elemento in set(S.objects)-fijo:elemento.location.y-=.151
 # Hojas independientes
 prev=set(S.objects)
 cube('Sello',s*.604,-.214,1.375,1.208,.19,2.75,.026)
 for j in range(3):placa('Esmalte',s*.61,-.369,.46+.914*j,1.18,.904)
 cube('Perfil',s*.057,-.39,1.375,.082,.084,2.75,.011)
 for z in [.43,2.31]:
  cube('Pizarra',s*.91,-.399,z,.56,.091,.114,.021)
  rod('Níquel',(s*.69,-.447,z),(s*1.17,-.447,z),.025)
 for r,y,k in [(.273,-.389,'Perfil'),(.24,-.419,'Níquel'),(.207,-.443,'Pizarra'),(.102,-.461,'Perfil')]:
  rod(k,(s*.59,y+.042,1.36),(s*.59,y,1.36),r)
 for j in range(10):perno(s*.59+.225*cos(j*pi/5),-.42,1.36+.225*sin(j*pi/5),.011)
 text('A' if s<0 else 'B',s*.595,-.378,1.97,.145,'Sello')
 for j in range(11):cube('Azufre',s*(.215+.078*j),-.375,.23,.041,.005,.089).rotation_euler.y=.49*s
 parts=set(S.objects)-prev
 parent=bpy.data.objects.new('Hoja izquierda' if s<0 else 'Hoja derecha',None);S.collection.objects.link(parent)
 for ob in parts:ob.parent=parent
 for f,dx in [(1,0),(16,0),(84,s*1.31)]:
  parent.location.x=dx;parent.keyframe_insert(data_path='location',frame=f)
 for j in range(10):cube('Azufre',s*(.09+j*.14),-.94,.005,.072,.317,.008).rotation_euler.z=.53*s
 for j in range(3):cube('Níquel',s*.65,-.59+j*.066,.01,1.29,.032,.019)
cube('Perfil',0,-.59,3.26,5.68,.7,.9,.047)
for j in range(23):cube('Pizarra',0,-.952,2.875+j*.034,5.4,.083,.016)
placa('Perfil',0,-1.04,3.26,2.09,.46)
text('U M B R A L    /    0 3',0,-1.045,3.26,.176,'Etiqueta')
cube('LED',0,-.82,2.791,2.35,.068,.026)
area((0,-.87,2.74),(0,-.38,1.2),2.1,.08,(.31,.69,1),29)
area((0,-5,2.6),(0,0,1.6),4,2,(.33,.58,1),45)

# Geometría efectiva de la cámara, sin el decorado de fondo
S.frame_set(1)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
batches=[[],[],[]]
for original in list(S.objects):
 if original.type not in ['MESH','CURVE','FONT']:continue
 e=original.evaluated_get(dg);m=e.to_mesh()
 if not m or not m.polygons:continue
 k=m.materials[0].name.split('.')[0]
 m.calc_loop_triangles()
 def read(items,field,count=3,dtype=np.float32):
  ar=np.empty(len(items)*count,dtype);items.foreach_get(field,ar);return ar.reshape(-1,count)
 v=read(m.vertices,'co');mat4=np.array(e.matrix_world,dtype='f');v=v@mat4[:3,:3].T+mat4[:3,3]
 indices=read(m.loops,'vertex_index',1,np.int32).ravel()
 n=read(m.corner_normals,'vector')@mat4[:3,:3].T;n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
 t=read(m.loop_triangles,'loops',3,np.int32)
 bs=M[k].node_tree.nodes.get('Principled BSDF')
 c=np.array(bs.inputs[0].default_value[:3])**(1/2.2)
 mode={'LED':2,'Ámbar':2,'Solera':11,'Vidrio':8,'Pizarra':12,'Níquel':12}.get(k,10)
 col=np.tile([*c,mode/255],(len(indices),1))
 data=np.column_stack([v[indices][:,[0,2,1]],n[:,[0,2,1]],col])
 data[:,2]-=12.18
 group=0 if original.parent is None else 1 if original.parent.name=='Hoja izquierda' else 2
 batches[group].append((data,t[:,[0,2,1]]))
 e.to_mesh_clear()
with (out/'Puerta.bin').open('wb') as file:
 for items in batches:
  ofs=0;idx=[]
  for a,t in items:idx.append(t+ofs);ofs+=len(a)
  np.array([ofs,np.vstack(idx).size],'<i4').tofile(file)
  np.vstack([a for a,t in items]).astype('<f4').tofile(file)
  np.vstack(idx).astype('<i4').tofile(file)
# Apertura a la sala amarilla
cube('Moqueta',0,4.5,-.05,18,9,.1)
cube('Techo',0,4.5,2.88,18,9,.16)
cube('Papel',0,9,1.4,18,.2,2.8)
for s in [-1,1]:
 cube('Papel',s*1.5,1.31,1.4,.24,2.72,2.8)
 cube('Zocalo',s*1.5,1.31,.08,.28,2.72,.16)
 cube('Papel',s*2.14,6,1.4,.83,.83,2.8)
cube('Papel',-.97,5.08,1.4,1.35,.27,2.8)
cube('Zocalo',-.97,5.08,.08,1.4,.31,.16)
for x,y in [(0,1.93),(0,6.8),(-3,4),(3,4)]:
 cube('Neon',x,y,2.76,1.18,.58,.055)
 area((x,y,2.7),(x,y,0),1.14,.55,(1,.72,.26),97)
cam=bpy.data.cameras.new('Óptica');ob=bpy.data.objects.new('Cámara',cam);S.collection.objects.link(ob);S.camera=ob
S.render.engine='CYCLES';S.cycles.samples=9;S.cycles.use_denoising=True;S.cycles.max_bounces=5
S.render.resolution_x=1152;S.render.resolution_y=648;S.render.resolution_percentage=100
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
S.world=bpy.data.worlds.new('Interior');S.world.color=(0,0,0)
S.render.fps=30;S.frame_end=120
bpy.ops.file.pack_all()
for name,f,p,q,lens in [('Cerrada',1,(0,-6.65,1.5),(0,0,1.91),21),('Abierta',100,(.36,-5.7,1.48),(0,0,1.7),25),('Cierre',1,(1.13,-2.36,1.54),(.37,-.34,1.37),43)]:
 if name=='Cierre':break
 S.frame_set(f);ob.location=p;ob.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.lens=lens
 S.render.filepath=str(out/(name+'.png'))
 if name=='Cerrada':bpy.ops.wm.save_as_mainfile(filepath=str(out/'Camara.blend'))
 bpy.ops.render.render(write_still=True)
