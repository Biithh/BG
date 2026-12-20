import bpy,math,json,sys
from math import sin,cos,pi
from mathutils import Vector
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[1]
src=(root/'Blender/edificio.py').read_text(encoding='utf8')
src=src[:src.index('# Reloj')].replace(' wall(i*18,2,.22,28,5.6)',' if i==-1:wall(-18,2,.22,28,5.6)').replace('box(\'Metal\',-10,12.76','if False:box(\'Metal\',-10,12.76')
src=src[:src.index("box('Roble',-10.13")]+src[src.index('for y in [11.4'):]
src=src[:src.index('# Cable')]+src[src.index('for x in [-16,-12'):]
src=src.replace("range(-14,-5,2)","[-14,-8,-6]")
src=src.replace('wall(2.1,4,3.5,.35,2.55)','wall(4.6,-.99,.23,3.16,2.55)')
src=src.replace(" wall(0,2+i*14,36,.22,5.6)", """ if i<0:
  for xx in [-9.6,9.6]:wall(xx,-12,16.8,.22,5.6)
  wall(0,-12,2.4,.22,2.84,2.76)
 else:
  wall(14,16,8,.22,5.6)
  wall(-15.45,16,5.1,.22,5.6)
  wall(-10.65,16,1.3,.22,5.6)
  wall(-12.1,16,1.6,.22,3.33,2.27)
  for xx in [-12.9,-11.3]:box('Roble',xx,16,1.14,.074,.29,2.28,False)
  box('Roble',-12.1,16,2.27,1.67,.29,.08,False)
  wall(0,16,16,.22,5.6)
  for xx in [-9,9]:wall(xx,16,2,.22,3.05,2.55)""")
src=src.replace(' wall(i*13,6,10,.2,2.85,2.78)','').replace('wall(0,10,36,.2,2.85,2.78)','')
src=src.replace('wall(-2.7,-3.3,3.6,.32,2.55)','').replace('wall(4.6,-.99,.23,3.16,2.55)','wall(4.6,-.99,.23,3.16,5.6)')
src=src.replace('wall(i*8,0,.24,12,2.85,2.78)','wall(i*8,0,.25,12,2.8,2.8)').replace('wall(0,-6,16,.22,2.85,2.78)','wall(0,-6,16,.24,2.8,2.8)')
src=src[:src.index('for x,w in [(-16.5')]+"""
# Núcleo continuo, dos accesos laterales de 2,40 m, galería apoyada.
for y in [6,10]:
 for s in [-1,1]:
  wall(s*16.8,y,2.4,.25,5.6)
  wall(s*14.4,y,2.4,.25,3,2.6)
  for xx in [13.2,15.6]:
   box('Roble',s*xx,y,1.3,.092,.326,2.6,False)
  box('Roble',s*14.4,y,2.62,2.49,.326,.105,False)
wall(0,10,26.4,.25,5.6)
wall(0,6,16,.25,2.7)
for s in [-1,1]:wall(s*10.6,6,5.2,.25,5.6)
box('Moqueta',0,8,1.35,12,3.76,2.7)
for s in [-1,1]:
 for j in range(18):
  x=s*(13-(j+.5)*7/18)
  box('Moqueta',x,8,.075*(j+1),7/18,3.76,.15*(j+1))
  box('Remate',x+s*.165,8,.15*(j+1)+.003,.053,3.75,.008,False)
box('Roble',0,6,2.68,16,.31,.073,False)
box('Roble',0,6.21,3.74,16,.08,.08,False)
for i in range(81):
 x=-8+.2*i
 base=min(2.7,(13-abs(x))*2.7/7)
 box('Metal',x,6.21,(3.74+base)/2,.023,.023,3.74-base,False)
solids.append([0,2.98,6.2,16,1.55,.06])
for x in [-8,8]:
 box('Roble',x,0,2.8,.33,12,.127,False)
box('Roble',0,-6,2.8,16,.33,.127,False)
for s in [-1,1]:
 box('Roble',s*10.58,6,2.8,5.26,.33,.127,False)
for y in [6,10]:
 box('Roble',0,y,5.52,36,.33,.14,False)
"""+src[src.index('wall(-10,13,10,.24)'):]
src=src.replace('wall(-10,13,10,.24)','''wall(-13.95,13,2.1,.24)
wall(-8.15,13,6.3,.24)
wall(-12.1,13,1.6,.24,.53,2.27)
for x in [-12.9,-11.3]:box('Roble',x,13,1.14,.074,.29,2.28,False)
box('Roble',-12.1,13,2.27,1.67,.29,.08,False)''')
exec(src.replace('parents[1]','parents[2]'))
res=root/'Assets/Resources'
for y,d in [(-8.5,7),(0,6),(10.5,11)]:wall(18,y,.22,d,5.6)
for y in [-4,4]:wall(18,y,.22,2,.5,2.3)
box('Terrazo',25,0,-.1,14,12,.2)
roof(25,0,14,12,3.8)
for y in [-6,6]:wall(25,y,14,.22,3.8)
# Ala de vestuarios. Acceso doble por el extremo del pasaje.
for cy,dy in [(-8,2),(-5.3,1.4),(0,5.2),(5.3,1.4),(8,2)]:
 wall(32,cy,.22,dy,3.8)
