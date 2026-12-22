# Pasa la mesa de trabajo a Unity. Requiere Mesa_juego.blend (mesa.py -- ninguna juego=1 guardar=1).
#   blender -b Mesa_juego.blend -P mesa_juego.py -- hornear Osciloscopio   (también Medidor y Generador; se pueden lanzar a la vez)
#   blender -b Mesa_juego.blend -P mesa_juego.py -- exportar              -> Assets/Sala0/Mesa/Mesa.fbx, texturas y mesa.json
# Cada aparato queda en dos piezas: _Cuerpo (materiales procedurales horneados en un atlas) y _Frente (serigrafías, pantallas y pilotos).
import bpy, json, math, os, shutil, sys
import numpy as np
from mathutils import Vector, Matrix
AQUI = os.path.dirname(os.path.abspath(__file__)); SAL = os.path.join(AQUI, "..", "..", "Assets", "Sala0", "Mesa"); TMP = os.path.join(AQUI, "Mesa", "juego")
os.makedirs(SAL, exist_ok=True); os.makedirs(TMP, exist_ok=True)
modo, *resto = sys.argv[sys.argv.index("--") + 1:]; sc = bpy.context.scene; LADO = 4096
METAL = .6      # la sala es muy oscura: el metal puro no tiene qué reflejar y saldría negro
FRENTE = ("Panel", "TuboOsc", "Visor", "Esfera", "Etiqueta", "Cinta", "Led", "CristalFino")

def raiz(o):
    while o.parent: o = o.parent
    return o
