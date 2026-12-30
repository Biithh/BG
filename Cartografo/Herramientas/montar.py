"""Monta /Game/Nivel0/Nivel0 a partir de Fuente/ (ver convertir.py y sala0.py). Se ejecuta dentro del editor.

Rehace la escena cada vez; las texturas, materiales y mallas solo si faltan o si existe Saved/rehacer_todo.
Todo lo de /Game/Nivel0 es generado: no poner ahí nada hecho a mano.
"""
import json, math, traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
FUENTE = RAIZ / 'Fuente'
UNITY = RAIZ.parent / 'BG' / 'Assets'
BASE = '/Game/Nivel0'
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ATOOLS = unreal.AssetToolsHelpers.get_asset_tools()


def log(*a):
    unreal.log('MONTAR ' + ' '.join(str(x) for x in a))


def importar(ficheros, destino):
    tareas = []
    for f in ficheros:
        t = unreal.AssetImportTask()
        for k, v in (('filename', str(f)), ('destination_path', destino), ('automated', True), ('save', False), ('replace_existing', True)):
            t.set_editor_property(k, v)
        tareas.append(t)
    ATOOLS.import_asset_tasks(tareas)


def activos(carpeta, clase):
    salida = []
    for ruta in EAL.list_assets(carpeta, recursive=True):
        a = EAL.load_asset(ruta)
        if isinstance(a, clase):
            salida.append(a)
    return salida


# ------------------------------------------------------------------ texturas
def texturas(rutas):
    importar(rutas, BASE + '/Texturas')
    salida = {}
    for r in rutas:
        t = EAL.load_asset(f'{BASE}/Texturas/{r.stem}')
        if not t:
            raise RuntimeError('No se importó ' + str(r))
        if r.stem.endswith('_N') or '_nor_' in r.stem:
            t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            t.set_editor_property('srgb', False)
            t.set_editor_property('flip_green_channel', True)      # vienen en convención OpenGL
        if r.stem.endswith('_AO'):
            t.set_editor_property('srgb', False)                   # es un dato, no un color
        salida[r.name] = t
    return salida


