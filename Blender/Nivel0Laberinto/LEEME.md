# Nivel 0 · Laberinto

Estado a 22/12/2026: **aprobado y montado en el juego** (`Assets/Scenes/Nivel0.unity`,
`Build/Windows/Cartografo.exe`). La Sala 0 (inicio, mesa y tablero) es la de siempre.
`Backrooms15.unity` queda sin tocar por si hay que volver al mapa anterior.

## Lo pedido
- Moqueta beige muy realista, normalmente húmeda de un líquido desconocido.
- Cuartos rectangulares; algunos anchísimos, otros imposiblemente altos o estrechos.
- El mapa anterior convertido en un laberinto, con objetos escasos.
- El espacio se cierra sobre sí mismo: en línea recta se vuelve al punto de partida.
- Luces que cambian; unas funcionan, otras apagadas; bajo algunas rotas, cristales y cables.
- Lámpara de referencia: panel de rejilla 4x4 con cuatro tubos, uno apagado y un cable delante.

## Cómo está hecho
- 150 x 150 m con los bordes conectados. El juego recoloca el mapa por trozos de 15 m y salta al
  jugador 150 m sin que se note (`Assets/Scripts/Laberinto.cs`).
- La luz de paredes, suelos y techos está horneada en Cycles (canal R fija, G y B parpadeos).
- Muebles y pilares del mapa anterior están en las salas que usan los 20 encargos; reciben luz
  ambiente calculada desde las lámparas que los ven.
- Los reflejos de los charcos solo muestran paneles sin muro por medio.
- El proyecto trabaja en espacio de color *gamma*: los sombreadores calculan en lineal y codifican
  a la salida. Los mapas de luz se importan en RGB9E5 (BC6H los rompe en cuadrados).

## Regenerar (desde la raíz de BG)
    py Blender/Nivel0Laberinto/plano.py
    blender -b -P Blender/Nivel0Laberinto/escena.py -- exportar 256 4096   # geometría y luz (~15 min)
    py Blender/Nivel0Laberinto/misiones.py                                  # encargos a las salas nuevas

En Unity: menú `Cartografo > Nivel 0 > Montar laberinto`, y compilar con `CompilarEquipo15.Ejecutar`.

## Comprobaciones
- `plano.py`: todas las celdas alcanzables y ninguna recta cortada.
- `Nivel0Verificar.Ejecutar`: recorre las colisiones reales y comprueba los 20 encargos.
- `Cartografo.exe -pruebaNivel0`: anda los 150 m, mide tiempos y saca capturas (variable
  `NIVEL0_CAPTURAS` para elegir carpeta). No toca el guardado. No mover el ratón mientras corre.
- `Nivel0Montaje.Capturas`: capturas desde las cámaras de `Assets/Nivel0/vistas.txt`.
- `Cartografo.exe -videoNivel0`: juega solo un recorrido de 30 s y guarda fotogramas y `sonido.wav`
  en la carpeta `NIVEL0_VIDEO`. Acepta un encargo: copiar antes `misiones_Nivel0.*` y restaurarlo
  después. El MP4 se monta con el secuenciador de vídeo de Blender.

Las imágenes de `Vistas/` son renders de Cycles hechos antes de reservar la Sala 0 y las salas de
los encargos: no son capturas del motor y la distribución ha cambiado desde entonces.

## Pendiente
- Recorrido a mano: sonido, parpadeo, sensación de humedad y las 20 misiones jugadas.
- Los charcos brillan menos que en Cycles (reflejan los paneles, no las paredes).
- `Assets/Nivel0/Generado/piezas.asset` pesa 161 MB: GitHub no admite archivos de más de 100 MB.
