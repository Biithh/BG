# Exporta la Sala 0 a Unity: blender -b Blender/Sala0/Sala0.blend -P Blender/Sala0/exportar.py
# Quita la sala amarilla de muestra (en el juego se entra en el Nivel 0), aplica modificadores,
# genera UV en metros (proyección por caras) y coloca la sala en coordenadas del plano del nivel:
# la boca del paso coincide con el muro sur del nivel (x = 36, y = 0).
import bpy, bmesh, os
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "..", "..", "Assets", "Sala0", "Sala0.fbx")
DESPLAZA = Vector((36.0, -1.7, 0.0))
AMARILLA = ("AmSuelo", "AmIzq", "AmDer", "AmFondo", "AmFrente", "AmTecho", "Fluor", "LuzAm", "PuertaMarco", "Puerta",
            "MesaAm", "PataAm", "Franja", "CajaAm")
DETALLE = ("Remaches", "Cable", "Diag", "Viga", "Correa", "TuboTecho", "TuboPared", "Bajante", "Abraz", "Poste", "Pasamano",
           "Ventanal", "MarcoV", "Travesano", "Mando", "Display", "Frontal", "_placa", "_ranura", "_bisagra", "_Cerrojo")

sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in {"LIGHT", "CAMERA"} or o.name.startswith(AMARILLA) and o.name != "AmDintel":
        bpy.data.objects.remove(o, do_unlink=True)
# Correas de la sala amarilla ("Correa5", ...) frente a las del techo ("Correa-5.0", ...)
for n in ("Correa5", "Correa8", "Correa11", "Correa14"):
    if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)

# Dintel sobre la boca del paso: cubre del techo del nivel (2,55 m) al del paso.
d = bpy.data.objects["AmDintel"]
for v in d.data.vertices:
    if v.co.z < 3.4: v.co.z = 2.55
# Jambas de 0,2 m que rellenan el grosor del muro del nivel a cada lado del hueco.
def caja(nombre, a, b, mat):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(b) - Vector(a), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(Vector(a) + Vector(b)) / 2, verts=bm.verts)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); return o
am = bpy.data.materials["ParedAmarilla"]
caja("JambaI", (-1.25, 1.55, 0), (-1.15, 1.95, 2.55), am)
caja("JambaD", (1.15, 1.55, 0), (1.25, 1.95, 2.55), am)

# Atrezo importado: raíces vacías -> se aplanan conservando sus UV y materiales.
props = {o.name for o in bpy.data.objects if o.type == "MESH" and o.parent and o.parent.type == "EMPTY"}
bpy.ops.object.select_all(action="DESELECT")
for o in bpy.data.objects:
    if o.type in {"MESH", "CURVE"}: o.select_set(True)
bpy.context.view_layer.objects.active = next(o for o in bpy.data.objects if o.select_get())
bpy.ops.object.convert(target="MESH")
for o in list(bpy.data.objects):
    if o.type == "MESH":
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.ops.object.select_all(action="SELECT")
for o in list(bpy.data.objects):
    if o.type == "EMPTY": bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# UV en metros para la geometría propia: proyección según el eje dominante de cada cara.
for o in bpy.data.objects:
    if o.type != "MESH" or o.name in props or o.name == "Tablero_Pantalla": continue
    me = o.data
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = (c.y, c.z) if ax == 0 else (c.x, c.z) if ax == 1 else (c.x, c.y)
    bm.to_mesh(me); bm.free()

# Unir: sólido (con colisión) y detalle (sin colisión). El atrezo queda por piezas.
def unir(nombre, objs):
    if not objs: return
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); objs[0].name = nombre; objs[0].data.name = nombre
propias = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in props]
# Por celdas de 3,5 m: en Unity (Forward, 4 luces por objeto) cada trozo recibe las luces cercanas.
def celda(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    c = sum(bb, Vector()) / 8
    return (int((c.x + 7.0) // 3.5), int((c.y + 14.0) // 3.5))
grupos = {}
for o in propias:
    if o.name.startswith("Tablero"): continue
    tipo = "Detalle" if any(k in o.name for k in DETALLE) else "Solido"
    grupos.setdefault((tipo,) + celda(o), []).append(o)
for (tipo, i, j), objs in grupos.items(): unir("Sala0_%s_%d_%d" % (tipo, i, j), objs)
for o in bpy.data.objects:
    if o.type == "MESH": o.data.transform(Matrix.Translation(DESPLAZA))
for o in bpy.data.objects:
    if o.type == "MESH" and not o.name.startswith(("Sala0_", "Tablero")): o.name = "Prop_" + o.name

os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=SALIDA, use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True,
                         mesh_smooth_type="FACE", use_tspace=False, path_mode="COPY", embed_textures=True,
                         axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                         add_leaf_bones=False, use_custom_props=False, colors_type="NONE")
print("EXPORTADO", SALIDA, len([o for o in bpy.data.objects if o.type == "MESH"]), "objetos",
      sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"), "caras")
