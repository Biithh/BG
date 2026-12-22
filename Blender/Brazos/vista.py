# Compara el andar de antes y el de braceo nuevo (marchas.braceo) sin tocar el juego.
#   blender -b Blender/Explorador_BG.blend --python-exit-code 1 -P Blender/Brazos/vista.py -- carpeta
# Escribe carpeta/{antes,despues}_{frente,lado,ojos}_NN.png: una vuelta a 30 fps, al ritmo del juego.
# Delante, de lado y lo que ve el jugador mirando hacia abajo.
import bpy, math, os, sys
from mathutils import Vector
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import marchas

SALIDA = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
ZANCADA, VELOCIDAD, FPS = 1.65, 1.9, 30     # como en Explorador15 y HombreBG
CUADROS = round(ZANCADA / VELOCIDAD * FPS)

antes = marchas.andar()
clips = dict(antes=antes, despues=marchas.braceo(antes))
sc = bpy.context.scene
arm, malla = marchas.esqueleto(), bpy.data.objects['char1']
for o in sc.objects:
    o.hide_render = o not in (arm, malla)
arm.hide_render = True


def material(nombre, color, rugosidad=.9):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rugosidad
    return m


# Suelo de baldosas que retrocede: se ve que avanza.
LOSA = .5
claro, oscuro = material('claro', (.30, .27, .19)), material('oscuro', (.17, .15, .11))
suelo = bpy.data.objects.new('suelo', None)
sc.collection.objects.link(suelo)
for i in range(-8, 8):
    for j in range(-8, 8):
        me = bpy.data.meshes.new('losa')
        me.from_pydata([(i * LOSA, j * LOSA, 0), ((i + 1) * LOSA, j * LOSA, 0), ((i + 1) * LOSA, (j + 1) * LOSA, 0), (i * LOSA, (j + 1) * LOSA, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(claro if (i + j) % 2 else oscuro)
        o = bpy.data.objects.new('losa', me)
        sc.collection.objects.link(o)
        o.parent = suelo

mundo = bpy.data.worlds.new('mundo')
sc.world = mundo
mundo.use_nodes = True
fondo = next(n for n in mundo.node_tree.nodes if n.type == 'BACKGROUND')
fondo.inputs['Color'].default_value = (.55, .53, .45, 1)
fondo.inputs['Strength'].default_value = .55
for nombre, energia, giro in (('sol', 2.6, (38, 0, 35)), ('relleno', 1.0, (55, 0, -120))):
    luz = bpy.data.lights.new(nombre, 'SUN')
    luz.energy, luz.angle = energia, .2
    o = bpy.data.objects.new(nombre, luz)
    sc.collection.objects.link(o)
    o.rotation_euler = [math.radians(g) for g in giro]


def camara(nombre, pos, mira=None, giro=None, focal=None, vertical=None):
    c = bpy.data.cameras.new(nombre)
    c.clip_start = .03
    if vertical:
        c.sensor_fit, c.angle_y = 'VERTICAL', math.radians(vertical)
    else:
        c.lens = focal
    o = bpy.data.objects.new(nombre, c)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = giro or (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return o


# El cuello queda 30 cm por detrás de los ojos (retroceso del cuerpo en primera persona).
ojos = (0, -.34, 1.61)
camaras = dict(frente=camara('frente', (.0, -3.9, 1.05), mira=(0, 0, .92), focal=62),
               lado=camara('lado', (3.9, -.1, 1.05), mira=(0, -.1, .92), focal=62),
               ojos=camara('ojos', ojos, giro=(math.radians(90 - 62), 0, 0), vertical=69))

# En primera persona el juego no dibuja cabeza, cuello ni la parte alta de los hombros (Piel.shader).
altos = malla.vertex_groups.new(name='fuera_de_la_vista')
altos.add([v.index for v in malla.data.vertices if (malla.matrix_world @ v.co).z > 1.37], 1, 'REPLACE')
recorte = malla.modifiers.new('primera persona', 'MASK')
recorte.vertex_group, recorte.invert_vertex_group = altos.name, True

sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_y = 560
sc.render.resolution_percentage = 100
s = sc.render.image_settings
if hasattr(s, 'media_type'):
    s.media_type = 'IMAGE'
s.file_format = 'PNG'
os.makedirs(SALIDA, exist_ok=True)
for clave, clip in clips.items():
    for f in range(CUADROS):
        marchas.aplicar(marchas.tomar(clip, f / CUADROS))
        suelo.location.y = (f / FPS * VELOCIDAD) % (2 * LOSA)
        for vista, cam in camaras.items():
            sc.camera = cam
            sc.render.resolution_x = 996 if vista == 'ojos' else 560
            recorte.show_render = vista == 'ojos'
            sc.render.filepath = os.path.join(SALIDA, f'{clave}_{vista}_{f:02d}.png')
            bpy.ops.render.render(write_still=True)
print('VISTA', CUADROS, 'cuadros en', SALIDA)
