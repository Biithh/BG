# Revisión 13 · Detalles mejorados y paso a Unity

Fecha: 21/12/2026. Parte de la Revisión 12 (Backrooms de 72 × 56 m con salas de función aparente).

## Petición de Axel

Mejorar los sofás (texturas y modelo), la fuente de agua, las barandillas y las escaleras, que se veían low poly,
hacerlo en Blender y meterlo directamente en el juego en Unity, sin enviarle renders.

## Qué cambia en Blender (`backrooms.py`)

- **Sofás**: sofá moderno modelado con cojines mullidos (subdivisión, bisel y desplazamiento suave), cojines con
  hundimiento y caída aleatorios y patas torneadas, tapizado en pana, terciopelo oliva, terciopelo ocre o lana de espiga
  con texturas escaneadas de Poly Haven. Además, sofás y sillón reales de Poly Haven: `Sofa_01`, `sofa_02` (hundido en el
  suelo), `sofa_03` (en la casa) y `ArmChair_01`.
- **Fuente de agua**: cuerpo redondeado, hueco con grifos rojo y azul, bandeja con rejilla, puerta, dispensador de vasos,
  garrafa PET de 19 l con nervios, hueca y con agua dentro.
- **Escalera**: peldaños de roble con mamperlán redondeado, contrahuellas pintadas, alfombra con varillas, zanca cerrada,
  balaústres torneados (dos por peldaño), postes de arranque y llegada, pasamanos moldurado y pasamanos metálico en la pared.
- **Barandilla de la galería**: zócalo, balaústres torneados cada 13 cm, pasamanos moldurado y postes cada ~4,5 m.
- **Otros**: sillas monobloque, estanterías metálicas, cajas de cartón, farola y cama de Poly Haven; lámpara de pie y mesas
  de centro de roble modeladas.
- La geometría se agrupa por material y por bloques de 12 m (`{material}_{i}_{j}`) para que Unity pueda descartar lo que no se ve.

Recursos de terceros: `Blender/Recursos/PolyHaven` (modelos y texturas CC0 de https://polyhaven.com).

## Exportación a Unity

    blender -b --python-exit-code 1 -P Blender/Revision13/backrooms.py -- unity

Escribe en `Assets/Backrooms13`: `Backrooms13.fbx`, texturas, audio y `Nivel13.json` (materiales, luces, colisiones,
objetos con sonido y salas). Ejes: Blender (x, y, z) → Unity (x, z, y).

## Montaje en Unity (`Assets/Editor/Backrooms13.cs`)

Menú **Cartografo > Backrooms 13**:

1. *Preparar importación*: ajustes de texturas, materiales URP Lit y UV de lightmap del FBX.
2. *Montar escena*: crea `Assets/Scenes/Backrooms13.unity` (primera en Build Settings) con colisiones, luces horneadas de
   área, sondas de reflexión, sonido, fluorescentes que parpadean, hallazgos con acorde, postprocesado y jugador.
3. *Hornear luz*: horneado GPU (resolución 14, 48/320 muestras, 4 rebotes, AO).

Calibración: potencia en Unity = 0,12 × vatios de Blender / (π · área); los paneles de los fluorescentes brillan sin aportar
luz al horneado (la ponen las luces de área).

## Pruebas hechas (Unity 6000.3.15f1)

- Horneado final: 4 lightmaps de 2048, sin errores. Avisos: cuatro mallas `Negro_*` con UV nulas quedan fuera del horneado.
- Jugador: aparece apoyado en el suelo; sube los 16 peldaños hasta la galería (2,43 m), recorre la galería, la barandilla
  frena el paso y vuelve a bajar.
- Rendimiento en el editor con la vista Game pequeña: unos 190 fps, ~0,9 M triángulos visibles, 387 lotes. No es una
  medida del ejecutable a 1080p.
- Capturas del motor (no renders de Blender) en `Prueba13/`.

## Pendiente

- Probar a mano en Play: ratón, sonido de pasos y sensación de escala.
- Compilar el ejecutable de Windows y medir rendimiento real a 1080p.
- Corregir las UV de las mallas `Negro_*`.
