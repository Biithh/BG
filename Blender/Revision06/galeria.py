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
paint('Nogal','6b3623',.31,f=4);paint('Bosque','496350',.68,f=64);paint('Cru','e4cda0',.48,f=21);paint('Vino','80232b',.85,f=120);paint('Dibujo','bb8351',.84,f=95)
paint('Tulipa','ffd69d',.56,e=2.8);paint('Salida','72efbd',e=2)
box('Vino',0,53,-.1,4,28,.2)
box('Cru',0,53,3.35,4,28,.18)
for s in [-1,1]:
 x=2*s
 for a,b in [(39,50.4),(53.6,67)]:
  box('Bosque',x,(a+b)/2,1.64,.18,b-a,3.28)
  box('Nogal',x-.09*s,(a+b)/2,.47,.045,b-a,.94)
  for z,w,h in [(.09,.13,.18),(.94,.15,.074),(1,.12,.02),(3.18,.19,.16),(3.08,.14,.035)]:
   box('Nogal' if h>.021 else 'Laton',x-s*.09,(a+b)/2,z,w,b-a,h,.006)
  for j in range(int((b-a)/.56)):
   box('Nogal',s*1.88,a+.29+j*.56,.51,.035,.038,.74,.008)
 for w,a in [(.035,1.28),(.013,1.34),(.012,1.16)]:box('Dibujo',a*s,53,.002,w,28,.004)
 for j in range(56):
  tube('Dibujo',[(s*(1.16+.11*(i%2)),39+.5*j+.25*i,.003) for i in range(3)],.009)
 for j,y in enumerate([40.85,44.86,48.87,55.22,59.22,63.22]):
  box('Nogal',s*1.84,y,1.15,.095,1.21,2.3,.014)
  for yy in [y-.57,y+.57]:box('Laton',s*1.782,yy,1.13,.027,.02,2.26)
  for z,h in [(1.57,1.05),(.54,.72)]:
   box('Nogal',s*1.78,y,z,.04,.86,h,.016)
   box('Nogal',s*1.747,y,z,.04,.76,h-.11,.016)
  box('Bronze' if False else 'Bronce',s*1.705,y,1.67,.045,.31,.14,.014)
  label('Laton',str(301+2*j+(s>0)),s*1.68,y,1.67,.091,-s*pi/2)
  box('Bronce',s*1.742,y+.405,.96,.08,.094,.28,.014)
  tube('Laton',[(s*1.74,y+.405,.99),(s*1.61,y+.405,.99),(s*1.61,y+.27,.99)],.022)
  yy=y+.93
  box('Bronce',s*1.835,yy,1.78,.16,.13,.47,.025)
  box('Tulipa',s*1.693,yy,1.85,.19,.24,.4,.046)
  for z in [1.65,2.05]:box('Bronce',s*1.69,yy,z,.205,.25,.03,.009)
  area((s*1.565,yy,1.88),(s*.9,yy,1.2),.23,.38,23,warm)
  area((s*1.67,yy,2.09),(s*2,yy,3),.15,.2,9,warm)
  area((s*1.66,yy,1.6),(s*2,yy,.3),.13,.18,7,warm)
 for i in range(8):
  y=40.5+i*3.48
  box('Nogal',s*1.77,y,3.2,.15,3.48,.14)
 for yy in [50.4,53.6]:
  box('Nogal',s*4.5,yy,1.65,5.2,.16,3.3)
 box('Bosque',s*7,52,1.65,.18,3.2,3.3)
 box('Nogal',s*4.5,52,-.088,5,3.2,.176)
 box('Cru',s*4.5,52,3.35,5,3.2,.18)
 for z in [.45,.78,1.13,1.48,1.83,2.18]:
  box('Nogal',s*6.66,52,z,.58,2.8,.048)
  for j in range(25):
   if random.random()<.23:continue
   box(random.choice(['Vino','Cru','Verde','Laton']),s*6.56,50.7+j*.102,z+.153,.28,.091,.245,.01)
 area((s*4.6,52,3.05),(s*6.7,52,1),.7,.7,70,warm)
for y in [40,44,48,52,56,60,64,66]:
 box('Nogal',0,y,3.17,4,.14,.17,.008)
 tube('Bronce',[(0,y,3.16),(0,y,2.82)],.018)
 for z,r,h,k in [(2.8,.32,.045,'Bronce'),(2.694,.3,.18,'Tulipa'),(2.595,.32,.026,'Bronce')]:
  tube(k,[(0,y,z-h/2),(0,y,z+h/2)],r)
 area((0,y,2.565),(0,y,0),.53,.53,28,warm)
cut('Nogal',67,-2,2,0,2.26,2.45,3.3)
box('Verde',0,66.84,2.74,.94,.06,.24)
label('Salida','S A L A    3',0,66.8,2.74,.136)
views=[('Hotel',(-.81,39.58,1.57),(.24,47,1.55),24,.15),('Lectura',(-1.04,51.25,1.6),(6.1,52.4,1.35),25,.1)]
cam=bpy.data.cameras.new('Visitante');o=bpy.data.objects.new('Vista',cam);sc.collection.objects.link(o);sc.camera=o
for obj in sc.objects:obj.location.x+=55
for name,p,q,lens,ev in views:
 o.location=Vector(p)+Vector((55,0,0));o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.lens=lens
 sc.view_settings.exposure=ev
 sc.render.filepath=str(D/(name+'.png'))
 if name==views[0][0]:bpy.ops.wm.save_as_mainfile(filepath=str(D/(name+'.blend')))
 bpy.ops.render.render(write_still=True)