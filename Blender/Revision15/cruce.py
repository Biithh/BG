import bpy,sys,json
from mathutils import Vector
from pathlib import Path
d=Path(bpy.data.filepath).parent
lay=d/'layout.json'
data=json.loads(lay.read_text())
extra={"Cruce":[[20.57,13.18,1.61],[24.57,15.2,1.05]],"Pasos":[[16.7,13.18,1.61],[21.5,14.53,1.23]],"PasilloEste":[[20.03,13,1.61],[29,13,1.37]]}
data['views'].update(extra)
lay.write_text(json.dumps(data))
scene=bpy.context.scene
for name,(p,t) in extra.items():
    c=scene.camera
    c.location=p
    c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    c.data.dof.focus_distance=(Vector(t)-Vector(p)).length
    scene.render.filepath=str(d/'Vistas'/(name+'.png'))
    bpy.ops.render.render(write_still=True)