for y in [-3.6,3.6]:wall(32,y,.22,2,1.35,2.45)
for s in [-1,1]:wall(32,s*6.5,.22,1,3.8)
box('Baldosa',43,0,-.1,22,18,.2)
roof(43,0,22,18,3.8)
def enlosado(x,y,w,d,h=3.8):
 box('Azulejo',x,y,h/2,w,d,h)
 box('Cenefa',x,y,1.54,w+.018,d+.018,.115,False)
 box('Cenefa',x,y,.078,w+.018,d+.018,.156,False)
for y in [-9,9]:enlosado(43,y,22,.22)
enlosado(54,0,.22,18)
enlosado(37,0,.22,5.3)
enlosado(43,0,7,.25,3.8)
enlosado(48,-5.7,.25,6.6)
enlosado(48,5.7,.25,6.6)
for x in [35,40,45,51]:
 for y in [-6,-3,3,6]:
  if x==51 and abs(y)==3:continue
  lamp(x,y,3.8,int(y<0 or x==51))
lamp(51,0,3.8,1)
for x in [39.5,46.5]:
 for y in [-4.6,4.6]:enlosado(x,y,.62,.62)

wall(23,0,6,.25,3.8)
wall(29,2.9,.25,6,3.8)
for x in [19,22,26,30]:
 for y in [-3.6,3.6]:lamp(x,y,3.8, int(y>0))
lamp(30.5,0,3.8,1)
lamp(6.48,-1.62,5.6)
lamp(-10,12.2,2.8,1)
lamp(13.9,8,5.6);lamp(-13.9,8,5.6)
# Ala de clasificación. El vestíbulo rodea un archivo central con ventanas al mostrador.
box('Moqueta',0,25,-.1,28,18,.2)
roof(0,25,28,18,3.2)
wall(0,34,28,.21,3.2)
for s in [-1,1]:
 wall(14*s,25,.22,18,3.2)
 wall(5.2*s,20.05,.22,8.1,3.2)
 wall(5.2*s,25.85,.22,.30,3.2)
 wall(5.2*s,24.9,.22,1.6,.9,2.3)
 for edge in [24.1,25.7]:box("Roble",5.2*s,edge,1.15,.27,.078,2.3,False)
 box("Roble",5.2*s,24.9,2.3,.27,1.68,.083,False)
 wall(10.3*s,23.2,7.4,.22,3.2)
 wall(5.2*s,29.9,.22,3.8,3.2)
 wall(s*8.6,29.9,6.8,.22,3.2)
 wall(s*4.33,26,1.74,.22,3.2)
 for y in [19.25,25.9,32.2]:lamp(s*9.15,y,3.2)
