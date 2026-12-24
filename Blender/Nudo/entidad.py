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
hide=mat('Piel carbonizada',(.004,.0028,.002),.36);wire=mat('Fibra húmeda',(.018,.012,.008),.29);bone=mat('Queratina',(.135,.086,.041));light=mat('Fósforo',(1,.69,.27),.4,5)
wall=mat('Ocre',(.48,.33,.111));floor=mat('Moqueta',(.19,.132,.068));trim=mat('Zócalo',(.33,.246,.136))
def tube(pts,w,m=hide):
 c=b.data.curves.new('Fibra','CURVE');c.dimensions='3D';c.resolution_u=8;c.bevel_depth=1;c.bevel_resolution=2;c.use_fill_caps=True
 t=c.splines.new('BEZIER');t.bezier_points.add(len(pts)-1)
 for a,v,d in zip(t.bezier_points,pts,w):
  a.co=v;a.radius=d;a.handle_left_type=a.handle_right_type='AUTO'
 o=b.data.objects.new(m.name,c);s.collection.objects.link(o);c.materials.append(m)

def bundle(q,w,n=5):
 tube(q,w)
 for i in range(n):
  a=r(0,6.28);z=[]
  for pt,d in zip(q,w):
   a+=r(-1.6,1.6)
   z.append(V(pt)+V((cos(a),sin(a),r(-.6,.6)))*d*r(.76,1.57))
  tube(z,[min(.009,d*r(.13,.41)) for d in w],wire if i%3==0 else hide)
bundle([(0,0,.98),(-.045,.012,1.14),(.019,.032,1.27),(-.071,.015,1.54),(.041,-.015,1.68),(.019,0,1.93),(-.042,0,2.1),(-.006,-.05,2.32)],[.024,.048,.022,.013,.028,.021,.043,.059],9)
for h in [-1,1]:
 def f(x,y,z):return (x*h,y,z)
 y=.153*h
 bundle([(0,0,1.06),f(.113,.012,1.015),f(.218,y,.93),f(.198,y-.036,.824),f(.289,y-.082,.672-h*.041),f(.271,y,.522),f(.286,y+.035,.097),f(.302,y-.02,.036),f(.34,y-.175,.012)],[.031,.025,.02,.014,.025,.018,.014,.022,.004])
 for i in range(3):
  tube([f(.275,y,.26),f(.29+i*.013,y,.046),f(.24+i*.068,y-.19,.005)],[.006,.01,.001])
 tube([f(.22,y,.875),f(.131,y-.055,.76),f(.098,y-.058,.715)],[.012,.009,.0004])
 bundle([(0,0,1.986),f(.17,0,2.079),f(.344,.018,2.086),f(.398,.006,2.112),f(.393,.006,1.938),f(.426,y*.38,1.65),f(.493,y*.5,1.18+h*.042),f(.548,y,.94),f(.647,y-.103,.425+h*.09)],[.031,.032,.029,.019,.032,.021,.012,.016,.009],7)
 for i in range(5):
  x=.647+(i-2)*.034
  tube([f(.647,y-.103,.425+h*.09),f(x,y-.13,.329+h*.09),f(x+.027+i*.012,y-.215,.15+h*.078+abs(2-i)*.042),f(x+.029+i*.018,y-.29,.127+h*.08+abs(2-i)*.043)],[.009,.006,.003,.0004])
 for i in range(3):
  tube([f(.39,0,2.06),f(.425+i*.025,y*.3,1.78),f(.44+i*.025,y*.4,1.42),f(.522,y,.996)],[.006,.002,.001,.004])
 bundle([f(.32,0,2.08),f(.218,.02,2.12),f(.034,-.02,2.125),f(.17,-.045,2.198),f(.341,-.024,2.235),f(.172,-.048,2.257),f(.017,-.085,2.24)],[.006,.016,.022,.016,.009,.014,.028],3)
for i in range(4):
 tube([(-.495,-.073,1.19+i*.012),(-.261,-.02,1.19+r(-.06,.04)),(-.011,0,1.156+i*.026)],[.004,.003,.007])
