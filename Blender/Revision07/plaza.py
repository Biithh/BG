import bpy,mathutils,pathlib
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=16
s.cycles.use_denoising=True
s.cycles.max_bounces=4
s.cycles.sample_clamp_indirect=4
s.render.resolution_x=1280
s.render.resolution_y=720
s.render.resolution_percentage=100
s.render.use_persistent_data=True
s.world=bpy.data.worlds.new('Exterior')
s.world.color=(.17,.23,.3)
def add(d,p):
 o=bpy.data.objects.new(d.name,d)
 s.collection.objects.link(o)
 o.location=p
 return o
def light(x,y,z,e,size,c):
 l=bpy.data.lights.new('Luz','POINT')
 l.energy=e
 l.shadow_soft_size=size
 l.color=c
 add(l,(x,y,z))
for x,y in [(40,156),(42,181),(10,154),(79,154),(51,240),(55,327),(211,164),(-100,198)]:
 light(x,y,473,7500,7,(.78,.9,1))
for x,y in [(112,173),(56,202),(21,195),(58,271),(95,119),(155,167),(-29,192),(48,112),(120,142),(9,139),(47,157)]:
 light(x,y,464,650,3,(1,.72,.44))
for x in [9,40,75]:
 light(x,154,450,1700,4,(1,.84,.62))
cam=s.camera=add(bpy.data.cameras.new('Vista'),(0,0,0))
cam.data.lens=18
cam.data.clip_end=1600
s.view_settings.look='AgX - Medium High Contrast'
for name,p,t in [('Plaza',(27,197,459.7),(47,142,458)),('Escaleras',(90,155,459.7),(32,133,458))]:
 cam.location=p
 cam.rotation_euler=(mathutils.Vector(t)-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(pathlib.Path.cwd()/(name+'.png'))
 bpy.ops.render.render(write_still=True)
