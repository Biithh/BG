import math
import struct
import sys
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
TEX = RAIZ / 'Assets' / 'Backrooms15' / 'Texturas'
PUERTAS = RAIZ / 'Assets' / 'PuertasNivel0' / 'Ultra'
ATREZO = RAIZ / 'Blender' / 'Recursos' / 'PolyHaven'
ESCENA = 'BG_EscalerasInfinitas'
assert bpy.app.background, 'ejecutar en segundo plano (ver arriba)'

escena = bpy.context.scene
for o in list(escena.collection.all_objects):
    bpy.data.objects.remove(o)
escena.name = ESCENA


# ---------------------------------------------------------------- materiales
def material(nombre, imagen=None, tile=1.0, color=(1, 1, 1), rugoso=.85, emision=0.0, hondo=False,
             metal=0.0, normal=None, ruta=TEX):
    m = bpy.data.materials.new('V_' + nombre)
    m.use_nodes = True
    n, une = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    salida = n.new('ShaderNodeOutputMaterial')
    b = n.new('ShaderNodeBsdfPrincipled')
    une(b.outputs['BSDF'], salida.inputs['Surface'])
    b.inputs['Roughness'].default_value = rugoso
    b.inputs['Metallic'].default_value = metal
    b.inputs['Base Color'].default_value = (*color, 1)
    if emision:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emision
        return m
    uv = n.new('ShaderNodeUVMap')
    escala = n.new('ShaderNodeVectorMath')
    escala.operation = 'SCALE'
    escala.inputs['Scale'].default_value = tile
    une(uv.outputs['UV'], escala.inputs[0])

    def foto(archivo, datos=False):
        tx = n.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(str(ruta / archivo), check_existing=True)
        if datos:
            tx.image.colorspace_settings.name = 'Non-Color'
        une(escala.outputs[0], tx.inputs['Vector'])
        return tx.outputs['Color']

    base = None
    if imagen:
        tinte = n.new('ShaderNodeVectorMath')
        tinte.operation = 'MULTIPLY'
        tinte.inputs[1].default_value = color
        une(foto(imagen), tinte.inputs[0])
        base = tinte.outputs[0]
        une(base, b.inputs['Base Color'])
    if normal:
        relieve = n.new('ShaderNodeNormalMap')
        une(foto(normal, True), relieve.inputs['Color'])
        une(relieve.outputs[0], b.inputs['Normal'])
    if hondo:                                   # los pozos se apagan hacia abajo
        geo, xyz, rango, mult = (n.new(t) for t in (
            'ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeMapRange', 'ShaderNodeVectorMath'))
        mult.operation = 'SCALE'
        rango.inputs['From Min'].default_value, rango.inputs['From Max'].default_value = -9.0, -.2
        une(geo.outputs['Position'], xyz.inputs[0])
        une(xyz.outputs['Z'], rango.inputs['Value'])
        une(base, mult.inputs[0])
        une(rango.outputs[0], mult.inputs['Scale'])
        une(mult.outputs[0], b.inputs['Base Color'])
    return m


def malla(nombre, caras, mat, sala, grupo=None):
    """caras: listas de puntos. UV en metros según la cara."""
    v, f, uv = [], [], []
    for c in caras:
        p = [Vector(q) for q in c]
        nor = (p[1] - p[0]).cross(p[2] - p[0])
        eje = max(range(3), key=lambda i: abs(nor[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][eje]
        f.append(list(range(len(v), len(v) + len(p))))
        v += p
        uv += [(q[a], q[b]) for q in p]
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v, [], f)
    capa = me.uv_layers.new(name='UVMap')
    capa.data.foreach_set('uv', [c for par in uv for c in par])
    me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me)
    sala.objects.link(o)
    if grupo:
        o['g'] = grupo
    return o


