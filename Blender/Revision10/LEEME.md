# Revisión 10 · Backrooms ampliados (solo Blender, pendiente de aprobación)

- `backrooms.py`: genera el nivel completo (72 × 56 m, 85 salas sobre rejilla de 2 m), texturas
  (`Texturas/`), materiales PBR, luminarias con luz de área real, atrezo, `layout.json`
  (salas, luces, colisiones, cámaras) y `Backrooms.blend`; renderiza las vistas en `Vistas/`.
  `blender -b -P Blender/Revision10/backrooms.py -- [rapido] [Vista ...]`
- `ambiente.py`: sonidos sintéticos en bucle (`Audio/`): fluorescente, sala, parpadeo, máquina, televisor.

Zonas: inicio, nave de pilares (4,8 m de techo), pasillo largo de 56 m, sala de las sillas,
archivo visto por una ventana interior (se llega rodeando), transición a azulejo con una
rejilla iluminada en cian, zona oscura con un televisor encendido, máquina expendedora,
silla de oficina sola, fuente de agua, radio, señal de salida, reloj, enchufes y placas de
techo manchadas o ausentes. Luces apagadas (5 %) y parpadeantes (5 %) marcadas en layout.json.

Las imágenes de `Vistas/` son renders de Cycles, no capturas de Unity. Siguiente paso tras la
aprobación de Axel: exportar a Unity (FBX + colisiones de layout.json + luces y sonido).
