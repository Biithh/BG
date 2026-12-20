import bpy,json,numpy as np
from pathlib import Path
from mathutils import Vector
out=Path(__file__).parent
root=out.parents[1]
bpy.ops.wm.open_mainfile(filepath=str(out/'Conjunto.blend'),load_ui=False)
S=bpy.context.scene
M=bpy.data.materials
solids=json.loads((out/'colisiones.json').read_text())
src=(out.parent/'Umbral/montar.py').read_text(encoding='utf8')
exec(src[src.index('from mathutils.bvhtree'):].replace('Interior03','Interior05').replace("nodes.get('Principled BSDF')","nodes.get('Principled BSDF')"))

