from pathlib import Path
import bpy,math,numpy as np,random
from math import *
from mathutils import Vector
D=Path(__file__).parent
base=(D.parent/'Revision06/palacio.py').read_text(encoding='utf8')
bpy.ops.wm.open_mainfile(filepath=str(D.parent/'Revision07/Orbita.blend'),load_ui=False)
sc=bpy.context.scene
M={m.name:m for m in bpy.data.materials}
exec(base[base.index('def paint'):base.index("paint('Marfil'")])

random.seed(81)
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.get_devices()
for gpu in pref.devices:gpu.use=gpu.type=='OPTIX'
sc.cycles.device='GPU' if any(gpu.use for gpu in pref.devices) else 'CPU'
print('Device',sc.cycles.device,flush=True)
sc.cycles.samples=34;sc.cycles.max_bounces=6;sc.cycles.use_denoising=True
sc.render.resolution_x=1440;sc.render.resolution_y=810
sc.render.use_persistent_data=True
for k,c,r,m in [('Welting','bc7143',.48,0),('Merlot','771e2c',.66,0),('Lino','dec299',.7,0),('Piel','812f20',.36,0),('Cobre','a57b45',.31,.65),('Gres','154b55',.3,0),('Hueso','e7d8b6',.4,0),('Cromo','99acb1',.21,.85),('Oxford','10181c',.46,.25),('Coral','c74923',.34,0),('Oro','c79948',.3,.52),('Perla','d2b88b',.45,0),('Tinta08','163646',.52,0),('Granito','757775',.42,0),('Latte','ab7a43',.34,0),('Esfera','214c69',.16,.19),('Jaspe','8e291c',.17,.23),('Onix','1b2029',.15,.22)]:
 paint(k,c,r,m,0,45 if m==0 else 0)
paint('Lector','ffcf91',e=2.3)
def pipe(k,points,r,n=1):
 o=tube(k,points,r);o.data.bevel_resolution=n;return o
def sp(a,p):return copysign(abs(a)**p,a)
def smooth(o):
 for f in o.data.polygons:f.use_smooth=True
 return o
def rings(k,rows):
 N=len(rows[0]);f=[]
 for j in range(len(rows)-1):
  for i in range(N):
   a=j*N+i;b=j*N+(i+1)%N;f.append((a,b,b+N,a+N))
 f.extend([tuple(reversed(range(N))),tuple(range((len(rows)-1)*N,len(rows)*N))])
 return smooth(mesh(k,sum(rows,[]),f))
def rev(k,x,y,z,profile,N=32):
 return rings(k,[[(x+r*cos(a*tau/N),y+r*sin(a*tau/N),z+h) for a in range(N)] for h,r in profile])
