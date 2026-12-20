from pathlib import Path
import bpy,math,numpy as np,random
from math import *
from mathutils import Vector
D=Path(__file__).parent
base=(D.parent/'Revision06/palacio.py').read_text(encoding='utf8')
bpy.ops.wm.open_mainfile(filepath=str(D.parent/'Revision06/Palacio.blend'),load_ui=False)
sc=bpy.context.scene
M={m.name:m for m in bpy.data.materials}
exec(base[base.index('def paint'):base.index("paint('Marfil'")])
solids=[]
def solid(x,y,z,w,d,h):solids.append([x,z,y,w,h,d])
def slab(k,x,y,z,w,d,h,r=0):
 solid(x,y,z,w,d,h)
 return box(k,x,y,z,w,d,h,r)
for ob in list(sc.objects):
 x,y,z=ob.location
 if abs(y-78)<.01 and ((abs(x-65)<.01 and abs(z-4)<.01) or (abs(x-64.78)<.01 and z<.3)):
  bpy.data.objects.remove(ob,do_unlink=True)
for a,b in [(67,69.55),(71.45,81.55),(83.45,89)]:
 slab('Muro',65,(a+b)/2,4,.34,b-a,8)
 for z in [.16,.23]:box('Bronce',64.78,(a+b)/2,z,.24,b-a,.05)
for key,col,r,m,e in [('Teal','154448',.42,0,0),('Bone','e4d7ba',.44,0,0),('Rug','283440',.88,0,0),('Ash','d69753',.26,0,0),('Iron','192027',.31,.5,0),('Chrome','adbdbe',.25,.78,0),('Red','a62e24',.32,0,0),('Amber','ff9947',.3,0,5),('Ice','c6f6f5',.3,0,4),('Pin','f7edd8',.22,0,0),('Blue','166487',.18,.2,0),('Stripe','e98538',.4,0,0)]:
 paint(key,col,r,m,e,0 if e else 48)
for y in [70.5,82.5]:
 box('Muro',65,y,5.2,.34,1.9,5.6)
 for j in [-1,1]:box('Chrome',65,y+j*.933,1.2,.39,.045,2.4,.009)
 box('Iron',64.79,y,2.64,.11,1.82,.38,.025)
 label('Amber','B O L E R A',64.72,y,2.64,.205,-pi/2)
 box('Iron',65,y,2.4,.39,1.91,.06)
 box('Rug',65.07,y,-.066,.2,1.9,.13)
slab('Rug',70.085,76.5,-.102,9.83,19,.2)
slab('Ash',85.5,76.5,-.10,21,19,.2)
box('Iron',80.5,76.5,4.4,31,19,.2)
slab('Teal',96,76.5,2.15,.22,19,4.3)
for y in [67,86]:
 slab('Teal',80.5,y,2.15,31,.2,4.3)
 s=1 if y==67 else -1
 for z,k,h in [(.15,'Iron',.3),(1.6,'Stripe',.24),(1.81,'Bone',.07),(1.92,'Red',.08),(3.8,'Iron',.9)]:
  box(k,80.5,y+s*.11,z,31,.04,h)
for x in range(66,96,2):box('Teal',x,76.5,4.24,.05,19,.13)
for y in [68,73,78,83,85]:tube('Chrome',[(65.2,y,4.12),(95.9,y,4.12)],.045)
def lathe(k,x,y,z,profile,N=24):
 pts=[(x+r*cos(i*tau/N),y+r*sin(i*tau/N),z+h) for h,r in profile for i in range(N)]
 faces=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(len(profile)-1) for i in range(N)]
 o=mesh(k,pts,faces)
 for p in o.data.polygons:p.use_smooth=True
 return o
def ball(x,y,z,k):
 lathe(k,x,y,z,[(.112*sin(i*pi/16),.112*cos(i*pi/16)) for i in range(-8,9)])
 for a,b in [(-.024,.02),(.024,.02),(0,-.04)]:lathe('Iron',x+a,y+b,z+.105,[(0,.012),(.003,.011),(.004,0)],12)
