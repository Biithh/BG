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
paint('Marmol','ded7c3',.17,tile=.86);paint('Coral','b56256',.44,f=8);paint('Pino','214a47',.3,.25);paint('Hoja','405f35',.46,f=8);paint('Hoja2','718852',.58);paint('Tierra','231817',.74);paint('Tronco','876344',.68,f=36);paint('Cristal','16282b',.13,.37);paint('Noche','283341',.35);paint('Opalo','f8dcaf',e=2)
box('Marmol',0,24,-.16,28,52,.32)
for s in [-1,1]:
 for x in [2.4,2.52,6,6.12,10]:
  box('Pino',x*s,24,.005,.056,52,.009)
 box('Marfil',s*9.4,24,10.05,9.3,52,.36)
 box('Marfil',s*9.25,24,4.78,9.5,52,.43,.06)
 for z in [4.57,4.94,9.87]:box('Coral',s*4.52,24,z,.095,52,.128)
 for z in [5.16,5.93,6.03]:tube('Pino',[(4.62*s,-2,z),(4.62*s,50,z)],.04)
 for j in range(260):tube('Pino',[(4.62*s,j*.2-2,5),(4.62*s,j*.2-2,5.94)],.018)
 for y in range(0,51,6):
  tube('Marfil',[(s*6,y,0),(s*6,y,10)],.409)
  for z in [0,5]:
   for dz,R in [(.09,.49),(.24,.45),(4.29,.49),(4.43,.57)]:tube('Coral',[(s*6,y,z+dz-.07),(s*6,y,z+dz+.07)],R)
 for j in range(8):
  y=1+j*6.4
  for z in [0,5]:
   box('Cristal',s*11.87,y,z+1.63,.18,6.4,3.26)
   box('Pino',s*11.68,y,z+3.68,.46,6.4,.84)
   box('Marfil',s*11.78,y,z+4.53,.41,6.4,.86)
   for i in range(29):box('Acero',s*11.685,y,z+.08+i*.112,.047,6.27,.022)
   for i in range(6):box('Pino',s*11.62,y-3.18+i*1.27,z+1.6,.096,.073,3.2)
   label('Opalo',['L U N A','FOTO · 24','S A U C E','MARFIL','DIARIO','O R B I T A','A L B A','R I O'][(j+int(z)+s)%8],s*11.434,y,z+3.66,.47,-s*pi/2)
   for yy in [-1.6,1.6]:
    box('Luz',s*9,y+yy,(4.53 if z==0 else 9.84),.29,.29,.042)
    area((s*9,y+yy,(4.48 if z==0 else 9.77)),(s*11,y+yy,z+.8),.51,.51,18,warm)
for i in range(17):
 t=i*pi/17;u=(i+1)*pi/17
 pts=[(4.85*cos(v),y,10+2.55*sin(v)) for y in [-2,50] for v in [t,u]]
 mesh('Cielo',pts,[(0,1,3,2)])
 tube('Pino',[pts[0],pts[2]],.047)
for y in range(-2,51,2):tube('Pino',[(4.8*cos(i*pi/40),y,10+2.5*sin(i*pi/40)) for i in range(41)],.082)
for y in range(0,50,5):area((0,y,10.8),(1,y+1,0),7,4,910,sky)
for y in [10,23,36]:
 for h,r,k in [(0,2.25,'Coral'),(.29,2.27,'Marfil'),(.39,2.1,'Tierra')]:
  tube(k,[(0,y,h),(0,y,h+.12 if h else .3)],r)
 for j in range(165):
  t=j*2.4;x=1.89*cos(t);Y=y+1.89*sin(t);h=random.uniform(.11,.43)
  pts=[(x-.074,Y,.5),(x+.074,Y,.5),(x+.25*cos(t),Y+.25*sin(t),.51+h)]
  mesh('Hoja' if j%3 else 'Hoja2',pts,[(0,1,2),(2,1,0)])
 for j in range(3):
  x=cos(2*pi*j/3)*.95;Y=y+sin(2*pi*j/3)*.95;H=4.4+j*.98
  tube('Tronco',[(x,Y,.45),(x*1.22,Y,H)],.133)
  for i in range(26):
   t=i*2.4+j;d=Vector((cos(t),sin(t),0));w=Vector((-sin(t),cos(t),0))
   def pt(u):return Vector((x*1.22,Y,H))+d*(u*(1.9+i*.033))+Vector((0,0,(1.8+i*.18)*u-4.3*u*u))
   tube('Hoja2',[pt(n/16) for n in range(17)],.014)
   pts=[];faces=[]
   for n in range(1,27):
    u=n/27;a=pt(u)
    for sign in [-1,1]:
     b=a+(sign*w*.4+d*.32)*sin(pi*u)**.5-Vector((0,0,.24))
     faces.append((len(pts),len(pts)+1,len(pts)+2));pts.extend([a,pt(u+.035),b])
   mesh('Hoja' if i%3 else 'Hoja2',pts,faces)
for y in [-2,50]:box('Pino',0,y,6,28,.26,12)
for z in [0,5]:
 box('Cristal',0,49.8,z+2,21,.14,4)
 for i in range(-10,11):box('Marfil',i,49.68,z+2,.06,.12,4)
label('Luz','P A S A J E    /    A Z A H A R',0,49.59,4.66,.74)
views=[('Azahar',(-3.71,2.35,1.57),(1.2,15,4.28),19,-.65),('GaleriaAlta',(-5.17,16,6.61),(2.3,26,4.72),20,-.7)]
cam=bpy.data.cameras.new('Visitante');o=bpy.data.objects.new('Vista',cam);sc.collection.objects.link(o);sc.camera=o
for obj in sc.objects:obj.location.x+=55
for name,p,q,lens,ev in views:
 o.location=Vector(p)+Vector((55,0,0));o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.lens=lens
 sc.view_settings.exposure=ev
 sc.render.filepath=str(D/(name+'.png'))
 if name==views[0][0]:bpy.ops.wm.save_as_mainfile(filepath=str(D/(name+'.blend')))
 bpy.ops.render.render(write_still=True)