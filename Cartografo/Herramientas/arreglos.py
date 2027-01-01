"""Mete en el mapa los cambios pedidos por Axel. Se ejecuta en el editor, después de

    python Herramientas/preparar_arreglos.py
    blender -b --factory-startup -P Herramientas/modelar_arreglos.py

Crea el material del límite de visión, cambia las mallas recortadas, coloca la sala de los científicos y el
exterior de la tienda, y rehace El Pozo y los pasillos del vacío (escaleras_vacio.py). Se puede repetir.
"""
import json
import traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
FUENTE = RAIZ / 'Fuente/ue'
BASE = '/Game/BG'
EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
ATOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ETIQUETA = unreal.Name('Arreglo')
BIEN = RAIZ / 'Saved/arreglos.ok'
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(*a):
    unreal.log('ARREGLOS ' + ' '.join(map(str, a)))


def ue(p):
    return unreal.Vector(p[2] * 100, p[0] * 100, p[1] * 100)


def importar(ficheros, destino):
    tareas = []
    for f in ficheros:
        t = unreal.AssetImportTask()
        for k, v in (('filename', str(f)), ('destination_path', destino), ('automated', True), ('save', False), ('replace_existing', True)):
            t.set_editor_property(k, v)
        tareas.append(t)
    ATOOLS.import_asset_tasks(tareas)


def mallas(carpeta, nombres):
    todas = {}
    for ruta in EAL.list_assets(carpeta, recursive=True, include_folder=False):
        a = EAL.load_asset(ruta)
        if isinstance(a, unreal.StaticMesh):
            todas[ruta.rsplit('.', 1)[-1]] = a
    salida = {}
    for n in nombres:
        cual = todas.get(n) or next((a for k, a in todas.items() if k.endswith('_' + n)), None)
        assert cual, ('falta la malla', n, sorted(todas)[:8])
        salida[n] = cual
    return salida


def preparar(sm, nanite, choca):
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    bs = smes.get_lod_build_settings(sm, 0)
    bs.set_editor_property('generate_lightmap_u_vs', False)
    bs.set_editor_property('use_full_precision_u_vs', True)
    bs.set_editor_property('max_lumen_mesh_cards', 24)
    smes.set_lod_build_settings(sm, 0, bs)
    ns = sm.get_editor_property('nanite_settings')
    ns.set_editor_property('enabled', nanite)
    if choca:
        ns.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
        ns.set_editor_property('fallback_percent_triangles', 1.0)
        sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    smes.set_nanite_settings(sm, ns, True)


# ------------------------------------------------------------------ límite de visión
def limite_vista():
    ruta = BASE + '/Materiales/M_LimiteVista'
    m = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else ATOOLS.create_asset('M_LimiteVista', BASE + '/Materiales', unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
    def nodo(clase, x, y, **p):
        n = MEL.create_material_expression(m, clase, x, y)
        for k, v in p.items():
            n.set_editor_property(k, v)
        return n
    color = nodo(unreal.MaterialExpressionSceneTexture, -900, 0, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    entradas = [('C', color, 'Color'), ('P', nodo(unreal.MaterialExpressionWorldPosition, -900, 200), ''),
                ('O', nodo(unreal.MaterialExpressionCameraPositionWS, -900, 320), '')]
    for i, (n, v) in enumerate((('Inicio', 900), ('Fin', 2700), ('Peso', 0))):
        entradas.append((n, nodo(unreal.MaterialExpressionScalarParameter, -900, 440 + 90 * i, parameter_name=n, default_value=v), ''))
    c = nodo(unreal.MaterialExpressionCustom, -400, 100, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3,
             code='float d = abs(P.z - O.z);\nfloat k = 1 - saturate((d - Inicio) / (Fin - Inicio));\nreturn C.rgb * lerp(1, k * k, Peso);')
    lista = []
    for n, _, _ in entradas:
        e = unreal.CustomInput()
        e.set_editor_property('input_name', n)
        lista.append(e)
    c.set_editor_property('inputs', lista)
    for n, o, s in entradas:
        assert MEL.connect_material_expressions(o, s, c, n), n
    assert MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)


def papel_pozo():
    """El papel del Nivel 0 bajo mucha más luz: el mismo dibujo, casi crema."""
    ruta = BASE + '/Materiales/M_PapelPozo'
    if EAL.does_asset_exist(ruta):
        return
    m = EAL.duplicate_asset(BASE + '/Materiales/M_PapelNivel0', ruta)
    antes = MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, 0, 200)
    c.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c.set_editor_property('code', 'float g = dot(C, float3(.45, .5, .05));\nreturn lerp(C, float3(1.02, .95, .60) * g * 1.12, .8);')
    e = unreal.CustomInput()
    e.set_editor_property('input_name', 'C')
    c.set_editor_property('inputs', [e])
    assert MEL.connect_material_expressions(antes, '', c, 'C') and MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)