wall(0,26,6.92,.22,1.04)
wall(0,26,6.92,.22,1.06,2.14)
box('Roble',0,26,1.051,7.04,.58,.066)
for x in np.linspace(-3.45,3.45,7):box('Metal',x,26,1.605,.053,.138,1.1)
for x in [-3.35,0,3.35]:
 for y in [18.5,23.65,28.27,32.2]:lamp(x,y,3.2,int(y==23.65))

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
 n=24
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
off={(2,-.9),(-4,-.9),(6,3.5),(-12,-7.5),(4,12.15),(-6,3.5),(-2,3.5),(2,-4),(-6,-4),(6,-.9),(-2,8),(6,8),(-10,8),(22,-3.6),(19,3.6),(30,-3.6),(26,3.6),(-7,12.15),(13.4,0),(-9.5,0),(0,-10.5)}
off.update([(40,-6),(45,3),(35,6),(51,-6)])
for k,x,y,z,w,d,h in B:
 if k in ['Neon','Frio'] and (x,y) in off:k='Apagada'
 if k=='Metal' and w==.035 and h==1:rod(k,(x,y,z-.5),(x,y,z+.5),.016);continue
 cube(k,x,y,z,w,d,h,.025 if k in ['Papel','Roble'] else .004)
for x,y,z,c in L:
 if (x,y) in off:continue
 a=bpy.data.lights.new('Tubo','AREA');a.shape='RECTANGLE';a.size=1.09;a.size_y=.48
 a.energy=16 if z>4 else 11
 if x>18:a.energy=24
 if x>32:a.energy=18
 if x==6.48:a.energy=32
 if x==-10 and y==12.2:a.energy=18
 a.color=(.87,.91,.92) if c else (1,.88,.71)
 o=bpy.data.objects.new('Tubo',a);S.collection.objects.link(o);o.location=(x,y,z+.05)

# Arcos del pasaje
for x in [20,24,28]:
 for y in [-5.35,-1.85]:
  rod('Yeso',(x,y,0),(x,y,2.13),.26);rod('Terrazo',(x,y,0),(x,y,.27),.31)
  rod('Yeso',(x,y,2.1),(x,y,2.186),.34)
  cube('Yeso',x,y,2.197,.665,.665,.075,.009)
  solids.append([x,1.15,y,.55,2.3,.55])
 for i in range(40):
  def profile(j):
   t=pi*j/40
   return -3.6+1.49*cos(t),2.22+1.15*sin(t)
  pts=[(x+u,v,z) for u in [-.235,.235] for v,h in [profile(i),profile(i+1)] for z in [h,3.8]]
  m=bpy.data.meshes.new('Dovela');m.from_pydata(pts,[],[(0,2,3,1),(4,5,7,6),(0,4,6,2),(1,3,7,5)]);obj('Yeso',m)
 for y,d in [(-5.55,.92),(-1.05,2.13)]:cube('Yeso',x,y,3.015,.47,d,1.59,0)
for x in range(19,32):
 cube('Metal',x,0,.001,.006,12,.002)
for y in range(-5,6):cube('Metal',25,y,.001,14,.006,.002)
# Banco
for x,y in [(25.9,-.85),(-3.55,4.93)]:
 anteriores=set(S.objects)
 solids.append([x,.44,y,2.22,.88,.57])
 for i in range(5):cube('Roble',x,y-.22+i*.11,.45,2.24,.099,.048,.015)
 for i in range(4):cube('Roble',x,y+.24+i*.022,.59+i*.104,2.24,.045,.093,.014).rotation_euler.x=-.19
 for u in [-1.077,1.077]:
  X=x+u
  for v in [-.18,.18]:
   rod('Metal',(X,y+v*1.3,.035),(X,y+v,.41),.027);rod('Tinta',(X,y+v*1.3,0),(X,y+v*1.3,.045),.032)
  rod('Metal',(X,y-.255,.4),(X,y+.25,.4),.026);rod('Metal',(X,y+.24,.4),(X,y+.35,.92),.024)
  pipe('Metal',[(X,y-.18,.44),(X,y-.18,.61)]+[(X,y-.1-.08*cos(t),.61+.08*sin(t)) for t in np.linspace(0,pi/2,16)]+[(X,y+.29,.69)],.019)
  cube('Roble',X,y+.067,.713,.065,.37,.036,.017)
 for i in range(4):
  for u in [-1.077,1.077]:rod('Cromo',(x+u,y+.20+i*.022,.59+i*.104),(x+u,y+.23+i*.022,.59+i*.104),.006)
