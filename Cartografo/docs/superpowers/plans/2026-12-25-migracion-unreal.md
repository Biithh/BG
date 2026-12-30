# Migración completa a Unreal: plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Sin subagentes (el usuario no los ha pedido).

**Goal:** que `BG_Unreal` haga todo lo que hace hoy `BG` (escena `Assets/Mapa/Mapa.unity`), con la luz de Lumen.

**Architecture:** la geometría, los materiales, las colisiones y los datos de los componentes salen de una copia del
proyecto de Unity, exportados desde la escena ya montada. El juego (C#) se porta a un módulo C++ con el mismo reparto
de clases y los mismos números. Cada bloque se comprueba con el juego en marcha.

**Tech Stack:** Unreal 5.7.3, C++ (MSVC 14.44), Unity 6000.3.13f1 solo para exportar, Python 3.11 para convertir.

**Spec:** el propio juego: `BG/Assets/Scripts/*.cs`, `BG/Assets/Mapa/Mapa.unity`, `BG/Assets/Resources`.

## Global Constraints

- `BG` no se modifica: Unity se abre sobre una copia en `BG_Unreal/_copia_unity`.
- Solo lo que está hoy en el juego. Bloques de salas y renders sin aprobar quedan fuera.
- Los números del juego se copian tal cual (ojos 1,61 m; alturas 1,80/1,15/0,60; velocidades 1,9/1,1/0,65; correr 18 s).
- Unity (x, y, z) en metros → Unreal (z, x, y) en centímetros. Rumbo Unity = yaw Unreal.
- Se mantiene el ambiente oscuro. Textos del juego en español.
- Sin commits mientras no los pida el usuario.

## Review Focus

1. El jugador se atasca o atraviesa el suelo (colisión del mapa): debe poder andar todos los recorridos de `mapa22.json`.
2. Caída de FPS con cientos de lámparas: la imagen debe seguir fluida a 1080p en la RTX 4060 Ti.
3. Cruzar un portal mirando de lado o volviendo atrás: nunca acaba fuera del mapa.
4. Abrir o cerrar una puerta con el cuerpo en medio: la hoja se frena y no encierra.
5. Cerrar el juego con una misión a medias: al volver sigue el progreso; un guardado roto no impide arrancar.

---

### Task 1: Módulo C++ que compila
- Create: `Source/Cartografo/{Cartografo.Build.cs,Cartografo.cpp}`, `Source/Cartografo.Target.cs`, `Source/CartografoEditor.Target.cs`; Modify: `Cartografo.uproject`.
- [ ] `Build.bat CartografoEditor Win64 Development` termina con `Result: Succeeded`.

### Task 2: Exportar la escena de Unity
- Create: `Herramientas/unity/ExportarEscena.cs` (se copia a `_copia_unity/Assets/Editor`), `Herramientas/copiar_unity.py`.
- Produces: `Fuente/escena/escena.json` (objetos: nombre, ruta, matriz, malla, materiales, colisionador, componentes
  de script con sus campos, luces, audio) + `Fuente/escena/mallas/*.bin` + texturas.
- [ ] El número de MeshRenderer y de colisionadores del JSON coincide con el que cuenta Unity en la escena.

### Task 3: Montar la escena en Unreal
- Create: `Herramientas/convertir_escena.py` (bin → glb), `Herramientas/montar_escena.py`. Sustituyen a `convertir.py`/`montar.py`.
- Produces: nivel `/Game/Nivel0/Nivel0`; actores con etiqueta = ruta de Unity (la usan las tareas siguientes).
- [ ] Fotos en los puntos del panel F9, comparadas con las de Unity: no falta ninguna pieza.

### Task 4: Jugador (`Explorador15`)
- Create: `Source/Cartografo/Explorador.{h,cpp}` (`ACartografoExplorador : ACharacter`), `CartografoGameMode.{h,cpp}`.
- Produces: `bool Postura(int)`, `float Estamina()`, `void Trasladar(FVector Pies, float Yaw)`, `void Renacer()`, `bool EnPausa()`.
- Andar, correr, estamina, agacharse, tumbarse, balanceo, linterna (F), agua, volver (R), menú (Esc).
- [ ] `-prueba=andar`: recorre las rutas de `mapa22.json` sin atascos.

### Task 5: Puertas (`Puerta15`, herrajes)
- Create: `Source/Cartografo/Puerta.{h,cpp}` (`APuerta`): `void Accionar(FVector)`, `bool Abierta()`; sonidos de `PuertasNivel0`.
- [ ] `-prueba=puertas`: las 19 abren y cierran; con la cápsula en el barrido se frenan.

### Task 6: Lámparas (`Mapa22`, `Mapa22.Apagado`, `HuecosTecho`, placas)
- Create: `Source/Cartografo/Lamparas.{h,cpp}` (`ALamparas`): parpadeo, apagado tubo a tubo, cátodos, zumbido y chispazos.
- [ ] Prueba automática: `Estado(tubo, t)` da los mismos valores que la fórmula de C# en t = -5, 0, 2.4, 3, 8, 9.

### Task 7: Sonido (`Nivel0Sonido`, pasos, respiración, sucesos, `Hallazgo`)
- Create: `Source/Cartografo/SonidoNivel.{h,cpp}`; importa `Resources/Audio` y `Resources/*.wav`.
- [ ] El registro muestra pasos al andar y capas de ambiente activas; ningún aviso de sonido que falte.

### Task 8: Saltar y trepar (`Bordes`, `Movimientos`)
- Create: `Source/Cartografo/{Bordes,Movimientos}.{h,cpp}`; lee `Resources/Explorador/Trepar.json`.
- [ ] `-prueba=trepar`: mismas alturas alcanzadas que `PruebaTrepar.cs`.

### Task 9: Cuerpo y manos (`HombreBG`, `Equipo15`, `Escaleras`)
- Create: `Source/Cartografo/{Cuerpo,Equipo,Escaleras}.{h,cpp}`; importa el personaje y sus animaciones.
- [ ] Capturas en primera persona de pie, agachado, tumbado, con linterna y en escalera.

### Task 10: Lugares aparte (`Verticalidad`, `EscaleraInfinita`, puente, tienda, espejo)
- Create: `Source/Cartografo/{Verticalidad,EscaleraInfinita}.{h,cpp}`: portales con vista, fundido, caída mortal.
- [ ] `-prueba=verticalidad`: cada paso deja en su destino (< 1 m); la caída despierta al principio.

### Task 11: Tablero y misiones (`Tablero`, `Misiones`)
- Create: `Source/Cartografo/{Misiones,Tablero}.{h,cpp}`; lee `Resources/Misiones/*.json`; guarda en `Saved/`.
- [ ] Prueba: elegir misión, cumplirla, cerrar y abrir: sigue cumplida; con un guardado roto arranca de cero.

### Task 12: Panel F9 (`PanelTP`)
- Create: `Source/Cartografo/PanelLugares.{h,cpp}`; lugares sacados del export.
- [ ] `-prueba=panel`: cada lugar deja al jugador de pie sobre suelo.

### Task 13: Ejecutable y rendimiento
- [ ] `RunUAT BuildCookRun` deja `BG_Unreal/Build/Windows/Cartografo.exe`, que arranca.
- [ ] FPS en los puntos de `PruebaNivel0` anotados en `LEEME.md`.
