# Bloques de salas para el Nivel 0 (24/12/2026, **pendientes de aprobación, no están en el juego**)

Para que al andar cambie lo que se ve: bloques de 27 × 27 m con cuatro salas unidas, repartidos por el mar
amarillo del mapa. El primero: salón hundido, galería con barandilla, nave de columnas y nichos, y plaza con
escaparate («Almacenes Lucero», nombre propio).

- `tipos.py`: las salas, con `V.aire` / `V.solido` como el generador del mapa, más lámparas y muebles.
- `maqueta.py`: la maqueta y sus fotos (`Vistas/`). `-- plano` dibuja dónde irían los 16 bloques (`SITIOS`).

Si se aprueban: antes de integrar faltan más tipos de sala para que no haya dos bloques iguales. La integración
va en `Blender/Mapa22/escena.py` (como `vacios.py`) y obliga a volver a hornear la luz de todo el mapa.

## La tienda grande (**en el juego** desde el 24/12, pendiente de que la juegue)

«Almacenes Lucero», aprobada. Es una pieza aparte del mapa, como El Atrio (no rehornea nada). Entrada y salida son iguales, como en la película:
un hueco marcado con cinta azul en una pared (en el Nivel 0, a unos 22 m andando de la salida; en la tienda, en el
aparcamiento). La pared ondula dentro de la cinta al acercarse y, al tocarla mirando hacia ella, absorbe al jugador y
sale por el otro lado (`Verticalidad.Atravesar`, `Assets/Tienda/Portal.shader` y `Remolino.shader`).
En el panel F9 sale como «Almacenes Lucero».

- `tienda.py` (maqueta y renders; fotos en `Vistas/tienda_*.png`), `bajar_tienda.py` (modelos CC0).
- `exportar_tienda.py`: `blender -b --factory-startup --python-exit-code 1 -P tienda.py -- exportar` (unos 2 min).
  Simplifica los modelos (de 39 M a 1,4 M de triángulos), hornea la luz en los vértices y escribe `Assets/Tienda`.
- `Assets/Editor/TiendaMontaje.cs`: menú `Cartografo > Mapa 22 > Tienda`; `TiendaMontaje.Revisar` además comprueba que
  se llega andando a cada zona y hace capturas. También lo llama `VerticalidadMontaje`.
- Autoprueba en el juego: `Cartografo.exe -tienda <carpeta>` cruza los dos portales andando, los fotografía, mide y sale.
- Se renderiza con **un solo Blender a la vez**: la gráfica es de 8 GB y dos a la vez no terminan.
