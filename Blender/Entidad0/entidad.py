import bpy as b, math,random,os
from mathutils import Vector as V
from math import sin,cos,pi
random.seed(17)
r=random.uniform
p=os.path.dirname(__file__)+'/'
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.world=b.data.worlds.new('Nivel 0')
s.world.color=(.075,.061,.034)
def mat(name,c,rough=.45,glow=0):
 m=b.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
 n=m.node_tree.nodes;l=m.node_tree.links.new
 a=n.get('Principled BSDF');a.inputs['Base Color'].default_value=(*c,1);a.inputs['Roughness'].default_value=rough
 if glow:
  a.inputs['Emission Color'].default_value=(*c,1);a.inputs['Emission Strength'].default_value=glow
 else:
  t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=85;t.inputs['Detail'].default_value=5
  g=n.new('ShaderNodeTexCoord');l(g.outputs['Object'],t.inputs[0])
  u=n.new('ShaderNodeBump');u.inputs['Strength'].default_value=.45;u.inputs['Distance'].default_value=.004;l(t.outputs[0],u.inputs['Height']);l(u.outputs[0],a.inputs['Normal'])
 return m
hide=mat('Piel carbonizada',(.021,.017,.013),.42);wire=mat('Fibra húmeda',(.063,.039,.022),.32);bone=mat('Queratina',(.135,.086,.041));light=mat('Fósforo',(1,.69,.27),.4,5)
wall=mat('Ocre',(.48,.33,.111));floor=mat('Moqueta',(.19,.132,.068));trim=mat('Zócalo',(.33,.246,.136))
def tube(pts,w,m=hide):
 c=b.data.curves.new('Fibra','CURVE');c.dimensions='3D';c.resolution_u=8;c.bevel_depth=1;c.bevel_resolution=2;c.use_fill_caps=True
 t=c.splines.new('BEZIER');t.bezier_points.add(len(pts)-1)
 for a,v,d in zip(t.bezier_points,pts,w):
  a.co=v;a.radius=d;a.handle_left_type=a.handle_right_type='AUTO'
 o=b.data.objects.new(m.name,c);s.collection.objects.link(o);c.materials.append(m)
def limb(q,w,k=10):
 tube(q,w)
 for i in range(k):
  a=i*2*pi/k;pts=[]
  for j,(v,d) in enumerate(zip(q,w)):
   axis=(V(q[min(j+1,len(q)-1)])-V(q[max(0,j-1)])).normalized()
   x=axis.cross(V((0,1,.05))).normalized();y=axis.cross(x)
   a+=r(-.6,.6);pts.append(V(v)+d*r(.87,1.22)*(cos(a)*x+sin(a)*y))
  tube(pts,[min(d*.21,r(.003,.012)) for d in w],random.choice([hide,wire,hide]))
limb([(0,0,1.05),(0,.03,1.22),(.045,.054,1.46),(0,0,1.79),(-.03,-.04,1.92),(-.067,-.18,2.14)],[.045,.126,.069,.17,.109,.065],23)
for h in [-1,1]:
 def f(x,y,z):return (x*h,y,z)
 y=h*.214
 limb([f(.05,0,1.18),f(.137,.02,1.13),f(.19,y-.15,.72),f(.216,y+.09,.31),f(.25,y,.094),f(.258,y-.12,.048)],[.084,.092,.057,.032,.042,.034],14)
 for j in range(4):
  tube([f(.25,y,.085),f(.205+j*.032,y-.138,.038),f(.185+j*.045,y-.24+.016*j,.008)],[.024,.019,.004],hide)
 limb([f(.02,0,1.84),f(.262,.012,1.869),f(.35,-.021,1.70),f(.485,.12*h,1.31),f(.524,-.05,1.165),f(.59,-.18,.77+h*.09),f(.585,-.215,.665+h*.09)],[.088,.093,.063,.041,.052,.025,.048],15)
 for i in range(5):
  x=.52+i*.031;z=.655+h*.09;d=[.163,.262,.315,.285,.23][i]
  limb([f(.58,-.21,z+.04),f(x,-.25,z-.04),f(x+(i-2)*.027,-.305,z-d*.62),f(x+(i-2)*.018,-.36,z-d),f(x-.04,-.394,z-d+.021)],[.019,.015,.011,.007,.0008],2)
 for j in range(7):
  z=1.84-j*.057;x=.221-abs(j-2)*.018
  tube([f(.024,.08,z),f(x,.01,z-.06),f(x*.83,-.126,z-.115),f(.018+j*.009,-.157+j*.009,z-.16)],[.022,.025,.018,.002],wire if j%2 else hide)
 for i in range(10):
  x=r(.09,.31)
  tube([f(x,0,1.85),f(x+.092,-.008,r(1.33,1.78)),f(.416,.09*h,1.51)],[.006,.002,.004])
