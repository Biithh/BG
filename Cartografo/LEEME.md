# Cartógrafo en Unreal 5.7

Desde el 30/12/2026 esta es la única versión en la que se trabaja. Nació como traslado del juego de Unity,
que queda descartado; lo que se dice abajo de traer la escena desde Unity es solo historia.

## Jugar

`Probar.bat`, o directamente `Build/Windows/Cartografo.exe`. Alt+F4 cierra.

| Tecla | Acción |
|---|---|
| WASD, ratón | caminar y mirar |
| Mayús izquierda | correr |
| Espacio | saltar y trepar |
| C / Z | agacharse / tumbarse |
| E | abrir puertas, usar el tablero y el ordenador, coger el paquete |
| F | linterna |
| V (mantener) | vista en tercera persona |
| F9 | panel de teletransporte y modo volar |
| F10 | volar: WASD hacia donde se mira, Espacio sube, C baja, Mayús más rápido; atraviesa paredes y no cansa |
| F8 | reiniciar las misiones |
| R | volver a la entrada |
| Esc | pausa |

## Qué está trasladado

Mapa del Nivel 0 con sus muebles y materiales, luminarias con apagados, placas sueltas, puertas, sonido,
linterna, cuerpo y animaciones, trepar y saltar, tableta de misiones, panel F9, Las Fosas y El Atrio,
puente, tienda, escalera sin fin e iluminación Lumen con trazado de rayos.

Lo que en Unity seguía pendiente de aprobación (los bloques de salas) no se ha trasladado.

## Cambiar el código y volver a generar el ejecutable

Con el juego y el editor cerrados, desde esta carpeta:

    "C:\Program Files\Epic Games\UE_5.7\Engine\Build\BatchFiles\Build.bat" CartografoEditor Win64 Development -Project="%CD%\Cartografo.uproject"
    "C:\Program Files\Epic Games\UE_5.7\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="%CD%\Cartografo.uproject" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory="%CD%\Build"

El ejecutable se genera siempre encima de `Build/Windows`.

## Volver a traer la escena desde Unity

1. `Herramientas/unity/ExportarEscena.cs` exporta la escena desde una copia del proyecto (`_copia_unity`).
2. `python Herramientas/convertir_escena.py` la traduce a `Fuente/ue` y `Content/Datos`.
3. `UnrealEditor.exe <ruta>/Cartografo.uproject -ExecCmds="py <ruta>/Herramientas/todo.py"` monta el nivel,
   los sonidos y los materiales.

`/Game/Nivel0` y `/Game/BG` son generados: no poner ahí nada hecho a mano.

## Música

"The Lobby", de juanjo_sound (Backrooms Vol. 1, gratuito), suena en bucle en el Nivel 0 y se apaga al salir.
El archivo está en `Fuente/Musica`, junto a su licencia: se puede usar en el juego, pero no repartir suelto.
La importa `Herramientas/importar_audio.py`; el volumen y las zonas están en `SonidoNivel0.cpp`.
El resto del pack está en Descargas.

## Pisadas

Andar, correr, agachado, tumbado, impulso y aterrizaje tienen sus propios sonidos (`Fuente/Pasos`), hechos
con grabaciones CC0 de Kenney mediante `Herramientas/hacer_pisadas.py` (con el Python de Blender) e
importados con `Herramientas/importar_audio.py`. Los volúmenes están en `SonidoNivel0.cpp`.

## Paredes del Nivel 0

Papel clásico de flechas y, al acercarse a las piscinas, humedad que sube desde el suelo (empieza a 30 m,
completa a 6 m). Las texturas salen de `Herramientas/texturas_papel.py` y el material de `papel_nivel0` en
`Herramientas/montar_escena.py`; `Herramientas/aplicar_papel.py` lo pone sin rehacer la escena.
En Git Bash hay que usar `MSYS_NO_PATHCONV=1` para lanzar el editor con `/Game/...`.

## Pruebas automáticas

    UnrealEditor.exe <ruta>\Cartografo.uproject /Game/Nivel0/Nivel0 -game -windowed -prueba=<nombre> -benchmark -fps=30

`andar`, `puertas`, `mapa` (pasillos nuevos, volar y puertas cerradas), `tienda` (comprar y recoger el pedido), `trepar`, `aparte` (portales, pozos y escalera sin fin), `interfaz` (panel F9 y
misiones), `apagado`, `lugares`, `vistas` y `fps` (sin `-benchmark`). El informe y las capturas quedan en
`Saved/pruebas` (con el ejecutable, en `Build/Windows/Cartografo/Saved/pruebas`).