def caja(nombre, x0, y0, z0, x1, y1, z1, mat, sala, tapa=None, grupo=None):
    lados = [
        [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
        [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
        [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
        [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]]
    abajo = [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
    arriba = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    if tapa:
        malla(nombre + '_tapa', [arriba], tapa, sala, grupo)
        return malla(nombre, lados + [abajo], mat, sala, grupo)
    return malla(nombre, lados + [abajo, arriba], mat, sala, grupo)

from math import sin,cos,pi
papel=material('Papel','Papel.png',1.35,(1,.94,.55))
piso=material('Moqueta','Bucle.png',.94,(.82,.68,.44),.96)
laca=material('Esmalte marfil',color=(.76,.735,.64),rugoso=.32,metal=.16)
goma=material('Nariz antideslizante',color=(.28,.21,.115),rugoso=.62)
borde=material('Zocalo',color=(.48,.37,.21))
cajaL=material('Chapa',color=(.32,.30,.23),metal=.42)
luz=material('Difusor',color=(1,.938,.75),emision=5)
s=bpy.data.collections.new('Tramo maestro · 10 peldaños')
escena.collection.children.link(s)
def box(n,x,y,z,X,Y,Z,m):
    return caja(n,x,y,z,X,Y,Z,m,s)
def barra(n,puntos,r,mat=laca):
    caras=[]
    previo=None
    for i,p in enumerate(puntos):
        t=(Vector(puntos[min(i+1,len(puntos)-1)])-Vector(puntos[max(i-1,0)])).normalized()
        a=t.cross(Vector((0,0,1)) if abs(t.z)<.99 else Vector((0,1,0))).normalized()
        b=t.cross(a)
        aro=[Vector(p)+r*(a*cos(j*pi/8)+b*sin(j*pi/8)) for j in range(16)]
        if previo:
            for j in range(16):caras.append([previo[j-1],previo[j],aro[j],aro[j-1]])
        else:caras.append(aro[::-1])
        previo=aro
    caras.append(aro)
    o=malla(n,caras,mat,s)
    for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
# Un tramo, su descansillo superior y un sector de la envolvente.
box('Papel continuo',-3.4,-3.48,0,3.4,-3.4,6.4,papel)
caja('Descansillo',1.5,-3.4,1.35,3.4,-1.5,1.60,papel,s,piso)
box('Rodapie derecho',1.5,-3.4,1.60,3.4,-3.375,1.71,borde)
box('Rodapie izquierdo',-3.4,-3.4,0,-1.5,-3.375,.11,borde)
def rampa(n,y,Y,z,Z,m):
    a=[(-1.5,y,z),(1.5,y,z+1.6),(1.5,y,Z+1.6),(-1.5,y,Z)]
    b=[(x,Y,h) for x,_,h in a]
    malla(n,[a,b[::-1]]+[[a[i-1],b[i-1],b[i],a[i]] for i in range(4)],m,s)
rampa('Losa inclinada',-3.4,-1.5,-.25,0,papel)
rampa('Rodapie inclinado',-3.4,-3.375,0,.26,borde)
for i in range(10):
    x=-1.5+.30*i
    z=.16*(i+1)
    # Perfil triangular sin caras superpuestas sobre la losa.
    a=[(x,-3.4,z-.16),(x+.30,-3.4,z),(x,-3.4,z)]
    b=[(X,-1.5,Z) for X,_,Z in a]
    malla('Huella y contrahuella',[a,b[::-1],[a[1],b[1],b[2],a[2]],[a[2],b[2],b[0],a[0]]],piso,s)
    box('Canto',x-.004,-3.375,z-.022,x+.027,-1.50,z+.003,goma)
    for j in range(2):
        X=x+.065+.15*j
        h=1.02+(X+1.5)*1.6/3
        barra('Balaustre',[(X,-1.60,z),(X,-1.60,h)],.014 if j else .018)
        barra('Casquillo',[(X,-1.6,z),(X,-1.6,z+.038)],.032,cajaL)
for h,r in [(1.02,.036),(.25,.013)]:
    path=[(-1.5,-1.60,h),(1.47,-1.60,h+1.584)]
    path.extend([(1.5+.10*sin(j*pi/24),-1.5-.10*cos(j*pi/24),h+1.6) for j in range(13)])
    barra('Pasamanos curvo',path,r)
# Regleta bajo el descansillo y luz difusa.
box('Bastidor',1.79,-2.74,1.26,3.11,-2.16,1.35,cajaL)
for i in range(3):
    y=-2.69+i*.17
    box('Luz de tubo',1.835,y,1.248,3.065,y+.14,1.263,luz)
for i in range(9):
    x=1.84+.152*i
    box('Lama',x,-2.71,1.235,x+.009,-2.19,1.264,laca)
def foco(x,y,z,w):
    d=bpy.data.lights.new('Fluorescente','AREA')
    d.energy=w;d.shape='RECTANGLE';d.size=1.21;d.size_y=.5;d.color=(1,.941,.8)
    o=bpy.data.objects.new('Rebote',d);s.objects.link(o);o.location=(x,y,z)
foco(2.45,-2.45,1.22,105)
# Los módulos se repiten con un cuarto de giro, sin tapas en el hueco.
for k in range(-32,36):
    if k==0:continue
    o=bpy.data.objects.new('Tramo %+03d'%k,None)
    escena.collection.objects.link(o)
    o.instance_type='COLLECTION';o.instance_collection=s
    o.rotation_euler.z=k*pi/2;o.location.z=k*1.6
escena.world.use_nodes=True
escena.world.node_tree.nodes.get('Background').inputs[0].default_value=(.014,.011,.006,1)
escena.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
if any(d.use for d in prefs.devices):escena.cycles.device='GPU'
escena.cycles.samples=40;escena.cycles.max_bounces=6;escena.cycles.use_denoising=True
escena.render.resolution_x=1280;escena.render.resolution_y=800;escena.render.resolution_percentage=100
escena.view_settings.view_transform='AgX';escena.view_settings.look='AgX - Medium High Contrast'
escena.view_settings.exposure=.12
escena.render.use_persistent_data=True
def cam(n,pos,objetivo,lente,giro=0):
    d=bpy.data.cameras.new(n);d.lens=lente
    o=bpy.data.objects.new(n,d);escena.collection.objects.link(o)
    o.location=pos;o.rotation_euler=((Vector(objetivo)-Vector(pos)).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(giro,3,'Z')).to_euler()
    return o
vistas=[cam('Hueco',(0,-.85,1.75),(.035,.1,10),21,.32),cam('Subida',(-2.87,-2.89,1.62),(.7,-1.42,2.25),18),cam('Descenso',(1.73,-1.74,3.21),(-.32,.29,-2.4),16)]
escena.camera=vistas[1]
escena['Altura_vuelta']=6.4
escena['Ancho_libre']=1.77
# Recorrido de prueba en primera persona. El módulo maestro se repite
# cada 6.40 m. La cámara sube una vuelta y vuelve al mismo encuadre.
escena.render.fps=30
escena.frame_start=1; escena.frame_end=480
rec=cam('Recorrido',(-1.5,-2.45,1.62),(1.5,-2.45,2.1),19)
rec.rotation_mode='XYZ'
for f in range(481):
    k=f//120
    u=(f%120)/120
    a=k*pi/2
    if u<.6:
        t=u/.6
        x,y,z=-1.5+3*t,-2.45,1.6*t
        ang=0
    else:
        t=(u-.6)/.4
        ang=pi*.5*t
        x,y,z=1.5+.95*sin(ang),-1.5-.95*cos(ang),1.6
    rec.location=(x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),1.62+1.6*k+z)
    rec.rotation_euler=(pi/2+.11,0,a+ang-pi/2)
    rec.keyframe_insert(data_path='location',frame=f+1)
    rec.keyframe_insert(data_path='rotation_euler',frame=f+1)
escena.frame_set(1)
escena.camera=rec
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(AQUI/'Infinitas.blend'),compress=True)
for v in ([rec] if 'prueba' in sys.argv else vistas+[rec]):
    escena.camera=v;escena.render.filepath=str(AQUI/'Vistas'/('Infinita_'+v.name+'.png'))
    bpy.ops.render.render(write_still=True)