def convertir(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.make_single_user(object=True, obdata=True); bpy.ops.object.convert(target="MESH")
    for o in objs: mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
def unir(objs, nombre):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = objs[0].data.name = nombre; return objs[0]
def gpu():
    sc.render.engine = "CYCLES"; pref = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            pref.compute_device_type = t; pref.refresh_devices()
            if any(d.type == t for d in pref.devices): break
        except TypeError: pass
    for d in pref.devices: d.use = d.type != "CPU"
    sc.cycles.device = "GPU"; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False

def hornear(ap):
    objs = [o for o in bpy.data.objects if o.type in {"MESH", "CURVE", "FONT"} and raiz(o).name == ap]
    for o in list(bpy.data.objects):
        if o not in objs and o.type != "EMPTY": bpy.data.objects.remove(o)
    objs.sort(key=lambda o: o.name != ap + "_Caja")      # la caja primero: presta su origen (el del aparato)
    es_f = lambda o: o.material_slots[0].material.name.startswith(FRENTE)
    F = [o for o in objs if es_f(o)]; C = [o for o in objs if not es_f(o)]
    convertir(objs); fr = unir(F, "Prop_Mesa_%s_Frente" % ap); cu = unir(C, "Prop_Mesa_%s_Cuerpo" % ap); me = cu.data
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT"); cu.select_set(True); bpy.context.view_layer.objects.active = cu
    m = cu.modifiers.new("Tri", "TRIANGULATE"); m.keep_custom_normals = True; bpy.ops.object.modifier_apply(modifier="Tri")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, area_weight=0); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=6 / LADO, margin_method="FRACTION", shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); u = uv.reshape(-1, 3, 2)
    cob = np.abs(np.cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])).sum() / 2; area = sum(p.area for p in me.polygons)
    print("ATLAS %s: %d triángulos, cobertura %.0f%%, %.1f px/mm" % (ap, len(me.polygons), cob * 100, math.sqrt(cob * LADO ** 2 / area) / 1000), flush=True)
    for s in fr.material_slots:
        if s.material.name.startswith("Cristal"): fr.visible_shadow = False
    gpu(); sc.render.bake.margin = 10; sc.render.bake.use_selected_to_active = False
    mats = [s.material for s in cu.material_slots if s.material]; nodos = {}
    for m in set(mats):
        t = m.node_tree; n = t.nodes.new("ShaderNodeTexImage"); t.nodes.active = n; e = t.nodes.new("ShaderNodeEmission")
        nodos[m] = (n, e, next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"), next(x for x in t.nodes if x.type == "OUTPUT_MATERIAL"))
    def pase(nombre, entrada, dato, muestras):
        im = bpy.data.images.new(nombre, LADO, LADO, alpha=False, float_buffer=False); im.colorspace_settings.name = "Non-Color" if dato else "sRGB"
        for m, (n, e, b, o) in nodos.items():
            t = m.node_tree; n.image = im
            if entrada:
                for l in list(e.inputs[0].links): t.links.remove(l)
                i = b.inputs[entrada]
                if i.links: t.links.new(i.links[0].from_socket, e.inputs[0])
                else: v = i.default_value; e.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
                t.links.new(e.outputs[0], o.inputs[0])
            else: t.links.new(b.outputs[0], o.inputs[0])
        sc.cycles.samples = muestras; bpy.ops.object.bake(type="EMIT" if entrada else "NORMAL"); return im
    def guardar(im, n):
        im.filepath_raw = os.path.join(SAL, n); im.file_format = "JPEG" if n.endswith("jpg") else "PNG"; im.save(quality=96)
    guardar(pase("dif", "Base Color", False, 48), "Mesa_%s_diff.jpg" % ap); guardar(pase("nor", None, True, 24), "Mesa_%s_nor.jpg" % ap)
    px = lambda im: np.array(im.pixels, np.float32) if False else (lambda a: (im.pixels.foreach_get(a), a)[1])(np.empty(LADO * LADO * 4, np.float32)).reshape(LADO, LADO, 4)[..., 0]
    r, mt = px(pase("rug", "Roughness", True, 16)), px(pase("met", "Metallic", True, 24))
    q = lambda a: a.reshape(LADO // 2, 2, LADO // 2, 2).mean((1, 3)); r, mt = q(r), q(mt) * METAL      # R metal, G oclusión, A lisura (URP)
    ms = bpy.data.images.new("ms", LADO // 2, LADO // 2, alpha=True); ms.colorspace_settings.name = "Non-Color"; ms.alpha_mode = "CHANNEL_PACKED"
    ms.pixels.foreach_set(np.stack([mt, np.ones_like(mt), np.zeros_like(mt), 1 - r], -1).ravel()); guardar(ms, "Mesa_%s_ms.png" % ap)
    print("MEDIAS %s: rugosidad %.2f, metal %.2f" % (ap, r[r > 0].mean(), mt.mean()))
    un = bpy.data.materials.new("Mesa_%s_Cuerpo" % ap); me.materials.clear(); me.materials.append(un)
    me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
    bpy.data.libraries.write(os.path.join(TMP, ap + ".blend"), {cu, fr}, fake_user=True); print("HORNEADO", ap, flush=True)

def exportar():
    datos = dict(bombilla=list(sc["bombilla"]), eje=list(sc["eje"])); final = []
    D = Vector((36.0, -1.7, 0.0))      # mismo desplazamiento que exportar.py
    for ap in ("Osciloscopio", "Medidor", "Generador"):
        for o in [o for o in bpy.data.objects if raiz(o).name == ap and o.type != "EMPTY"]: bpy.data.objects.remove(o)
        with bpy.data.libraries.load(os.path.join(TMP, ap + ".blend")) as (de, a): a.objects = [n for n in de.objects if n.startswith("Prop_Mesa_")]
        for o in a.objects: sc.collection.objects.link(o); final.append(o)
    for n, pre, nuevo in (("metal_office_desk", "metal", "Prop_Mesa_Escritorio"), ("classic_laptop", "classic", "Prop_Mesa_laptop"), ("desk_lamp_arm_01", "desk", "Mesa_Flexo")):
        ob = [o for o in bpy.data.objects if o.type == "MESH" and raiz(o).name.startswith(n)]; convertir(ob); final.append(unir(ob, nuevo))
    cab = [o for o in bpy.data.objects if o.type == "CURVE" and o.parent is None]; convertir(cab); final.append(unir(cab, "Mesa_Cables"))
    for o in list(bpy.data.objects):
        if o not in final: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in final:
        o.data.transform(Matrix.Translation(D))
        if len(o.data.uv_layers) > 1: raise SystemExit("Varios juegos de UV en " + o.name)
        for s in o.material_slots:
            if s.material.name[-4:-3] == ".": s.material = bpy.data.materials.get(s.material.name[:-4]) or s.material      # copia del horneado -> original
        print("PIEZA", o.name, len(o.data.loop_triangles) or sum(len(p.vertices) - 2 for p in o.data.polygons), [round(x, 2) for x in o.dimensions], [s.material.name for s in o.material_slots])
    bpy.ops.export_scene.fbx(filepath=os.path.join(SAL, "Mesa.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", use_tspace=False, path_mode="STRIP", embed_textures=False,
        axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, add_leaf_bones=False, use_custom_props=False, colors_type="NONE")
    datos["bombilla"] = list(Vector(datos["bombilla"]) + D); json.dump(datos, open(os.path.join(SAL, "mesa.json"), "w"))
    for n in ("panel_osc", "panel_med", "panel_gen", "crt", "vfd", "esfera_a", "esfera_b", "portatil", "et_cal", "et_inv", "et_cinta"): shutil.copy(os.path.join(AQUI, "Mesa", n + ".png"), SAL)
    for m in ("metal_office_desk", "classic_laptop", "desk_lamp_arm_01"):
        T4 = os.path.join(AQUI, "Fuentes", "mod4k", m, "textures", m + "_%s_4k.jpg")
        for s in ("diff", "nor_gl"): shutil.copy(T4 % s, SAL)
        im = bpy.data.images.load(T4 % "arm"); im.colorspace_settings.name = "Non-Color"; L = im.size[0]; a = np.empty(L * L * 4, np.float32); im.pixels.foreach_get(a)
        a = a.reshape(L // 2, 2, L // 2, 2, 4).mean((1, 3)); ms = bpy.data.images.new(m + "ms", L // 2, L // 2, alpha=True); ms.colorspace_settings.name = "Non-Color"; ms.alpha_mode = "CHANNEL_PACKED"
        ms.pixels.foreach_set(np.stack([a[..., 2] * METAL, a[..., 0], a[..., 0] * 0, 1 - a[..., 1]], -1).ravel()); ms.filepath_raw = os.path.join(SAL, m + "_ms.png"); ms.file_format = "PNG"; ms.save()
    print("EXPORTADO", len(final), "piezas")
hornear(resto[0]) if modo == "hornear" else exportar()
