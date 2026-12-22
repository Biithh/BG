# Reorganiza módulos del nivel 15. Coordenadas de planta en metros.
from pathlib import Path
import bpy,bmesh,math,random,json
from mathutils import Vector,Matrix
D=Path(__file__).parent
PHD=D.parent/'Recursos'/'PolyHaven'
src=(D.parent/'Revision15'/'backrooms.py').read_text(encoding='utf8')
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
M={}
for k in ('Moqueta','Techo','Papel','Zocalo','Marco','Difusor','Apagado','Metal','Grafito','Roble','Barniz','Laton','Yeso'):
 m=M[k]=bpy.data.materials.new(k);m.use_nodes=True
 bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs['Base Color'].default_value=(.51,.45,.32,1) if k!='Metal' else (.08,.08,.07,1)
 tex=D.parent/'Revision15'/'Texturas'/(k+'.png')
 if tex.exists():
  t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(tex))
  m.node_tree.links.new(t.outputs[0],bs.inputs['Base Color'])
for a,b in [('GEO = {}','def add_mesh'),('PH_T = {}','# ------------------------------------------------ tapicer'),('def finish():','# ------------------------------------------------------------------- planta')]:
 exec(src[src.index(a):src.index(b,src.index(a))])
H=4.2
def muro(x,z,X,Z):
 box('Papel',x,z,0,X,Z,H,True)
 box('Zocalo',x-.016,z-.016,.002,X+.016,Z+.016,.092)
for x in range(0,72,6):
 for z in range(-24,0,6):
  box('Moqueta',x,z,-.11,x+6,z+6,0)
  box('Techo',x,z,H,x+6,z+6,H+.09)
COLL.extend([[36,-12,-.06,72,24,.12],[36,-12,H+.05,72,24,.1]])
muro(0,-24,.16,0);muro(71.84,-24,72,0)
for z in [-24]:
 muro(.16,z,34.85,z+.18);muro(37.15,z,71.84,z+.18)
 box('Papel',34.85,z,2.54,37.15,z+.18,H,True)
for x in [24,51.6]:
 for a,b in [(-24,-21),(-17.4,-6.9),(-3.3,0)]:muro(x,a,x+.22,b)
for x in (4.8,9.6,14.4,19.2):
 for z in (-19.2,-14.4,-9.6,-4.8):muro(x-.44,z-.44,x+.44,z+.44)
for r in [(28,-24,28.22,-18.5),(31,-18,35.1,-17.78),(39,-20.4,39.22,-14.4),(43.2,-21.6,47.4,-21.38),(46,-17.8,46.24,-12),(49,-14,51.6,-13.78),(25,-13.2,30,-12.98),(32,-14.5,32.22,-9.6),(35,-10.5,39.8,-10.28),(42.4,-12,42.62,-6.4),(28,-7,28.22,-2),(32,-5,35,-4.78),(39,-5.4,39.25,0),(46,-6.2,49,-5.98),(47,-6,47.22,-3.3),(53,-10,53.35,-9.6),(70,-16,70.35,-15.6)]:muro(*r)
for x,z in [(42,-16.8),(32.4,-2.4),(26.4,-9.6),(48,-9.6),(36,-14.4)]:muro(x-.38,z-.38,x+.38,z+.38)
# Reutiliza el plano y las piezas de la revisión 15.
import numpy as np
old=json.loads((D.parent.parent/'Assets/Backrooms15/Nivel15.json').read_text())
N=4.8
exec(src[src.index('def add_mesh'):src.index('def sweep(')])
exec(src[src.index('def prism_x'):src.index('def rounded_rect')])
exec(src[src.index('def frame('):src.index('def part(')])
exec(src[src.index('ARCHES=[]'):src.index('def doorway')])
exec(src[src.index('def envelope('):src.index('def widen()')].replace('if axis!=2 and k in','if False and k in'))
# Filtrar las antiguas bases de fluorescentes y los cercos de pasos que se ensanchan.
paredes=old['colliders'][:next(i for i,b in enumerate(old['colliders']) if b[2]<0)]
def activa(x,z):
 return any(abs(x-X)+abs(z-Z)<.03 for X,Z,*_ in old['leaves'])
vacantes=[(x,z,w<d) for x,z,y,w,d,h in paredes if abs(y-h*.5-2.16)<.001 and not activa(x,z)]
anclas=[(25.5,46),(39.5,46),(62.5,16),(41,46),(4,47),(60,47),(35,46),(40,7),(28,31),(18,28)]
with bpy.data.libraries.load(str(D.parent/'Revision15/Backrooms.blend'),link=False) as (a,b):
 b.objects=[n for n in a.objects if n.split('_')[0] in ('Grafito','Marfil','Roble','Barniz','Laton') and '_' in n]
