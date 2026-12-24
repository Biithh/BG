import bpy as b, math, numpy as np
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=10;s.cycles.use_denoising=True
s.render.resolution_x=1200;s.render.resolution_y=820;s.render.resolution_percentage=100
s.world=b.data.worlds.new("Interior");s.world.color=(.14,.135,.11)
def mat(n,c,metal=0,r=.58):
 m=b.data.materials.new(n);m.use_nodes=True
 p=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
 for k,v in [('Base Color',(*c,1)),('Roughness',r),('Metallic',metal)]:p.inputs[k].default_value=v
 return m
def tex(n,im):
 m=mat(n,(1,1,1));t=m.node_tree;p=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED')
 a=t.nodes.new('ShaderNodeTexImage');a.image=im;t.links.new(a.outputs[0],p.inputs['Base Color'])
 h=t.nodes.new('ShaderNodeBump');h.inputs['Strength'].default_value=.31;h.inputs['Distance'].default_value=.006
 t.links.new(a.outputs[0],h.inputs['Height']);t.links.new(h.outputs[0],p.inputs['Normal'])
 return m
N=1536;W=928
rng=np.random.default_rng(411)
y,x=np.mgrid[0:N,0:W]/np.array([N,W])[:,None,None]
def noise(k,stretch=1):
 a=rng.standard_normal((k+2,int(k*.61*stretch)+3))
 u=x*k*.61*stretch;v=y*k;i=u.astype(int);j=v.astype(int);u-=i;v-=j
 u=u*u*(3-2*u);v=v*v*(3-2*v)
 return (a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
def sat(x):return np.clip(x,0,1)
a=noise(6);q=noise(21);f=noise(77);g=noise(320);h=rng.standard_normal(x.shape)
edge=np.minimum(np.minimum(x,1-x)*.61,np.minimum(y,1-y))
stain=.16*a+.17*q+.12*f+.13*g+.09*h
im=b.data.images.load(str(D.parent/'Recursos/PolyHaven/Texturas/oak_veneer_01_diff.jpg'))
im.scale(W,N);pix=np.empty(N*W*4,dtype=np.float32);im.pixels.foreach_get(pix)
grain=pix.reshape(N,W,4)[:,:,:3].mean(2);grain=grain/np.mean(grain)
def piel(wet):
 base=(np.array([.158,.098,.053]) if wet else np.array([.164,.077,.029]))
 v=(grain**(.95 if wet else 1.18))*(1+.045*h+.05*f+.036*q)
 c=base*v[:,:,None]
 c*=1-.38*sat(1-edge/.018)[:,:,None]
 if wet:
  m=.85*np.exp(-y*4.8)+.53*np.exp(-edge*18)+.36*np.exp(-((x-.14)**2+(y-.8)**2)*14)+stain+.09*noise(9,14)
  for t,col in [(.29,[.099,.106,.039]),(.48,[.043,.065,.023]),(.69,[.011,.026,.008]),(.87,[.002,.005,.002])]:
   mask=sat((m-t)*4)[:,:,None];c=c*(1-mask)+np.array(col)*mask*(1+.27*h[:,:,None])
  for _ in range(1650):
   i,j=rng.integers(10,N-10),rng.integers(10,W-10)
   if m[i,j]<.18:continue
   r=rng.integers(1,8);z=c[i-r:i+r,j-r:j+r]
   z[np.hypot(*np.mgrid[-r:r,-r:r])<r*.92]*=.13
 else:c*=1-.34*sat((.18-y+stain*.13)*5)[:,:,None]
 n='Humedad' if wet else 'Roble'
 img=b.data.images.new(n,W,N,alpha=False);img.pixels.foreach_set(np.dstack((np.clip(c,0,1),np.ones(x.shape))).astype(np.float32).ravel());img.filepath_raw=str(D/(n+'.png'));img.file_format='PNG';img.save();img.pack()
 return tex(n,img)
wood,moss=piel(False),piel(True)
brass=mat('Latón gastado',(.48,.26,.069),.81,.32);steel=mat('Aluminio',(.32,.33,.31),.82,.31);dark=mat('Bakelita',(.016,.012,.007),.3)
wall=tex('Papel',b.data.images.load(str(D.parent/'Revision15/Texturas/Papel.png')))
floor=mat('Moqueta',(.21,.173,.11));frame=mat('Nogal',(.022,.009,.003));enamel=mat('Cerco',(.18,.235,.185));glass=mat('Vidrio armado',(.042,.124,.135),.28,.21)
def finish(o,n,m,r):
 o.name=n;o.data.materials.append(m)
 if r:
  mod=o.modifiers.new('Canto','BEVEL');mod.width=r;mod.segments=3;mod.harden_normals=True
 return o
def box(n,x,y,z,w,d,h,m,r=.002):
 b.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=b.context.object;o.scale=(w,d,h);b.ops.object.transform_apply(location=False,rotation=False,scale=True)
 uv=o.data.uv_layers.active.data
 for i,l in enumerate(o.data.loops):
  p=o.data.vertices[l.vertex_index].co
  uv[i].uv=((p.x+x-X)/1.28+.5,(p.z+z-.015)/2.116) if m in [wood,moss] else ((p.x+x)*1.5,(p.z+z)*1.5)
 return finish(o,n,m,r)
def rot(n,x,y,z,r,d,m,axis='y'):
 b.ops.mesh.primitive_cylinder_add(vertices=40,radius=r,depth=d,location=(x,y,z),rotation=(math.pi/2 if axis=='y' else 0,math.pi/2 if axis=='x' else 0,0))
 return finish(b.context.object,n,m,.0012)
X=0
box('Suelo',0,0,-.055,10,9,.11,floor)
box('Muro',0,.168,1.8,9,.14,3.6,wall)
for wet,X in enumerate([-.94,.94]):
 m=moss if wet else wood;f=frame;metal=brass
 box('Sombra',X,.05,1.07,1.33,.06,2.14,dark)
 for side in (-1,1):
  box('Cerco',X+side*.69,0,1.0625,.084,.162,2.125,f,.004)
 box('Dintel',X,0,2.17,1.465,.162,.09,f,.004)
 box('Hoja',X,0,1.066,1.28,.046,2.112,m,.004)
 for sg in (-1,1):
  def panel(n,u,z,w,h,ma,d=.009,depth=.027):return box(n,X+u,sg*depth,z,w,d,h,ma)
  panel('Escudo',-.529,1.01,.058,.212,metal,.012,.031)
  for z in (.91,1.107):rot('Tornillo',X-.529,sg*.039,z,.004,.004,dark)
  rot('Cilindro',X-.529,sg*.036,.953,.021,.014,metal)
  panel('Bocallave',-.529,.952,.004,.019,dark,.004,.044)
  rot('Roseta',X-.529,sg*.039,1.052,.036,.023,metal)
  rot('Cuello',X-.529,sg*.065,1.052,.016,.045,metal)
  rot('Manilla',X-.466,sg*.085,1.052,.014,.15,metal,'x')
 for z in (.22,1.03,1.85):rot('Bisagra',X+.64,-.023,z,.01,.095,metal,'z')
def light(p,t,color,energy,size):
 b.ops.object.light_add(type='AREA',location=p);o=b.context.object;o.data.energy=energy;o.data.color=color;o.data.size=size;o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
light((-1.4,-1.1,2.95),(-1,0,1),(1,.79,.51),115,1.65)
light((1.6,-1.2,2.84),(1,0,.8),(1,.94,.76),130,1.6)
light((0,-3,1.5),(0,0,.9),(1,.93,.8),45,3)
b.ops.object.camera_add();cam=s.camera=b.context.object;cam.data.lens=48
def view(name,p,t):
 cam.location=p;cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(D/(name+'.png'));b.ops.render.render(write_still=True)
b.ops.file.pack_all()
view('Puertas',(0,-5.22,1.43),(0,0,1.12))
b.ops.wm.save_as_mainfile(filepath=str(D/'Puertas.blend'))
view('Detalle',(1.05,-1.23,1.20),(.42,0,1.02))
for wet,X in enumerate([-.94,.94]):
 name=['Puerta_Nogal','Puerta_Moho'][wet]
 b.ops.object.select_all(action='DESELECT')
 parts=[]
 for framepart in (False,True):
  b.ops.object.select_all(action='DESELECT')
  for obj in list(s.objects):
   if obj.type!='MESH' or abs(obj.location.x-X)>.8 or obj.name.startswith(('Sombra','Muro','Suelo')):continue
   if obj.name.startswith(('Cerco','Dintel'))!=framepart:continue
   obj.select_set(True);b.context.view_layer.objects.active=obj
  b.ops.object.convert(target='MESH');b.ops.object.join();part=b.context.object
  part.name='Marco_'+name if framepart else 'Hoja_'+name
  s.cursor.location=(X+.64,0,0) if not framepart else (X,0,0)
  b.ops.object.origin_set(type='ORIGIN_CURSOR')
  part.location.x-=X;parts.append(part)
  if not framepart:part.hide_set(True)
 b.ops.object.select_all(action='DESELECT')
 for part in parts:part.hide_set(False);part.select_set(True)
 b.ops.export_scene.fbx(filepath=str(D/(name+'.fbx')),use_selection=True,apply_scale_options='FBX_SCALE_ALL',path_mode='COPY',embed_textures=True,bake_anim=False,axis_forward='-Z',axis_up='Y')
 for part in parts:b.data.objects.remove(part,do_unlink=True)
