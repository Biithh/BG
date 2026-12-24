"""Renders finales de la tienda ultrarrealista.

    blender -b <escena guardada>.blend -P ultra_fotos.py -- <carpeta> [captura carro rotulo puerta carteles fachada]
"""
import sys
import time
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index('--') + 1:]
carpeta, que = Path(args[0]), args[1:] or ['captura', 'carro', 'rotulo', 'carteles', 'puerta']
carpeta.mkdir(parents=True, exist_ok=True)
S = bpy.data.scenes['BG_Lucero']
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
S.render.engine = 'CYCLES'
S.cycles.device = 'GPU'
S.cycles.samples, S.cycles.adaptive_threshold, S.cycles.use_denoising = 72, .025, True
S.render.use_persistent_data = True
S.render.image_settings.file_format = 'PNG'
for nombre in que:
    S.camera = next(o for o in S.collection.all_objects if o.type == 'CAMERA' and o.name.startswith('cam_' + nombre))
    S.render.resolution_x, S.render.resolution_y = (1920, 822) if nombre == 'captura' else (1600, 900)
    S.render.filepath = str(carpeta / f'ultra_{nombre}.png')
    t = time.time()
    bpy.ops.render.render(write_still=True, scene=S.name)
    print('VISTA', nombre, round(time.time() - t), 's', flush=True)