for ob in b.objects:
 if not ob or ob.type!='MESH':continue
 k=ob.name.split('_')[0]
 bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.transform(bm,matrix=ob.matrix_world,verts=bm.verts)
 if k=='Marfil':
  anclas.extend([(v.co.x,v.co.y) for v in list(bm.verts)[::16] if .25<v.co.z<.4]);bm.free();continue
 def quitar(f):
  x,z,y=f.calc_center_median()
  if k=='Grafito':return y>2.31
  return y<2.26 and any(abs(x-X)<(.16 if v else .81) and abs(z-Z)<(.81 if v else .16) for X,Z,v in vacantes)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if quitar(f)],context='FACES')
 if bm.faces:
  me=bpy.data.meshes.new(k);bm.to_mesh(me);me.materials.append(M[k])
  o=bpy.data.objects.new(k+'_detalle',me);S.collection.objects.link(o)
 bm.free()
# Las puertas funcionales conservan la bisagra y el ancho. Mantener el acceso a la escalera.
muros=[];rodapies=[]
def tramo(x,z,w,d,a=0,b=N):
 muros.append((x-w/2,z-d/2,a,x+w/2,z+d/2,b,'Papel'))
 if a==0:rodapies.append((x-w/2-.012,z-d/2-.012,0,x+w/2+.012,z+d/2+.012,.096,'Zocalo'))
 COLL.append([x,z,(a+b)/2,w,d,b-a])
tramo(0,28,.2,56);tramo(72,28,.2,56);tramo(36,56,72.2,.2)
# El acceso sur es un vano ancho de altura completa entre ambas plantas.
tramo(15,0,30,.2);tramo(57,0,30,.2);tramo(36,0,12,.2,H,N)
for x,z,y,w,d,h in paredes:
 a=y-h/2;v=w<d
 if x in (0,72) or z in (0,56):continue
 if abs(a-2.16)<.001 and activa(x,z):
  tramo(x,z,w,d,a)
 elif abs(max(w,d)-1.53)<.001:
  arch(frame(x,z,0,math.pi/2 if v else 0),.765,a-.765,N,'Papel')
 elif abs(a-2.05)<.001:tramo(x,z,w,d,a)
 elif a<.01 and h<1:tramo(x,z,w,d,0,h)
 elif abs(a-1)<.01:COLL.append([x,z,y,w,d,h])
 elif a<.01:
  largo=max(w,d)
  if largo<.5:
   if any(abs(x-X)+abs(z-Z)<1 for X,Z,_ in vacantes):continue
  elif not any(abs(x-u)<w/2+.17 and abs(z-t)<d/2+.17 for u,t in anclas):
   if z==2 or (largo<3 and not (z in (46,48) and x<15)):continue
   if largo>5 and not (x==28 and 30<=z<=40):
    if v:d-=2.6
    else:w-=2.6
   elif int(x*7+z*13)%5<3:continue
  tramo(x,z,w,d)
# Galería, canto y zanca originales
box('Techo',28,36,2.2,52,40,2.25)
box('Papel',29.4,35.9,2.1,52,36,2.4)
prism_x('Papel',[(31.4,0),(36,0),(36,2.38)],28.1,29.4)
for x in range(32,52,4):
 for z in range(24,40,4):
  box('Papel',x-.35,z-.35,0,x+.35,z+.35,N)
  box('Zocalo',x-.365,z-.365,0,x+.365,z+.365,.1)
# Suelo continuo sin huellas de las particiones horneadas de la revisión 15.
for x in range(0,72,6):
 for z in range(0,56,6):box('Moqueta',x,z,-.10,x+6,min(56,z+6),0)
box('Moqueta',28,36,2.25,52,40,2.4)
for j in range(16):
 y0=31.4+4.6*j/16; y1=y0+4.6/16; t=(j+1)*.15
 box('Moqueta',28.3,y0-.028,t,29.2,y1,t+.008)
 box('Moqueta',28.3,y0-.006,t-.15,29.2,y0,t-.03)
envelope(muros);envelope(rodapies)
FLAT.update(('Marco','Metal','Difusor','Apagado','Metal','Grafito','Roble','Barniz','Laton','Yeso'))
for x in range(0,72,6):
 for z in range(0,56,6):box('Techo',x,z,N,x+6,min(56,z+6),N+.09)
