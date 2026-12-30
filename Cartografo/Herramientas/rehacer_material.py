"""Rehace materiales sueltos de importar_extras.py: py rehacer_material.py guante [pantalla ...]"""
import sys
import traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
try:
    guion = (RAIZ / 'Herramientas' / 'importar_extras.py').read_text(encoding='utf-8')
    ambito = {'__name__': 'extras'}
    exec(compile(guion.split('\ntry:\n    unreal.EditorLoadingAndSavingUtils')[0], 'importar_extras.py', 'exec'), ambito)
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    for nombre in sys.argv[1:]:
        ambito[nombre]()
    unreal.EditorAssetLibrary.save_directory(ambito['BASE'] + '/Materiales', only_if_is_dirty=True, recursive=True)
    (RAIZ / 'Saved' / 'material.ok').write_text('ok')
except Exception:
    (RAIZ / 'Saved' / 'material.ok').write_text(traceback.format_exc())
unreal.SystemLibrary.quit_editor()
