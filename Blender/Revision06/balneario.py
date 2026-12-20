import bpy,math,sys,random,json
from math import *
from mathutils import Vector
from pathlib import Path
random.seed(31)
D=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.world=bpy.data.worlds.new("Noche");sc.world.color=(0,0,0)
sc.render.engine="CYCLES";sc.cycles.samples=12;sc.cycles.max_bounces=5;sc.cycles.use_denoising=True;sc.cycles.sample_clamp_indirect=4
sc.render.resolution_x=1104;sc.render.resolution_y=621;sc.render.resolution_percentage=100
sc.view_settings.view_transform="AgX";sc.view_settings.look='AgX - Medium High Contrast'
M={}
def paint(k,col,r=.5,m=0,e=0,f=0,b=.003,tile=0):
 a=bpy.data.materials.new(k);a.use_nodes=True;M[k]=a
 n=a.node_tree.nodes;L=a.node_tree.links.new;s=n.get('Principled BSDF')
 c=tuple((v/255)**2.2 for v in bytes.fromhex(col))+(1,)
 s.inputs[0].default_value=c;s.inputs['Roughness'].default_value=r;s.inputs['Metallic'].default_value=m
 if e:s.inputs['Emission Color'].default_value=c;s.inputs['Emission Strength'].default_value=e;a.cycles.emission_sampling='NONE'
 if f or tile:
  p=n.new('ShaderNodeTexCoord');u=n.new('ShaderNodeTexNoise');L(p.outputs['Object'],u.inputs[0]);u.inputs['Scale'].default_value=f or 60;u.inputs['Detail'].default_value=4
  mix=n.new('ShaderNodeMixRGB');mix.inputs[1].default_value=tuple(x*.42 for x in c);mix.inputs[2].default_value=c;L(u.outputs[0],mix.inputs[0]);L(mix.outputs[0],s.inputs[0])
  bump=n.new('ShaderNodeBump');bump.inputs['Distance'].default_value=b;bump.inputs['Strength'].default_value=.38;L(u.outputs[0],bump.inputs['Height']);L(bump.outputs[0],s.inputs['Normal'])
  if tile:
   w=n.new('ShaderNodeTexVoronoi');w.feature='DISTANCE_TO_EDGE';w.inputs['Randomness'].default_value=0;w.inputs['Scale'].default_value=1/tile;L(p.outputs["Object"],w.inputs[0])
   # proyección según la cara
   sep=n.new('ShaderNodeVectorMath');sep.operation='ABSOLUTE';L(n.new('ShaderNodeNewGeometry').outputs['Normal'],sep.inputs[0])
   inv=n.new('ShaderNodeVectorMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=(1,1,1);L(sep.outputs[0],inv.inputs[1])
   mul=n.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';L(p.outputs['Object'],mul.inputs[0]);L(inv.outputs[0],mul.inputs[1])
   add=n.new('ShaderNodeVectorMath');add.operation='ADD';add.inputs[1].default_value=(.032,.032,.032);L(mul.outputs[0],add.inputs[0]);L(add.outputs[0],w.inputs[0])
   ramp=n.new('ShaderNodeValToRGB');v,h=ramp.color_ramp.elements;v.position=.003;h.position=.016
   L(w.outputs[0],ramp.inputs[0]);mix2=n.new('ShaderNodeMixRGB');mix2.inputs[1].default_value=(.09,.125,.12,1);L(ramp.outputs[0],mix2.inputs[0]);L(mix.outputs[0],mix2.inputs[2]);L(mix2.outputs[0],s.inputs[0]);L(ramp.outputs[0],bump.inputs['Height'])
 return s
def mesh(k,pts,faces):
 a=bpy.data.meshes.new(k);a.from_pydata(pts,[],faces);a.update();a.materials.append(M[k]);o=bpy.data.objects.new(k,a);sc.collection.objects.link(o);return o
def box(k,x,y,z,w,d,h,b=0):
 pts=[(i*w/2,j*d/2,l*h/2) for i in [-1,1] for j in [-1,1] for l in [-1,1]]
 o=mesh(k,pts,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);o.location=(x,y,z)
 if b:
  mod=o.modifiers.new('Borde','BEVEL');mod.width=b;mod.segments=4;o.modifiers.new('Normal','WEIGHTED_NORMAL')
 return o
def tube(k,points,r):
 a=bpy.data.curves.new(k,'CURVE');a.dimensions='3D';a.bevel_depth=r;a.bevel_resolution=3;a.use_fill_caps=True
 u=a.splines.new('POLY');u.points.add(len(points)-1)
 for p,v in zip(u.points,points):p.co=(*v,1)
 a.materials.append(M[k]);o=bpy.data.objects.new(k,a);sc.collection.objects.link(o);return o
def label(k,t,x,y,z,h,ang=0):
 a=bpy.data.curves.new(t,'FONT');a.body=t;a.size=h;a.align_x='CENTER';a.align_y='CENTER';a.extrude=.002;a.materials.append(M[k]);o=bpy.data.objects.new(t,a);sc.collection.objects.link(o);o.rotation_euler=(pi/2,0,ang);o.location=(x,y,z)
def area(p,q,w,d,E,c):
 a=bpy.data.lights.new('Rebote','AREA');a.shape='RECTANGLE';a.size=w;a.size_y=d;a.energy=E;a.color=c
 o=bpy.data.objects.new('Luz',a);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def cut(k,y,l,r,x,w,h,H,d=.25):
 for a,b in [(l,x-w/2),(x+w/2,r)]:box(k,(a+b)/2,y,H/2,b-a,d,H)
 box(k,x,y,(h+H)/2,w,d,H-h)
warm=(1,.55,.26);sky=(.66,.86,1)
paint('Marfil','ede5d3',.57,f=8);paint('Acero','c2cccc',.21,.85);paint('Bronce','b38a4a',.26,.76);paint('Negro','16181b',.4,.32);paint('Luz','ffce8a',e=6);paint('Cielo','d3f4ff',e=5);paint('Verde','10505c',.24);paint('Baldosa','dcf1ec',.26,tile=.19);paint('Piscina','52b5bc',.19,tile=.125);paint('Piedra','bdbcb0',.32,tile=.45)
paint('Agua','21828b',.114,.24,f=3.4,b=.095)
paint('Sombra','243437',.74);paint('Laton','ddbf7c',.32,.48)
cut('Baldosa',9,-10,10,-7,1.52,2.4,6)
cut('Baldosa',39,-10,10,0,2.8,2.64,6)
for s in [-1,1]:
 box('Baldosa',s*10,24,3,.28,30,6)
 box('Piedra',s*7.5,24,-.13,5,30,.26)
 box('Baldosa',s*5.01,24,-.7,.19,22,1.44,.012)
 box('Verde',s*9.85,24,1.14,.04,30,.18)
 for j in range(3):box('Verde',s*(5.32+j*.034),24,.003,.018,22,.006)
 for y in range(12,38,5):
  box('Baldosa',s*6.2,y,2.08,.88,.92,4.16,.025)
  for z in [.13,1.14]:box('Verde',s*6.2,y,z,.91,.95,.16,.012)
  for i in range(20):
   t=pi*i/20;u=pi*(i+1)/20
   x=s*6.2
   a=x+1.55*cos(t);b=x+1.55*cos(u);c=3.87+1.55*sin(t);d=3.87+1.55*sin(u)
   pts=[(x,Y,Z) for Y in [y+.46,y+4.54] for x,Z in [(a,c),(b,d),(b,6),(a,6)]]
   mesh('Marfil',pts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(3,2,6,7)])