# tilted split cranial shell
def head(x,y,z):return (-.075+x*.968+z*.25,-.235+y,2.267+z*.968-x*.25)
for h in [-1,1]:
 for i in range(27):
  a=i*pi/26
  pts=[head(h*(.015+.018*sin(t)+.137*sin(t)*sin(a)),.154*sin(t)*cos(a),.219*cos(t)) for t in [.04,.41,.88,1.48,2.06,2.58,3.11]]
  tube(pts,[.016,.019,.021,.022,.018,.014,.006],random.choice([hide,hide,wire]))
 for j in range(19):
  z=r(-.18,.18)
  tube([head(h*.11,0,z*.6),head(h*r(.138,.19),r(-.06,.06),z),head(h*r(.14,.28),.09,z-r(.035,.31))],[.008,.004,.0004])
 for j in range(9):
  z=.144-j*.034
  tube([head(.06*h,-.138,z),head(.017*h,-.166,z-.014),head(.003*h,-.164,z-.032)],[.01,.006,.001],bone)
tube([head(0,-.163+.043*(z/.155)**2,z) for z in [-.147,-.07,0,.07,.155]],[.001,.009,.012,.008,.001],light)
b.ops.object.select_all(action='SELECT');b.context.view_layer.objects.active=o=list(s.objects)[0]
b.ops.object.convert(target='MESH');b.ops.object.join();o=b.context.object;o.name='El Filamento • Nivel 0';b.ops.object.shade_smooth()
print('Mesh',len(o.data.polygons),o.dimensions)
stage=b.data.collections.new('Estudio • ocultar para exportar');s.collection.children.link(stage)
def move(o):
 stage.objects.link(o);s.collection.objects.unlink(o)
def box(x,y,z,w,d,h,m):
 b.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));a=b.context.object;a.dimensions=(w,d,h);a.data.materials.append(m);move(a)
box(0,0,-.06,20,20,.12,floor)
for x,y,w in [(-2,1.67,4.6),(3.3,2.5,4),(0,6,12)]:
 box(x,y,1.7,w,.45,3.4,wall);box(x,y-.01,.055,w,.48,.11,trim)
for i in range(-9,10):
 for j in range(-5,9):box(i*.61,j*1.22,3.26,.604,1.214,.04,trim)
def lamp(pos,target,power,size,color):
 b.ops.object.light_add(type='AREA',location=pos);a=b.context.object;move(a);a.data.energy=power;a.data.shape='DISK';a.data.size=size;a.data.color=color;a.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
lamp((-1.4,-1.3,3.19),(0,0,1.4),165,1.6,(1,.84,.55));lamp((.88,1,2.95),(0,0,1.65),255,1.15,(.77,1,.87));lamp((1,-3,1.5),(0,0,1.4),55,2,(1,.93,.8))
b.ops.object.camera_add();a=b.context.object;move(a);s.camera=a
def cam(pos,aim,l):
 a.location=pos;a.rotation_euler=(V(aim)-V(pos)).to_track_quat('-Z','Y').to_euler();a.data.lens=l
cam((1.05,-5.22,1.33),(0,0,1.26),62)
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True;s.render.resolution_percentage=100;s.render.resolution_x=850;s.render.resolution_y=1100
s.view_settings.look='AgX - Medium High Contrast'
b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
b.ops.wm.save_as_mainfile(filepath=p+'Filamento.blend')
def render(name):
 s.render.filepath=p+name+'.png';b.ops.render.render(write_still=True)
render('Filamento')
cam((.68,-1.97,2.21),(-.064,-.19,2.194),72);s.render.resolution_x=1000;s.render.resolution_y=840;render('Rostro')