## Fluidez medida (26/12/2026, RTX 4060 Ti, 1080p, ejecutable)

Mirando al frente en nueve sitios: de 77 a 111 imágenes por segundo de media; el 1 % peor, de 47 a 59.
El cuerpo (101.000 vértices) se deforma en el procesador, unos 9 ms, y solo mientras se ve. Por eso al mirar
hacia abajo o en tercera persona la fluidez baja. Pasar esa deformación a la tarjeta lo resolvería.

## Nivel 0 · Escaleras sin destino

Acceso por el final de Zigzag en El Atrio o desde F9 > Nivel 0 > Escaleras sin destino.
Se llega andando, por el pasillo que rodea Las Fosas. En el extremo opuesto hay una puerta cerrada.
Desde el fondo hay cuatro subidas.

Si se vuelve a importar la escena, después de todo.py y con el editor cerrado, ejecutar
en la raíz del proyecto desde PowerShell antes de empaquetar:

    & "C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$pwd\Cartografo.uproject" -nullrhi -run=pythonscript "-script=$pwd\Herramientas\escaleras_vacio.py"

El script sustituye los actores SalaVacio, guarda el nivel y actualiza Datos/juego.json.
Comprobar el resultado en Saved/vacio.ok.

### Salidas laterales

Mirando desde la entrada de las escaleras, tomar la pasarela a altura cero en el centro
de la pared derecha para llegar a El Pozo o la izquierda para llegar a la sala de columnas.
Ambas conexiones se recorren andando. F9 permite entrar directamente en cualquiera de ellas.
Las 30 plantas se conectan por la escalera de la esquina noroeste. Desde la entrada
del Pozo, seguir el borde izquierdo y girar a la izquierda tras el último tabique.
El tramo derecho baja y el izquierdo sube. El fondo es transitable a -92 m y la planta
superior queda a +24 m. F9 incluye la bajada, el fondo y la cima.
La prueba aparte recorre los dos pasillos y las 29 conexiones en ambos sentidos.

### Galería del fondo

Desde el suelo de El Pozo, la abertura iluminada en el centro de la pared oeste lleva
al pasillo inferior. Atraviesa la sala de tabiques y la nave de vigas hasta la escalera
de regreso. Tras 23 pisos desemboca en la sala de columnas, a la altura de entrada.
El recorrido es continuo. F9 incluye tres puntos para revisarlo por separado; el cuarto, Mirador del vacío, está en las escaleras.
Las zonas nuevas usan la luminaria de cuatro tubos de Mapa22. El generador
reemplaza las entradas vacio de Content/Datos/luminarias.json sin duplicarlas.
El campo fallo controla los cinco parpadeos locales de los tubos y su luz rectangular.
Los descansillos conservan luz estable.

## Arreglos de diciembre (30/12/2026)

Van encima del mapa ya montado. Orden para rehacerlos:

1. `python Herramientas/preparar_arreglos.py`: recorta mallas (puente a la mitad, hueco del cristal de la base,
   escaparate de la tienda), quita objetos en noclip y cambia `juego.json`. Escribe `Fuente/ue/arreglos.*`.
2. `blender -b --factory-startup -P Herramientas/modelar_arreglos.py`: laboratorio, científicos, aparcamiento,
   puertas cerradas y cielo. Escribe `Fuente/ue/nuevas.*`. Con `-- --ver` deja imágenes en `Saved/vistas_modelos`.
3. `UnrealEditor.exe <proyecto> -ExecutePythonScript=Herramientas/arreglos.py`: lo mete todo en el mapa y
   vuelve a montar El Pozo y Entrada al vacío (`escaleras_vacio.py`, `vacio_infinito.py`). Con la variable
   `ARREGLOS=nuevas` o `ARREGLOS=pozo` solo repite esa parte. No sirve como commandlet: la importación se cae.
   Al cerrarse puede fallar python311.dll; si `Saved/arreglos.ok` pone `ok`, el mapa ya estaba guardado.

`Infinito.cpp` lleva la escalera sin fin, la repetición de Entrada al vacío y el límite de visión (`M_LimiteVista`,
que oscurece poco a poco entre `Inicio` y `Fin`). Las copias están quietas. Cuando el jugador se aleja más de media
vuelta, `Ajustar` lo mueve un número entero de vueltas junto con la cámara y los vectores de movimiento
(`r.MotionVectorSimulation=1`), y la imagen no cambia. La escalera sin fin tiene la puerta de salida en cada piso.
`Cientificos.cpp` gira las cabezas hacia el jugador.

