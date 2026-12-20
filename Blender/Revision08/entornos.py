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

S.cycles.samples=16;S.cycles.use_denoising=True
S.render.use_persistent_data=True
S.render.resolution_x=1536;S.render.resolution_y=768
c=S.camera;c.data.type='PANO';c.data.panorama_type='EQUIRECTANGULAR';c.rotation_euler=(math.pi/2,0,0)
for i,p in enumerate([(55,21,1.31),(55,47,1.41),(55,74,1.36),(74.2,74,1.08)]):
 c.location=p;S.view_settings.exposure=[-.3,.35,.55,.49][i]
 S.render.filepath=str(D/('Entorno%d.png'%i))
 bpy.ops.render.render(write_still=True)