COLL.append([36,28,N+.05,72,56,.1])
# Luminaria de chapa plegada: dos tubos T8, terminales y lamas transversales.
def luminaria(x,z,alto,encendida):
 def pieza(k,a,b,c,d,e,f):box(k,x+a,z+b,alto+c,x+d,z+e,alto+f)
 pieza('Marco',-.613,-.302,-.019,.613,.302,0)
 for s in (-1,1):
  pieza('Metal',-.612,s*.296-.009,-.092,.612,s*.296+.009,-.012)
  pieza('Marco',s*.602-.012,-.29,-.092,s*.602+.012,.29,-.015)
  pieza('Marco',-.624,s*.293-.02,-.099,.624,s*.293+.02,-.09)
  pieza('Marco',s*.6-.024,-.28,-.099,s*.6+.024,.28,-.09)
  for t in (-1,1):
   pieza('Apagado',t*.555-.022,s*.13-.024,-.079,t*.555+.022,s*.13+.024,-.018)
  for a,b,k in [(-.527,.527,'Difusor' if encendida else 'Apagado'),(-.548,-.527,'Metal'),(.527,.548,'Metal')]:
   lathe(k,[(.017,0),(.017,b-a)],Matrix.Translation((x+a,z+s*.13,alto-.052))@Matrix.Rotation(math.pi/2,4,'Y'),12)
 pieza('Metal',-.58,-.012,-.09,.58,.012,-.021)
 for t in range(-4,5):pieza('Marco',t*.12-.005,-.285,-.092,t*.12+.005,.285,-.075)
 if encendida:
  luces.append([x,z,alto])
  if z<0 or (x<18 and z<18):
   l=bpy.data.lights.new('Tubo','AREA');l.energy=110;l.shape='RECTANGLE';l.size=1.1;l.size_y=.5;l.color=(1,.94,.79)
   o=bpy.data.objects.new('Luz',l);S.collection.objects.link(o);o.location=(x,z,alto-.105)
luces=[]
for i in range(20):
 for j in range(23):
  x=1.75+i*3.5;z=-22.25+j*3.5
  if z>55:continue
  if any(abs(x-X)<w/2+.67 and abs(z-Z)<d/2+.36 and h>2 for X,Z,_,w,d,h in COLL):continue
  on=(i*17+j*7)%13!=1 and not (i>15 and j in [2,3]) and not (0<z<13 and x<26)
  luminaria(x,z,H if z<0 else N,on)
print('PANELES',len(luces),'muros',len(muros),'reservas',len(anclas))

finish()
name='plastic_monobloc_chair_01'
for fila in range(9):
 for x in [55,61.2,67.4]:
  for n in range(5):ph(name,x+.72*n,-20.5+fila*1.38,0,s=.94,coll=False)
  COLL.append([x+1.44,-20.5+fila*1.38,.42,3.54,.59,.84])
for o in PH_OBJS:o.name='Butaca'
for m in M.values():
 if m.name=='Difusor':
  bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  bs.inputs['Emission Strength'].default_value=4
  bs.inputs['Emission Color'].default_value=(1,1,.85,1)
cam=bpy.data.objects.new('Recorrido',bpy.data.cameras.new('Vista'));S.collection.objects.link(cam);S.camera=cam;cam.data.lens=23
S.render.engine='CYCLES';S.cycles.samples=4;S.cycles.use_denoising=True;S.render.resolution_x=720;S.render.resolution_y=405;S.render.resolution_percentage=100
cam.location=(36,-23,1.58);cam.rotation_euler=(Vector((39,-13,1.42))-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Salas.blend'))
(D/'planta.json').write_text(json.dumps(dict(altura=N,cajas=[dict(x=x,z=z,y=y,w=w,d=d,h=h) for x,z,y,w,d,h in COLL],luces=[dict(x=x,z=z,y=y) for x,z,y in luces])))
print(len(luces),len(PH_OBJS),len(PH_OBJS[0].data.polygons))
bpy.ops.export_scene.fbx(filepath=str(D/'Salas.fbx'),object_types={'MESH'},use_mesh_modifiers=True,mesh_smooth_type='FACE',path_mode='STRIP',axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,add_leaf_bones=False,colors_type='NONE',bake_anim=False)
S.render.filepath=str(D/'Revision.png');bpy.ops.render.render(write_still=True)


cam.location=(1.75,-22.25,2.95);cam.rotation_euler=(Vector((1.75,-22.25,4.2))-cam.location).to_track_quat('-Z','Y').to_euler();S.render.filepath=str(D/'Detalle.png');bpy.ops.render.render(write_still=True)