for i in range(15):
 z=r(1,1.65);x=r(-.1,.1)
 tube([(0,.02,z+.09),(x,.02,z),(x*1.35,-.014,z-.08)], [.007,.004,.0002])
# asymmetric wound coils
for j in range(48):
 z=r(-.144,.147);d=.181*(1-(z/.17)**2)**.5
 a=r(0,6.28);pts=[]
 for i in range(16):
  t=a+i*.46;u=cos(t)*d*r(.94,1.06)
  pts.append((-.052+u+.25*z,-.102+sin(t)*d*.91,2.363+z+u*.16+r(-.013,.013)))
 tube(pts,[r(.009,.025) for v in pts],wire if j%11==0 else hide)
for i in range(13):
 x=r(-.16,.16)
 tube([(x,-.15,2.38),(x*1.45,-.121,2.227),(x*1.72,-.09,r(1.89,2.22))],[.004,.0015,.00025])
b.ops.object.select_all(action='SELECT');b.context.view_layer.objects.active=o=list(s.objects)[0]
b.ops.object.convert(target='MESH');b.ops.object.join();o=b.context.object;o.name='El Nudo • Nivel 0';b.ops.object.shade_smooth()
print('Mesh',len(o.data.polygons),o.dimensions)
stage=b.data.collections.new('Estudio • ocultar para exportar');s.collection.children.link(stage)
def move(o):
 stage.objects.link(o);s.collection.objects.unlink(o)
def box(x,y,z,w,d,h,m):
 b.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));a=b.context.object;a.dimensions=(w,d,h);a.data.materials.append(m);move(a)
box(0,0,-.06,20,20,.12,floor)
for x,y,w in [(-.5,2.1,5.6),(-3.52,-.55,1.54),(3.3,2.5,4),(0,6,12)]:
 box(x,y,1.7,w,.45,3.4,wall);box(x,y-.01,.055,w,.48,.11,trim)
for i in range(-9,10):
 for j in range(-5,9):box(i*.61,j*1.22,3.26,.604,1.214,.04,trim)
def lamp(pos,target,power,size,color):
 b.ops.object.light_add(type='AREA',location=pos);a=b.context.object;move(a);a.data.energy=power;a.data.shape='DISK';a.data.size=size;a.data.color=color;a.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
lamp((-1.4,-1.3,3.19),(0,0,1.4),64,1.6,(1,.84,.55));lamp((.88,1,2.95),(0,0,1.65),162,1.15,(.77,1,.87));lamp((1,-3,1.5),(0,0,1.4),22,2,(1,.93,.8))
b.ops.object.camera_add();a=b.context.object;move(a);s.camera=a
def cam(pos,aim,l):
 a.location=pos;a.rotation_euler=(V(aim)-V(pos)).to_track_quat('-Z','Y').to_euler();a.data.lens=l
cam((0.45,-5.65,1.33),(0,0,1.26),62)
s.render.engine='CYCLES';s.cycles.samples=9;s.cycles.use_denoising=True;s.render.resolution_percentage=100;s.render.resolution_x=850;s.render.resolution_y=1100
s.view_settings.look='AgX - Medium High Contrast'
b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
box(2.555,-1.02,1.62,4.2,.93,3.24,wall);corner=b.context.object;corner.hide_render=True;corner.hide_set(True)
b.ops.wm.save_as_mainfile(filepath=p+'Nudo.blend')
def render(name):
 s.render.filepath=p+name+'.png';b.ops.render.render(write_still=True)
render('Nudo')

corner.hide_render=False;corner.hide_set(False)
cam((-.34,-6,1.53),(.24,0,1.39),28);s.render.resolution_x=1280;s.render.resolution_y=720;render('Pasillo')
corner.hide_render=True
cam((.55,-1.99,2.07),(-.032,0,2.158),69);s.render.resolution_x=960;s.render.resolution_y=880;render('DetalleNudo')