def pad(k,x,y,z,w,d,h,tilt=0,turn=0,seam='Welting',back=False,N=28):
 def loc(a,b,c):
  if back:b+=.065*(2*a/w)**2
  return (x+a*cos(turn)-(b-c*tilt)*sin(turn),y+a*sin(turn)+(b-c*tilt)*cos(turn),z+c)
 rows=[]
 for t in [-1.56,-1.34,-.92,-.45,-.166,0,.166,.45,.92,1.34,1.56]:
  row=[]
  for i in range(N):
   u=i*tau/N;f=cos(t)**.39
   a=w*.5*sp(cos(u),.36)*f;b=d*.5*sp(sin(u),.46)*f;c=h*.5*sp(sin(t),.48)
   if back:c-=.043*(a*2/w)**2*max(0,sin(t))
   row.append(loc(a,b,c))
  rows.append(row)
 rings(k,rows)
 if seam:
  if back:
   pts=[r[0] for r in rows]+[r[N//2] for r in reversed(rows)]
   for j in [0,N//2]:pipe(seam,[r[j] for r in rows],.005,1)
   return
  else:pts=rows[7]
  pipe(seam,pts+[pts[0]],.004,0)
def roundline(k,x,y,z,r,b,axis=0,N=32):
 pipe(k,[(x+r*cos(i*tau/N),y+r*sin(i*tau/N)*(axis==0),z+r*sin(i*tau/N)*(axis==1)) for i in range(N+1)],b,1)
# Retirar los asientos, las bolas y las lámparas que se sustituyen
for o in list(sc.objects):
 if o.type not in ['MESH','CURVE']:continue
 k=o.data.materials[0].name;x,y,z=o.location
 if (k=='Butaca' or (k in ['Cine','Laton'] and 69<y<83 and z>.5) or
 (k=='Red' and 71<x<73 and z<1.3) or (k=='Iron' and 72<x<73 and z>.5) or
 (k=='Vino' and 50<y<54 and 4<abs(x-55)<6 and z>.2) or
 (k=='Tulipa' and abs(x-55)>1) or
 (k in ['Red','Blue','Iron'] and o.type=='MESH' and x==0 and o.data.vertices and 66<o.data.vertices[0].co.x<75 and o.data.vertices[0].co.z<2.8)):
  bpy.data.objects.remove(o,do_unlink=True)
# Sala de proyección
for row in range(10):
 y=69.85+1.36*row
 for s in [-1,1]:
  for j in range(9):
   x=55+s*(1.33+.825*j)
   pad('Butaca',x,y+.16,.48,.713,.62,.18,.04,seam='Merlot',N=20)
   pad('Merlot',x,y-.144,.783,.735,.185,.924,.134,seam='Butaca',back=True,N=32)
   pad('Butaca',x,y-.017,.823,.63,.127,.66,.126,seam=None,back=True,N=28)
   pad('Oxford',x,y-.233,.715,.626,.061,.678,.134,seam=None,back=True,N=20)
   box('Cobre',x,y-.289,.953,.117,.012,.05,.004)
   label('Oxford',str(9-j if s<0 else 10+j),x,y-.297,.953,.037)
   xx=x+s*.41
   rev('Oxford',xx,y+.316,.725,[(0,.047),(.012,.049),(.014,.041),(.002,.038)],16)
   if j==0:
    box('Cobre',x-s*.41,y-.148,.45,.084,.013,.105,.006)
    label('Lino',chr(65+row),x-s*.41,y-.157,.45,.07)
for s in [-1,1]:
 for y in [72,78,84]:
  box('Oxford',55+s*9.41,y,4.87,.57,.72,1.1,.076)
  for z,r in [(4.73,.227),(5.14,.097)]:
   pipe('Negro',[(55+s*9.14,y,z),(55+s*9.108,y,z)],r,5)
   pipe('Cromo',[(55+s*9.108,y,z),(55+s*9.101,y,z)],r*.86,5)
   pipe('Oxford',[(55+s*9.101,y,z),(55+s*9.097,y,z)],r*.8,5)
 for y in [70.5,73.5,76.5,79.5,82.5,85.5]:
  for j in range(9):box('Cine',55+s*9.779,y+(j-4)*.24,4.92,.082,.226,3.98,.023)
for z in [7.28,7.36,7.46]:
 pipe('Oro',[(48,87.08,z),(62,87.08,z)],.013)
# Hotel
for s in [-1,1]:
 for y in [40.85,44.86,48.87,55.22,59.22,63.22]:
  yy=y+.93;x=55+s*1.694
  rev('Tulipa',x,yy,1.65,[(0,.133),(.04,.137),(.18,.112),(.36,.118),(.4,.13)])
  for a in range(8):
   pipe('Cobre',[(x+cos(a*pi/4)*r,yy+sin(a*pi/4)*r,z) for z,r in [(1.65,.134),(1.69,.14),(1.83,.117),(2.01,.12),(2.05,.132)]],.004)
  for z in [1.65,2.05]:rev('Oro',x,yy,z,[(-.014,.141),(.014,.141),(.021,.116)])
  for z in [1.47,.888]:
   for k,r,u in [('Oro',.022,1.721),('Oxford',.012,1.715)]:
    pipe(k,[(55+s*(u+.01),y if z>1 else y+.405,z),(55+s*u,y if z>1 else y+.405,z)],r,4)
  for t in [-1,1]:
   box('Nogal',55+s*1.785,y+t*.626,1.18,.114,.106,2.36,.018)
  box('Nogal',55+s*1.785,y,2.347,.13,1.39,.084,.015)
  for z in [2.403,2.438]:box('Cobre',55+s*1.795,y,z,.119,1.38,.014,.005)
 for y in [50.86,53.14]:
  sign=1 if y>52 else -1
  X=55+4.86*s
  pad('Vino',X,y,.36,1.32,.725,.25)
  pad('Merlot',X,y+sign*.257,.754,1.27,.233,.76,.09,pi if sign>0 else 0,back=True)
  for t in [-1,1]:
   pad('Vino',X+t*.255,y-sign*.085,.519,.506,.568,.153)
   pad('Merlot',X+t*.583,y,.578,.194,.74,.38)
   for a in [-1,1]:rev('Cobre',X+t*.58,y+a*.25,.015,[(0,.043),(.051,.046),(.124,.032)])
 X=55+s*4.9
 rev('Cobre',X,52.235,.56,[(0,.113),(.02,.115),(.042,.07),(.068,.028),(.37,.017)])
 rev('Lector',X,52.235,.852,[(0,.18),(.012,.18),(.243,.091)])
 for z,r in [(.851,.18),(1.095,.092)]:roundline('Oro',X,52.235,z,r,.006)
 area((X,52.235,.836),(X,52,.56),.25,.25,5,(1,.55,.18))
 for zz in [.049,.071]:box('Oro',55+s*6.37,52,2.18+zz,.026,2.8,.009)
# Balneario
for s in [-1,1]:
 for y in range(12,38,5):
  x=55+s*6.2
  for z,w,h,k in [(.068,.99,.132,'Gres'),(.189,.944,.034,'Cromo'),(3.79,.98,.127,'Marfil'),(3.87,1.016,.057,'Gres')]:
   box(k,x,y,z,w,w,h,.014)
  if y<37:
   for side in [-1,1]:
    for k,r,b in [('Gres',.061,.035),('Hueso',.128,.021)]:
     pipe(k,[(x+side*.418,y+2.5+(2.04+r)*cos(i*pi/56),3.87+(1.55+r)*sin(i*pi/56)) for i in range(57)],b)
 for y in [15,26,32]:
  for off in [-.29,.29]:
   rev('Cromo',55+s*5.36,y+off,.002,[(0,.091),(.016,.09),(.036,.054),(.049,.041)])
 for j in range(44):
  Y=13.25+j*.5
  box('Hueso',55+s*5.13,Y,.021,.252,.493,.045,.009)
  box('Granito',55+s*5.579,Y,.003,.195,.494,.006)
  for a in range(8):box('Piedra',55+s*5.579,Y+(a-3.5)*.061,.009,.18,.037,.012)
 for y in [17.8,29.8]:
  x=55+s*9.707
  for j in range(12):
   pipe('Coral' if j%3!=0 else 'Hueso',[(x,y+.304*cos(a*pi/48),1.68+.304*sin(a*pi/48)) for a in range(j*8,(j+1)*8+1)],.067,3)
  for t in [-1,1]:box('Cromo',x+s*.08,y+t*.231,1.86,.19,.04,.05,.007)
  box('Gres',55+s*9.842,y,.76,.04,1.1,.34,.009)
  label('Hueso','1.25  m',55+s*9.816,y,.76,.206,-s*pi/2)
for i in [-2,-1,0,1,2]:box('Gres',55+i*1.93,24,-1.341,.156,21,.012)
# Bolera
for y in [70.5,74.5,78.5,82.5]:
 pad('Piel',72.07,y,.795,2.35,.248,.761,.092,-pi/2,back=True,N=48)
 for j in [-1,0,1]:
  pad('Red',72.52,y+j*.778,.47,.77,.715,.212,0,-pi/2)
  pad('Red',72.201,y+j*.778,.85,.77,.159,.59,.109,-pi/2,back=True)
  for a in [-.19,.19]:pipe('Piel',[(72.285,y+j*.778+a,.88),(72.299,y+j*.778+a,.88)],.019,2)
 for t in [-1,1]:
  rev('Chrome',72.37,y+t*.96,0,[(0,.137),(.062,.131),(.09,.082),(.23,.079)])
  for z in [.09,.283]:box('Chrome',74.1,y,z,.492,1.81,.024,.009)
 pad('Teal',74.1,y+.69,.55,.54,.544,.36,seam=None)
 for j in range(9):box('Iron',74.1,y+.53+j*.04,.733,.27,.016,.012,.005)
 for a in [-.55,.55]:
  for z in [2.478,3.043]:box('Chrome',76.75,y+a,z,.022,1.073,.022,.005)
  for j in range(5):box('Teal',76.738,y+a-.457+j*.125,2.757,.012,.006,.477)
  for j in range(7):box('Chrome',76.763,y+a-.477+j*.024,2.543,.017,.007,.063)
  label('Ice','LANE   %02d'%(1+int((y+a-68.5)/2)),76.735,y+a,2.931,.059,-pi/2)
 for x in [69,73]:
  rev('Chrome',x,y,3.324,[(0,.074),(.051,.074),(.069,.034)])
  rev('Chrome',x,y,4.19,[(0,.04),(.073,.092),(.107,.102)])
for y in [67.15,85.85]:
 for j in range(27):
  box('Oxford',81.05+j*.525,y,2.898,.504,.067,1.64,.019)
 for j in range(4):box('Chrome',87.9,y+(.043 if y<70 else -.043),2.29+j*.039,14.18,.014,.016)
for y in [69.5+2*i for i in range(8)]:
 for j in [-1,1]:
  box('Chrome',85.49,y+j*.696,.016,20.98,.022,.023,.009)
 for j in range(9):box('Iron',94.139,y-.52+j*.13,1.327,.021,.074,.029,.008)
for j in range(25):box('Latte',68.551,73.62+j*.24,.5,.017,.036,.823,.005)
for z in [.43,.86,1.29,1.72,2.15]:
 box('Cobre',66.573,76.5,z,.026,6,.046,.006)
for y in [75,78]:
 for j in range(4):
  for i in range(5):box('Bone',68.368-j*.039,y+(i-2)*.044,1.34,.033,.036,.016,.004)
# Esferas perforadas, una malla compartida
bpy.ops.mesh.primitive_uv_sphere_add(segments=36,ring_count=22,radius=.112)
proto=smooth(bpy.context.object)
for a,b,r in [(-.024,.027,.012),(.024,.027,.012),(0,-.041,.014)]:
 bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=.121,location=(a,b,.114))
 cutter=bpy.context.object
 mod=proto.modifiers.new('Taladro','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cutter
 bpy.context.view_layer.objects.active=proto
 bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
for poly in proto.data.polygons:
 if len(poly.vertices)>5:poly.use_smooth=False
balls=[]
for k in ['Jaspe','Onix','Esfera']:
 a=proto.data.copy();a.materials.append(M[k]);balls.append(a)
bpy.data.objects.remove(proto,do_unlink=True)
def place(x,y,z):
 o=bpy.data.objects.new('Bola',random.choice(balls));sc.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler=(random.uniform(-.6,.6),random.uniform(0,1.14),random.uniform(0,6))
for y in [70.5,74.5,78.5,82.5]:
 for j in range(4):place(74.1,y-.53+j*.251,.592)
for z in [.43,.86,1.29,1.72,2.15]:
 for j in range(15):
  if (j+round(z*10))%5:place(66.38,73.75+j*.39,z+.137)

for o in list(sc.objects):
 if o.type=='CURVE' and abs(o.data.bevel_depth)>.14:o.data.bevel_resolution=12
 if o.type=='CURVE' and o.data.materials[0].name=='Bronce' and .01<o.data.bevel_depth<.08:o.data.bevel_resolution=5
 if o.type=='MESH' and o.data.materials[0].name=='Oro' and abs(o.location.x-55)>6 and abs(o.location.y-52)<.02:bpy.data.objects.remove(o,do_unlink=True)
for s in [-1,1]:
 for y in [50.52,53.48]:
  box('Nogal',55+s*6.66,y,1.34,.63,.115,2.68,.016)
  box('Oro',55+s*6.33,y,1.34,.016,.018,2.65)
 for z in [.45,.78,1.13,1.48,1.83,2.18,2.56]:
  box('Nogal',55+s*6.66,52,z,.614,2.86,.057,.006)
  box('Oro',55+s*6.348,52,z,.012,2.88,.008)
 for t in [-1,1]:
  y=52+t*1.508
  for x in [55+4.91*s]:
   box('Cobre',x,y,1.896,1.22,.066,.984,.019)
   box('Hueso',x,y-t*.035,1.896,1.15,.011,.907)
   box('Tinta08',x,y-t*.043,1.896,.97,.008,.755)
   for j in range(19):
    h=.09+.42*(.5+.49*sin(.45*j+1.6*s))
    box('Latte',x+(j-9)*.048,y-t*.049,1.56+h/2,.045,.006,h)
   pipe('Perla',[(x+.16*s,y-t*.051,2.09),(x+.16*s,y-t*.056,2.09)],.121,8)
for y in [70.5,74.5,78.5,82.5]:
 for i in [-1,1]:
  pipe('Chrome',[(74.1+i*.094,y-.85,.39),(74.1+i*.094,y-.85,.50)],.022)

for k in ['Ash','Latte','Nogal','Vino','Piel','Rug','Merlot','Red','Butaca','Jaspe','Esfera','Onix','Agua','Bosque']:
 m=M[k];n=m.node_tree.nodes;L=m.node_tree.links.new;s=n.get('Principled BSDF')
 c=s.inputs[0].default_value[:]
 tex=n.new('ShaderNodeTexCoord');u=n.new('ShaderNodeTexNoise');u.inputs['Detail'].default_value=5
 scale=n.new('ShaderNodeVectorMath');scale.operation='MULTIPLY'
 L(tex.outputs['Object'],scale.inputs[0]);L(scale.outputs[0],u.inputs[0]);u.inputs[2 if False else 'Scale'].default_value=1
 scale.inputs[1].default_value=(3,103,23) if k in ['Ash','Latte'] else (65,27,3) if k=='Nogal' else (24,16,30) if k in ['Esfera','Jaspe','Onix'] else (2.6,4.7,3) if k=='Agua' else (166,166,166)
 u.inputs['Distortion'].default_value=2.3 if k in ['Jaspe','Esfera','Onix'] else .26
 mix=n.new('ShaderNodeMixRGB');mix.inputs[1].default_value=tuple(x*.29 for x in c[:3])+(1,);mix.inputs[2].default_value=tuple(x*1.25 for x in c[:3])+(1,)
 L(u.outputs[0],mix.inputs[0]);L(mix.outputs[0],s.inputs[0])
 bump=n.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00067;bump.inputs['Strength'].default_value=.25
 L(u.outputs[0],bump.inputs['Height']);L(bump.outputs[0],s.inputs['Normal'])
 if k=='Agua':
  bump.inputs['Distance'].default_value=.055;bump.inputs['Strength'].default_value=.49
  s.inputs['Transmission Weight'].default_value=.39;s.inputs['IOR'].default_value=1.333;s.inputs['Roughness'].default_value=.071
 if k in ['Merlot','Butaca','Vino']:s.inputs['Sheen Weight'].default_value=.24
 if k in ['Ash','Onix','Esfera','Jaspe','Red']:s.inputs['Coat Weight'].default_value=.32
views=[
('Bolera',(70.35,71.88,1.56),(76,74.62,1.18),.35),
('Cine',(54.36,69.28,1.57),(57,82,2.7),.45),
('Hotel',(54.45,42.34,1.56),(55.58,47.76,1.54),.18),
('Piscina',(49.52,16.33,1.58),(55.1,23.73,2.1),-.29),
('Lectura',(56.88,51.57,1.56),(60.5,52.26,1.28),.48),
('Butacas',(54.7,76.26,1.52),(52.5,75.2,.9),.77),
('Bolas',(73.41,73.43,1.27),(74.12,74.51,.64),.33),
('Orilla',(51.85,10.48,1.6),(55.75,22.69,2),-.32),
('Alquiler',(71.34,72,1.56),(67,76,1.48),.46)]
cam=sc.camera
for name,p,q,ev in views:
 cam.location=p;cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.data.lens=17.2
 sc.view_settings.exposure=ev
 sc.render.filepath=str(D/(name+'.png'))
 if name=='Bolera':bpy.ops.wm.save_as_mainfile(filepath=str(D/'Salas.blend'))
 bpy.ops.render.render(write_still=True)
