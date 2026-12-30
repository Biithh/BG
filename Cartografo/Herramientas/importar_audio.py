"""Importa la música (en bucle) y las pisadas de Fuente a /Game/BG/Audio. Dentro del editor."""
import traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
DESTINO = '/Game/BG/Audio'


def audio():
    ficheros = [f for c in ('Musica', 'Pasos', 'Maquina') for f in sorted((RAIZ / 'Fuente' / c).glob('*.wav'))]
    tareas = []
    for f in ficheros:
        t = unreal.AssetImportTask()
        for k, v in (('filename', str(f)), ('destination_path', DESTINO), ('automated', True), ('save', False), ('replace_existing', True)):
            t.set_editor_property(k, v)
        tareas.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)
    for f in ficheros:
        ruta = f'{DESTINO}/{f.stem}'
        sonido = unreal.EditorAssetLibrary.load_asset(ruta)
        if not sonido:
            raise RuntimeError('sin importar ' + f.name)
        sonido.set_editor_property('looping', f.parent.name == 'Musica')
        unreal.EditorAssetLibrary.save_loaded_asset(sonido, False)
    unreal.log('AUDIO importado %d: ' % len(ficheros) + ', '.join(f.stem for f in ficheros))


try:
    audio()
    (RAIZ / 'Saved' / 'audio.ok').write_text('ok')
except Exception:
    unreal.log_error('MONTAR FALLO ' + traceback.format_exc())
    (RAIZ / 'Saved' / 'audio.ok').write_text(traceback.format_exc())
unreal.SystemLibrary.quit_editor()
