"""Quita del nivel las mallas que no tienen ningún triángulo (restos vacíos de las lámparas antiguas)."""
import json
import struct
import traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
try:
    d = (RAIZ / 'Fuente' / 'ue' / 'escena.glb').read_bytes()
    j = json.loads(d[20:20 + struct.unpack('<I', d[12:16])[0]])
    vacias = {m['name'] for m in j['meshes'] if not m['primitives']}
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/Nivel0/Nivel0')
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    quitadas = 0
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor):
            c = a.static_mesh_component
            if c.static_mesh and c.static_mesh.get_name() in vacias:
                c.set_static_mesh(None)
                quitadas += 1
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    borradas = sum(unreal.EditorAssetLibrary.delete_asset(f'/Game/BG/Mallas/escena/StaticMeshes/{n}') for n in vacias
                   if unreal.EditorAssetLibrary.does_asset_exist(f'/Game/BG/Mallas/escena/StaticMeshes/{n}'))
    (RAIZ / 'Saved' / 'vacias.ok').write_text(f'ok: {len(vacias)} vacias, {quitadas} actores, {borradas} borradas')
except Exception:
    (RAIZ / 'Saved' / 'vacias.ok').write_text(traceback.format_exc())
unreal.SystemLibrary.quit_editor()
