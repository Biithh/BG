"""Saca capturas del nivel dentro del editor y lo cierra. Van a Saved/Screenshots/WindowsEditor."""
import json
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
nivel = json.loads((RAIZ / 'Fuente' / 'nivel.json').read_text(encoding='utf-8'))
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Nivel0/Nivel0')


def U(x, y, z):
    return unreal.Vector(z * 100, x * 100, y * 100)


vistas = [('inicio', U(36, 1.61, -35.3), U(36, 2.0, -25.7))]
# Los mismos puntos que "Las sillas" y "Los sofás" del panel F9 de Unity: pie, rumbo y cabeceo.
for nombre, x, z, rumbo, cabeceo in (('sillas', -8.46, 7.5, -135, 12.987), ('sofas', 64.7, -1.99, -90, 12.976)):
    ojo = U(x, 1.66, z)
    d = unreal.MathLibrary.get_forward_vector(unreal.Rotator(roll=0, pitch=-cabeceo, yaw=rumbo))
    vistas.append((nombre, ojo, unreal.Vector(ojo.x + d.x * 300, ojo.y + d.y * 300, ojo.z + d.z * 300)))
# la foto espera a que la imagen se asiente, así no sale con ruido
unreal.SystemLibrary.execute_console_command(None, 'r.HighResScreenshotDelay 96')

estado = {'i': 0, 't': -900, 'tarea': None, 'camara': None}      # primero deja compilar sombreadores


def paso(dt):
    estado['t'] += 1
    i = estado['i']
    if i >= len(vistas):
        if estado['t'] > 120:
            unreal.unregister_slate_post_tick_callback(mango)
            (RAIZ / 'Saved' / 'capturas.ok').write_text('ok')
            unreal.SystemLibrary.quit_editor()
        return
    nombre, ojo, mira = vistas[i]
    rot = unreal.MathLibrary.find_look_at_rotation(ojo, mira)
    editor.set_level_viewport_camera_info(ojo, rot)          # Lumen acumula en la vista antes de la foto
    if estado['t'] == 1:
        cam = eas.spawn_actor_from_class(unreal.CameraActor, ojo, rot)
        cam.camera_component.set_editor_property('field_of_view', 101.0)      # 69º en vertical a 16:9
        cam.camera_component.set_editor_property('constrain_aspect_ratio', False)
        estado['camara'] = cam
    elif estado['t'] >= 150 and estado['tarea'] is None:      # si la vista aún no está lista devuelve None
        estado['tarea'] = unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, nombre + '.png', estado['camara'])
    elif estado['t'] > 180 and estado['tarea'] and estado['tarea'].is_task_done():
        eas.destroy_actor(estado['camara'])
        unreal.log('CAPTURA ' + nombre)
        estado['i'] += 1
        estado['t'] = 0
        estado['tarea'] = None


mango = unreal.register_slate_post_tick_callback(paso)
