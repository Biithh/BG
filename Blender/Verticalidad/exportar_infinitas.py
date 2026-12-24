"""Ejecutar sobre Infinitas.blend. Comparte el horneado y formato binario de las salas."""
import bpy, json, time, struct, shutil, math, bmesh
import numpy as np
from pathlib import Path
from mathutils import Vector
AQUI=Path(__file__).resolve().parent
RAIZ=AQUI.parents[1]
escena=bpy.context.scene
s=bpy.data.collections['Tramo maestro · 10 peldaños']
# Mantener los tramos contiguos para calcular sombras y rebotes.
vecinos=bpy.data.collections.new('Vecinos')
for o in s.objects: vecinos.objects.link(o.copy())
for o in list(escena.objects):
    if o.instance_collection==s:
        if abs(o.location.z)>14: bpy.data.objects.remove(o,do_unlink=True)
        else:o.instance_collection=vecinos
mallas=[o for o in s.objects if o.type=='MESH']
PROTOS={}
bpy.context.view_layer.update()
src=(AQUI/'exportar_juego.py').read_text(encoding='utf-8')
def bloque(a,b):
    return src[src.index(a):src.index(b,src.index(a))]
exec(bloque('T0 = time.time()', '# ------------------------------------------------------------ puertas'))
ARISTA=.24
MUESTRAS=256
exec(bloque('def lienzo(', '    fosa = pos[:, 0]')+"""
    luz=np.maximum(luz,np.array([.032,.024,.013],np.float32))
"""+bloque('    d = material_juego(mat)','blob += struct.pack'))
(DESTINO/'infinitas.bytes').write_bytes(blob)
(DESTINO/'infinitas.json').write_text(json.dumps(dict(materiales=materiales)),encoding='utf-8')
marca('Exportado')