for y in [11,37]:
 box('Piedra',0,y,-.13,10,4,.26)
 box('Baldosa',0,y+(-1 if y>20 else 1)*2,-.69,10,.22,1.42,.012)
box('Agua',0,24,-.17,10,22,.05)
box('Piscina',0,24,-1.4,10,22,.1)
for s in [-1,1]:box('Marfil',s*6.6,24,6.1,6.8,30,.24)
box('Cielo',0,24,6.15,6.4,30,.1)
for i in range(-3,4):box('Marfil',i,24,5.94,.07,30,.18)
for j in range(31):box('Marfil',0,9+j,5.92,6.5,.072,.16)
for y in range(12,38,5):
 box('Marfil',0,y,5.71,20,.36,.52,.025)
 area((0,y+.61,5.79),(0,y,0),5.9,3.8,680,sky)
 area((0,y,.07),(0,y,5),4,3,118,(.14,.93,1))
for y in [15,26,32]:
 for s in [-1,1]:
  for off in [-.29,.29]:
   tube('Acero',[(s*5.36,y+off,0)]+[(s*(5+.36*cos(pi*i/24)),y+off,.46+.36*sin(pi*i/24)) for i in range(25)]+[(s*4.64,y+off,-1)],.024)
  for z in [-.09,-.36,-.63]:box('Acero',s*4.64,y,z,.1,.61,.038,.009)
for y in [13,35]:
 for x in [-3.6,-1.2,1.2,3.6]:
  box('Verde',x,y+(.42 if y>20 else -.42),.006,.25,.83,.012)
for x in [-8.6,8.6]:
 for y in [14.5,24.5,34.5]:
  box('Cielo',x,y,5.85,.22,2,.08);area((x,y,5.7),(x,y,0),.28,1.9,55,sky)
label('Verde','B A Ñ O S    /    0 6',0,38.85,3.37,.48)
for x in [-4,4]:box('Verde',x,38.85,1.15,5.2,.025,.18)
views=[('Balneario',(-5.96,10.36,1.54),(-1.3,23.5,2.06),21,-.51),('Orilla',(-5.77,17.92,1.56),(2.6,25.9,1.63),23,-.52)]
cam=bpy.data.cameras.new('Visitante');o=bpy.data.objects.new('Vista',cam);sc.collection.objects.link(o);sc.camera=o
for obj in sc.objects:obj.location.x+=55
for name,p,q,lens,ev in views:
 o.location=Vector(p)+Vector((55,0,0));o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.lens=lens
 sc.view_settings.exposure=ev
 sc.render.filepath=str(D/(name+'.png'))
 if name==views[0][0]:bpy.ops.wm.save_as_mainfile(filepath=str(D/(name+'.blend')))
 bpy.ops.render.render(write_still=True)