# ------------------------------------------------------------------ mallas recortadas
def recortes(actores, plan, datos):
    importar([FUENTE / 'arreglos.glb'], BASE + '/MallasArreglos')
    nombres = list(plan['mallas'].values()) + list(plan['colision'].values()) + list(plan['sueltas'])
    hechas = mallas(BASE + '/MallasArreglos', nombres)
    por_id = {str(a['id']): a for a in datos['actores']}
    vidrio = {i for i, m in datos['materiales'].items() if m['padre'] in ('vidrio', 'agua', 'portal')}
    for i, n in plan['mallas'].items():
        a, sm = por_id[i], hechas[n]
        preparar(sm, not any(str(k) in vidrio for k in a['mats']), any('malla' in c for c in a.get('colisiones', [])))
        comp = actores['u' + i][0].static_mesh_component
        comp.set_static_mesh(sm)
        unico = plan['materiales'].get(i)
        for k, s in enumerate(sm.get_editor_property('static_materials')):
            if unico:
                comp.set_material(k, EAL.load_asset(f'{BASE}/Materiales/{unico}'))
                continue
            cual = a['mats'][int(str(s.get_editor_property('material_slot_name'))[1:])]
            comp.set_material(k, EAL.load_asset(f'{BASE}/Materiales/MI_{cual:04d}'))
    for i, n in plan['colision'].items():
        preparar(hechas[n], False, True)
        hijos = [x for x in actores['c' + i] if 'Cube' not in x.static_mesh_component.static_mesh.get_name()]
        assert len(hijos) == 1, (i, len(hijos))
        hijos[0].static_mesh_component.set_static_mesh(hechas[n])
    for n, d in plan['sueltas'].items():
        preparar(hechas[n], not d['choca'], d['choca'])
    EAL.save_directory(BASE + '/MallasArreglos', only_if_is_dirty=False, recursive=True)


def extras():
    """Las funciones con las que se montó el mapa, sin ejecutar nada."""
    texto = (RAIZ / 'Herramientas/importar_extras.py').read_text(encoding='utf8')
    ambito = {'__name__': 'extras', '__file__': str(RAIZ / 'Herramientas/importar_extras.py')}
    exec(compile(texto.split('\ntry:\n')[0], 'importar_extras.py', 'exec'), ambito)
    return ambito


def reponer(actores, plan, datos):
    """Deshace lo que un pase anterior quitó o recortó y este ya no pide, para que repetir dé siempre lo mismo."""
    x = extras()
    originales = x['mallas_importadas']()
    mats = {int(n): EAL.load_asset(f'{BASE}/Materiales/MI_{int(n):04d}') for n in datos['materiales']}
    quitados = set(plan['quitar'])
    faltan, vueltas = [], 0
    for a in datos['actores']:                                   # de padres a hijos
        if a['padre'] in quitados:
            quitados.add(a['id'])
        if a['id'] in quitados or 'malla' not in a:
            continue
        hay = actores.get(f"u{a['id']}")
        if not hay:
            faltan.append(a)
            continue
        comp = hay[0].static_mesh_component
        if str(a['id']) not in plan['mallas'] and comp.static_mesh and 'MallasArreglos' in comp.static_mesh.get_path_name():
            sm = originales[a['malla']]
            comp.set_static_mesh(sm)
            for k, s in enumerate(sm.get_editor_property('static_materials')):
                comp.set_material(k, mats[a['mats'][int(str(s.get_editor_property('material_slot_name'))[1:])]])
            vueltas += 1
    if faltan:
        x['montar_actores'](dict(datos, actores=faltan), originales, mats)
        nuevos = {str(t) for a in faltan for t in (f"u{a['id']}", f"c{a['id']}")}
        for b in EAS.get_all_level_actors():
            for t in b.get_editor_property('tags'):
                if str(t) in nuevos:
                    actores.setdefault(str(t), []).append(b)
    log('repuestos', len(faltan), [a['nombre'] for a in faltan][:40], 'mallas devueltas', vueltas)


