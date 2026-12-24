"""Monta Almacenes Lucero con los objetos de ultra.py en una escena nueva («BG_Lucero») del Blender abierto.

No toca tienda.py, ni las demás escenas, ni el juego. Desde Blender:
    exec(open(r'...\\Blender\\Bloques\\ultra_montar.py', encoding='utf-8').read())
"""
from pathlib import Path

import bpy

AQUI = Path(r'C:\Users\User\Documents\backrooms\BG\Blender\Bloques')


def cambia(src, desde, hasta, por):
    """Sustituye el tramo [desde, hasta) del guion; falla si no está."""
    i = src.index(desde)
    j = src.index(hasta, i)
    return src[:i] + por + src[j:]


def montar():
    vieja = bpy.data.scenes.get('BG_Lucero')
    escena = bpy.data.scenes.new('BG_Lucero_nueva')
    bpy.context.window.scene = escena
    if vieja:                                        # solo lo que había en nuestra escena
        for o in list(vieja.collection.all_objects):
            bpy.data.objects.remove(o)
        for c in list(vieja.collection.children_recursive):
            bpy.data.collections.remove(c)
        bpy.data.scenes.remove(vieja)
    escena.name = 'BG_Lucero'

    ns = {'__file__': str(AQUI / 'tienda.py'), '__name__': 'lucero'}
    ultra = {'__file__': str(AQUI / 'ultra.py')}
    exec(compile((AQUI / 'ultra.py').read_text(encoding='utf-8'), 'ultra.py', 'exec'), ns)

    src = (AQUI / 'tienda.py').read_text(encoding='utf-8')
    fabrica = 'bpy.ops.wm.read_factory_settings(use_empty=True)'
    assert fabrica in (AQUI / 'maqueta.py').read_text(encoding='utf-8')
    antes = "exec(compile(cabeza.split("
    assert src.count(antes) == 1
    # nunca reiniciar el Blender del usuario
    src = src.replace(antes, f"exec(compile(cabeza.replace({fabrica!r}, '').split(")
    linea = '# ----------------------------------------------------------------'
    src = cambia(src, f'{linea} la fachada', f'{linea} los modelos', 'fachada()\n\n')
    src = cambia(src, 'for k in range(9):\n    for x0 in (2.0, 22.4):', 'for x in (3.0, 8.4, 27.6, 33.0):', '')
    src = cambia(src, 'for x in (6, 18, 30):\n    for y in (3.5, 9):', f'{linea} dentro', 'techo_plaza()\n\n')
    src = src.replace('def colgado(', 'def _colgado_viejo(').replace('def carro(', 'def _carro_viejo(')
    src = cambia(src, "for y, cadena in ((19.0, '", '# aparcamiento: carros abandonados', 'pancartas_pared()\n\n')
    src = src[:src.index("if 'exportar' in QUE:")]
    exec(compile(src, 'tienda_ultra', 'exec'), ns)

    # los mostradores y lo que quedaba en color plano
    cambios = {'Mostrador': 'U_roble', 'Madera': 'U_roble', 'Amarillo': 'U_pintura_amarilla', 'Rojo': 'U_pl_rojo',
               'Encimera': 'U_piedra', 'Metal': 'U_bronce', 'Cromo': 'U_cromo'}
    for o in escena.collection.all_objects:
        if o.type in ('MESH', 'CURVE', 'FONT'):
            for ranura in o.material_slots:
                if ranura.material and ranura.material.name.split('.')[0] in cambios:
                    ranura.material = bpy.data.materials[cambios[ranura.material.name.split('.')[0]]]

    # el suelo de la sala
    for o in escena.collection.all_objects:
        if o.name.startswith('suelo') and o.data.materials and o.data.materials[0].name.startswith('Sintasol'):
            m = o.data.materials[0]
            b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
            b.inputs['Roughness'].default_value = .16
    mundo = bpy.data.worlds.get('U_noche') or bpy.data.worlds.new('U_noche')
    mundo.use_nodes = True
    next(n for n in mundo.node_tree.nodes if n.type == 'BACKGROUND').inputs['Color'].default_value = (.004, .003, .001, 1)
    escena.world = mundo
    escena.render.engine = 'CYCLES'
    escena.cycles.device = 'GPU'
    escena.cycles.samples = 96
    escena.cycles.preview_samples = 24
    escena.cycles.adaptive_threshold = .02
    escena.cycles.use_denoising = True
    escena.cycles.sample_clamp_indirect = 8
    escena.render.resolution_x, escena.render.resolution_y = 1920, 1080
    escena.view_settings.view_transform = 'AgX'
    escena.view_settings.look = 'AgX - Medium High Contrast'
    escena.view_settings.exposure = .9
    camara(escena, 'fachada', (19.2, .7, 1.65), (17.8, 12.6, 2.9), 62)
    camara(escena, 'carro', (15.35, 4.7, 1.45), (14.0, 6.45, .6), 42)
    camara(escena, 'rotulo', (15.4, 6.6, 3.2), (16.6, 12.6, 5.6), 46)
    camara(escena, 'puerta', (15.6, 8.6, 1.65), (15.5, 13.0, 1.9), 60)
    camara(escena, 'carteles', (9.6, 8.2, 1.5), (11.7, 11.6, .9), 48)
    camara(escena, 'captura', (18.0, .25, 1.65), (18.0, 13.0, 1.65), 49.8)     # el encuadre de su captura
    captura = bpy.data.objects['cam_captura'].data
    captura.sensor_fit, captura.shift_y = 'VERTICAL', .031 * 1919 / 822
    escena.camera = bpy.data.objects['cam_fachada']
    return ns


def camara(escena, nombre, pos, mira, fov):
    from mathutils import Vector
    c = bpy.data.cameras.new('cam_' + nombre)
    c.sensor_fit, c.angle_y = 'VERTICAL', fov * 3.14159265 / 180
    o = bpy.data.objects.new('cam_' + nombre, c)
    o.name = 'cam_' + nombre
    o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    escena.collection.objects.link(o)


LUCERO = montar()
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.collection.all_objects if o.type == 'MESH')
print('OBJETOS', len(bpy.context.scene.collection.all_objects), 'TRIANGULOS', tris)
