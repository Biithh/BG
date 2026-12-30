import unreal, json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
src=(root/'Herramientas/montar_escena.py').read_text(encoding='utf8')
exec(src.split('\ntry:\n    montar()')[0])
datos=json.loads((FUENTE/'montaje.json').read_text(encoding='utf8'))
tex={}
unreal.AssetRegistryHelpers.get_asset_registry().wait_for_completion()
padres={'parking':maestro('M_Aparcamiento')}
if '-soloparking' not in unreal.SystemLibrary.get_command_line().lower():
    padres['lucero']=maestro('M_Lucero')
for padre in padres.values():
    assert EAL.save_loaded_asset(padre,False)
lista=[(i,e) for i,e in acabados_lucero(datos,tex) if e['padre'] in padres]
for i,e in lista:
    mi=instancia(f'MI_{i:04d}',padres[e['padre']],e,tex)
    MEL.update_material_instance(mi)
    assert EAL.save_loaded_asset(mi,False)
unreal.log('LUCERO OK %d materiales %d normales'%(len(lista),len(tex)))

