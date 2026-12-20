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
paint('Crema','dbc9af',.27,tile=.61)
paint('Greca','765645',.23,tile=.3)
paint('Granito','a89580',.35,f=60)
paint('Blanco','faf7ed',.33)
paint('Panel','c3b9a2',.72,f=32)
paint('Negocio','202628',.23,.38)
paint('Ascensor','1f3839',.09,.61)
paint('Azul','173c63',.54)
paint('Rojo','a41d24',.32)
paint('Rótulo','ed3022',.43,e=.85)
paint('Yema','edb128',.42)
paint('Hojas','385734',.66,f=5)
paint('Hojas2','738147',.6)
paint('Tierra','302118',.81)
paint('Aluminio','909593',.37,.59)
box('Crema',0,20,-.13,38,52,.26)
for s in [-1,1]:
 for x in [5.75,6.03,10.64,13.43]:
  box('Greca',s*x,20,.003,.138,52,.006)
 for y in range(-5,47,5):
  box('Granito',s*9,y,.004,5.92,.17,.008)
  box('Greca',s*6,y,.009,.74,.74,.012).rotation_euler.z=pi/4
 box('Panel',s*13.8,20,4.76,10.4,52,.48)
 box('Crema',s*13.8,20,4.99,10.4,52,.02)
 box('Blanco',s*8.62,20,4.66,.25,52,.75,.035)
 for z in [4.34,4.45,5.06,5.18,5.92,6.04]:tube('Blanco',[(s*8.62,-6,z),(s*8.62,46,z)],.049)
 for i in range(348):tube('Blanco',[(s*8.62,i*.15-6,5.05),(s*8.62,i*.15-6,5.93)],.017)
 for y in range(-4,46,7):
  for z in [0,5]:
   tube('Blanco',[(s*9.39,y,z),(s*9.39,y,z+5.9)],.422)
   tube('Granito',[(s*9.39,y,z),(s*9.39,y,z+.23)],.466)
   tube('Blanco',[(s*9.39,y,z+4.02),(s*9.39,y,z+4.21)],.516)
   tube('Blanco',[(s*9.39,y,z+4.21),(s*9.39,y,z+4.56)],.623)
 for i in range(7):
  y=-2+7*i
  for z in [0,5]:
   x=15.8*s
   box('Negocio',x,y,z+1.65,.21,7,3.3)
   box('Panel' if (i+s)%3 else 'Marfil',x-.15*s,y,z+3.89,.56,7,1.22)
   if i%3!=2:
    for j in range(29):box('Aluminio',s*15.61,y,z+.09+j*.111,.044,6.7,.015)
   else:box('Granito',s*15.6,y,z+1.64,.12,6.68,3.28)
   for j in range(6):box('Acero',s*15.55,y-3.4+1.36*j,z+1.68,.112,.069,3.36)
   box('Blanco',s*15.56,y+3.45,z+2.25,.78,.39,4.5)
   for dy in [-2.4,0,2.4]:
    tube('Luz',[(s*12.69,y+dy,z+4.47),(s*12.69,y+dy,z+4.52)],.103)
   area((s*12.69,y,z+4.39),(s*14,y,z),1,3,28,warm)
   if z==5 and i==3:
    box('Verde',s*15.32,y,8.85,.19,5,.95)
    label('Yema','SUBWAY',s*15.19,y,8.86,.74,-s*pi/2)
   if z==0 and i==2:label('Negro','GALLERY AT MIDTOWN',s*15.39,y,3.86,.38,-s*pi/2)
   if z==0 and i==4:label('Marfil','MENSWEAR   •   FASHIONS   •   FURNITURE',s*15.39,y,3.84,.246,-s*pi/2)
 box('Panel',s*13.3,20,9.82,11.4,52,.67)
 box('Blanco',s*8.25,20,10.52,2.35,52,1.24)
 box('Blanco',s*7.12,20,10.42,.24,52,1.83)
 box('Marfil',s*10.65,20,11.64,7.5,52,1.33)
 box('Blanco',s*7.01,20,12.39,.42,52,1.17)
 box('Cielo',s*3.54,20,14.18,7.54,52,.09).rotation_euler.y=s*.343
 for j in range(8):
  x=j*.92
  box('Blanco',s*x,20,15.28-x*.357,.082,52,.137)
 for j in range(27):
  y=j*2-6
  box('Blanco',s*3.54,y,14,7.6,.1,.22).rotation_euler.y=s*.343
box('Blanco',0,20,15.4,.36,52,.42)
for y in [-5.98,45.98]:box('Marfil',0,y,14.4,16,.21,3.2)
for y in range(-4,46,7):
 box('Marfil',0,y,12.47,14.2,.43,.65,.028)
 area((0,y,13.02),(1,y+1,0),12.8,6,1710,(.86,.93,1))
 for x in [-4.6,4.6]:
  tube('Negro',[(x,y,12.25),(x,y,8.1)],.014)
  for z,r,k in [(8.12,.33,'Acero'),(8,.46,'Blanco'),(7.904,.38,'Luz')]:tube(k,[(x,y,z),(x,y,z+.094)],r)
  area((x,y,7.85),(x,y,0),.8,.8,49,warm)
