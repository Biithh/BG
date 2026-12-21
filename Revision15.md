# Cartógrafo · Revisión 15

## Probar la demo

Abre `Build/Backrooms15/Cartografo.exe`. La revisión 14 sigue en su carpeta.

- Usa WASD para caminar, el ratón para mirar y Mayús para acelerar.
- Mira una puerta desde cerca y pulsa E cuando aparezca el aviso. La hoja se abre hacia el lado opuesto. Si se detiene al cerrar, apártate de su recorrido. También puedes pulsar E para invertir el movimiento.
- Pulsa F para encender la linterna. En Esc puedes ajustar la potencia entre el 60 % y el 165 %. El haz baja de intensidad al acercarte a una superficie.
- Pulsa R para volver a la entrada y cerrar todas las puertas.

Abre `Comparar15.html` desde la carpeta del proyecto para ver las mismas cámaras en Blender y Windows, comparar la linterna o ver la puerta del dormitorio abierta y cerrada. Arrastra la línea central o selecciónala con Tab y usa las flechas.

## Editar el nivel

La escena es `Assets/Scenes/Backrooms15.unity`. Ábrela en Unity 6000.3.15f1 y pulsa Play. El archivo de Blender está en `Blender/Revision15/Backrooms.blend`.

El generador `Blender/Revision15/backrooms.py` reconstruye el modelo desde cero. Guarda una copia si has editado el archivo de Blender a mano. Desde la raíz del proyecto, con Blender 4.4 en la ruta de ejecutables, puedes reproducir las vistas con

```
blender -b --python-exit-code 1 -P Blender/Revision15/backrooms.py -- rapido unity Pasos Paso2 Cama Tele Tubo Cruce PasilloEste Archivo Doble Estantes Curva0 Nave Sofas Inicio
```

Revisa las imágenes en `Blender/Revision15/Vistas`. Para actualizar la escena, copia el contenido de `Blender/Revision15/Intercambio` a `Assets/Backrooms15` conservando los archivos .meta existentes. En Unity, usa el menú Cartografo → Backrooms 15 → Preparar todo. Este paso regenera la escena y la iluminación. Al acabar, selecciona 4 Compilar Windows.

## Comprobaciones

El ejecutable con las opciones `-batchmode -prueba15` prueba el suelo, el arco, las escaleras, la linterna y las puertas en ambos sentidos. Guarda las vistas sin interfaz en `Build/Backrooms15/Prueba`. El proceso termina con código cero si las comprobaciones pasan.

Para comprobar las imágenes desde la raíz del proyecto usa `python Blender/Revision15/validar15.py .` con NumPy y Pillow. Para comprobar los accesos del plano usa `python Blender/Revision15/pasos15.py Assets/Backrooms15` y repite añadiendo `otro` para invertir el giro. Esta última comprobación requiere NumPy y SciPy. El cálculo usa una cuadrícula de 5 cm y el radio del personaje. Las escaleras se prueban dentro del juego.
