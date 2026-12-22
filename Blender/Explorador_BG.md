# Explorador de BG

El archivo Explorador_BG.blend contiene el modelo en reposo, el esqueleto y las tres texturas de 4096 × 4096. Para revisar las animaciones, activar Pose Position en Armature y elegir walk o run en el editor de acciones. La malla de juego usa una reducción al 42 % y conserva cuatro influencias por vértice.

El modelo se basa en [Hiker de Grab3D](https://grab3d.com/models/characters/hiker/), publicado bajo CC0. Se combinaron las versiones rigged y de alta resolución. Adaptaciones de BG incluyen los materiales, los iris, la barba y el pelo por hebras en Blender. En Unity, HombreBG.cs controla el esqueleto y el shader Piel conserva el pelo de la malla base para reducir el coste. La cámara principal oculta la cabeza. Mantener V permite ver al jugador desde fuera.

## Andar, correr, agachado y de lado

De pie, el juego usa las acciones walk y run del modelo. El modelo no trae andar agachado: Blender/marchas.py lo construye a partir de walk. Tras cambiar cualquiera de las tres, exportarlas de nuevo y compilar:

    blender -b Blender/Explorador_BG.blend --python-exit-code 1 -P Blender/exportar_marcha.py

El script escribe Assets/Resources/Explorador/Marcha.bytes sin guardar el .blend y corrige los pocos centímetros que las acciones quedan sobre el suelo. HombreBG.cs ajusta las piernas a la zancada del juego (andar a 1,9 m/s, agachado a 1,1 m/s, correr a 4,5 m/s). Parado, agachado quieto, tumbado y la mano que sujeta la linterna siguen siendo procedurales.

De lado y en diagonal no hay clip propio: las caderas giran hasta 65° hacia donde se va, el tronco reparte el giro y la cabeza mira al frente. Marchas.ladear lo hace en Blender y HombreBG.PrepararMarcha en el juego. Hacia atrás la vuelta se recorre al revés.

El argumento -videoAndar graba 15 s de andar y correr en la carpeta NIVEL0_VIDEO; -videoLado graba 20 s de paso lateral y agachado. La prueba -andar15 admite -rumbo grados (90 = a la derecha) y -linterna.

La compilación se genera con CompilarEquipo15.Ejecutar en Build/Windows. El argumento -hombre15 genera capturas en Cartografo_Data. Se puede verificar el agarre con -equipo15, la marcha con -marcha15 y el arrastre con -marcha15 -apoyo15.
