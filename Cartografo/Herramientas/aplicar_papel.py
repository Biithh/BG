"""Pone el papel del Nivel 0 sin rehacer la escena. Dentro del editor, después de texturas_papel.py."""
import json
import traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
BASE = '/Game/BG'
exec((RAIZ / 'Herramientas' / 'montar_escena.py').read_text(encoding='utf-8').split('\ndef montar():')[0]
     .replace("RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))", ''))

try:
    datos = json.loads((FUENTE / 'montaje.json').read_text(encoding='utf-8'))
    tex = texturas()
    EAL.save_directory(BASE + '/Texturas', only_if_is_dirty=True, recursive=True)
    papel_nivel0(datos, tex)
    puerta()                                     # no compilaba: las puertas salían con el material gris
    EAL.save_directory(BASE + '/Materiales', only_if_is_dirty=True, recursive=True)
    (RAIZ / 'Saved' / 'papel.ok').write_text('ok')
except Exception:
    unreal.log_error('PAPEL FALLO ' + traceback.format_exc())
    (RAIZ / 'Saved' / 'papel.ok').write_text(traceback.format_exc())
unreal.SystemLibrary.quit_editor()
