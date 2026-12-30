"""Monta la escena y después importa sonidos y materiales del código, en una sola sesión del editor."""
import re
import traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
GUIONES = ('montar_escena.py', 'importar_extras.py', 'importar_audio.py')

# Antes de gastar tiempo: que todos los nombres del motor que usan los guiones existan.
faltan = []
for g in GUIONES:
    for nombre in set(re.findall(r'unreal\.((?:[A-Za-z0-9_]+)(?:\.[A-Z][A-Z0-9_]+)?)', (RAIZ / 'Herramientas' / g).read_text(encoding='utf-8'))):
        objeto = unreal
        for parte in nombre.split('.'):
            objeto = getattr(objeto, parte, None)
            if objeto is None:
                faltan.append(nombre)
                break
if faltan:
    unreal.log_error('MONTAR FALLO nombres que no existen: ' + ', '.join(sorted(faltan)))
    (RAIZ / 'Saved' / 'montar.ok').write_text('faltan ' + ', '.join(sorted(faltan)))
else:
    salir = unreal.SystemLibrary.quit_editor
    for g in GUIONES:
        texto = (RAIZ / 'Herramientas' / g).read_text(encoding='utf-8').replace('unreal.SystemLibrary.quit_editor()', '')
        try:
            exec(compile(texto, g, 'exec'), {'__name__': g})
        except Exception:
            unreal.log_error('MONTAR FALLO ' + traceback.format_exc())
unreal.SystemLibrary.quit_editor()
