# Saltar y trepar sobre objetos (22/12/2026)

## Intención
Poder subirse a los objetos del nivel con un movimiento fluido y creíble. Sirve a la exploración;
no añade objetivos ni peligro.

## Caminos considerados
1. **Trepar según la altura** (elegido): manos al borde, impulso, rodilla arriba. Salto corto si no
   hay nada delante. Más trabajo.
2. Solo un salto de unos 50 cm. Rápido, pero sin manos y sin llegar a las mesas.

La animación se construye por código en Blender sobre el esqueleto del explorador
(`Blender/Trepar/trepar.py`), porque el modelo solo trae `walk` y `run` y así las manos y los pies
quedan clavados al borde real. No se usa captura de movimiento.

## Comportamiento en el juego (pendiente de aprobar el vídeo)
- **Espacio.** Sin nada delante: salto corto (32 cm). Con un borde delante, según su altura:
  0,32–0,60 m zancada; 0,60–1,00 m manos e impulso; 1,00–1,30 m saltar y trepar.
  Por encima de 1,30 m no se sube.
- Solo si arriba hay superficie donde apoyar los pies y hueco para el cuerpo; si no cabe de pie,
  acaba agachado.
- Los movimientos se interpolan según la altura real; manos y pies van al borde detectado.
- La cámara sigue el recorrido del vídeo y el ratón sigue funcionando por encima.
- La mano con linterna la conserva encendida y apoya los nudillos (decisión propia, a revisar).
- Trepar gasta estamina; agotado no se puede el movimiento alto (decisión propia, a revisar).
- Bajar es andar fuera del borde: cae con gravedad y amortigua al aterrizar.

## Fuera de alcance
Trepar estando tumbado, colgarse de cornisas, saltar huecos con carrerilla.

## Cómo se comprueba
Manos y pies apoyados sin deslizamiento, sin saltos de articulación, sin atravesar el objeto,
recorrido con las colisiones reales del Nivel 0 y capturas del motor aparte de las de Blender.
