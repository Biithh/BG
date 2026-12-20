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
for name,p,q,ev in [('Manilla',(55.99,44.972,1.161),(56.744,45.21,.97),.02),('Numero',(56.128,44.64,1.62),(56.73,44.87,1.663),.13)]:
 from mathutils import Vector
 c.location=p;c.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
 S.view_settings.exposure=ev-.16;S.render.resolution_x=1440;S.render.resolution_y=810
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
S.render.resolution_x=1536;S.render.resolution_y=768
S.render.image_settings.file_format='OPEN_EXR';S.render.image_settings.color_depth='16'
c.data.type='PANO';c.data.panorama_type='EQUIRECTANGULAR';c.rotation_euler=(math.pi/2,0,0)
for i,p in enumerate([(55,21,1.31),(55,47,1.41),(55,74,1.36),(74.2,74,1.08),(56.49,45.17,1.245),(73.88,74.14,.741),(59.98,52,1.42)]):
 c.location=p;S.view_settings.exposure=0
 S.render.filepath=str(D/('Entorno%d.exr'%i))
 bpy.ops.render.render(write_still=True)
 img=bpy.data.images.load(S.render.filepath)
 pix=np.empty(1536*768*4,'f');img.pixels.foreach_get(pix)
 print('HDR',i,np.percentile(pix[::4],[10,60,95,99,100]),flush=True)
 np.clip(pix,0,16).astype('float16').tofile(D/('Entorno%d.raw'%i))
 bpy.data.images.remove(img)

