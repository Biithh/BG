# Verticalidad: Las Fosas y El Atrio (nivel 0, 24/12/2026)

2.ª versión aprobada y metida en el juego. No rehornea el mapa: son dos piezas aparte, con su luz en los vértices.

## Archivos

- `salas.py`: construye las salas y saca las vistas.
  `blender -b --factory-startup --python-exit-code 1 -P salas.py` (añadir `-- nombre_de_vista` para una sola).
- `exportar_juego.py`: hornea y escribe `Assets/Verticalidad` (`salas.bytes`, `salas.json`, `Texturas/`).
  `blender -b --factory-startup --python-exit-code 1 -P salas.py -- exportar` (unos 90 s).
- `Salas.blend`: la escena `BG_Verticalidad`.
- `Vistas/`: renders de Blender (no son capturas del motor). `_planta` y `_seccion` son maquetas.

## Muebles nuevos y cosas atravesadas (aprobados el 24/12/2026)

- `muebles.py` → `Muebles.blend`: cama, ropa de las camas de hierro, mesas bajas, mueble de la tele y alfombras.
  `salas.py` los coloca en las habitaciones.
- `raros.py` → `Raros.blend`: muebles atravesando suelo, pared y techo, ventanal interior y puerta de lamas.
  `-- exportar` (usa `exportar_raros.py`, menos de 1 min) escribe `Assets/Raros/`.
- `descargar.py`: baja los modelos CC0 de Poly Haven que usan estos dos.
- Renders: `Vistas/hoja_muebles.png` y `Vistas/hoja_raros.png`.
- En Unity los reparte `Assets/Editor/RarosMontaje.cs` (lo llama `VerticalidadMontaje`): cuántos van de cada
  cosa está en la tabla `Reparto`. La luz de cada copia sale de las paredes y el suelo que la rodean.
- Los ventanales no tienen nada detrás: el pasillo lo dibuja `Assets/Raros/Ventanal.shader`. Caben en cualquier
  pared lisa y no se puede entrar.
- La puerta de lamas es una `Puerta15` con `sentido = 90` (abre hacia la habitación) y da a un hueco negro.

## En Unity

- `Assets/Editor/VerticalidadMontaje.cs`: menú `Cartografo > Mapa 22 > Verticalidad` (repetible). También lo llama
  `Mapa22Montaje` al montar, así que un remontaje del mapa las conserva.
- `Assets/Scripts/Verticalidad.cs`: pasos, fundido, caída en los pozos, luces y zumbido.
- `Assets/Verticalidad/Sala.shader`: luz horneada con el color, la niebla y la linterna del mapa.
- Autoprueba: `Cartografo.exe -verticalidad <carpeta>` cruza los pasos, fotografía, mide y sale.

## Cómo se llega

Un vano negro con marco en la zona amarilla, a unos 16 m andando de la salida, lleva a El Atrio. En El Atrio:
la entrada devuelve al vano; el pasillo norte (abriendo su puerta) lleva a Las Fosas; los demás pasillos devuelven
al mapa en sitios distintos. En Las Fosas, el hueco sur vuelve al Atrio, el norte al mapa, y caer en un pozo
mata: se cae a oscuras, suena el golpe, sale «Has muerto» y se despierta al principio (Sala 0).

## Panel F9 (para revisar el mapa)

`Assets/Scripts/PanelTP.cs` muestra a la derecha los niveles y sus lugares; un clic te lleva allí. Los lugares los
calcula `Assets/Editor/PanelMontaje.cs` al montar las salas (vistas y recorridos de `mapa22.json`, puertas, placas
sueltas y las dos salas). Autoprueba: `Cartografo.exe -panel <carpeta>` visita y fotografía todos.

## Las salas

- **Las Fosas** (30 × 36 m, techo 4,2 m, 36 pozos de 4 × 4 m y 70 m de hondo, negros a partir de unos 30): inspirada en las «Pitfalls» del
  nivel 0 (wiki de fans). Todo igual, sin objetos.
- **El Atrio** (14 × 14 m, 10,2 m de alto): cinco pasillos abajo; arriba, seis puertas del juego con salón,
  trastero, dormitorio, oficina, sala de espera y enfermería; más arriba, puertas inalcanzables.

Unos 600.000 triángulos, que solo se dibujan estando dentro.