for i in range(8):
 y=69.5+i*2
 for j in [-1,1]:
  box('Iron',85.5,y+j*.82,.011,21,.29,.022,.009)
  box('Teal',85.5,y+j*.982,.05,21,.056,.1,.017)
 for j in range(-3,4):
  x=78+.18*abs(j);a=y+j*.17
  mesh('Iron',[(x,a-.03,.004),(x+.19,a,.004),(x,a+.03,.004)],[(0,1,2)])
 for j in range(4):
  for t in range(j+1):
   x=92.9+.27*j;a=y+(t-j/2)*.31
   lathe('Pin',x,a,0,[(0,.031),(.045,.054),(.11,.061),(.16,.049),(.215,.028),(.26,.021),(.31,.025),(.345,.033),(.37,.026),(.38,0)],16)
   for z in [.24,.27]:lathe('Red',x,a,z,[(0,.025),(.012,.025)],16)
 box('Iron',95,y,2.66,1.4,2,3.32)
 box('Teal',94.25,y,1.97,.16,1.98,1.89,.03)
 box('Amber',94.15,y,1.11,.04,1.9,.05)
 label('Ice',f'{i+1:02}',94.14,y,1.99,.84,-pi/2)
 if i%2==0:
  for x in [77,84,91]:
   box('Iron',x,y+1,3.76,.44,3.37,.15,.035)
   for dx in [-.11,.11]:box('Ice',x+dx,y+1,3.67,.065,3.17,.04,.019)
   area((x,y+1,3.59),(x,y+1,0),.44,3.2,165,(.66,.92,1))
  for x in [76.85,77.15]:tube('Iron',[(x,y+1,2.8),(x,y+1,4.3)],.035)
  box('Iron',77,y+1,2.76,.44,2.29,.68,.054)
  for dy in [-.55,.55]:
   box('Teal',76.77,y+1+dy,2.76,.034,1.04,.55,.013)
   label('Ice','– – –   0',76.741,y+1+dy,2.76,.157,-pi/2)
slab('Iron',95,76.5,.48,1.33,18,.96)
for y in [70.5,74.5,78.5,82.5]:
 slab('Iron',72.45,y,.19,.82,2.29,.38,.04)
 box('Red',72.45,y,.46,.88,2.35,.2,.08)
 slab('Red',72.09,y,.79,.19,2.34,.66,.085)
 for i in range(1,4):box('Iron',72.46,y-1.17+i*.585,.56,.63,.009,.006)
 slab('Iron',74.1,y,.225,.47,1.8,.45,.042)
 for dx in [-.094,.094]:tube('Chrome',[(74.1+dx,y-.87,.5),(74.1+dx,y+.87,.5)],.024)
 for j in range(4):ball(74.1,y-.53+j*.255,.58,['Blue','Red','Iron','Blue'][j])
 for x in [69,73]:
  tube('Iron',[(x,y,3.25),(x,y,4.3)],.018)
  lathe('Red',x,y,3.05,[(0,.35),(.05,.35),(.22,.14),(.24,.06),(.29,.06)])
  lathe('Amber',x,y,3.04,[(0,0),(.01,.326)])
  area((x,y,2.99),(x,y,0),.63,.63,89,(1,.52,.24))
# Mostrador de alquiler
slab('Teal',65.67,76.5,1.3,1,6,2.6,.035)
for z in [.43,.86,1.29,1.72,2.15,2.58]:
 box('Ash',66.34,76.5,z,.45,6,.05,.01)
 if z<2.5:
  for j in range(15):
   if (j+round(z*10))%5:ball(66.38,73.75+j*.39,z+.14,['Red','Iron','Blue'][j%3])
slab('Teal',68.1,76.5,.52,.84,6,1.04,.048)
box('Ash',68.1,76.5,1.09,1.03,6.17,.11,.041)
for i in range(48):box('Ash',68.53,73.56+i*.125,.53,.033,.055,.92,.008)
box('Amber',68.56,76.5,.99,.028,5.92,.025)
label('Amber','O R B I T A    /    0 8',66.26,76.5,3.09,.42,pi/2)
for y in [75,78]:
 box('Iron',68.2,y,1.24,.37,.45,.19,.035)
 box('Chrome',68.19,y,1.39,.24,.41,.16,.022)
 box('Teal',68.317,y,1.39,.018,.34,.11)
 label('Ice','00.00',68.33,y,1.39,.078,pi/2)
for y in [68,85]:
 slab('Red',70,y,.43,4,.87,.86,.09)
 box('Bone',70,y,.62,4.02,.9,.09,.028)
sc.cycles.samples=10
cam=sc.camera
for name,p,q in [('Pistas',(73.55,68.94,1.57),(85,75,1.62)),('Alquiler',(71.34,72,1.56),(67,76,1.48)),('Paso',(63.93,70.5,1.55),(69,70.5,1.69))]:
 cam.location=p;cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.data.lens=20
 sc.view_settings.exposure=.35
 sc.render.filepath=str(D/(name+'.png'))
 if name=='Pistas':bpy.ops.wm.save_as_mainfile(filepath=str(D/'Orbita.blend'))
 bpy.ops.render.render(write_still=True)

S=sc
root=D
code=(D.parent/'Revision06/exportar.py').read_text(encoding='utf8').split("S=bpy.context.scene")[-1]
code=code[code.index('from mathutils.bvhtree'):]
code=code.replace("path=root/'Blender'/'Anexo06.bin'","path=D/'Orbita.bin'").replace(" m.calc_loop_triangles()", """ if k in ['Muro','Bronce']:
  if zone!=2:continue
 elif k not in ['Teal','Bone','Rug','Ash','Iron','Chrome','Red','Amber','Ice','Pin','Blue','Stripe']:continue
 else:zone=3
 m.calc_loop_triangles()""")
exec(code)