def sin_horno(plan):
    """La luz pintada en las texturas del atrio sobra ahora que tiene lámparas de verdad. De los muebles copiados de la tienda, copia sin ella."""
    for n in plan['sin_horno']:
        mi = EAL.load_asset(f'{BASE}/Materiales/MI_{n:04d}')
        MEL.set_material_instance_scalar_parameter_value(mi, 'Horneada', 0)
        MEL.update_material_instance(mi)
    for n in sorted({m for d in plan['sueltas'].values() for m in d['mats'] if m.startswith('L_')}):
        ruta = f'{BASE}/Materiales/{n}'
        mi = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else EAL.duplicate_asset(f'{BASE}/Materiales/MI_{n[2:]}', ruta)
        MEL.set_material_instance_scalar_parameter_value(mi, 'Horneada', 0)
        MEL.update_material_instance(mi)
    extras()['techo']()
    EAL.save_directory(BASE + '/Materiales', only_if_is_dirty=True, recursive=True)


def poner(plan):
    """Pasillos nuevos y copias de muebles y puertas. Las sillas propias vienen de nuevas.glb."""
    j = json.loads((FUENTE / 'nuevas.json').read_text(encoding='utf8'))
    propias = [n for n, d in j['piezas'].items() if d.get('molde')]
    hechas = mallas(BASE + '/MallasArreglos', list(plan['sueltas']))
    hechas.update({'N_' + n: sm for n, sm in mallas(BASE + '/MallasNuevas', propias).items()})
    def sale(n, p, yaw, choca):
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, ue(p), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        a.set_actor_label(n)
        a.set_folder_path('Arreglos')
        a.set_editor_property('tags', [ETIQUETA])
        k = a.static_mesh_component
        k.set_static_mesh(hechas[n])
        k.set_collision_profile_name('BlockAll' if choca else 'NoCollision')
        for i, s in enumerate(hechas[n].get_editor_property('static_materials')):
            s = str(s.get_editor_property('material_slot_name'))
            cual = plan['sueltas'][n]['mats'][int(s[1:])] if n in plan['sueltas'] else 'MI_' + s
            m = EAL.load_asset(f'{BASE}/Materiales/{cual}')
            assert m, cual
            k.set_material(i, m)
    for n, d in plan['sueltas'].items():
        if not d['molde']:
            sale(n, (0, 0, 0), 0, d['choca'])
    for o in plan['poner']:
        sale('N_Mueble_' + o['modelo'], o['p'], o['yaw'], False)


def quitar_cajas(actores, plan):
    for m in plan['cajas_quitar']:
        for x in actores.get(f"c{m['actor']}", []):
            if unreal.SystemLibrary.is_valid(x) and (x.get_actor_location() - unreal.Vector(*m['p'])).length() < 1:
                EAS.destroy_actor(x)


def mover_cajas(actores, plan):
    for m in plan['cajas_mover']:
        cerca = lambda p: next((x for x in actores[f"c{m['actor']}"] if (x.get_actor_location() - unreal.Vector(*p)).length() < 1), None)
        x = cerca(m['de'])
        if x is None:
            assert cerca(m['p']), ('no está la caja', m)
            continue
        x.set_actor_location(unreal.Vector(*m['p']), False, False)
        x.set_actor_scale3d(unreal.Vector(*m['s']))


def quitar(actores, plan):
    def borrar(a):
        for h in a.get_attached_actors():
            borrar(h)
        EAS.destroy_actor(a)
    for i in plan['quitar']:
        for a in actores.get(f'u{i}', []) + actores.get(f'c{i}', []):
            if unreal.SystemLibrary.is_valid(a):          # puede haber caído ya con su padre
                borrar(a)