La tienda de la Sala 0 (el ordenador y la máquina de entrega) se modela en `modelar_terminal.py`. Su función `datos()`
escribe en `juego.json` los artículos de `articulos.py`, la bandeja y el recorrido
de la persiana. Los acabados se pintan y hornean en `horno.py`; lo ya horneado queda en `Fuente/ue/horno` y solo se repite
lo que cambia (`HORNO=borrador` lo hace pequeño y rápido). El túnel del carril atraviesa la pared: `preparar_arreglos.py`
abre el hueco y `BLOQUE` es el bulto empapelado que lo tapa en el Nivel 0.

`Tienda.cpp` hereda la pantalla de `Tablero.cpp` y mueve las lamas, el paquete y los pilotos. `Terminal.cpp` es el
escritorio: ventanas, programas, correos y avisos de acceso. Los iconos y el fondo salen de `dibujar_escritorio.py`.
Mientras se usa una pantalla (ordenador o tablero), `FTablero::Aclarar` enseña encima la misma imagen con
`M_PantallaNitida`, que se pinta después del suavizado temporal: si no, el texto se ve borroso al cambiar.

**Enlazar los objetos de verdad.** Los 17 artículos están en `Herramientas/articulos.py` y, ya exportados, en
`Content/Datos/juego.json` (`Tienda`, `campos`, `articulos`). Hoy se compran y se cuentan, pero no hacen nada.
- Función: en `AExplorador`, después de `tienda->Preparar`, asignar `tienda->alRecibir = [this](const FString& clave) { ... }`.
  Se llama al coger el paquete con la clave del artículo (`dron`, `botiquin`, `vision_nocturna`, `tarjeta_nivel1`...).
  `tienda->Tengo(clave)` dice cuántos tiene el jugador.
- Foto: poner en `imagen` la ruta de una textura 4:3 (`/Game/Carpeta/T_Dron.T_Dron`). Vacía, el hueco queda en blanco.
- Los precios y textos se cambian en el mismo sitio. Si se tocan en `articulos.py`, hay que repetir `preparar_arreglos.py`.

El saldo y las compras no se
guardan entre partidas y lo comprado todavía no hace nada: la linterna de F es la de siempre. Los sonidos salen de
`hacer_maquina.py` (numpy) y entran con `importar_audio.py`.

Los científicos salen de `civiles.py`: cuerpos escaneados de Renderpeople, exportados con `exportar_civiles.py` a
`Fuente/civiles`. Su licencia no permite redistribuirlos y por eso `Fuente` no se sube al repositorio.
La puerta de cinta azul de la tienda está en la pared del fondo (`X_CINTA`, `Z_CINTA` en `preparar_arreglos.py`).

### Tercera ronda: `ordenar_mapa.py`

Lo llama `preparar_arreglos.py` y parte siempre de los datos originales, así que se puede repetir.

- Luces: todas las luminarias con la misma orientación y tamaño (`YAW`, `ESC`), también las del Atrio y Las Fosas, que
  eran un dibujo. Las posiciones de partida quedan en `Fuente/ue/luminarias_base.json`.
- Lámparas rotas: 14, a 25 m o más unas de otras y cada una distinta (`rotas`); las modela `modelar_muebles.py`.
- Pasillos de verdad en lugar de los nueve pasos con fundido (`conexiones`). Las Fosas se han trasladado justo detrás de
  su puerta. Solo queda el portal de cinta azul de la tienda.
- Sillas y muebles (`muebles`): ninguno se coloca si toca otro o una pared. Salas del Atrio en `salas_atrio`.
- Puertas que no se abren (`cierres`): van en `PuertasCerradas` de `juego.json`.

`python Herramientas/comprobar_mapa.py` repasa orientación de luces, separación de las rotas y muebles que se tocan.
La primera vez hay que ejecutar los pasos 1 y 2 y otra vez el 1, para que tenga las medidas de las sillas nuevas.

## Si no compila

- Una ruta con acentos (`Cartógrafo`) rompe el compilador. Crear una unidad temporal y usar
  `U:\Cartografo\Cartografo.uproject`: `subst U: "C:\ruta\de\Cartógrafo"`. Se pierde al reiniciar.
- Si falta el SDK de .NET Framework, lo correcto es instalarlo desde Visual Studio Installer. En el PC de Axel se
  evita con `UE_SDKS_ROOT` apuntando a `Intermediate/sdk`, que contiene un `mscoree.h` de relleno.
