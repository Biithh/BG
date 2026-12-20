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
exec(src.replace('parents[1]','parents[2]'))
res=root/'Assets/Resources'
for y,d in [(-8.5,7),(0,6),(10.5,11)]:wall(18,y,.22,d,5.6)
for y in [-4,4]:wall(18,y,.22,2,.5,2.3)
box('Terrazo',25,0,-.1,14,12,.2)
roof(25,0,14,12,3.8)
for y in [-6,6]:wall(25,y,14,.22,3.8)
wall(32,0,.22,12,3.8)
wall(23,0,6,.25,3.8)
wall(29,2.9,.25,6,3.8)
for x in [19,22,26,30]:
 for y in [-3.6,3.6]:lamp(x,y,3.8, int(y>0))
lamp(30.5,0,3.8,1)
lamp(-3.3,4.35,5.6)
lamp(-10,12.2,2.8,1)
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
def obj(k,mesh,r=0):
 o=bpy.data.objects.new(k,mesh);S.collection.objects.link(o);mesh.materials.append(M[k])
 if r:
  mod=o.modifiers.new('Canto','BEVEL');mod.width=r;mod.segments=4;mod.harden_normals=True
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
 bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=(q-p).length,location=(p+q)/2)
 o=bpy.context.object;o.rotation_euler=(q-p).to_track_quat('Z','Y').to_euler();o.data.materials.append(M[k]);o.name=k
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
for k,x,y,z,w,d,h in B:
 if k in ['Neon','Frio'] and (x,y) in off:k='Apagada'
 if k=='Metal' and w==.035 and h==1:rod(k,(x,y,z-.5),(x,y,z+.5),.016);continue
 cube(k,x,y,z,w,d,h,.025 if k in ['Papel','Roble'] else .004)
for x,y,z,c in L:
 if (x,y) in off:continue
 a=bpy.data.lights.new('Tubo','AREA');a.shape='RECTANGLE';a.size=1.09;a.size_y=.48
 a.energy=16 if z>4 else 11
 if x>18:a.energy=24
 if x==-3.3:a.energy=28
 if x==-10 and y==12.2:a.energy=10
 a.color=(.68,.88,1) if c else (1,.83,.57)
 o=bpy.data.objects.new('Tubo',a);S.collection.objects.link(o);o.location=(x,y,z+.05)

# Arcos del pasaje
for x in [20,24,28]:
 for y in [-5.35,-1.85]:
  rod('Yeso',(x,y,0),(x,y,2.4),.26);rod('Terrazo',(x,y,0),(x,y,.27),.31)
  rod('Yeso',(x,y,2.1),(x,y,2.25),.34)
  solids.append([x,1.15,y,.55,2.3,.55])
 for i in range(40):
  def profile(j):
   t=pi*j/40
   return -3.6+1.49*cos(t),2.21+1.15*sin(t)
  pts=[(x+u,v,z) for u in [-.235,.235] for v,h in [profile(i),profile(i+1)] for z in [h,3.8]]
  m=bpy.data.meshes.new('Dovela');m.from_pydata(pts,[],[(0,2,3,1),(4,5,7,6),(0,4,6,2),(1,3,7,5)]);obj('Yeso',m)
 for y,d in [(-5.55,.92),(-1.05,2.13)]:cube('Yeso',x,y,3,.47,d,1.6)
for x in range(19,32):
 cube('Metal',x,0,.001,.006,12,.002)
for y in range(-5,6):cube('Metal',25,y,.001,14,.006,.002)
# Banco
for x,y in [(-3.55,4.93),(25.9,-.85)]:
 solids.append([x,.44,y,2.22,.88,.57])
 for i in range(5):cube('Roble',x,y-.22+i*.11,.45,2.24,.099,.048,.015)
 for i in range(4):cube('Roble',x,y+.24+i*.022,.59+i*.104,2.24,.045,.093,.014).rotation_euler.x=-.19
 for u in [-.86,.86]:
  X=x+u
  for v in [-.18,.18]:
   rod('Metal',(X,y+v*1.3,.035),(X,y+v,.41),.027);rod('Tinta',(X,y+v*1.3,0),(X,y+v*1.3,.045),.032)
  rod('Metal',(X,y-.255,.4),(X,y+.25,.4),.026);rod('Metal',(X,y+.24,.4),(X,y+.35,.92),.024)
  pipe('Metal',[(X,y-.18,.44),(X,y-.18,.61)]+[(X,y-.1-.08*cos(t),.61+.08*sin(t)) for t in np.linspace(0,pi/2,16)]+[(X,y+.29,.69)],.019)
  cube('Roble',X,y+.067,.713,.065,.37,.036,.017)
 for i in range(4):
  for u in [-.86,.86]:rod('Cromo',(x+u,y+.20+i*.022,.59+i*.104),(x+u,y+.23+i*.022,.59+i*.104),.006)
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
# Teléfono
cube('Metal',-10,12.79,1.42,.39,.166,.55,.045)
cube('Verde',-10,12.69,1.42,.373,.082,.527,.035)
cube('Marfil',-9.945,12.644,1.56,.177,.015,.065)
text('EXT.  203',-9.945,12.632,1.56,.033)
for j,key in enumerate('123456789*0#'):
 x=-10.003+(j%3)*.056;z=1.47-(j//3)*.054
 cube('Cromo',x,12.635,z,.046,.039,.043,.009);text(key,x,12.614,z,.026)
for i in range(6):cube('Tinta',-9.943,12.646,1.207+i*.01,.12,.01,.004)
cube('Baquelita',-10.126,12.55,1.42,.071,.089,.39,.034)
for z in [1.232,1.608]:
 rod('Baquelita',(-10.126,12.505,z),(-10.126,12.65,z),.065)
 rod('Tinta',(-10.126,12.591,z),(-10.126,12.626,z),.07)
pipe('Tinta',[(-10.126+.24*t+.009*cos(t*2*pi*57),12.56+.15*t+.009*sin(t*2*pi*57),1.206-.49*sin(pi*t)) for t in np.linspace(0,1,1250)],.004)
(out/'colisiones.json').write_text(json.dumps(solids))
cam=bpy.data.cameras.new('Vista');o=bpy.data.objects.new('Vista',cam);S.collection.objects.link(o);S.camera=o
S.render.engine='CYCLES';S.cycles.samples=14;S.cycles.max_bounces=4;S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE'
S.render.resolution_x=960;S.render.resolution_y=540;S.render.resolution_percentage=100
S.view_settings.view_transform='AgX';S.view_settings.exposure=-.85
S.world=bpy.data.worlds.new('Sin exterior');S.world.color=(0,0,0)
bpy.ops.file.pack_all()
views=[('Pasaje',(18.35,-3.85,1.53),(26,-3.13,1.6),24),('Banco',(-1.38,1.84,1.39),(-3.48,5.18,1.13),29),('Telefono',(-9.34,11.04,1.49),(-10.03,12.63,1.22),29),('Nave',(1,-5.51,1.61),(0,5,1.95),21)]
for i,(name,p,q,f) in enumerate(views):
 o.location=p;o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.lens=f
 S.render.filepath=str(out/(name+'.png'))
 if i==0:bpy.ops.wm.save_as_mainfile(filepath=str(out/'Pasaje.blend'))
 bpy.ops.render.render(write_still=True)