# ------------------------------------------------------------------ materiales
def nodo(m, clase, x, y, **props):
    n = MEL.create_material_expression(m, clase, x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def material(nombre, mezcla=None, dos_caras=False):
    ruta = f'{BASE}/Materiales/{nombre}'
    if EAL.does_asset_exist(ruta):                          # se rehace en el sitio: las mallas ya lo usan
        m = EAL.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = ATOOLS.create_asset(nombre, BASE + '/Materiales', unreal.Material, unreal.MaterialFactoryNew())
    if mezcla is not None:
        m.set_editor_property('blend_mode', mezcla)
    m.set_editor_property('two_sided', dos_caras)
    return m


def maestro(nombre, mezcla=None, dos_caras=False):
    m = material(nombre, mezcla, dos_caras)
    uv = nodo(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    tiling = nodo(m, unreal.MaterialExpressionScalarParameter, -900, 120, parameter_name='Tiling', default_value=1.0)
    uvt = nodo(m, unreal.MaterialExpressionMultiply, -700, 40)
    MEL.connect_material_expressions(uv, '', uvt, 'A')
    MEL.connect_material_expressions(tiling, '', uvt, 'B')
    base = nodo(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, -200, parameter_name='BaseTex',
                texture=EAL.load_asset('/Engine/EngineResources/WhiteSquareTexture'))
    normal = nodo(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, 250, parameter_name='NormalTex',
                  texture=EAL.load_asset('/Engine/EngineMaterials/DefaultNormal'),
                  sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    MEL.connect_material_expressions(uvt, '', base, 'UVs')
    MEL.connect_material_expressions(uvt, '', normal, 'UVs')
    tinte = nodo(m, unreal.MaterialExpressionVectorParameter, -500, -380, parameter_name='Tint',
                 default_value=unreal.LinearColor(1, 1, 1, 1))
    color = nodo(m, unreal.MaterialExpressionMultiply, -200, -250)
    MEL.connect_material_expressions(base, 'RGB', color, 'A')
    MEL.connect_material_expressions(tinte, '', color, 'B')
    # oclusión pintada (la moqueta): color *= 1 + (ao - 1) * AOStrength
    ao = nodo(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, -620, parameter_name='AOTex',
              texture=EAL.load_asset('/Engine/EngineResources/WhiteSquareTexture'))
    MEL.connect_material_expressions(uvt, '', ao, 'UVs')
    fuerza = nodo(m, unreal.MaterialExpressionScalarParameter, -500, -480, parameter_name='AOStrength', default_value=0.0)
    uno = nodo(m, unreal.MaterialExpressionConstant, -350, -700, r=1.0)
    mezclado = nodo(m, unreal.MaterialExpressionLinearInterpolate, -100, -520)
    MEL.connect_material_expressions(uno, '', mezclado, 'A')
    MEL.connect_material_expressions(ao, 'R', mezclado, 'B')
    MEL.connect_material_expressions(fuerza, '', mezclado, 'Alpha')
    final = nodo(m, unreal.MaterialExpressionMultiply, 50, -300)
    MEL.connect_material_expressions(color, '', final, 'A')
    MEL.connect_material_expressions(mezclado, '', final, 'B')
    MEL.connect_material_property(final, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(normal, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    for nom, prop, val, y in (('Roughness', unreal.MaterialProperty.MP_ROUGHNESS, .8, 480),
                              ('Metallic', unreal.MaterialProperty.MP_METALLIC, 0.0, 560)):
        p = nodo(m, unreal.MaterialExpressionScalarParameter, -500, y, parameter_name=nom, default_value=val)
        MEL.connect_material_property(p, '', prop)
    emi = nodo(m, unreal.MaterialExpressionVectorParameter, -500, 650, parameter_name='Emission',
               default_value=unreal.LinearColor(0, 0, 0, 1))
    MEL.connect_material_property(emi, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if mezcla == unreal.BlendMode.BLEND_MASKED:
        MEL.connect_material_property(base, 'A', unreal.MaterialProperty.MP_OPACITY_MASK)
    if mezcla == unreal.BlendMode.BLEND_TRANSLUCENT:
        op = nodo(m, unreal.MaterialExpressionScalarParameter, -500, 760, parameter_name='Opacity', default_value=.3)
        MEL.connect_material_property(op, '', unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m)
    return m


def instancia(nombre, padre, tex=None, normal=None, tinte=(1, 1, 1), rugoso=.8, metal=0.0, emision=(0, 0, 0), tiling=1.0, opacidad=None,
              ao=None):
    ruta = f'{BASE}/Materiales/{nombre}'
    mi = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else ATOOLS.create_asset(
        nombre, BASE + '/Materiales', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, padre)
    if tex:
        MEL.set_material_instance_texture_parameter_value(mi, 'BaseTex', tex)
    if normal:
        MEL.set_material_instance_texture_parameter_value(mi, 'NormalTex', normal)
    MEL.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(*tinte, 1))
    MEL.set_material_instance_vector_parameter_value(mi, 'Emission', unreal.LinearColor(*emision, 1))
    for k, v in (('Roughness', rugoso), ('Metallic', metal), ('Tiling', tiling), ('Opacity', opacidad)):
        if v is not None:
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    if ao:
        MEL.set_material_instance_texture_parameter_value(mi, 'AOTex', ao)
        MEL.set_material_instance_scalar_parameter_value(mi, 'AOStrength', .6)   # como en Unity
    MEL.update_material_instance(mi)
    return mi


def material_tubo():
    m = material('M_Tubo')
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    luz = nodo(m, unreal.MaterialExpressionPerInstanceCustomData, -600, 0, data_index=0, const_default_value=0.0)
    color = nodo(m, unreal.MaterialExpressionVectorParameter, -600, 120, parameter_name='Color',
                 default_value=unreal.LinearColor(30, 29, 24, 1))
    mult = nodo(m, unreal.MaterialExpressionMultiply, -350, 60)
    MEL.connect_material_expressions(luz, '', mult, 'A')
    MEL.connect_material_expressions(color, '', mult, 'B')
    MEL.connect_material_property(mult, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    base = nodo(m, unreal.MaterialExpressionConstant3Vector, -350, -150, constant=unreal.LinearColor(.35, .36, .33, 1))
    MEL.connect_material_property(base, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = nodo(m, unreal.MaterialExpressionConstant, -350, 220, r=.18)
    MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    return m


# ------------------------------------------------------------------ mallas
def preparar(sm, colision=True, cartas=32):
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if colision:
        sm.get_editor_property('body_setup').set_editor_property(
            'collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    bs = smes.get_lod_build_settings(sm, 0)
    bs.set_editor_property('max_lumen_mesh_cards', cartas)
    smes.set_lod_build_settings(sm, 0, bs)


def colocar(sm, carpeta, colision=True):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = eas.spawn_actor_from_object(sm, unreal.Vector(0, 0, 0))
    a.set_folder_path(carpeta)
    if not colision:
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return a


def instanciado(nombre, sm, mat, transformaciones, datos=None):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    actor.set_actor_label(nombre)
    actor.set_folder_path('Luminarias')
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    raiz = sds.k2_gather_subobject_data_for_instance(actor)[0]
    h, fallo = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=raiz, new_class=unreal.InstancedStaticMeshComponent))
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    comp = lib.get_object(lib.get_data(h))
    comp.set_static_mesh(sm)
    comp.set_material(0, mat)
    comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    comp.set_editor_property('cast_shadow', False)           # no taparse su propia luz
    if datos is not None:
        comp.set_editor_property('num_custom_data_floats', 1)
    comp.add_instances(transformaciones, False, True)
    if datos is not None:
        for i, v in enumerate(datos):
            comp.set_custom_data_value(i, 0, v, False)
    return comp


# ------------------------------------------------------------------ luces
def V(p):
    return unreal.Vector(*p)


def U(x, y, z):
    """Punto de Unity (metros) a Unreal (cm)."""
    return unreal.Vector(z * 100, x * 100, y * 100)


SALA_Z = -24.0                                            # así la coloca la escena de Unity (Sala0 en z = -24)


def US(x, y, z):
    return U(x, y, z + SALA_Z)


def luz(clase, pos, lumenes, color, alcance, carpeta, rot=None, sombra=True):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = eas.spawn_actor_from_class(clase, pos, rot or unreal.Rotator())
    a.set_folder_path(carpeta)
    c = a.get_component_by_class(unreal.LightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', unreal.LightUnits.LUMENS)
    c.set_editor_property('intensity', lumenes)
    c.set_editor_property('attenuation_radius', alcance)
    c.set_light_color(unreal.LinearColor(*color, 1))
    c.set_editor_property('cast_shadows', sombra)
    return a, c


def luminarias(nivel, mallas_lum, mats):
    caja, reflector, tubo = mallas_lum
    cajas, datos_t, trans_t = [], [], []
    luces = 0
    for l in nivel['lamparas']:
        p, yaw = V(l['p']), l['yaw']
        rot = unreal.Rotator(roll=0, pitch=0, yaw=yaw)
        escala = unreal.Vector(1, 1, .55)
        cajas.append(unreal.Transform(p, rot, escala))
        k = min(1.0, l['zona'] / .8) ** .45                 # las zonas apagadas siguen oscuras, pero se ven
        potencia = sum(.25 if e == 0 else .05 if e == 1 else 0 for e in l['e'])
        co, si = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for i, e in enumerate(l['e']):
            if e == 3:
                continue
            d = -45 + 30 * i                                 # a lo largo del eje Y local
            trans_t.append(unreal.Transform(unreal.Vector(p.x - si * d, p.y + co * d, p.z), rot, escala))
            datos_t.append(k * (1.0 if e == 0 else .17 if e == 1 else 0.0))
        lum = 3600 * potencia * k
        if lum < 40:
            continue
        a, c = luz(unreal.RectLight, unreal.Vector(p.x, p.y, p.z - 9), lum, (1.0, .85, .57), 1000, 'Luces/Nivel0',
                   unreal.Rotator(roll=0, pitch=-90, yaw=yaw))
        c.set_editor_property('source_width', 112.0)
        c.set_editor_property('source_height', 112.0)
        c.set_editor_property('barn_door_angle', 88.0)
        luces += 1
    instanciado('Luminarias_Cajas', caja, mats['caja'], cajas)
    instanciado('Luminarias_Reflectores', reflector, mats['reflector'], cajas)
    instanciado('Luminarias_Tubos', tubo, mats['tubo'], trans_t, datos_t)
    log('luminarias', len(cajas), 'tubos', len(trans_t), 'luces', luces)


def lineal(c):
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


# Los materiales propios de la Sala 0, con los mismos valores que sus .mat de Unity.
SALA = {
    # nombre: (color, normal, tinte sRGB, rugosidad, metal, tiling, emisión)
    'Alfombra': ('dirty_carpet_diff_2k.jpg', 'dirty_carpet_nor_gl_2k.jpg', (.75, .45, .3), .95, 0, .6, (0, 0, 0)),
    'Cable': (None, None, (.015, .015, .017), .5, 0, 1, (0, 0, 0)),
    'Equipo': (None, None, (.78, .76, .7), .55, 0, 1, (0, 0, 0)),
    'FrenteEquipo': (None, None, (.08, .08, .09), .45, 0, 1, (0, 0, 0)),
    'Hierro': ('rusty_metal_02_diff_2k.jpg', 'rusty_metal_02_nor_gl_2k.jpg', (.33, .34, .37), .55, .85, 1.2, (0, 0, 0)),
    'Hormigon': ('concrete_floor_damaged_01_diff_2k.jpg', 'concrete_floor_damaged_01_nor_gl_2k.jpg', (.62, .66, .7), .7, 0, .32, (0, 0, 0)),
    'Junta': (None, None, (.02, .02, .025), .85, 0, 1, (0, 0, 0)),
    'Ladrillo': ('brick_wall_09_diff_2k.jpg', 'brick_wall_09_nor_gl_2k.jpg', (.34, .36, .4), .85, 0, .45, (0, 0, 0)),
    'MetalOscuro': ('rusty_metal_02_diff_2k.jpg', 'rusty_metal_02_nor_gl_2k.jpg', (.22, .23, .26), .6, .7, .8, (0, 0, 0)),
    'PanelPintado': ('concrete_wall_006_diff_2k.jpg', 'concrete_wall_006_nor_gl_2k.jpg', (1, 1, 1), .5, .15, .55, (0, 0, 0)),
    'PanelPintado2': ('concrete_wall_006_diff_2k.jpg', 'concrete_wall_006_nor_gl_2k.jpg', (.92, .97, 1), .53, .15, .7, (0, 0, 0)),
    'ParedAmarilla': ('concrete_wall_006_diff_2k.jpg', 'concrete_wall_006_nor_gl_2k.jpg', (1, .82, .2), .7, 0, .5, (0, 0, 0)),
    'Remache': (None, None, (.42, .45, .47), .4, .6, 1, (0, 0, 0)),
    'TableroCarcasa': (None, None, (.035, .037, .04), .35, .2, 1, (0, 0, 0)),
    'TableroPantalla': ('tablero_ui.png', None, (.92, .94, 1), .08, 0, 1, (1.5, 2.2, 3.4)),
    'TableroPie': (None, None, (.25, .26, .28), .35, .9, 1, (0, 0, 0)),
}


def importar_sala0(madre):
    importar([FUENTE / 'sala0.glb'], BASE + '/Sala0')
    usadas = {f for v in SALA.values() for f in v[:2] if f}
    tex = texturas([UNITY / 'Sala0' / 'Texturas' / f for f in sorted(usadas)])
    mis = {}
    for nombre, (c, n, tinte, rugoso, metal, tiling, emi) in SALA.items():
        mis[nombre] = instancia('MI_S0_' + nombre, madre, tex.get(c), tex.get(n), lineal(tinte), rugoso, metal, emi, tiling)
    for sm in activos(BASE + '/Sala0', unreal.StaticMesh):
        for i, s in enumerate(sm.get_editor_property('static_materials')):
            nombre = str(s.get_editor_property('material_slot_name'))
            if nombre in mis:
                sm.set_material(i, mis[nombre])
        preparar(sm, colision='Detalle' not in sm.get_name(), cartas=24)


def sala0():
    mallas = activos(BASE + '/Sala0', unreal.StaticMesh)
    for sm in mallas:
        a = colocar(sm, 'Sala0', colision='Detalle' not in sm.get_name())
        a.set_actor_location(unreal.Vector(SALA_Z * 100, 0, 0), False, False)
    log('sala0 mallas', len(mallas))

    calida, azul = (1, .74, .46), (.45, .62, 1)
    for x, y in ((-2.6, -9.4), (2.6, -9.4), (-2.6, -4.6), (2.6, -4.6)):
        luz(unreal.PointLight, US(36 + x, 4.0, y - 1.7), 2200, calida, 1300, 'Luces/Sala0')
    for x, y in ((6.45, -12.2), (6.45, -6.6), (-6.45, -12.2), (-6.45, -3.0)):
        luz(unreal.PointLight, US(36 + x, 2.5, y - 1.7), 380, calida, 600, 'Luces/Sala0', sombra=False)
    for pos, mira, color, lum in ((US(36, 7.6, -10.2), US(36, 3.0, -1.8), azul, 3400), (US(36, 2.3, -.6), US(36, 0, -6), (1, .74, .3), 1400)):
        rot = unreal.MathLibrary.find_look_at_rotation(pos, mira)
        a, c = luz(unreal.SpotLight, pos, lum, color, 3000, 'Luces/Sala0', rot)
        c.set_editor_property('outer_cone_angle', 57.0)
        c.set_editor_property('inner_cone_angle', 26.0)


def ambiente():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_editor_property('unbound', True)
    s = ppv.get_editor_property('settings')
    for k, v in (('auto_exposure_min_brightness', 3.4), ('auto_exposure_max_brightness', 6.1),
                 ('auto_exposure_bias', -.1), ('auto_exposure_speed_up', 1.5), ('auto_exposure_speed_down', .8),
                 ('bloom_intensity', .45), ('vignette_intensity', .45), ('film_grain_intensity', .10), ('color_saturation', unreal.Vector4(1, 1, 1, 1.06)),
                 ('scene_fringe_intensity', .12), ('motion_blur_amount', .2),
                 ('lumen_final_gather_quality', 4.0), ('lumen_scene_lighting_quality', 1.0), ('lumen_scene_detail', 1.0),
                 ('lumen_reflection_quality', 1.0)):
        s.set_editor_property('override_' + k, True)
        s.set_editor_property(k, v)
    ppv.set_editor_property('settings', s)


def personaje():
    ruta = '/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
    clase = EAL.load_blueprint_class(ruta)
    mov = unreal.get_default_object(clase).get_component_by_class(unreal.CharacterMovementComponent)
    mov.set_editor_property('max_walk_speed', 272.0)        # la velocidad del juego de Unity
    mov.set_editor_property('jump_z_velocity', 330.0)
    EAL.save_asset(ruta)


def rehacer_materiales(nivel):
    """Texturas y materiales (menos de un minuto). Devuelve los del mapa y el material madre."""
    log('texturas')
    tex = texturas(sorted((FUENTE / 'Texturas').iterdir()))
    log('materiales')
    madre = maestro('M_Base')
    recortada = maestro('M_Recortada', unreal.BlendMode.BLEND_MASKED, True)
    vidrio = maestro('M_Vidrio', unreal.BlendMode.BLEND_TRANSLUCENT, True)
    mats = {}
    for nombre, m in nivel['materiales'].items():
        doble = 'leaves' in nombre or 'fringe' in nombre
        padre = vidrio if m['transparente'] > 0 else recortada if m['recorte'] or doble else madre
        mats[nombre] = instancia('MI_' + m['clave'], padre, tex.get(m['base']), tex.get(m['normal']), m['color'],
                                 m['rugoso'], m['metal'], [c * 12 for c in m['emision']],
                                 opacidad=m['transparente'] or None, ao=tex.get(m.get('ao')))
    instancia('MI_LumCaja', madre, tinte=(.55, .54, .48), rugoso=.45)
    instancia('MI_LumReflector', madre, tinte=(.75, .75, .72), rugoso=.32, metal=1.0)
    material_tubo()
    instancia('MI_Agua', madre, tinte=(.006, .012, .01), rugoso=.04)
    return mats, madre


def importar_todo(nivel):
    """Lo lento (unos 10 minutos): además de los materiales, las mallas."""
    if EAL.does_directory_exist(BASE):
        EAL.delete_directory(BASE)
    mats, madre = rehacer_materiales(nivel)
    log('mapa')
    importar([FUENTE / 'mapa.glb'], BASE + '/Mapa')
    mallas = activos(BASE + '/Mapa', unreal.StaticMesh)
    log('mallas importadas', len(mallas), 'de', len(nivel['mallas']))
    with unreal.ScopedSlowTask(len(mallas), 'Preparando el mapa') as tarea:
        for sm in mallas:
            tarea.enter_progress_frame(1)
            sm.set_material(0, mats[nivel['mallas'][sm.get_name().split('_')[-1]]])
            preparar(sm)
    importar([FUENTE / 'luminaria.glb'], BASE + '/Luminaria')
    importar_sala0(madre)


def quitar_nanite_a_los_cristales():
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    cambiadas = 0
    for sm in activos(BASE + '/Mapa', unreal.StaticMesh) + activos(BASE + '/Sala0', unreal.StaticMesh):
        mats = [sm.get_material(i) for i in range(len(sm.get_editor_property('static_materials')))]
        if not any(m and m.get_blend_mode() == unreal.BlendMode.BLEND_TRANSLUCENT for m in mats):
            continue
        ns = sm.get_editor_property('nanite_settings')
        if not ns.get_editor_property('enabled'):
            continue
        ns.set_editor_property('enabled', False)
        smes.set_nanite_settings(sm, ns, True)
        EAL.save_loaded_asset(sm, False)
        cambiadas += 1
    log('cristales sin Nanite', cambiadas)


def crear_escena(nivel):
    niveles = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if EAL.does_asset_exist(BASE + '/Nivel0'):
        EAL.delete_asset(BASE + '/Nivel0')
    if not niveles.new_level(BASE + '/Nivel0'):
        raise RuntimeError('No se pudo crear el nivel')

    mallas = activos(BASE + '/Mapa', unreal.StaticMesh)
    for sm in mallas:
        colocar(sm, 'Mapa')
    log('mapa colocado', len(mallas))

    lum = {sm.get_name().split('_')[-1]: sm for sm in activos(BASE + '/Luminaria', unreal.StaticMesh)}
    mats_lum = {k: EAL.load_asset(f'{BASE}/Materiales/{v}') for k, v in
                (('caja', 'MI_LumCaja'), ('reflector', 'MI_LumReflector'), ('tubo', 'M_Tubo'))}
    luminarias(nivel, (lum['LumCaja'], lum['LumReflector'], lum['LumTubo']), mats_lum)

    agua = EAL.load_asset(BASE + '/Materiales/MI_Agua')
    plano = EAL.load_asset('/Engine/BasicShapes/Plane')
    for a in nivel['aguas']:
        o = colocar(plano, 'Agua', colision=False)
        o.set_actor_location(V(a['centro']), False, False)
        o.set_actor_scale3d(unreal.Vector(a['lado'][0] / 100, a['lado'][1] / 100, 1))
        o.static_mesh_component.set_material(0, agua)

    sala0()
    ambiente()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    # Play arranca delante de los sofás (el punto "Los sofás" del panel F9 de Unity). La sala inicial: US(36, 1.0, -11.3).
    eas.spawn_actor_from_class(unreal.PlayerStart, U(64.7, 1.0, -1.99), unreal.Rotator(roll=0, pitch=0, yaw=-90))
    niveles.save_current_level()


def montar():
    nivel = json.loads((FUENTE / 'nivel.json').read_text(encoding='utf-8'))
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    pedido = RAIZ / 'Saved' / 'rehacer_todo'
    if pedido.exists() or not EAL.does_asset_exist(BASE + '/Materiales/MI_Agua'):
        importar_todo(nivel)
        EAL.save_directory(BASE, only_if_is_dirty=False, recursive=True)
        pedido.unlink(missing_ok=True)
    else:
        rehacer_materiales(nivel)
        EAL.save_directory(BASE + '/Texturas', only_if_is_dirty=False, recursive=True)
        EAL.save_directory(BASE + '/Materiales', only_if_is_dirty=False, recursive=True)
    quitar_nanite_a_los_cristales()
    crear_escena(nivel)
    personaje()
    log('LISTO')


try:
    montar()
    (RAIZ / 'Saved' / 'montar.ok').write_text('ok')
except Exception:
    unreal.log_error('MONTAR FALLO ' + traceback.format_exc())
    (RAIZ / 'Saved').mkdir(exist_ok=True)
    (RAIZ / 'Saved' / 'montar.ok').write_text(traceback.format_exc())
unreal.SystemLibrary.quit_editor()