def cajas(plan):
    cubo = EAL.load_asset('/Engine/BasicShapes/Cube')
    for c in plan['cajas']:
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, ue(c['c']), unreal.Rotator(roll=0, pitch=0, yaw=c.get('yaw', 0)))
        a.set_actor_scale3d(unreal.Vector(c['s'][2], c['s'][0], c['s'][1]))
        a.set_actor_label(c['nombre'])
        a.set_folder_path('Arreglos')
        a.set_editor_property('tags', [ETIQUETA])
        k = a.static_mesh_component
        k.set_static_mesh(cubo)
        m = EAL.load_asset(f"{BASE}/Materiales/{c['mat']}") if c.get('mat') else None
        if m:
            k.set_material(0, m)
        else:
            k.set_visibility(False)
            k.set_cast_shadow(False)
        k.set_collision_profile_name('BlockAll')


# ------------------------------------------------------------------ lo nuevo
def pantalla_mate():
    """El cristal del ordenador de la tienda: como el del tablero, pero sin que las lámparas tapen las letras."""
    ruta = BASE + '/Materiales/M_Terminal'
    if EAL.does_asset_exist(ruta):
        return
    m = EAL.duplicate_asset(BASE + '/Materiales/M_Pantalla', ruta)
    MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_ROUGHNESS).set_editor_property('r', .7)
    brillo = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 450)
    brillo.set_editor_property('r', .1)
    MEL.connect_material_property(brillo, '', unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)


def pantalla_nitida():
    """La imagen de las pantallas mientras se usan: se pinta tras el suavizado temporal, que la emborronaba al moverse."""
    ruta = BASE + '/Materiales/M_PantallaNitida'
    if EAL.does_asset_exist(ruta):
        return
    m = ATOOLS.create_asset('M_PantallaNitida', BASE + '/Materiales', unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_MOTION_BLUR)
    t = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
    t.set_editor_property('parameter_name', 'Tex')
    t.set_editor_property('texture', unreal.load_asset('/Engine/EngineResources/Black'))
    escalares = {}
    for nombre, valor, y in (('Brillo', 5, 250), ('Tapa', 0, 400)):
        e = escalares[nombre] = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, y)
        e.set_editor_property('parameter_name', nombre)
        e.set_editor_property('default_value', valor)
    por = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    assert MEL.connect_material_expressions(t, 'RGB', por, 'A') and MEL.connect_material_expressions(escalares['Brillo'], '', por, 'B')
    assert MEL.connect_material_property(por, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    assert MEL.connect_material_property(escalares['Tapa'], '', unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)


def equipo():
    """Material de las piezas horneadas (horno.py): color, relieve y oclusión/rugosidad/metal en una textura."""
    ruta = BASE + '/Materiales/M_Equipo'
    if EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    m = ATOOLS.create_asset('M_Equipo', BASE + '/Materiales', unreal.Material, unreal.MaterialFactoryNew())
    P, S = unreal.MaterialProperty, unreal.MaterialSamplerType
    def textura(nombre, y, tipo, cual):
        n = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, y)
        n.set_editor_property('parameter_name', nombre)
        n.set_editor_property('texture', EAL.load_asset(f'{BASE}/TexturasNuevas/T_H_Maquina_{cual}'))
        n.set_editor_property('sampler_type', tipo)
        return n
    c, x, n = textura('BaseTex', 0, S.SAMPLERTYPE_COLOR, 'C'), textura('MaskTex', 300, S.SAMPLERTYPE_MASKS, 'M'), textura('NormalTex', 600, S.SAMPLERTYPE_NORMAL, 'N')
    for nodo, salida, p in ((c, 'RGB', P.MP_BASE_COLOR), (x, 'R', P.MP_AMBIENT_OCCLUSION), (x, 'G', P.MP_ROUGHNESS), (x, 'B', P.MP_METALLIC), (n, 'RGB', P.MP_NORMAL)):
        assert MEL.connect_material_property(nodo, salida, p), p
    m.set_editor_property('used_with_nanite', True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)
    return m


