# Revisión 11 · Backrooms con salas de función aparente (solo Blender, pendiente de aprobación)

Aplica el análisis de la partida comentada (Referencias/Documentos/CARTOGRAFO-ANALISIS-VIDEO-COMENTADO.md)
sobre la base de la Revisión 10. Diseño original: no reproduce mapas ni escenas del juego de referencia.

- Paleta amarillo verdoso; luces más dispersas (22 % huecos, 10 % apagadas, 5 % parpadeo), paneles
  cuadrados y alargados, un 12 % de salas a oscuras repartidas por el mapa.
- Arquitectura: arcos de medio punto, tabiques a media altura con remate de madera, puertas
  entreabiertas, papel de rayas y de lunares en algunas salas.
- Galería alta (2,4 m) en la nave con barandilla de madera, escalera de 16 peldaños y un sofá que
  mira a la silla de oficina sola.
- Salas con función aparente: sofás (uno hundido en el suelo), almacén con estanterías, palés y una
  farola de calle, rincón de casa con parqué y lámpara de pie, dormitorio oscuro con un maniquí,
  papeles por el suelo.
- `ambiente.py` añade `Descubrimiento.wav` para los lugares emblemáticos.

`blender -b -P Blender/Revision11/backrooms.py -- [rapido] [Vista ...]`. Las imágenes de `Vistas/`
son renders de Cycles, no capturas de Unity. Pendiente: colisiones de hojas de puerta y paso a Unity.