box('Panel',0,46,7,38,.44,14)
box('Panel',0,-6,7,38,.44,14)
box('Panel',0,35,4.76,17.2,22,.48)
box('Crema',0,35,4.99,17.2,22,.02)
box('Blanco',0,24,4.69,17.3,.14,.67)
for x,w in [(-6.19,4.82),(0,4),(6.19,4.82)]:
 for z in [5.14,5.93,6.04]:tube('Blanco',[(x-w/2,24,z),(x+w/2,24,z)],.042)
 for j in range(int(w/.14)+1):tube('Blanco',[(x-w/2+.14*j,24,5),(x-w/2+.14*j,24,5.95)],.017)
for s in [-1,1]:
 x=2.89*s
 for j in range(32):
  y=14.24+j*.31;z=(j+1)*5/32
  box('Negro',x,y,z-.154,1.31,.31,.308,.005)
  box('Yema',x,y-.142,z+.002,1.235,.019,.005)
  for i in range(4):box('Aluminio',x,y-.08+i*.063,z+.002,1.18,.013,.004)
 theta=atan(5/9.92)
 box('Aluminio',x,19.04,2.18,1.83,11.2,.76,.081).rotation_euler.x=theta
 for side in [-1,1]:
  X=x+.76*side
  box('Ascensor',X,19.04,2.96,.069,11.13,.91).rotation_euler.x=theta
  for z,k,r in [(0,'Acero',.118),(.955,'Negro',.066)]:
   tube(k,[(X,13.24,z+.045),(X,14,z+.045),(X,24,z+5.04),(X,24.78,z+5.04)],r)
  for y,z in [(13.24,.045),(24.78,5.04)]:
   tube('Negro',[(X,y+(-1 if y<20 else 1)*.471*sin(pi*i/20),z+.477+.477*cos(pi*i/20)) for i in range(21)],.066)
   box('Acero',X,y+.32*(1 if y<20 else -1),z+.42,.12,.87,.82,.055)
 box('Acero',x,13.05,.012,1.8,1.96,.024)
box('Ascensor',0,22.3,5.38,3.25,3.32,10.76,.054)
for x in [-1.6,-.87,0,.87,1.6]:box('Aluminio',x,20.62,5.35,.067,.067,10.7)
for z in [0,2.52,4.82,7.5,10.6]:box('Acero',0,22.3,z,3.37,3.46,.18)
for x in [-.48,.48]:box('Aluminio',x,20.57,1.19,.95,.1,2.38)
box('Panel',0,22.3,10.92,3.62,3.71,.56,.05)
box('Negocio',0,35,7.78,16,.47,5.57)
box('Marfil',0,34.65,9.86,16,.31,2.12)
label('Rótulo','amc',0,34.44,9.97,1.77)
label('Blanco','V A L L E Y   V I E W    1 6',0,34.48,8.32,.55)
for s in [-1]:
 box('Azul',s*6.1,24.87,6.93,4.17,.23,3.77)
 label('Blanco','FOOD COURT',s*6.1,24.72,7.91,.47)
 label('Blanco','SEARS',s*6.1,24.72,6.98,.65)
 label('Blanco','AMC THEATRES',s*6.1,24.72,6.22,.357)
for X in [-5,5]:
 for Y in [27,34,41]:
  box('Luz',X,Y,4.48,1.3,.32,.045)
  area((X,Y,4.39),(X,Y,0),1.3,.32,48,warm)
for x,y in [(0,13),(-6.85,10),(6.85,10),(-6.85,22),(6.85,22)]:
 for z,r,h,k in [(0,1.12,.46,'Granito'),(.46,1.16,.093,'Crema'),(.55,1.02,.04,'Tierra')]:
  tube(k,[(x,y,z),(x,y,z+h)],r)
 for j in range(135):
  t=j*2.4;R=random.uniform(.07,1);a=Vector((x+R*cos(t),y+R*sin(t),.57));b=a+Vector((.45*cos(t),.45*sin(t),random.uniform(.26,.76)))
  w=Vector((-.093*sin(t),.093*cos(t),0))
  mesh('Hojas' if j%3 else 'Hojas2',[a,(a+b)*.5+w,b,(a+b)*.5-w],[(0,1,2,3)])
views=[('ValleyView',(-5.42,4.91,1.59),(.06,20.27,5.02),20,-.72),('ValleySuperior',(9.26,11.3,6.59),(-.1,21.8,5.41),20,-.67)]
cam=bpy.data.cameras.new('Visitante');o=bpy.data.objects.new('Vista',cam);sc.collection.objects.link(o);sc.camera=o
for obj in sc.objects:obj.location.x+=55
for name,p,q,lens,ev in views:
 o.location=Vector(p)+Vector((55,0,0));o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.lens=lens
 sc.view_settings.exposure=ev
 sc.render.filepath=str(D/(name+'.png'))
 if name==views[0][0]:bpy.ops.wm.save_as_mainfile(filepath=str(D/(name+'.blend')))
 bpy.ops.render.render(write_still=True)