def ajustar_texturas(ficheros):
    for f in ficheros:
        t = EAL.load_asset(f'{BASE}/TexturasNuevas/{f.stem}')
        if f.stem.startswith('T_H_') and f.stem[-2:] in ('_N', '_M'):
            normal = f.stem.endswith('_N')
            t.set_editor_property('srgb', False)
            t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP if normal else unreal.TextureCompressionSettings.TC_MASKS)
            t.set_editor_property('flip_green_channel', normal)             # vienen en convención OpenGL
        elif f.stem.startswith('T_Esc_'):                                   # dibujos del ordenador: nítidos y siempre enteros
            t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            t.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            t.set_editor_property('never_stream', True)
            t.set_editor_property('filter', unreal.TextureFilter.TF_BILINEAR if f.stem in ('T_Esc_Fondo', 'T_Esc_Linterna') else unreal.TextureFilter.TF_NEAREST)


def nuevas():
    pantalla_mate()
    pantalla_nitida()
    j = json.loads((FUENTE / 'nuevas.json').read_text(encoding='utf8'))
    def cambiada(f):
        u = RAIZ / 'Content/BG/TexturasNuevas' / (f.stem + '.uasset')
        return not u.exists() or u.stat().st_mtime < f.stat().st_mtime
    ficheros = [f for f in sorted((FUENTE / 'texturas_nuevas').glob('*.png')) if cambiada(f)]
    importar(ficheros, BASE + '/TexturasNuevas')
    ajustar_texturas(ficheros)
    EAL.save_directory(BASE + '/TexturasNuevas', only_if_is_dirty=True, recursive=True)
    equipo()
    importar([FUENTE / 'nuevas.glb'], BASE + '/MallasNuevas')
    hechas = mallas(BASE + '/MallasNuevas', j['piezas'])
    mats = {}
    for n, d in j['materiales'].items():
        if n == 'X_papel':
            mats[n] = EAL.load_asset(BASE + '/Materiales/M_PapelNivel0')
            continue
        ruta = f'{BASE}/Materiales/MI_{n}'
        mi = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else ATOOLS.create_asset(
            'MI_' + n, BASE + '/Materiales', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        if d.get('horno'):
            MEL.set_material_instance_parent(mi, equipo())
            for p, c in (('BaseTex', 'C'), ('MaskTex', 'M'), ('NormalTex', 'N')):
                t = EAL.load_asset(f'{BASE}/TexturasNuevas/{d["horno"]}_{c}')
                MEL.set_material_instance_texture_parameter_value(mi, p, t)
                assert t and MEL.get_material_instance_texture_parameter_value(mi, p) == t, (n, p)
            MEL.update_material_instance(mi)
            mats[n] = mi
            continue
        MEL.set_material_instance_parent(mi, EAL.load_asset(BASE + '/Materiales/' + ('M_Vidrio' if d['opaco'] is not None else 'M_Base')))
        if d['tex']:
            t = next((EAL.load_asset(f'{BASE}/{c}/{d["tex"]}') for c in ('TexturasNuevas', 'Texturas') if EAL.does_asset_exist(f'{BASE}/{c}/{d["tex"]}')), None)
            assert t, d['tex']
            MEL.set_material_instance_texture_parameter_value(mi, 'BaseTex', t)
        MEL.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(*d['color'], 1))
        MEL.set_material_instance_vector_parameter_value(mi, 'Emission', unreal.LinearColor(*(d['emite'] or (0, 0, 0)), 1))
        for k, v in (('Roughness', d['rug']), ('Metallic', d['metal']), ('Horneada', d['brillo_tex']), ('NormalStrength', 0)):
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
        if d['opaco'] is not None:
            MEL.set_material_instance_scalar_parameter_value(mi, 'Opacity', d['opaco'])
        MEL.update_material_instance(mi)
        mats[n] = mi
    for n, d in j['piezas'].items():
        sm = hechas[n]
        preparar(sm, n == 'LuceroVerde', d['choca'])      # el resto se ve de cerca: malla completa
        if d.get('molde'):
            continue
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, ue(d['pos']), unreal.Rotator())
        a.set_actor_label(n)
        a.set_folder_path('Arreglos')
        a.set_editor_property('tags', [ETIQUETA] + ([unreal.Name(d['etiqueta'])] if d['etiqueta'] else []))
        k = a.static_mesh_component
        k.set_mobility(unreal.ComponentMobility.MOVABLE if d['etiqueta'] else unreal.ComponentMobility.STATIC)
        k.set_static_mesh(sm)
        k.set_cast_shadow(d['sombra'])
        if d.get('oculta'):
            a.set_actor_hidden_in_game(True)
        k.set_collision_profile_name('BlockAll' if d['choca'] else 'NoCollision')
        for i, s in enumerate(sm.get_editor_property('static_materials')):
            cual = mats.get(str(s.get_editor_property('material_slot_name')))      # al reimportar quedan huecos de antes, sin uso
            if cual:
                k.set_material(i, cual)
    for l in j['luces']:
        clase = unreal.RectLight if l['tam'] else unreal.SpotLight if l['foco'] else unreal.PointLight
        a = EAS.spawn_actor_from_class(clase, ue(l['p']), unreal.Rotator(roll=0, pitch=l['mira'][0], yaw=l['mira'][1]) if clase != unreal.PointLight else unreal.Rotator())
        a.set_actor_label('Luz_' + l['nombre'])
        a.set_folder_path('Arreglos')
        a.set_editor_property('tags', [ETIQUETA] + ([unreal.Name(l['etiqueta'])] if l.get('etiqueta') else []))
        c = a.get_component_by_class(unreal.LightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', unreal.LightUnits.LUMENS)
        c.set_editor_property('intensity', l['lumenes'])
        c.set_editor_property('attenuation_radius', l['alcance'] * 100)
        c.set_light_color(unreal.LinearColor(*l['color'], 1))
        c.set_cast_shadows(l['sombra'])
        if l['tam']:
            c.set_editor_property('source_width', l['tam'][0] * 100)
            c.set_editor_property('source_height', l['tam'][1] * 100)
            c.set_editor_property('barn_door_length', 0)
        if l['foco']:
            c.set_editor_property('outer_cone_angle', l['foco'] / 2)
            c.set_editor_property('inner_cone_angle', l['foco'] / 5)
    for c in ('TexturasNuevas', 'MallasNuevas', 'Materiales'):
        EAL.save_directory(f'{BASE}/{c}', only_if_is_dirty=True, recursive=True)


def todo():
    # ARREGLOS=nuevas,pozo en el entorno repite solo esas partes sobre un mapa que ya los tiene.
    import os
    partes = os.environ.get('ARREGLOS', 'mapa,nuevas,pozo').split(',')
    if 'mapa' in partes:
        limite_vista()
    papel_pozo()
    plan = json.loads((FUENTE / 'arreglos.json').read_text(encoding='utf8'))
    datos = json.loads((FUENTE / 'montaje.json').read_text(encoding='utf8'))
    assert unreal.EditorLoadingAndSavingUtils.load_map('/Game/Nivel0/Nivel0')
    actores = {}
    for a in EAS.get_all_level_actors():
        if ETIQUETA in a.get_editor_property('tags') and 'nuevas' in partes:
            EAS.destroy_actor(a)
            continue
        for t in a.get_editor_property('tags'):
            actores.setdefault(str(t), []).append(a)
    if 'mapa' in partes:
        reponer(actores, plan, datos)
        recortes(actores, plan, datos)
        sin_horno(plan)
    quitar_cajas(actores, plan)
    mover_cajas(actores, plan)
    for i, r in plan['recolocar'].items():
        actores['u' + i][0].set_actor_location_and_rotation(unreal.Vector(*r['p']), unreal.Rotator(roll=0, pitch=0, yaw=r['gira']), False, False)
    quitar(actores, plan)
    if 'nuevas' in partes:
        cajas(plan)
        nuevas()
        poner(plan)
    assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log('mapa guardado')
    if 'pozo' not in partes:
        return
    texto = (RAIZ / 'Herramientas/escaleras_vacio.py').read_text(encoding='utf8').replace('ue.SystemLibrary.quit_editor()', 'pass')
    exec(compile(texto, 'escaleras_vacio.py', 'exec'), {'__name__': 'escaleras_vacio'})
    s = (RAIZ / 'Saved/vacio.ok').read_text()
    assert s == 'ok', s


try:
    BIEN.unlink(missing_ok=True)
    todo()
    BIEN.write_text('ok')
    log('LISTO')
except Exception:
    BIEN.write_text(traceback.format_exc())
    unreal.log_error('ARREGLOS FALLO ' + traceback.format_exc())
unreal.SystemLibrary.quit_editor()
