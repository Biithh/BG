from mathutils import Vector
import bpy,numpy as np,struct,math
from pathlib import Path
D=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(D/'Salas.blend'),load_ui=False)
S=bpy.context.scene
cfg=bpy.context.preferences.addons['cycles'].preferences
cfg.compute_device_type='OPTIX';cfg.get_devices()
for gpu in cfg.devices:gpu.use=gpu.type=='OPTIX'
S.cycles.device='GPU';S.cycles.samples=24;S.cycles.use_denoising=False;S.cycles.max_bounces=3;S.cycles.diffuse_bounces=2;S.cycles.sample_clamp_indirect=2
S.render.use_persistent_data=False

S.cycles.samples=23;S.cycles.use_denoising=True
S.render.use_persistent_data=True
S.render.resolution_x=1536;S.render.resolution_y=768
c=S.camera

# Esmalte en la cara del medallón. Misma geometría y coordenadas del mapa de luz.
m=bpy.data.materials['Obsidiana'].copy();m.name='Esmalte oscuro'
m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.49
count=0
for ob in S.objects:
 if ob.type=='MESH' and ob.data.materials[0].name=='Satin' and len(ob.data.vertices)==256 and 1.59<ob.data.vertices[0].co.z<1.73:
  ob.data.materials.append(m)
  ob.data.polygons[-2].material_index=1
  ob.data.polygons[-1].material_index=1
  # Evitar dos tapas coplanares
  import bmesh
  bm=bmesh.new();bm.from_mesh(ob.data);bm.faces.ensure_lookup_table()
  bm.faces.remove(bm.faces[-2]);bm.to_mesh(ob.data);bm.free()
  count+=1
print('Placas',count,flush=True)
assert count==12
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Acabado.blend'))
views=[
('Manilla',(55.99,44.972,1.161),(56.744,45.21,.97),.02),
('Numero',(56.128,44.64,1.62),(56.73,44.87,1.663),.13),
('Puerta',(55.27,43.804,1.54),(56.83,44.99,1.28),.2),
('Fila',(55.29,72.98,1.44),(57.72,74.62,1.002),.44),
('Bolera',(70.35,71.88,1.56),(76,74.62,1.18),.35),
('Cine',(54.36,69.28,1.57),(57,82,2.7),.45),
('Hotel',(54.45,42.34,1.56),(55.58,47.76,1.54),.18),
('Piscina',(49.52,16.33,1.58),(55.1,23.73,2.1),-.29),
('Lectura',(56.88,51.57,1.56),(60.5,52.26,1.28),.48),
('Butacas',(54.7,76.26,1.52),(52.5,75.2,.9),.77),
('Bolas',(73.41,73.43,1.27),(74.12,74.51,.64),.33),
('Orilla',(51.85,10.48,1.6),(55.75,22.69,2),-.32),
('Alquiler',(71.34,72,1.56),(67,76,1.48),.46)]
sc=S
cam=sc.camera
sc.render.resolution_x=1440;sc.render.resolution_y=810;sc.cycles.samples=36
for name,p,q,ev in views:
 if name not in ['Manilla','Puerta','Numero','Hotel']:continue
 cam.location=p;cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.data.lens=27 if name in ["Numero","Manilla"] else 17.2
 sc.view_settings.exposure=ev-.16
 sc.render.filepath=str(D/(name+'.png'))
 
 bpy.ops.render.render(write_still=True)
