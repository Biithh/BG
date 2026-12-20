from pathlib import Path
D=Path(__file__).parent
code=(D.parent/'Revision05/conjunto.py').read_text(encoding='utf8')
code=code[:code.index("(out/'colisiones.json')")]
code=code.replace('for y in [-9,9]:enlosado(43,y,22,.22)','enlosado(43,-9,22,.22)\nenlosado(38.5,9,13,.22)').replace('enlosado(48,5.7,.25,6.6)','enlosado(48,4.35,.25,3.90)')
exec(code)
with bpy.data.libraries.load(str(D/'Palacio.blend'),link=False) as (source,dest):
 dest.objects=list(source.objects)
for a in dest.objects:
 if a.type=='CAMERA':continue
 if abs(a.location.y-67)<.01 and abs(a.location.z-5.67)<.001:a.location.z-=.02
 S.collection.objects.link(a)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def route(points):
 for a,b in zip(points,points[1:]):
  p=Vector((*a,0));q=Vector((*b,0));v=q-p
  w=Vector((-v.y,v.x,0)).normalized()
  for offset in [-.33,0,.33]:
   for h in [.08,.44,.86,1.3,1.79]:
    hit,pt,_,_,thing,_=S.ray_cast(dg,p+w*offset+Vector((0,0,h)),v.normalized(),distance=v.length)
    if hit:raise ValueError((thing.name,pt,a,b))
   for j in range(1,int(v.length*5)):
    hit,pt,*_=S.ray_cast(dg,p+w*offset+v.normalized()*j*.2+Vector((0,0,.06)),Vector((0,0,-1)),distance=.10)
    if not hit:raise ValueError(('sin suelo',a,b,j))
 print('Paso libre',points,flush=True)
route([(50,3),(50,7.36),(48.1,7.36),(48.1,10.5),(46.7,10.5),(46.7,38.17),(55,38.17),(55,83.8)])
route([(46.97,7.36),(48.1,7.36),(48.1,10.5),(63.4,10.5),(63.4,38.17),(55,38.17)])
route([(51.2,52),(58.8,52)])
cam=bpy.data.cameras.new('Jugador');o=bpy.data.objects.new('Vestuarios',cam);S.collection.objects.link(o);S.camera=o
o.location=(48.53,6.56,1.56);o.rotation_euler=(Vector((47.59,12,1.52))-o.location).to_track_quat('-Z','Y').to_euler();cam.lens=22
S.world=bpy.data.worlds.new('Interior');S.world.color=(0,0,0)
S.render.engine='CYCLES';S.cycles.samples=10;S.cycles.max_bounces=5;S.cycles.use_denoising=True
S.render.resolution_x=1104;S.render.resolution_y=621;S.render.resolution_percentage=100
S.view_settings.view_transform='AgX';S.view_settings.exposure=-.25
S.render.filepath=str(D/'Enlace.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Cartografo06.blend'))
bpy.ops.render.render(write_still=True)