# El banco se orienta hacia la ventanilla y el reloj queda sobre el mostrador.
from mathutils import Matrix
def situar(grupo,centro,destino,angulo,escala=1):
 a=Matrix.Translation(destino)@Matrix.Rotation(angulo,4,'Z')@Matrix.Scale(escala,4)@Matrix.Translation(-Vector(centro))
 bpy.context.view_layer.update()
 for part in set(S.objects)-grupo:part.matrix_world=a@part.matrix_world
situar(anteriores,(-3.55,4.93,0),(5.31,-.85,0),pi/2)
solids[-1]=[5.31,.44,-.85,.57,.88,2.24]
anteriores=set(S.objects)
# Reloj
for k,y,r in [('Baquelita',5.81,.313),('Cromo',5.767,.294),('Marfil',5.755,.28)]:
 rod(k,(-3.5,y,2),(-3.5,5.874,2),r)
for i in range(60):
 a=i*pi/30
 cube('Tinta',-3.5+.254*sin(a),5.75,2+.254*cos(a),.008 if i%5==0 else .003,.003,.026 if i%5==0 else .011).rotation_euler.y=a
 if i%5==0:text(str(i//5 or 12),-3.5+.206*sin(a),5.747,2+.206*cos(a),.052)
for a,l,k in [(0,.224,'Tinta'),(pi/2,.154,'Tinta'),(3.9,.23,'Rojo')]:
 cube(k,-3.5+l/2*sin(a),5.735,2+l/2*cos(a),.004 if k=='Rojo' else .014,.005,l).rotation_euler.y=a
rod('Rojo',(-3.5,5.72,2),(-3.5,5.74,2),.016)
situar(anteriores,(-3.5,5.874,2),(7.87,-.6,2.22),-pi/2,.74)
# Teléfono mural. Coordenadas de fabricación en milímetros.
def P(x,d,z):return Vector((-10+x*.001,12.878-d*.001,1.43+z*.001))
def slab(k,x,d,z,w,t,h,r):
 return cube(k,*P(x,d,z),w*.001,t*.001,h*.001,r*.001)
def pin(k,x,d,z,r,t):
 return rod(k,P(x,d,z),P(x,d+t,z),r*.001)
def label(t,x,d,z,h,k='Tinta'):
 text(t,*P(x,d,z),h*.001,k)
def finish(k,col,rough,metal=0):
 m=mat(k,col,rough,metal);nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
 bs.inputs['Coat Weight'].default_value=.21
 bs.inputs['Coat Roughness'].default_value=.24
 nodes=nt.nodes;link=nt.links.new
 xyz=nodes.new('ShaderNodeTexCoord')
 for scale,lo,hi,socket in [(36,rough-.085,rough+.13,'Roughness'),(1450,0,1,'Normal')]:
  noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=3
  link(xyz.outputs['Object'],noise.inputs[0])
  if socket=='Normal':
   b=nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.21;b.inputs['Distance'].default_value=.000045
   link(noise.outputs[0],b.inputs['Height']);link(b.outputs[0],bs.inputs[socket])
  else:
   b=nodes.new('ShaderNodeMapRange');b.inputs['To Min'].default_value=lo;b.inputs['To Max'].default_value=hi
   link(noise.outputs[0],b.inputs[0]);link(b.outputs[0],bs.inputs[socket])
finish('ABS','d1c5a5',.34);finish('Granate','66231d',.25);finish('Junta','261e1b',.5)
finish('Grafito','3e3931',.32);finish('Niquel','c8b99a',.35,.72)
finish('Tecla','ede3c8',.29);finish('Goma negra','241d19',.54)
def signed(v,f):return math.copysign(abs(v)**f,v)
def loft(k,profiles,vertical=False,sub=2):
 n=64;pts=[];faces=[]
 for a,x,y,w,h,e in profiles:
  for i in range(n):
   t=2*pi*i/n;u=x+signed(cos(t),2/e)*w;v=y+signed(sin(t),2/e)*h
   pts.append(P(u,v,a) if vertical else P(u,a,v))
 for i in range(len(profiles)-1):
  for j in range(n):
   a=i*n+j;b=i*n+(j+1)%n;faces.append((a,b,b+n,a+n))
 faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
 if vertical:faces=[f[::-1] for f in faces]
 m=bpy.data.meshes.new(k);m.from_pydata(pts,[],faces);m.update();o=obj(k,m)
 for f in m.polygons:f.use_smooth=True
 mod=o.modifiers.new('Molde','SUBSURF');mod.levels=1;mod.render_levels=sub
 return o
def shell(k,rows):return loft(k,[(d,0,0,w,h,7) for d,w,h in rows])
shell('Grafito',[(0,86,126),(1,90,130),(4,92,132),(11,92,132),(12,91,131)])
shell('Junta',[(10,90,130),(14,91,131),(16,90,130)])
shell('ABS',[(13,90,130),(14,92,132),(18,93,133),(34,92,132),(47,90,130),(53,88,128),(58,83,123),(59,76,116),(59,64,100)])
# Cerco de la placa y marco de papel
def panel(k,d,x,z,w,h,b):
 loft(k,[(d+delta,x,z,w-r,h-r,11) for delta,r in [(0,1),(.4,0),(b-.6,0),(b,1),(b,3)]])
panel('Junta',58,36,0,46,109,3)
panel('Niquel',60,36,0,45,108,3)
panel('Grafito',62,36,0,43.6,106.6,3)
panel('Junta',65,36,66,34,14,2)
slab('Marfil',36,67.1,66,64,1,24,.4)
label('ARCHIVO',36,67.8,71,5)
label('2 0 3',36,67.8,61.5,10)
for z in [91,-91]:
 for x in [9,63]:
  pin('Junta',x,65,z,3.55,.55);pin('Niquel',x,65.4,z,2.95,1)
  slab('Tinta',x,66.45,z,4.4,.15,.65,.05).rotation_euler.y=x*.12+z
for j,ch in enumerate('123456789*0#'):
 x=12+j%3*24;z=30-j//3*22
 panel('Junta',65,x,z,10.7,9.7,1.2)
 loft('Tecla',[(d,x,z,w,h,5) for d,w,h in [(65,9.4,8.4),(67,9.5,8.5),(71,9.1,8.1),(72,8,7),(72.3,6,5),(72.12,3,2)]])
 label(ch,x,72.55,z,10.5)
 if ch=='5':pin('ABS',x,72.45,z-5.3,.8,.48)
for j in range(7):
 w=27-abs(j-3)**2*.67
 slab('Junta',36,65.2,-52-j*4.1,w*2,1.6,2.4,.8)
 slab('Niquel',36,65.4,-53.3-j*4.1,w*2,.4,.32,.1)
# Horquilla, apoyos y cápsulas giradas hacia la base
for sign in [-1,1]:
 z=sign*90
 pin('Grafito',-48,57,z,35,6);pin('Junta',-48,63,z,32,5)
 for x in [-81,-15]:slab('ABS',x,76,z-4,9,44,29,4)
 if sign==1:slab('Niquel',-48,80,54,49,39,9,4)
 for k,d,r,l in [('Granate',68,30,7),('Junta',75,31,1.6),('Granate',76.6,32,6),('Junta',82.6,31,.85)]:
  pin(k,-48,d,z,r,l)
# Auricular continuo con perfil ahusado y extremos acampanados
rows=[(0,127,17,14,3.3),(38,125,18,14,3.2),(54,122,19,15,3),(61,118,20,18,2.8),(67,109,23,26,2.5),(73,107,27,28,2.4),(84,106,32,27,2.2),(94,105,32,25,2.2),(105,104,29,23,2.2),(114,102,22,19,2),(120,100,14,14,2),(123,99,7,8,2),(124,99,3,4,2)]
loft('Granate',[(s*z,-48,d,w,h,e) for s,seq in [(-1,rows[:0:-1]),(1,rows)] for z,d,w,h,e in seq],True)
for x,d,z in [(-48,100,-118),(23,31,-128)]:
 for j in range(6):rod('Goma negra',P(x,d,z-j*2.7),P(x,d,z-j*2.7-3),(.0065-j*.0006))
pts=[]
for t in np.linspace(0,1,2600):
 t=float(t);a=t*pi;theta=t*2*pi*104
 center=P(-48+71*(.5-.5*cos(a)),100-69*(.5-.5*cos(a)),-132-10*t-287*sin(a))
 tangent=Vector((35.5*pi*sin(a),34.5*pi*sin(a),-10-287*pi*cos(a))).normalized()
 n=Vector((-.697,.717,0));v=tangent.cross(n)
 pts.append(center+.0044*min(1,t*45,(1-t)*45)*(cos(theta)*n+sin(theta)*v))
pipe('Goma negra',pts,.00138)
solids.append([-10,1.43,12.80,.185,.27,.15])
# Módulos de acero esmaltado, tiradores, cerraduras y bancos de vestuario
for start,y,n in [(39.85,-.41,12),(34.1,8.52,9),(43.2,8.52,8),(49.25,8.52,7)]:
 cube('Grafito',start+(n-1)*.27,y,.98,.54*n,.53,1.96,.018)
 solids.append([start+(n-1)*.27,.98,y,.54*n,1.96,.58])
 for j in range(n):
  x=start+j*.54
  k='Esmalte' if j%7 else 'EsmalteClaro'
  cube(k,x,y-.275,1.028,.528,.043,1.85,.012)
  for z in [1.71,.265]:
   for i in range(5):
    cube('Grafito',x,y-.297,z+i*.027,.316,.012,.014,.006)
    cube(k,x,y-.304,z+.007+i*.027,.326,.015,.013,.005)
  cube('Niquel',x,y-.3,1.53,.145,.018,.074,.006)
  cube('Marfil',x,y-.311,1.53,.122,.006,.056)
  text(str(100+round(start)*3+j),x,y-.316,1.53,.04)
  rod('Cromo',(x+.173,y-.3,1.1),(x+.173,y-.327,1.1),.027)
  cube('Tinta',x+.173,y-.328,1.1,.005,.004,.023)
  pipe('Cromo',[(x+.173,y-.298,1.03),(x+.173,y-.358,1.03),(x+.173,y-.358,.91),(x+.173,y-.298,.91)],.009)
  for z in [.41,1.63]:rod('Metal',(x-.249,y-.303,z),(x-.249,y-.303,z+.105),.011)
for x,y in [(41.35,-2.14),(44.8,-2.14),(36,6.35),(45,6.35)]:
 for j in range(4):cube('Roble',x,y-.165+.11*j,.47,2.64,.1,.047,.012)
 for u in [-1.12,1.12]:
  for v in [-.15,.15]:
   rod('Metal',(x+u,y+v,.025),(x+u,y+v,.422),.023)
   rod('Goma negra',(x+u,y+v,0),(x+u,y+v,.038),.029)
  cube('Metal',x+u,y,.424,.06,.42,.045)
 solids.append([x,.24,y,2.64,.48,.44])
# Duchas, mandos cerámicos y desagües
for y in [-6.4,-3.2,0,3.2,6.4]:
 pipe('Cromo',[(53.77,y,.98),(53.77,y,2.02)]+[(53.57+.20*cos(t),y,2.02+.20*sin(t)) for t in np.linspace(0,pi/2,16)]+[(53.32,y,2.22),(53.32,y,2.14)],.018)
 rod('Cromo',(53.32,y,2.08),(53.32,y,2.15),.103)
 rod('Grafito',(53.32,y,2.074),(53.32,y,2.081),.095)
 rod('Cromo',(53.77,y,.99),(53.91,y,.99),.083)
 rod('Marfil',(53.71,y,.99),(53.78,y,.99),.045)
 cube('Metal',53.17,y,.002,.24,.24,.004)
 for j in range(9):cube('Tinta',53.17,y-.08+j*.02,.004,.205,.012,.003)
for y in [-4.8,-1.6,1.6,4.8]:cube('Azulejo',52.78,y,1.05,2.22,.13,2.1,.026);solids.append([52.78,1.05,y,2.22,2.1,.13])
# Objetos de orientación en la planta original
for x,y in [(-6.9,-5.58),(7.22,2.17),(16.98,-5.43),(30.9,-5.38)]:
 rod('Metal',(x,y,.018),(x,y,.57),.168)
 rod('Cromo',(x,y,.57),(x,y,.605),.182)
 rod('Tinta',(x,y,.605),(x,y,.607),.154)
 for j in range(24):
  a=j*pi/12
  rod('Grafito',(x+.168*cos(a),y+.168*sin(a),.08),(x+.168*cos(a),y+.168*sin(a),.52),.004)
 solids.append([x,.3,y,.35,.6,.35])
for x,y,t in [(3.1,5.87,'ARCHIVO    /    203'),(-8.1,12.85,'MANTENIMIENTO'),(22,-.13,'VESTUARIOS     >')]:
 cube('Verde',x,y,1.63,1.18,.038,.226,.018)
 text(t,x,y-.023,1.63,.085,'Marfil')
 for u in [-.546,.546]:rod('Niquel',(x+u,y-.027,1.63),(x+u,y-.018,1.63),.01)
# Carrito de expedientes
x,y=11.52,-1
for u in [-.34,.34]:
 for v in [-.185,.185]:
  rod('Goma negra',(x+u,y+v-.025,.065),(x+u,y+v+.025,.065),.064)
  rod('Cromo',(x+u,y+v,.09),(x+u,y+v,1.03),.017)
 pipe('Cromo',[(x+u,y-.185,.96),(x+u,y-.185,1.07),(x+u,y+.185,1.07),(x+u,y+.185,.96)],.017)
for z in [.175,.56,.92]:cube('EsmalteClaro',x,y,z,.75,.45,.045,.009)
for i in range(7):cube('Caja' if i%2 else 'Marfil',x,y,.953+i*.016,.335,.268,.016).rotation_euler.z=.04*i
solids.append([x,.54,y,.75,1.08,.46])

# Pasamanos continuos con ménsulas, sin postes sobre las huellas
for y in [6.32,9.68]:
 for s in [-1,1]:
  pipe('Roble',[(s*13.19,y,.95),(s*13,y,.95),(s*6,y,3.65),(s*5.96,y,3.65)],.04)
  for j in range(8):
   xx=s*(13-j);zz=.95+j*2.7/7
   yy=6.125 if y<8 else 9.875
   if y<8 and abs(xx)<=8:yy=6.21
   rod('Cromo',(xx,yy,zz-.095),(xx,y,zz-.095),.014)
   rod('Cromo',(xx,y,zz-.095),(xx,y,zz),.014)
 rod('Roble',(-6,y,3.65),(6,y,3.65),.04)
 for xx in [-5,-3,-1,1,3,5]:
  yy=6.21 if y<8 else 9.875
  rod('Cromo',(xx,yy,3.55),(xx,y,3.55),.014)
  rod('Cromo',(xx,y,3.55),(xx,y,3.65),.014)
# Vitrina de anuncios del archivo con hojas bajo el descansillo
cube('Roble',-.62,5.813,1.51,2.48,.1,1.22,.024)
cube('Verde',-.62,5.756,1.51,2.37,.024,1.11)
for j in range(5):
 x=-1.52+j*.405;z=1.53+.08*sin(j*6.9)
 cube('Marfil',x,5.74,z,.30,.008,.42)
 for t in range(9):cube('Metal',x-.025,5.734,z+.09-t*.021,.18+.026*cos(j+t),.002,.004)
 cube('Rojo',x,5.731,z+.18,.021,.008,.021)
text('HORARIO   /   ARCHIVO',-.62,5.733,1.94,.075,'Marfil')

# Armarios de fichas y expedientes del depósito
for x in [-3.75,-1.24,1.24,3.75]:
 for side in [-1,1]:
  X=x+.245*side
  cube('Esmalte',X,20.78,1.05,.48,5.75,2.1,.017)
  for j in range(8):
   y=18.31+j*.7
   for k in range(5):
    z=.28+k*.391
    cube('EsmalteClaro',X+side*.24,y,z,.041,.684,.374,.013)
    cube('Marfil',X+side*.264,y,z+.077,.01,.198,.064,.002)
    cube('Metal',X+side*.28,y,z-.013,.054,.23,.033)
    cube('Tinta',X+side*.271,y,z+.077,.005,.111,.011)
 solids.append([x,1.05,20.78,1.08,2.1,5.75])
for x in [-2.7,-1.3,1.3]:
 for i in range(8):
  cube('Caja' if i%2 else 'Marfil',x,26,1.09+i*.017,.31,.25,.016).rotation_euler.z=i*.041
cube('Verde',0,26.12,2.56,3.82,.064,.379)
def cartel(s,x,y,z,k):
 text(s,x,y,z,k,'Marfil')
 name=list(S.objects)[-1]
 name.rotation_euler.z=pi
cartel('RECOGIDA    /    01 — 06',0,26.161,2.56,.158)
for x in [9.6,-9.6]:
 for i in range(5):
  cube('Roble',x,28.95+.107*i,.456,3.05,.103,.057,.013)
 for xx in [x-1.29,x+1.29]:
  for y in [28.99,29.35]:rod('Metal',(xx,y,.01),(xx,y,.44),.024)
 solids.append([x,.234,29.16,3.07,.47,.56])
# Carro de clasificación y bandejas
for x in [-9.9,10.6]:
 for y in [20,21]:
  for dx in [-.27,.27]:
   rod('Goma negra',(x+dx-.034,y,.081),(x+dx+.034,y,.081),.077)
   rod('Cromo',(x+dx,y,.112),(x+dx,y,1.027),.018)
  rod('Cromo',(x-.27,y,1.02),(x+.27,y,1.02),.017)
 for z in [.21,.53,.85]:
  cube('Esmalte',x,20.5,z,.59,1.13,.052,.016)
  for j in range(5):cube('Caja' if j%2 else 'Marfil',x,20.46,z+.043+j*.033,.34,.45,.031).rotation_euler.z=.04*j
 solids.append([x,.53,20.5,.63,1.06,1.16])
mat('Cinta','244682',.65)
# Cinta lateral oculta tras el último armario
for x in [2.03,3.05]:cube('Cinta',x,16.115,1.04,.042,.006,2.06)
cube('Cinta',2.55,16.117,2.03,1.21,.006,.048).rotation_euler.y=.022
for y in [30.44,31.54]:cube('Cinta',-13.885,y,1.04,.006,.043,2.08)
cube('Cinta',-13.884,30.99,2.036,.006,1.23,.047)

(out/'colisiones.json').write_text(json.dumps(solids))
cam=bpy.data.cameras.new('Vista');o=bpy.data.objects.new('Vista',cam);S.collection.objects.link(o);S.camera=o
S.render.engine='CYCLES';S.cycles.samples=9;S.cycles.max_bounces=4;S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE'
S.render.resolution_x=960;S.render.resolution_y=540;S.render.resolution_percentage=100
S.view_settings.view_transform='AgX';S.view_settings.exposure=-.26
S.world=bpy.data.worlds.new('Sin exterior');S.world.color=(0,0,0)
bpy.ops.file.pack_all()
for name,p,q,lens in [('Atajo',(-11.36,10.48,1.58),(-11.97,13.4,1.43),21)]:
 if name=='Escalera':p=(16.75,8.47,1.51);q=(8.3,7.69,2.21)
 o.location=p;o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.lens=lens
 S.render.filepath=str(out/(name+'.png'))
 if name=='Atajo':bpy.ops.wm.save_as_mainfile(filepath=str(out/'Conjunto.blend'))
 bpy.ops.render.render(write_still=True)
