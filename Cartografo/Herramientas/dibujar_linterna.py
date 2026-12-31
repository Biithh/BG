"""Foto de catálogo de la linterna para la tienda del ordenador:  blender -b --factory-startup -P Herramientas/dibujar_linterna.py"""
import sys
from pathlib import Path
import bpy
import numpy as np
RAIZ = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene


def mat(c, r, m, e=None):
    x = bpy.data.materials.new('m')
    x.use_nodes = True
    b = next(n for n in x.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = (*c, 1), r, m
    if e:
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*e, 1), 5
    return x


def torno(perfil, m, n=96, estrias=0):
    g = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = [(x, r * np.cos(t), r * np.sin(t)) for x, r in perfil for t in g]
    f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(perfil) - 1) for j in range(n)]
    d = bpy.data.meshes.new('t')
    d.from_pydata(v, [], f)
    d.materials.append(m)
    d.shade_smooth()
    o = bpy.data.objects.new('t', d)
    s.collection.objects.link(o)
    o.parent = eje
    return o


eje = bpy.data.objects.new('eje', None)
s.collection.objects.link(eje)
negro, acero, luz, rojo = mat((.035, .037, .04), .36, .85), mat((.55, .55, .53), .22, 1), mat((1, .9, .6), .1, 0, (1, .82, .45)), mat((.5, .02, .015), .35, 0)
torno([(-1.05, 0), (-1.05, .17), (-1.02, .195), (-.88, .195), (-.86, .18)], negro)
agarre = [(-.86, .18)]
for i in range(26):
    x = -.84 + i * .042
    agarre += [(x, .182), (x + .008, .172), (x + .026, .172), (x + .034, .182)]
torno(agarre + [(.26, .18), (.30, .165), (.40, .165)], negro)
torno([(.36, .167), (.37, .174), (.40, .174), (.41, .167)], acero)
torno([(.40, .165), (.46, .18), (.66, .285), (.70, .30), (.92, .30)], negro)
torno([(.92, .30), (.925, .315), (.985, .315), (1.0, .30), (1.0, .27), (.97, .262)], acero)
torno([(.97, .262), (.80, .16), (.74, .05)], acero)
torno([(.75, .045), (.80, .05), (.84, .035), (.855, 0)], luz)
b = torno([(-.001, .001), (0, .062), (.03, .062), (.045, .05), (.046, 0)], rojo, 40)
b.rotation_euler, b.location = (0, -np.pi / 2, 0), (.02, 0, .168)
eje.rotation_euler = (np.radians(8), np.radians(-14), np.radians(-38))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
s.collection.objects.link(cam)
cam.location, cam.rotation_euler = (0, -5.2, 1.5), (np.radians(74), 0, 0)
cam.data.lens = 72
s.camera = cam
for p, e, t in (((-2, -3, 3), 260, 2), ((3, -1, 1.5), 90, 1.5), ((0, 3, 3), 220, 2)):
    l = bpy.data.lights.new('l', 'AREA')
    l.energy, l.size = e, t
    o = bpy.data.objects.new('l', l)
    o.location = p
    o.rotation_euler = (-o.location).to_track_quat('-Z', 'Y').to_euler()
    s.collection.objects.link(o)
s.world = bpy.data.worlds.new('w')
s.world.use_nodes = True
next(n for n in s.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.5, .55, .6, 1)
s.render.engine = 'CYCLES'
s.cycles.samples, s.cycles.use_denoising = 96, False
s.render.film_transparent = True
s.render.resolution_x, s.render.resolution_y = 640, 480
s.render.filepath = str(RAIZ / 'Fuente/ue/horno/linterna.png')
bpy.ops.render.render(write_still=True)
