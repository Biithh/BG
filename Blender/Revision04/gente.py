import bpy,math
from mathutils import Vector,Matrix
from pathlib import Path
out=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(out/'Arquitectura.blend'),load_ui=False)
S=bpy.context.scene
for nm,loc,heading in [('Nathan',(-1.41,4.89,0),2.72),('Sophia',(1.46,4.46,0),-1.44)]:
 bpy.ops.object.select_all(action='DESELECT')
 bpy.ops.import_scene.fbx(filepath=str(out/(nm+'.fbx')))
 objects=list(bpy.context.selected_objects)
 rig=next(o for o in objects if o.type=='ARMATURE')
 mesh=next(o for o in objects if o.type=='MESH')
 parent=bpy.data.objects.new(nm,None);S.collection.objects.link(parent)
 for o in objects:
  if o.parent==None:o.parent=parent
 parent.scale=(.01,)*3;parent.rotation_euler.x=math.pi/2
 bpy.context.view_layer.update()
 def rotate(name,axis,angle):
  b=rig.pose.bones['rig:'+name]
  W=rig.matrix_world
  head=W@b.head
  b.matrix=W.inverted()@Matrix.Translation(head)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-head)@W@b.matrix
  bpy.context.view_layer.update()
 for side in ['Left','Right']:
  bone=rig.pose.bones['rig:'+side+'Arm']
  vec=rig.matrix_world.to_3x3()@(bone.tail-bone.head)
  print(side,vec);sign=1 if side=='Left' else -1
  rotate(side+'Arm','Y',sign*(1.38 if nm=='Nathan' else 1.425))
  rotate(side+'ForeArm','X',-.32 if side=='Left' else -.19)
 rotate('Neck','Z',.28 if nm=='Nathan' else -.32)
 rotate('Head','X',-.12)
 parent.rotation_euler.z=heading
 parent.location=loc
 bpy.context.view_layer.update()
 ev=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
 p=[ev.matrix_world@v.co for v in ev.data.vertices]
 print(nm,min(v.z for v in p),max(v.z for v in p),min(v.x for v in p),max(v.x for v in p))
 parent.location.z-=min(v.z for v in p)
S.camera.location=(-.44,.15,1.56)
S.camera.rotation_euler=(Vector((-.5,5,1.08))-S.camera.location).to_track_quat('-Z','Y').to_euler()
S.camera.data.lens=32
S.view_settings.exposure=.5
S.render.filepath=str(out/'Civiles.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Civiles.blend'))
bpy.ops.render.render(write_still=True)