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
cut('Baldosa',9,-10,10,-6.9,1.52,2.4,6)
cut('Baldosa',39,-10,10,0,2.8,2.64,6)
for s in [-1,1]:
 box('Baldosa',s*10,24,3,.28,30,6)
 box('Piedra',s*7.5,24,-.13,5,30,.26)
 box('Baldosa',s*5.01,24,-.7,.19,22,1.44,.012)
 box('Verde',s*9.85,24,1.14,.04,30,.18)
 for j in range(3):box('Verde',s*(5.32+j*.034),24,.003,.018,22,.006)
 for y in range(12,38,5):
  box('Baldosa',s*6.2,y,3,.88,.92,6,.025)
  for z in [.13,1.14]:box('Verde',s*6.2,y,z,.91,.95,.16,.012)
  if y==37:continue
  for i in range(20):
   t=pi*i/20;u=pi*(i+1)/20
   x=y+2.5
   a=x+2.04*cos(t);b=x+2.04*cos(u);c=3.87+1.55*sin(t);d=3.87+1.55*sin(u)
   pts=[(Y,x,Z) for Y in [s*6.2-.41,s*6.2+.41] for x,Z in [(a,c),(b,d),(b,6),(a,6)]]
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
  box('Bronce',s*1.705,y,1.67,.045,.31,.14,.014)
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
   h=random.uniform(.21,.29);Y=50.7+j*.102;X=s*random.uniform(6.52,6.57)
   box(random.choice(['Vino','Cru','Verde','Nogal','Bosque']),X,Y,z+.025+h/2,.27,.09,h,.009)
   for zz in [.049,.059,h-.014]:box('Laton',X-s*.136,Y,z+zz,.003,.075,.005)
   box('Nogal',X-s*.137,Y,z+h*.63,.004,.046,.066)
 for Y in [50.86,53.14]:
  box('Vino',s*4.86,Y,.4,1.31,.74,.28,.115)
  sign=1 if Y>52 else -1
  box('Vino',s*4.86,Y+sign*.278,.74,1.31,.18,.72,.084)
  for dx in [-.579,.579]:
   box('Vino',s*4.86+dx,Y,.584,.166,.74,.31,.077)
   for dy in [-.26,.26]:box('Nogal',s*4.86+dx,Y+dy,.155,.066,.066,.31,.01)
 tube('Nogal',[(s*4.9,52,.51),(s*4.9,52,.56)],.43)
 tube('Bronce',[(s*4.9,52,.01),(s*4.9,52,.52)],.046)
 tube('Nogal',[(s*4.9,52,.01),(s*4.9,52,.056)],.268)
 for i in range(3):box('Cru',s*4.9,52,.576+i*.034,.29,.2,.031,.004).rotation_euler.z=.4*i
 box('Luz',s*4.6,52,3.225,.49,.49,.046)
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
paint('Butaca','9b1931',.63,f=87);paint('Terciopelo','941527',.73,f=34);paint('Muro','302332',.69,f=50);paint('Cine','211d26',.86,f=80);paint('Pantalla','d7edff',e=1.35);paint('Guia','ff7c3c',e=5)
box('Cine',0,78,-.125,20,22,.25)
box('Negro',0,78,8.2,20,22,.4)
for s in [-1,1]:
 box('Muro',s*10,78,4,.34,22,8)
 box('Muro',s*5.56,67,4,8.88,.18,8)
 for y in range(69,88,3):
  box('Negro',s*9.78,y,4,.14,.6,8)
  for dy in [-.25,.25]:
   box('Bronce',s*9.68,y+dy,4,.05,.05,8)
  box('Guia',s*9.67,y,2.96,.14,.24,1.43,.055)
  area((s*9.47,y,2.96),(s*6,y,1.3),.25,1.44,65,(1,.19,.075))
  for z in [2.15,3.8]:box('Bronce',s*9.64,y,z,.25,.36,.15,.035)
 for z in [.16,.23,5.75,5.98]:box('Bronce',s*9.78,78,z,.24,22,.05)
box('Muro',0,67,5.67,2.26,.19,4.7)
box('Muro',0,89,4,20,.25,8)
box('Negro',0,87.7,4.24,14.4,.28,6.42)
box('Pantalla',0,87.53,4.24,13.89,.06,5.92)
area((0,87.31,4.32),(0,72,1.5),13,5.5,1360,(.58,.81,1))
box('Nogal',0,86.9,.26,20,4.2,.52,.025)
for z in [.04,.34,.45]:box('Bronce',0,84.8,z,20,.04,.026)
for s in [-1,1]:
 for j in range(2):
  pts=[];faces=[]
  for i in range(181):
   t=i/180
   for z in [0,1]:
    x=6.9+3.26*t if j==0 else 10*t
    y=87-j*.38+.19*cos(2*pi*t*(9 if j==0 else 32))
    h=.5+7.5*z if j==0 else 7.24+.76*z-.31*abs(sin(t*pi*3))*(1-z)
    pts.append((s*x,y,h))
   if i:faces.append((2*i-2,2*i-1,2*i+1,2*i))
  a=mesh('Terciopelo',pts,faces)
  for f in a.data.polygons:f.use_smooth=True
 area((s*8.15,85.94,.61),(s*8.15,87,5),2,.33,175,(1,.15,.052))
for y in [70,74,78,82,86]:
 box('Muro',0,y,7.88,20,.41,.32,.045)
 box('Guia',0,y+.23,7.96,19.5,.034,.032)
 area((0,y,7.63),(0,y,0),12,.45,72,(1,.49,.28))
for row in range(10):
 y=69.85+1.36*row
 for s in [-1,1]:
  for j in range(9):
   x=s*(1.33+.825*j)
   box('Negro',x,y,.253,.41,.36,.51,.04)
   box('Butaca',x,y+.16,.48,.705,.64,.162,.076)
   box('Butaca',x,y-.128,.777,.722,.21,.89,.103).rotation_euler.x=.122
   box('Cine',x,y-.23,.762,.62,.06,.69,.028).rotation_euler.x=.122
   box('Laton',x,y-.301,1.025,.123,.014,.051,.003)
   for xx in ([x-s*.41,x+s*.41] if j==0 else [x+s*.41]):
    box('Negro',xx,y+.075,.34,.092,.41,.68,.038)
    box('Nogal',xx,y+.114,.69,.112,.59,.071,.032)
  box('Guia',s*.858,y+.045,.16,.02,.15,.055,.008)
  area((s*.8,y+.045,.17),(s*.39,y+.045,0),.14,.056,1.2,(1,.29,.05))
views=[('Palacio',(-.34,68.44,1.59),(.29,86,3.25),22,.1),('Pasillo',(-.81,39.58,1.57),(.24,47,1.55),24,-.24),('Biblioteca',(1.4,51.25,1.56),(6.1,52.4,1.23),23,.31),('Termas',(-3.76,10.2,1.58),(.6,22.4,2.06),21,-.81)]
cam=bpy.data.cameras.new('Visitante');o=bpy.data.objects.new('Vista',cam);sc.collection.objects.link(o);sc.camera=o
for obj in sc.objects:obj.location.x+=55
for name,p,q,lens,ev in views:
 o.location=Vector(p)+Vector((55,0,0));o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.lens=lens
 sc.view_settings.exposure=ev
 sc.render.filepath=str(D/(name+'.png'))
 if name==views[0][0]:bpy.ops.wm.save_as_mainfile(filepath=str(D/(name+'.blend')))
 bpy.ops.render.render(write_still=True)