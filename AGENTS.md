# Estado actual (30 de diciembre de 2026): manda sobre todo lo que sigue

Axel descartó la versión de Unity. Solo se trabaja en `Cartografo/`, un proyecto de **Unreal Engine 5.7** hecho por
su amigo. Leer `Cartografo/LEEME.md` para compilar, probar y empaquetar. Lo de abajo que habla de Unity, de rutas y de
versiones es historia; siguen valiendo la idea del juego y las preferencias de diseño. Blender se usa para modelar.
No subir al repositorio público la música suelta, los vídeos personales ni modelos sin licencia de redistribución.

---

## Flujo de modelado acordado con Axel

Primero se crean y se revisan los modelos en Blender. Comprobar escala, uniones, materiales, iluminación y movimiento. Buscar un acabado fotorrealista y mostrar a Axel renders generales y de detalle para que pueda aprobarlos o pedir cambios. Solo después de su aprobación se pasan esos modelos a Unity. No sustituir los modelos por geometría provisional creada en Unity. Tras la integración, comprobar la cámara del jugador, las colisiones y el rendimiento y diferenciar las capturas del motor de los renders de Blender.

# Cartógrafo · Manual de continuidad para Codex
**Backrooms games · Axel · 19 de diciembre de 2026 · punto de partida 0.1**

## 1. Instrucciones activas

Trabaja en español, directamente en la carpeta local del proyecto de Axel. Usa **Unity con URP y Blender**. Axel descartó Godot expresamente. No cambies de motor, no abras otro proyecto para sustituir este y no conviertas el intercambio de ZIP en el flujo de desarrollo. El paquete de traslado se descomprime una sola vez. Trabaja sobre los archivos reales, respeta cambios locales y explica qué verificaste y qué sigue pendiente.

**Encargo vigente**. Conseguir que se pueda caminar por un espacio liminal en primera persona en el PC de Axel. Primero valida la versión 0.1 en Unity. Conserva la exploración libre, sin objetivos obligatorios, sustos programados, NPC, inventario, monstruos, combate o temporizadores. Las ideas de juego completo se guardan para después. Si Axel pide una ampliación, aplica la nueva petición al alcance correspondiente.

**Si la carga automática se corta**, lee este archivo entero por secciones antes de diseñar. El final contiene los dos documentos originales íntegros. También están en Referencias/Documentos en el paquete completo. Busca los títulos «Cartógrafo — Investigación» y «Cartógrafo — Anexo». Lee el anexo después de la investigación. Para una decisión espacial concreta consulta las marcas de tiempo de los vídeos. La prioridad es la última instrucción directa de Axel, seguida de las decisiones confirmadas. Las propuestas históricas y los ejemplos quedan abiertos.

## 2. Primera sesión local

1. Confirma la raíz que contiene Assets, Packages, ProjectSettings, Blender y LEEME.txt. Revisa cambios locales y guarda un punto de recuperación antes de regenerar. Si se ha abierto una carpeta superior, localiza Cartografo-Demo. No sobrescribas una copia más avanzada con la 0.1.
2. Localiza las instalaciones de Unity Hub, Unity Editor y Blender en Windows. Axel confirmó Unity instalado. La versión concreta y la disponibilidad local de Blender requieren comprobación. El proyecto apunta a Unity 6000.0.38f1, URP 17.0.3. Identifica incompatibilidades antes de actualizar versiones. Abre esa misma raíz en Unity. El primer arranque puede necesitar descargar paquetes.
3. Revisa los errores reales de importación, C#, renderizado y consola. El script de editor debe generar Assets/Scenes/Edificio.unity y Assets/Generado en la primera importación. La escena no viene guardada en la entrega inicial. Si se queda vacía, usa Cartografo > Crear o abrir demo. Si la escena ya existe, el comando la abre y no la reconstruye. No borres trabajo manual.
4. Prueba Play en Game. Comprueba ratón, WASD, Mayús izquierda, R para volver al inicio y Esc para liberar el cursor y ajustar sensibilidad o balanceo. Verifica que el movimiento, las colisiones y el sonido funcionan aun después de pausar y reiniciar. Comprueba el sistema de entrada clásico y los ejes Mouse X/Y antes de cambiarlo.
5. Haz un recorrido completo por ambas escaleras, la galería, los dos lados de la ventana de archivo, pasillos escalonados, banco, teléfono y zona técnica. Prueba subir y bajar en diagonal, bordes y barandillas. Comprueba que no se ve el vacío exterior, que se puede regresar desde cada ramal y que las superficies se ven por la cara correcta. Comprueba de cerca juntas, parpadeos, escala, texturas, contraste y cambios de sonido.
6. Si está disponible el soporte de Windows, compila mediante Cartografo > Compilar Windows x64 y prueba Build/Windows/Cartografo.exe con sus archivos adyacentes. Si solo puedes ejecutar Unity en modo batch, distingue compilación de prueba interactiva. Informa del primer error reproducible, qué cambiaste y qué evidencia queda. Las capturas de Unity y los renders de Blender deben identificarse por separado.
7. Actualiza el estado de trabajo local con versión, decisiones nuevas de Axel, pruebas y próximos pasos. Mantén los documentos históricos como fuentes. No redistribuyas las grabaciones personales dentro del juego ni las subas a un repositorio público.

## 3. Qué quiere sentir Axel

Un edificio familiar cuyo uso resulta cada vez más difícil de explicar. El jugador quiere avanzar porque ha visto algo al otro lado de un ventanal, una luz distinta o un pasillo por encima de su cabeza. Que se oriente por una viga, una silla o un sonido y que al regresar reconozca dónde estuvo. La soledad puede convivir con una iluminación cálida, calma y nostalgia. La impresión de que podría haber alguien importa incluso cuando no sucede nada.

La referencia de exploración es **Unseen Liminality**, en Roblox, tal como aparece en la partida de Axel. Analiza cómo la escala, el vacío y los cambios de uso despiertan curiosidad. Crea arquitectura, recorridos, sucesos, música e identidad propios. Conserva tramos tranquilos. Una habitación casi llena de un mismo objeto puede funcionar si los lugares vecinos son sobrios. La frase de trabajo previa fue «Todo tiene sentido por separado, pero nada tiene sentido en conjunto».

La revisión posterior a los vídeos flexibiliza la proporción 70/20/10 y la sugerencia de introducir un cambio cada 45 segundos. Son hipótesis antiguas, no cuotas ni temporizadores. El recorrido sigue siendo interesante cuando no hay nada que recoger. Un silencio largo puede ser intencional.

## 4. Memoria del diseño inicial y su evolución

La siguiente lista recupera el esquema del GDD mencionado en la conversación original. Mantener el orden de referencia ayuda a reconocer los nombres. La propuesta posterior permite rutas cruzadas, retornos y descubrimientos opcionales. No hay diez escenas terminadas.

| Orden inicial | Nombre que usó el proyecto | Estado o pista documental |
|---|---|---|
| 1 | La caída | Arranque del concepto. No se ha implementado la introducción. |
| 2 | Las salas amarillas | Base elegida para la prueba. El Edificio sin Fachada se llama también nivel 1 en los anexos por ser el primer espacio de prueba. |
| 3 | Cuartos de mantenimiento | Conexión posible con suelo técnico y conductos. |
| 4 | Las piscinas | Interés en reflejos, alturas y vistas cruzadas. |
| 5 | Almacén infinito | Existe una referencia visual de almacén. |
| 6 | El macrohotel | Pasillo, puertas con numeración improbable y luz de televisión en la referencia. |
| 7 | Supermercado nocturno | Sector diferenciado del centro comercial. |
| 8 | Centro comercial cerrado | Dos plantas, persianas y zona infantil en la referencia. |
| 9 | Colegio de noche | Región prevista antes del final en el esquema inicial. |
| 10 | La casa | Destino final previsto. No inventar el desenlace. |

**Sistemas recordados del GDD**. Exploración de terror en primera persona para PC. Cartografía a lápiz que puede mentir, desorientación, objetos narrativos, linterna con pilas, mochila de seis huecos, comida, herramientas, notas, recursos limitados y refugios. Entidades escasas que pueden sentirse atraídas por ruido. Música inicialmente casi inexistente, importancia de graves y ambiente. En la conversación posterior se valora la música ambiental sutil y evocadora, colocada en instantes concretos. No hay banda sonora definitiva ni una regla cerrada de frecuencia.

**Conversación de diseño posterior**. Axel priorizó explorar, orientarse y descubrir. Quiere encargos de objetos, muestras y pruebas, investigar fenómenos, buscar personas y encontrar supervivientes espontáneamente. Vida, miedo, agresividad y confusión son los cuatro estados recordados. La confianza sería una posible ampliación. El ejemplo específico de evento raro es una paloma que atraviesa la geometría por noclip, cae dentro del lugar y se comporta como un animal desorientado. La posibilidad de defensa sigue abierta. No se aprobó un arsenal. No tenemos confirmación definitiva de base, organización, persistencia, economía ni generación procedural integral.

**Evolución de prioridades**. El documento inicial de niveles proponía una misión para una entrega mayor. Tras los vídeos se planteó primero un recorrido libre con un ramal, transición y retorno. Axel delimitó luego la 0.1 a «solamente sea el espacio liminal». Este último encargo define la demo. Antes de expandirla pregunta en las pruebas qué sitios recuerda el jugador, qué quiso investigar y en qué momento perdió interés.

## 5. Qué se entregó y qué no se ha probado

La planta exterior mide 36 × 28 m, huella de 1.008 m². No equivale a superficie útil ni a duración garantizada. Hay techos de 2,8 y 5,6 m, galería a 2,7 m y dos tiros de 18 peldaños de 15 cm. Se modelaron entrada, nave de viga y pilares, banco, tabiques, desvíos, estanterías con cajas, ventana interior con antepecho, escaleras y barandillas, teléfono, placas, zona de goma y conductos. El archivo se alcanza rodeando los tabiques. Las letras A–J del documento son el diseño de referencia. La sala del reloj, el cierre blando completo, los biomas posteriores y el resto de la campaña no están acreditados como implementados.

| Archivo | Función y precaución |
|---|---|
| Blender/edificio.py | Fuente paramétrica del edificio. Genera geometría, luz por vértice, colisiones y vistas. Cambiar solo el .blend no actualiza la exportación. |
| Blender/Edificio.blend | Modelo de Blender 4.3.2 con texturas empaquetadas. Proteger los cambios manuales antes de regenerarlo. |
| Blender/materiales.py | Genera texturas y audio sintético con NumPy y Pillow. |
| Blender/prueba.py y volumenes.json | Validador geométrico y cajas. No simulan el CharacterController de Unity. |
| Assets/Resources/Meshes/Nave.bytes | Datos reales de geometría que utiliza el montaje. No es un FBX. Incluye posiciones, UV, colores, triángulos y cajas. |
| Assets/Resources/Interior.shader | Acabado con color de vértice, textura, grano y viñeta. Iluminación precalculada, sin luces dinámicas. |
| Assets/Resources/Textures y Audio | Papel, moqueta, goma, techo, Red, Aire y seis pasos. No incluyen audio extraído del juego de referencia. |
| Assets/Editor/Montaje.cs | Crea la configuración URP, materiales, mallas, colisiones, cámara, personaje y escena. Menú de compilación. |
| Assets/Scripts/Paseo.cs | Altura de ojos 1,61 m, FOV vertical 69°, radio 0,29 m, altura 1,80 m, paso 0,29 m, velocidades 2,72 y 4,5 m/s. |
| Vista0.png, Vista1.png y Vista2.png | Renders de Blender de la nave, galería y archivo. No prueban el aspecto dentro del motor. |

**Pruebas anteriores**. Se ejecutó Blender y se revisaron tres vistas. Se desactivó el denoiser no disponible y se corrigió el pasamanos escalonado. Una primera prueba de navegación falló al intentar acceder a la zona técnica. Se ensancharon pasos y se volvió a exportar. La prueba final del binario informó de 289.972 triángulos, 295 cajas, doce destinos conectados en planta y galería transitable en el muestreo central. No se verificaron en Unity la importación, el movimiento, la compilación, el sonido ni el rendimiento. No había ejecutable. El equipo indicado por Axel es Windows 11, i9-14900KF, RTX 5070, 32 GB DDR5 y monitor 1080p a 240 Hz. No usar esos datos como medición de rendimiento.

## 6. Registro de la conversación de implementación

Se conservan las intervenciones disponibles de Axel en este tramo para mantener su intención y el motivo de la migración. Las respuestas se condensan al lado. Los dos anexos más abajo conservan su texto original.

> ¿Te podrías? Conectar a mi PC y abrir Unity por ejemplo y ponerte a hacer una demo jugable, una pequeña demo en plan que solamente sea el espacio liminal. Si necesitas modelar algo, crear algún tipo de modelo o algo, puedes usar Blender también

Se comprobó que la sesión remota disponía de Blender y carecía del Unity local de Axel. Se barajó otro motor. La decisión siguiente cerró la cuestión.

> A ver, te digo, yo tengo Unity instalado en mi ordenador, ¿vale? Entonces se supone que lo podrías usar y todo. Entonces lo que quiero que uses sea Blender. Godot no quiero que lo uses. De hecho, Godot no lo tengo instalado No, Godot no lo tengo Entonces lo que quiero es que uses Blender y Unity y crees esta primera versión jugable

> sigue

Se produjo Cartografo-0.1.zip. La entrega incluía el modelo, fuentes, vistas y montaje de Unity descritos arriba. El alcance de las pruebas se limita a Blender y comprobaciones externas.

> ¿No te puedo dar una carpeta en mi ordenador y que trabajes sobre esa carpeta en vez de tú tener que pasarme zips y esas cosas?

Se propuso abrir un proyecto local en la aplicación de escritorio y limitar el acceso a la carpeta de trabajo. No se requiere control remoto de todo el ordenador.

> ¿Y cómo puedo pasar esta conversación a Codex? Porque, o sea, ya estoy en la aplicación de escritorio, pero que claro, estoy en ChatGPT, no en Codex. ¿Cómo puedo pasar esta conversación a Codex?

Se explicó que los historiales son independientes. Este documento permite retomar decisiones y referencias aunque el hilo anterior no se muestre en Codex.

> Vale, prefiero Codex, así que pásame el archivo este, pero quiero que crees un archivo con todo, o sea todo lo que hemos estado hablando con los vídeos que te he mandado también, todo lo que te he dicho, todo lo que, todo lo que hemos hablado. Quiero que esté todo, o sea, no te dejes nada

## 7. Material audiovisual y alcance de la recuperación

En el paquete completo las copias de reproducción están en Referencias/Videos (imagen recomprimida, mismo encuadre, audio copiado sin recodificar). Los enlaces inferiores apuntan a los originales, fuera de Assets. Ambos son MP4 de 1280 × 720, 30 fps, con audio. La parte 1 dura 08:43,67 y la parte 2 dura 08:37,63. Las marcas del anexo se reinician en cada archivo. Revisar la primera parte para escala, espacios infantiles, falsa salida al exterior y paisaje. Para la demo amarilla priorizar parte 2 desde 02:20, especialmente 03:10–04:38 y 06:21–08:24. Ver también 05:30–05:46 para entender el contraste de densidad.

**Falta de transcripción**. El análisis previo se basó en fotogramas espaciados. En la migración se comprobó la presencia de audio y se preservaron los dos originales. No se ha transcrito la voz. Si hay una herramienta local adecuada, revisar las dos pistas íntegras con tiempos, separar comentarios, juego y música y anotar dudas sin inventar palabras. Registrar cualquier indicación nueva de Axel y contrastarla con sus decisiones posteriores. No atribuir al vídeo observaciones musicales basadas únicamente en el chat.

El GDD inicial se ha recuperado en forma de contexto resumido. No se localizó un original independiente con su texto completo ni una exportación literal de todos los hilos anteriores. Los anexos de diseño y vídeo sí están íntegros. Las siete imágenes de referencia se incluyen en Referencias/Imagenes y también se enlazan desde la biblioteca de Axel, que puede requerir su sesión. No asumir que Codex puede abrir un enlace privado. Los enlaces son fuentes de consulta, no dependencias de ejecución.

- [Complejo beige de pasillos imposibles.png](https://chatgpt.com/library?file_id=libfile_e36d4c4d89b48191b0c498a6dbf91710&account_id=personal)
- [Oficina amarilla, silencio sin fin.png](https://chatgpt.com/library?file_id=libfile_85dcb98146b081919a6ff03f54a7c3c1&account_id=personal)
- [Encrucijada amarilla bajo fluorescentes.png](https://chatgpt.com/library?file_id=libfile_c2b76b3f6ae481918181e88ff06acfcf&account_id=personal)
- [Centro comercial desierto de madrugada.png](https://chatgpt.com/library?file_id=libfile_84039dc042bc8191b65f2cfa3480b5eb&account_id=personal)
- [Pasillo de hotel enigmático con interferencias VHS.png](https://chatgpt.com/library?file_id=libfile_8008875f637481919dea81fffd28673e&account_id=personal)
- [Almacén VHS con figura inquietante.png](https://chatgpt.com/library?file_id=libfile_d206c3eb5b7081919416dbf6aaa0b2b7&account_id=personal)
- [Oficina vacía tras la fiesta de cumpleaños.png](https://chatgpt.com/library?file_id=libfile_aa136a76972c8191a5cacd003f67eee2&account_id=personal)
- [2026-12-19 11-18-28 parte1.mp4](https://chatgpt.com/library?file_id=libfile_323783fa4d4c8191abd67c39bb726864&account_id=personal)
- [2026-12-19 11-18-28 parte2.mp4](https://chatgpt.com/library?file_id=libfile_ec89421387008191bac57e2dd9a84e89&account_id=personal)
- [Cartografo-0.1.zip](https://chatgpt.com/library?file_id=libfile_a6f3d4dfd0c48191b02c81baf66d0611&account_id=personal)

### Indicaciones visuales de los mensajes conservados

> Imagen fotorrealista con grano de vídeo antiguo. Pasillo de hotel largo y estrecho con moqueta estampada granate, papel pintado algo despegado y apliques de luz cálida y tenue. Puertas numeradas sin orden lógico (214, 9, 3071). Un carro de limpieza abandonado, una bandeja de servicio en el suelo, una maleta abierta con ropa y una puerta entreabierta con la luz azul de un televisor sin señal. Sin personas. Atmósfera liminal e inquietante. Formato horizontal 16:9.

> Imagen fotorrealista con grano de vídeo antiguo. Interior de un centro comercial de dos plantas cerrado de noche, con persianas metálicas a medio bajar en las tiendas. Escaleras mecánicas paradas, una fuente seca con monedas en el fondo, maniquíes en un escaparate mirando hacia el pasillo y una piscina de bolas de colores en una zona infantil. Solo algunas luces de emergencia y fluorescentes encendidos. Sin personas. Atmósfera liminal, silenciosa e inquietante. Formato horizontal 16:9.

Estas indicaciones pertenecen a imágenes conceptuales. Reservar cada paleta y cada objeto para el espacio que le corresponde.

## 8. Instrucciones originales de la demo

CARTÓGRAFO  /  EL EDIFICIO SIN FACHADA                              0.1

Prueba de exploración en primera persona para Windows. Sin objetivos, entidades
ni fin de partida. La planta mide 36 × 28 m. Hay dos alturas comunicadas.

ABRIR Y JUGAR
1. Extrae el ZIP completo. En Unity Hub añade desde disco la carpeta
   Cartografo-Demo, que contiene Assets, Packages y ProjectSettings.
2. Usa Unity 6.0 LTS (referencia 6000.0.38f1). La primera importación necesita
   conexión para resolver URP 17.0.3. No hace falta instalar Blender para jugar.
3. Al terminar la importación, el script de editor genera y guarda la escena
   Assets/Scenes/Edificio.unity. Si aparece una escena vacía, usa el menú
   Cartografo > Crear o abrir demo. Pulsa Play y haz clic en la vista Game.
4. Si Unity avisa de errores de compilación, abre Window > General > Console
   y conserva el primer error completo y la versión exacta del editor.

WASD para caminar, ratón para mirar, Mayús izquierda para acelerar.
R devuelve al inicio. Esc abre las opciones de cámara y permite salir.
En el editor, Esc también puede liberar el ratón. Haz clic en Game para retomar.

Para generar un ejecutable con el módulo de compilación de Windows instalado,
usa Cartografo > Compilar Windows x64. La salida estará en Build/Windows.
Distribuye la carpeta entera. El ZIP de origen no incluye un ejecutable.

CONTENIDO Y LÍMITES
Las tres vistas PNG son renders del modelo de Blender. La luz se ha calculado
en los vértices. No hay iluminación dinámica. Las mallas se agrupan por
material, con colisiones de cajas independientes. El audio es sintetizado.
Blender se ha ejecutado y se han verificado el formato de mallas y recorridos
geométricos. Pendientes de prueba en Unity la importación, compilación,
respuesta del control, sonido y aspecto final. El proyecto no se ha abierto
en el PC del usuario.

FUENTES
Edificio.blend incluye las texturas. Para ver los acabados utiliza la vista
renderizada de Cycles. El juego usa la exportación Nave.bytes ya incluida.
Editar el .blend por sí solo no actualiza la exportación. Para regenerar el
diseño paramétrico, trabaja sobre una copia y edita Blender/edificio.py.
Desde la raíz se puede ejecutar
  python Blender/materiales.py
  blender -b --python-exit-code 1 -P Blender/edificio.py
  python Blender/prueba.py
La primera orden usa NumPy y Pillow. La segunda usa Blender 4.3 y sobrescribe
el modelo, las vistas y la exportación. La última requiere NumPy. Para repetir
el montaje usa una copia nueva del proyecto sin la escena ni Assets/Generado.


---

**Documento histórico íntegro · CARTOGRAFO-DISENO-DE-NIVELES.md**

# Cartógrafo — Investigación y especificación de diseño de niveles
**19 de diciembre de 2026 · Anexo propuesto al GDD de Axel · Para Claude y ChatGPT**

## 0. Mandato de diseño

Construir un juego original de terror liminal e investigación en primera persona para PC (Unity URP / Blender), cuyo atractivo prioritario sea descubrir lugares, aprender a orientarse y sentir soledad. Unseen Liminality (The Unseen Zone, Roblox) pasa a ser nuestra referencia principal **de filosofía de exploración y nivel**, no un mapa a reproducir.

Lo confirmado por Axel: exploración interesante antes que combate; sensación de soledad y vacío con objetos ocasionales; referencias ambientales que permitan orientarse; misiones de recuperación de objetos, muestras y pruebas audiovisuales, búsqueda de personas, encuentros espontáneos con supervivientes y sus cuatro estados (vida, agresividad, miedo y confusión). El diseño inicial incorpora cuaderno cartográfico que puede mentir, linterna, inventario, refugios y amenazas poco frecuentes. Lo que añadimos o cambiamos en este anexo es una propuesta para validar, no decisiones ya aprobadas. La organización investigadora, la base de operaciones, la confianza como variable adicional y la persistencia se mantienen como propuestas pendientes.

**Regla de oro:** si un escenario es aburrido sin entidad, sin misión y sin recompensas, todavía no está bien diseñado. No arreglarlo llenándolo de muebles, ruido, texto o enemigos.

## 1. Investigación: qué hace la referencia

### 1.1 Fuentes y alcance

- [S1] Ficha oficial del juego: https://www.roblox.com/games/82797688803922/Unseen-Liminality
- [S2] Droid Gamers, *Unseen Liminality Levels Guide*, 3 de junio de 2026: https://www.droidgamers.com/guides/unseen-liminality-levels-guide/
- [S3] Gamezebo, *Unseen Liminality Walkthrough*: https://www.gamezebo.com/walkthroughs/unseen-liminality-walkthrough/
- [S4] Guía comunitaria de conexiones, actualizada 16 de noviembre: https://abizarrerun.org/unseen-liminality/levels
- [S5] Wiki no oficial, niveles y capturas: https://unseenliminality.com/levels/lobby ; https://unseenliminality.com/levels/poolrooms ; https://unseenliminality.com/levels/liminal-hotel ; https://unseenliminality.com/aoi
- [S6] Guía comunitaria de navegación (junio): https://unseenliminality.com/navigation
- [S7] Penny, guía audiovisual de las actualizaciones de agosto y septiembre, índices de capítulos: https://www.youtube.com/watch?v=Apl9EmXDGik ; https://www.youtube.com/watch?v=uQfdru8sbX4
- [S8] Penny, guía del nuevo nivel inferior, publicada el 4 de diciembre de 2026: https://www.youtube.com/watch?v=ABL1qSmIxiI ; metadatos/índice consultado en https://zolotube.com/watch?v=ABL1qSmIxiI
- [S9] Goober, índice de descubrimientos del Lower Floor del 4 de diciembre: https://www.youtube.com/watch?v=sMeIoNxXjmU
- [S10] Capturas promocionales de Roblox y captura del Lobby recopilada por Robipedia: https://robipedia.com/game/unseen-liminality-alpha-9885372266

Alcance: revisión documental de fuentes primarias, guías, capturas publicadas y descripciones/índices de vídeos, NO una partida presencial ni reproducción completa de vídeos. Las fuentes mezclan revisiones de un juego en desarrollo y algunas discrepan sobre conexiones y cantidades. No contamos con mapas internos, código de generación, medidas, tiempos medios de hallazgos, densidad medida de objetos ni configuración de iluminación. Todas las dimensiones y métricas de Cartógrafo de abajo son hipótesis para pruebas, no mediciones de Unseen Liminality.

### 1.2 Observaciones y lecciones

| Observación documentada | Efecto que inferimos | Aplicación original |
|---|---|---|
| El creador define el producto como exploración y cita escenarios liminales como referentes [S1]. | El espacio es el contenido, no el decorado de un combate. | Desarrollar primero un mapa atractivo sin enemigos. |
| El Lobby mantiene una gramática de paredes amarillentas, moqueta y luminarias, pero incluye zonas desproporcionadas y objetos fuera de lugar [S2, S3, S5]. | Mantener una base reconocible hace que cada desviación destaque. Las repeticiones son necesarias, pero necesitan contrastes. | Un paisaje de salas muy sobrias que cambian de sección, altura, luz y proporción; pocos objetos únicos. |
| Las capturas muestran pilares, vanos, distancias, superficies grandes y objetos aislados; en las zonas acuáticas destacan reflejos y aperturas [S1, S10]. | La vista puede orientar y sugerir destinos, aun sin señalización. | Diseñar perspectivas, líneas de visión, siluetas y cambios de suelo antes del atrezo. |
| Están documentadas zonas acuáticas apiladas en altura y espacios hoteleros en varias plantas [S2, S5]. | El jugador construye una imagen tridimensional y no solo una secuencia de puertas. | Diseñar vistas cruzadas, rampas, balcones, descansillos y rutas que se reconocen desde otro nivel. |
| Las guías de distintas versiones describen conexiones físicas entre regiones y pequeños espacios opcionales ocultos [S2, S4, S6]. | El hallazgo de otra región es en sí mismo una recompensa. | Red de niveles con bifurcaciones, retornos y conexiones estables que se descubren por pistas arquitectónicas. |
| Los puntos de interés y lugares fotografiables se siguen por separado [S3, S4, S7, S8]. | Un lugar puede importar por su forma; un detalle puede importar por el misterio que representa. | Descubrimientos arquitectónicos vs. evidencias; no reducirlos a una lista de objetos. |
| Algunas áreas se describen como relativamente tranquilas y las amenazas no están siempre presentes [S2, S3]. | La soledad se conserva y un encuentro adquiere importancia. | Amplios periodos de exploración no interrumpida y amenazas locales, raras y con reglas. |
| El índice de diciembre incluye descubrimientos de forma, materiales, composición y objetos ordinarios [S8, S9]. | El interés puede emerger de una alteración pequeña, no de una habitación recargada. | Biblioteca de anomalías originales de escala, geometría, luz, sonido y posición. |

### 1.3 Diferencia entre tres métodos de diseño

- **Laberinto procedural básico:** pasillos equivalentes conectados por azar, con objetos repartidos al azar. Gran tamaño nominal, baja identidad y mala memoria espacial.
- **Habitaciones temáticas saturadas:** muchos muebles, carteles y elementos interactivos. Puede ser un mundo rico, pero rompe la soledad si todo parece preparado para entretener al jugador.
- **Espacio liminal de descubrimiento (objetivo):** grandes superficies visualmente tranquilas, conexiones legibles localmente, incertidumbre global, hitos memorables aislados, hallazgos escasos y curiosidad por lo que queda oculto.

El contraste funciona en varias escalas: un detalle frente a una sala vacía; una sala especial frente a una región repetitiva; un cambio de material frente a la transición entera; un encuentro humano frente a un largo tiempo en soledad.

## 2. Gramática espacial de Cartógrafo

### 2.1 Seis tipos de espacio

1. **Matriz:** volumen silencioso, repetitivo, con proporciones variadas. No necesita contenido ni enemigos. El jugador debe poder perder la referencia global sin perder todo sentido de la dirección.
2. **Umbral:** estrechamiento, dintel, giro, cambio parcial de suelo, escalón o cambio de reverberación. Anticipa algo distinto sin anunciarlo.
3. **Mirador:** vista hacia otro espacio todavía inaccesible; ventana interior, hueco elevado, pasarela o rampa. Promete una ruta.
4. **Hito:** forma arquitectónica única o elemento aislado, reconocible desde varios ángulos. Su función es orientar.
5. **Bolsa de descubrimiento:** pequeño lugar opcional y memorable, con anomalía, evidencia o pura evocación. No todos los hallazgos tienen valor material.
6. **Intersticio:** conexión larga o breve entre biomas, con cambio gradual de material, luz y sonido; puede unir dos regiones sin una pantalla de carga evidente.

No es obligatorio crear un punto de interés por habitación. Repetir materiales y motivos, pero no repetir siempre la misma planta rectangular. Cada combinación debe generar perspectiva y rutas reales.

### 2.2 Lenguaje de navegación

Planificar tres escalas:
- **Macro:** un gran volumen o cambio de nivel, visible desde distintas entradas. Actúa como referencia regional.
- **Meso:** un patrón único, una pared de diferente material, una rampa, una luminaria característica, un hueco visible. Ayuda en los cruces.
- **Micro:** un teléfono, una silla, una maleta, una marca de otro explorador. Ayuda a identificar una sala concreta.

Una referencia eficaz tiene una silueta, color, sonido o relación espacial distinguible; no depende solo del nombre de una habitación. Los letreros originales pueden existir en lugares plausibles, no como flechas de videojuego. Evitar marcadores flotantes permanentes y GPS.

La incertidumbre debe ser **global, no local**: puedo saber que estoy cerca de la sala de la luz inclinada sin saber dónde está la extracción. En cruces, las rutas deberían parecer diferentes mediante proporciones, profundidad visible, altura, intensidad o color. Los bucles deben cerrar con un reconocimiento agradable o inquietante.

### 2.3 Vacío y ritmo

Propuesta inicial de presupuesto espacial (superficie transitable, no recuento de habitaciones):
- 70% matriz casi desnuda: ningún objeto o un único detalle.
- 20% espacios que se distinguen sobre todo por su arquitectura.
- 10% zonas singulares y hallazgos más densos.

No es una ley rígida ni una cifra de la referencia. Validar jugando. Algunas áreas deben estar completamente vacías: el espacio negativo transmite la sensación de abandono. Alternar miradores y pasos comprimidos con aperturas grandes. Evitar más de tres cuartos de minuto sin *ninguna* variación espacial o sensorial como primera hipótesis en recorridos principales de prueba; permitir tramos más largos deliberados cuando se sostengan por anticipación y composición. En desvíos, recompensar con un retorno, vista nueva, pista, escena o callejón memorable, no necesariamente botín.

No convertir el juego en un catálogo de anomalías. Si todo es raro, nada lo es. Los lugares normales y los silencios son la comparación necesaria.

### 2.4 Representación visual

- Materiales creíbles, sobrios, de finales del siglo XX/principios del XXI, sin marcas comerciales reales.
- Paleta restringida por región. Por defecto: superficies desaturadas, tonos cálidos apagados para el primer nivel, fluorescentes levemente fríos. Color singular reservado para orientar o anticipar.
- Suciedad localizada, sin estética posapocalíptica generalizada. Espacios que parecen intactos pero abandonados.
- Exposición estable; oscuridad localizada. El terror debe funcionar con luz.
- Iluminación por zonas; una lámpara apagada o una temperatura de color distinta puede crear una pista. Sombras creíbles. Evitar niebla artificial universal y distorsión continua.
- Sonido por material y por volumen: moqueta amortigua, baldosa devuelve eco, ductos transmiten vibración. Fuentes puntuales audibles antes de llegar: un timbre, un extractor, un transformador. El silencio también tiene valor.
- HUD discreto: objetivo textual pequeño, estado mínimo cuando proceda, equipo ocultable. Propuesta: abrir el cuaderno manualmente, sin minimapa perfecto persistente. Cámara y álbum con imágenes tomadas del escenario, no capturas prefabricadas. Ajustes de grano, parpadeos y movimiento de cámara.

## 3. Topología: cambiar el planteamiento lineal del GDD

No hacer diez niveles independientes con una única entrada y una única salida obligatoria. Conservar su identidad y progresión narrativa, pero permitir una red de expediciones. Primera propuesta de conectividad, ORIGINAL, no réplica de la referencia:

    EXTERIOR / ACCESO
            |
      SALAS AMARILLAS ----------- [archivo de tránsito]
         |       |                         |
         |       +-- [zona de servicio] ---+
         |                   |
      PISCINAS ---- MANTENIMIENTO ---- ALMACÉN
         |               |                  |
       HOTEL ------- CENTRO COMERCIAL --- SUPERMERCADO
         |               |
     [ala clausurada]   COLEGIO
                          |
                      LA CASA (final)

Los enlaces son relaciones de juego, no posiciones 3D ni recorridos reales. Definir accesos, permisos de misión y retorno antes de construirlos. El final puede seguir siendo diseñado y especial, aunque el mundo sea no lineal.

Tipos de transición:
- Ordinaria: pasar de recepción anómala a instalaciones, cambiando suelo y acústica de forma progresiva.
- Descubierta: un acceso aparentemente normal que lleva a otra región, reconocible después de aprender la ruta.
- Oculta y opcional: un camino estrecho tras un giro o a través de un cambio de altura.
- Anómala: un espacio infringe una regla específica, pero queda registrado con entrada y retorno comprobables.
- De expedición: entrada/extracción delimitada desde base si se aprueba dicho sistema.

La estructura regional y sus hitos principales permanecen coherentes entre expediciones. No regenerar todo en cada visita: inutilizaría la orientación aprendida, el mapa y las pistas de cámaras. Aleatorizar posiciones secundarias, variantes de eventos, estados de supervivientes y objetivos, no el esqueleto por defecto. Las alteraciones de conectividad deben ser explícitas, poco frecuentes y tener una salida alternativa.

## 4. Propuesta de bloque de prueba del nivel 1: «El Edificio sin Fachada»

Estética de salas amarillas: lugar ambiguo, quizá administrativo, que no permite reconstruir la función del edificio completo. Que no parezca una oficina funcional amueblada. La arquitectura es la protagonista.

### 4.1 Sectores originales

| ID | Espacio | Rasgo de orientación | Hallazgo/función |
|---|---|---|---|
| A | Umbral de las juntas | Tramo estrecho que se abre en una sala trapezoidal; una junta del techo cruza en diagonal. | Entrada y extracción estable; sin atrezo. |
| B | Sala de la viga | Nave de moqueta con una viga baja que parte el techo en dos. Un recorrido lateral cambia la perspectiva. | Hito grande y cruce de tres direcciones. |
| C | Las bandas claras | Paredes escalonadas con una franja intermitente de luz indirecta. | Rama de matriz, sin objetos ni misión obligatoria. |
| D | El hueco de escalera | Escalera recta de dos tiros con descansillo desmedidamente largo; se ve B desde un hueco horizontal. | Hito vertical y bucle de retorno. |
| E | Ventana de archivo | Un ventanal interior bajo deja ver estantes de archivo que no se pueden alcanzar desde ese lado. | La curiosidad motiva hallar otro acceso. |
| F | Línea de teléfonos | Una pared larga con placas de conexión vacías; queda un teléfono, sin mostrador ni muebles. | Posible grabación o recuperación anómala; una pista sonora. |
| G | El rellano de goma | Cambio gradual de moqueta a suelo técnico oscuro; un conducto vibra a intervalos. | Refugio o enlace futuro con mantenimiento. |
| H | La sala del reloj | Cuarto opcional de dimensiones ordinarias con una única pieza: reloj de pared que emite un clic irregular. | Evidencia fotográfica o sonora opcional; sin susto obligatorio. |
| I | Archivo sin puertas | Alcanzable dando un rodeo desde D; estanterías casi vacías, ventanal ahora a la altura de los ojos. | Recompensa de navegación: reconocer E desde el otro lado. |
| J | El cierre blando | Pasillo que deja de tener rodapiés y cambia lentamente de acústica. | Enlace futuro a otra región. |

Grafo original de conectividad de la prueba (no plano a escala):

    A — B — C — E
        |   |   :
        D — I   : vista sin paso
        |   |   :
        F — G — H
            |
            J

La ventana de E mira a I; NO hay paso directo E–I. G–H es ramal opcional. A–B es retorno fiable. Ajustar formas, alturas y conexiones con greybox.

### 4.2 Dimensiones de arranque, a probar

Escala real en metros, rejilla de 2 m. Altura de techos habitual 2,35–2,8 m (con piezas de ajuste vertical; la rejilla se aplica al encaje en planta). Pasos estrechos 1,4–2,4 m; corredores anchos 3–5 m; salas normales 6–12 m de ancho, volúmenes grandes 18–30 m. Algunos espacios de doble altura 5–7 m. Evitar que todos los módulos tengan el mismo tamaño y altura. Ajustar al FOV, altura de ojos y velocidad reales (no a capturas). Primera prueba a velocidad aproximada de 3 m/s caminando; sin obligar a correr.

Proponer 10 sectores principales con encuadres propios, 2 bucles, 1 mirador, 1 secreto, 1 refugio y 1 transición futura. Añadir matrices después de comprobar el recorrido en frío. Duración objetivo del primer prototipo: 12–20 minutos con una misión, no una partida de una hora.

## 5. Hacer que las misiones preserven la exploración

**La misión indica qué investigar, no dónde ir con exactitud.** El briefing aporta evidencia parcial (foto, fragmento de vigilancia, descripción de material, grabación, última zona, última hora relativa). En el cuaderno quedan pistas verificables y una ruta aprendida. Permitir regresar con hallazgos parciales sin que una tarea fallida borre toda la exploración.

Misiones iniciales:
- Fotografiar la anomalía de la pared, no un marcador flotante. Validar objetivo visible y encuadre suficiente, permitir fotos libres. No imponer ángulo exacto escondido.
- Registrar un sonido durante una ventana suficiente, identificar su origen o el eco.
- Recoger un objeto portátil o muestra ambiental en una localización coherente. No hacer que las paredes brillen por loot.
- Verificar una conexión cartográfica; contrastar croquis con vistas reales y entregar registro.
- Encontrar una persona tras detección de CCTV. Última imagen, hora relativa y pistas ambientales, no icono GPS. Puede desplazarse; la búsqueda se apoya en indicios frescos y testimonios.

### 5.1 Expedición ejemplo

Operaciones recibe una imagen de alguien cerca de un muro con tomas telefónicas y una puerta oscura. El jugador explora B; ve el desnivel de D y toma una nota. En F encuentra el teléfono y una huella húmeda, pero la persona ya se ha marchado. Un sonido apagado procede de G. Allí encuentra a la persona, que no sabe reconocer su nombre y sospecha del equipo. Puede asistirla, explicarle la ruta, darle espacio y decidir escoltarla o alertar a base si se aprueba radio. Durante el regreso reconoce B desde D; si la persona conoce un ramal alternativo, su información es una pista, no una garantía. El juego no requiere ninguna aparición hostil para que la expedición sea interesante.

### 5.2 Supervivientes: reglas de diseño y prototipo

Los cuatro estados pedidos por Axel funcionan entre 0 y 100: salud, miedo, agresividad y confusión. Una quinta variable de confianza hacia el jugador es propuesta, no confirmada. Personalidad fija y estado variable. Evitar NPC idéntico con distinto nombre.

- Salud baja puede reducir movimiento; miedo alto puede provocar evitación; agresividad elevada puede generar defensa o rechazo; confusión alta puede causar información contradictoria o desorientación.
- Los estados no deben equivaler siempre a hostilidad. Las combinaciones tienen prioridad contextual. Planificador sencillo: explorar/descansar/ocultarse/solicitar ayuda/seguir/evitar/defenderse. No dar al jugador porcentajes mágicos si no dispone de un examen; presentar señales de voz, comportamiento y estado observado.
- No poblar cada sector. Encuentros raros, individuales; el jugador debe sentir que importa haber encontrado a alguien. Encuentros espontáneos incluso en misiones fotográficas.
- En la demo, máximo un NPC real, con estados y dos destinos navegables. Simular movimiento entre zonas no cargadas por grafo y reloj de expedición, si se implementa persistencia después.
- El NPC nunca puede invalidar todas las salidas; siempre existe modo de regresar, pedir ayuda o dejar el rescate incompleto.

## 6. El cuaderno como sistema de orientación

El mapa es una herramienta que responde al espacio. Separar visualmente información medida, observaciones del jugador, rumores y trazos dudosos. Mantener notas manuales, puntos de referencia confirmados y fotos en el historial incluso cuando la desorientación altera los trazos estimados. El jugador puede marcar una falsedad y comprobarla en el mundo.

Tres capas de datos:
- Verdad del mundo: grafo, coordenadas, conexiones y estados reales (no se exponen directamente).
- Observación: recorrido visitado, hitos identificados, fotos y verificaciones.
- Representación: líneas a lápiz, etiquetas y alteraciones perceptivas, nunca única forma de completar una misión.

No simular corrupción alterando constantemente cada corredor; eso anula la orientación. Condiciones de anomalía comprensibles, pocos cambios a la vez, zonas de recuperación, marcas verificables. Probar primero mapa honesto.

## 7. Guía de producción para Claude (Unity/Blender)

### 7.1 Secuencia

1. **Greybox manual:** escena original de A–J, escala de ojos y anchuras reales, cubos, transiciones verticales, navegación y colisión. Sin inventario, monstruos, procedural ni texturas finales. Probar en primera persona.
2. **Ritmo y orientación:** asignar paleta a sectores, test de reconocimiento desde diferentes ángulos; ajustar visibilidad e intersecciones. Comprobar retorno.
3. **Kit modular:** suelo, pared de longitudes variadas, pilares rectangulares, vanos anchos y estrechos, techos de dos alturas, vigas, zócalos, escalera, rampa, barandilla, hueco de ventana interior, falso techo y luminarias. Texturas PBR repetibles e imperfecciones localizadas. Piezas grandes de encuentro diseñadas a mano.
4. **Vestir el nivel:** volumen vacío primero, después solo los objetos con una función compositiva, narrativa o de orientación. Luz global/local de URP, materiales y acústica.
5. **Exploración jugable:** cuaderno, interacción, cámara y álbum, linterna, una misión de evidencia. Guardar identificadores del nivel y las pruebas obtenidas.
6. **Rescate mínimo:** un NPC con los cuatro estados, contexto de detección y retorno. Añadir eventos ambientales discretos.
7. **Variación:** solo después de comprobar que funciona la versión fija. Variar bloques secundarios o contenidos, conservar hitos y conexiones.
8. **Expansión:** otros sectores/niveles con el mismo lenguaje, y entidades propias posteriores.

### 7.2 Modelo de datos orientativo (no API definitiva)

- LevelDefinition: id, paleta, spawn/extraction IDs, conjunto de regiones.
- SectorDefinition: id persistente, tipo espacial, scene/prefab, materiales, cotas, acústica, anchors.
- ConnectionDefinition: origen y destino, portal físico, bidireccionalidad, requisitos, ruta alterna.
- LandmarkDefinition: id estable, señal distinguible, ámbito de visibilidad, estado de descubrimiento.
- EvidenceDefinition: tipo, objetivo, condiciones de validez, señales ambientales, sector posible.
- MissionDefinition: objetivo, pista inicial, restricciones, extracción, resultado parcial.
- SurvivorState: id, personalidad, cuatro estados, sector real, objetivo, pistas, última observación.
- MapObservation: sector, trazo, certeza, fotografía opcional, observación temporal.

Usar IDs que sobrevivan a la carga de escenas; desacoplar representación del cuaderno del estado del mundo y de navegación de NPC. Para la demo no se necesita generación procedural, streaming del mundo entero ni simulación completa. Probar carga aditiva/sectorizada en fase posterior si el tamaño real lo exige. Validar una conexión mediante huecos compatibles, colisión, suelo transitable y alcance de NPC, no solo por existencia en el grafo.

## 8. Evaluación: qué significa «se siente liminal»

Primera sesión con 3–5 jugadores sin explicarles las rutas; después una segunda exploración con una misión distinta. Cifras de prueba sugeridas (no medidas ni requisitos comerciales):

- Preguntar al salir por tres lugares que recuerdan y comprobar si pueden regresar a dos de ellos sin consulta constante del mapa.
- Registrar tiempos entre cambios perceptibles y hallazgos, zonas donde se dan vueltas sin reconocer nada, distancia recorrida y vistas que llaman la atención.
- Comprobar al menos dos rutas útiles y un bucle que provoque reconocimiento.
- Separar puntuaciones subjetivas 1–5: soledad, curiosidad, sensación de escala, orientación local y frustración global. Objetivo preliminar: soledad y curiosidad altas, frustración baja o moderada.
- Probar 10 minutos sin misión y sin amenaza; si el jugador abandona por desinterés, corregir arquitectura y ritmo antes de añadir eventos.
- Validar misión con una pista visual, sin GPS. El jugador debe poder inferir adónde ir o cómo investigar; las fotos libres permanecen guardadas.
- Probar rescate sin exigir una ruta única: NPC debe poder volver o el jugador abandonar con resultado parcial.
- Revisar una captura al azar por sector: la composición debe ser legible y reconocer el sector sin muebles de más. Al comparar dos capturas, deben compartir identidad material pero presentar forma/iluminación diferente.

## 9. Qué no copiar y qué no hacer

No reproducir plantas, rutas exactas, escenas reconocibles, marcas, personajes, criaturas, objetos distintivos, textos, música o estética específica de otra obra. Las fuentes sirven para abstraer estrategias de diseño: vacío, contraste, hitos, descubrimiento y conectividad. Crear nuestros propios lugares, escala, formas, sucesos y narrativa. El género y elementos cotidianos generales (moqueta, fluorescentes, piscinas, hoteles) son compatibles con esta dirección original.

Evitar: paredes repetidas infinitamente sin cambios; decoración por densidad; anomalías cada pocos segundos; minimapa que resuelve todo; barras y avisos invasivos; misiones de llevar objetos sin investigación; supervivientes por todas partes; monstruos en la primera prueba; aleatoriedad que destruye lo aprendido. No aprobar un mapa solo por tamaño o cantidad de contenido.

## 10. Criterio de aceptación de la primera entrega

Entregar una escena Unity original, recorriendo A–J con colisión, escala creíble, baja densidad de objetos, diversidad arquitectónica, dos bucles, un punto desde el que se vea una zona inaccesible directamente, una ruta de vuelta, un hallazgo voluntario y una misión inicial documentable. Debe ser atractiva y reconocible incluso sin ninguna amenaza.

**La prioridad ya no es rellenar diez niveles. Es demostrar que un solo lugar enorme, vacío y coherente puede despertar curiosidad.**


---

**Documento histórico íntegro · CARTOGRAFO-ANEXO-ANALISIS-VIDEO.md**

# Cartógrafo — Anexo de dirección espacial tras ver la partida de Axel
**19/12/2026 · Complemento al documento CARTOGRAFO-DISENO-DE-NIVELES.md**  
Estado: observaciones y decisiones propuestas para validar junto a Axel y Claude.

## 1. Fuentes y alcance
Dos grabaciones de juego de Unseen Liminality realizadas por Axel: parte 1 (8:43,7) y parte 2 (8:37,6), duración conjunta 17:21,3. Análisis visual mediante fotogramas distribuidos por toda la grabación, aproximadamente cada 17,5 segundos; no reproducción continua ni inspección de cada acción. En este modelo no fue posible escuchar ni transcribir el audio, incluida la voz de Axel. Las recomendaciones musicales se basan por tanto en sus explicaciones escritas previas, no en una verificación de la banda sonora. Los tiempos se refieren a cada archivo, y las conclusiones de diseño son interpretaciones, no medidas del código o mapa interno del juego.

## 2. Qué se observa, y por qué importa

| Tiempo aproximado | Observación de la partida | Lección para un mundo ORIGINAL |
|---|---|---|
| P1 00:00–01:10 | Espacios infantiles de colores con arcos, bolas en el suelo y zonas oscuras, seguidos de una habitación con césped y aperturas cegadas. | Un lugar puede ser extraño por la combinación de uso cotidiano y contexto equivocado. Cambiar la función aparente del espacio sin saturarlo. |
| P1 01:27–02:20 | Paisaje de hierba y casas que parece un exterior, pero está en una gran estancia cerrada, con luz alta y vistas desde una estructura elevada. | La sorpresa más poderosa puede ser la escala o la relación interior/exterior, no una criatura. |
| P1 03:12–07:35 | Paisaje abierto con colinas, carreteras, viviendas, cercas y turbinas visibles a distancia; intervalos amplios en los que predomina el mismo ambiente. | Leer el paisaje desde varias escalas, usar siluetas lejanas y altura. La repetición puede hacer sentir distancia. No es obligatorio un hallazgo cada pocos segundos. |
| P1 07:52–08:43 y P2 00:00–02:03 | Vivienda y zona residencial de luz rosada; vías desiertas, buzones y postes. En P2 02:02 aparece un gran desnivel circular señalizado y un contador de puntos de interés. | Belleza, calma, nostalgia e inquietud pueden convivir. Un descubrimiento al cabo de un recorrido largo tiene más peso. |
| P2 02:20–02:38 | Vuelta a las salas amarillas: sala amplia, arcos y tabiques, papel pintado, una silla y una papelera; aparece un contador separado de sitios para fotografiar. | El objeto aislado identifica un rincón sin que este se convierta en una escena recargada. Separar registro fotográfico de descubrimiento del espacio. |
| P2 03:10–04:38 | Escalera, gran espacio visto desde un punto elevado, agrupación localizada de sofás, estrechamiento oscuro, ventanas interiores y pilares. | La arquitectura proporciona interés aunque todo sea del mismo color. La densidad cambia por escenas; crear perspectivas cruzadas y conexiones que se puedan investigar. |
| P2 05:30–05:46 | Muchas sillas volcadas y agrupadas en una estancia, con el resto del recorrido mucho más vacío. | El exceso puntual de un solo tipo de objeto funciona como contraste, sin añadir decenas de tipos de atrezo al azar. |
| P2 06:21–08:24 | Ventanas interiores, barandillas, desniveles, pasos oscuros y salas comunicadas. | Ver otras zonas sin llegar inmediatamente a ellas despierta curiosidad y facilita reconstruir un mapa mental. |

Los fotogramas no permiten afirmar que esos tramos sean continuos sin cortes, ni medir la frecuencia exacta de entidades, hallazgos o música. Se ven avatares en algunas escenas: no confundir la ausencia visual de personas en buena parte del recorrido con una partida estrictamente en solitario.

## 3. La identidad que buscamos
**Coherencia local, contradicción global.** Un sitio tiene suelo, paredes, luces y objetos que parecen pertenecer a un entorno cotidiano. Sin embargo, la relación con lo que lo rodea, la escala, la ausencia de gente o la función del lugar no encajan. No hace falta que todo esté destruido ni que todo sea oscuro. Puede ser cálido, luminoso, incluso hermoso, pero inquietante.

**El vacío es social y espacial, no un porcentaje fijo de mobiliario.** Un banco solo en una sala grande permite imaginar a quienes deberían estar allí. Un cuarto lleno de un único objeto puede ser igualmente liminal si el resto del mundo conserva calma y contraste. El presupuesto 70/20/10 del anexo previo es una hipótesis de arranque; medir por composición, no rellenar cuotas. También se elimina como regla rígida cualquier límite de tiempo entre hallazgos.

**La recompensa es el lugar.** Algo que se ve desde lejos, una abertura aparentemente secundaria, un desnivel, una vista hacia otra región o un cambio inesperado de suelo puede atraer sin ningún icono, texto, enemigo o botín. El mapa debe contener sorpresas de distinto tamaño: rincón, habitación, conexión, sector y región completa.

## 4. Propuesta de estructura del mapa
- Un mundo grande interconectado con memoria espacial estable, no diez mapas que únicamente se superan una vez. Mantener el avance narrativo por regiones, pero permitir regresos, atajos y expediciones cruzadas.
- Cada región tiene una matriz extensa y coherente, puntos de referencia arquitectónicos, desvíos pequeños y ramas profundas con sus propias subramas y, a veces, conexiones a zonas ya conocidas.
- La mayor parte de la topología y los hitos son diseñados a mano. Los módulos de Blender sirven para construirla, no para dictar un laberinto aleatorio. Cambiar las misiones, eventos, estados de personas y anomalías secundarias, no reiniciar por defecto la geometría principal.
- Estructura de sorpresa: vista anticipada de algo desconocido → aproximación o rodeo → espacio revelado → nueva pista visual o nueva vía. No aplicar como plantilla a todas las escenas.
- No dirigir al jugador continuamente; conservar tramos de tránsito contemplativo y permitir callejones sin recompensa material. Descubrir una ruta conocida desde otra altura también cuenta como progreso.

### Ejemplo original: expansión del Edificio sin Fachada
La matriz administrativa inicial contiene un gran hueco de escalera y la Ventana de Archivo definidos en el documento anterior. En un desvío, una puerta con restos de señalización de vestuarios conduce a una galería de suelos de terrazo que parece un pasaje costero cubierto. El espacio se amplía hasta una antigua zona de vacaciones artificial, con fachadas de apartamentos que no tienen acceso por detrás y una luz de tarde sin fuente evidente. Un paso técnico puede llevar a un corredor situado sobre las oficinas, mostrando una región anterior desde una perspectiva nueva. No se propone reproducir el recorrido, las escenas ni ningún punto de interés de la referencia.

### Reglas para los objetos
Pueden cumplir uno o varios propósitos: (1) orientar, (2) sugerir una historia, (3) crear contradicción espacial, (4) servir de evidencia, (5) ser simplemente cotidianos. Ejemplos propios: un reloj de fichar en un vestíbulo de balneario, un carrito de equipaje sin hotel, un expositor con un único folleto en una sala interminable. Evitar el diseño donde cada elemento tiene botón de interacción, resplandor de botín o anotación obligatoria.

## 5. Misiones compatibles con la atmósfera
Los objetivos se conocen; la posición precisa no siempre. Ejemplos: obtener una muestra de polvo de un material que no figura en el inventario; fotografiar desde ambos lados una ventana con vistas incompatibles; grabar un sonido que cambia al girar una esquina; recuperar una grabadora; localizar a una persona tras un fragmento de vigilancia.

La persona existe en el mundo aunque no haya una misión de rescate activa. Se puede encontrar andando, escondida, herida, colaboradora, asustada, confusa o agresiva. Conservar los estados requeridos: vida, miedo, agresividad y confusión, sin mostrar números mágicos de forma permanente. El comportamiento debería depender de personalidad, situación y combinación de estados, y ofrecer opciones coherentes de acercamiento, asistencia, escolta o retirada. Las apariciones deben ser poco frecuentes.

Separar los encargos de operaciones del diario de descubrimientos y álbum de evidencias. No exigir completar todos los puntos de interés; permitir que el jugador vuelva por pura curiosidad. Convertir una misión en excusa para visitar otros ramales de una región, no en vía de puntos GPS. No castigar innecesariamente desviarse para explorar.

## 6. Sonido y eventos: propuestas pendientes de validar cuando se escuche el vídeo
- Silencio, ambiente eléctrico, resonancia propia de cada superficie; música casi imperceptible y en momentos elegidos. Un motivo musical original, breve y evocador puede destacar un descubrimiento significativo, sin sonar en cada habitación ni parecer una recompensa arcade. A veces no debe sonar nada.
- Sugerir una presencia sin confirmarla: desplazamiento dudoso detrás de un cristal, sonido distante que no vuelve, cambio pequeño de un objeto, una voz que no es obligatoriamente hostil.
- Evento raro propuesto por Axel: una paloma cae mediante noclip y se comporta como un animal desconcertado. Sin anuncio ni premio garantizado. Otros eventos pueden ser llegada de otro humano, desplazamiento de un objeto, aparición excepcional de una entidad.
- Evitar que eventos disparados por tiempo conviertan todo silencio en cuenta atrás. Usar elegibilidad regional, azar controlado, enfriamiento, exclusiones y la posibilidad real de que una expedición no tenga ninguno.
- Armas/defensa: idea abierta de Axel, no requisito confirmado. Si se prueba, debe priorizar la retirada y supervivencia, no la eliminación habitual de amenazas. La primera prueba espacial no necesita combate.

## 7. Próximo hito
No construir todavía las diez regiones, ni invertir primero en IA de enemigos. Probar un bloque gris del Edificio sin Fachada con un ramal relativamente profundo, una zona visualmente distinta, al menos un retorno o vista hacia una región anterior, una apertura que solo se descubre al explorar y un trayecto tranquilo. Añadir pocos objetos deliberados, luz y acústica y un encargo sencillo después de comprobar el espacio libre. Probar el mismo lugar dos veces con encargos diferentes: debería seguir siendo reconocible y ofrecer algo que el primer recorrido no reveló.

Preguntas de aceptación:
1. ¿Apetece seguir sin encargo y sin entidad?
2. ¿Se recuerda un hito por su forma o posición, no solo por una etiqueta?
3. ¿Hay al menos un lugar que haga decir «¿cómo puede estar esto aquí?»?
4. ¿Se puede ver más mundo del que se puede alcanzar inmediatamente y regresar a puntos conocidos?
5. ¿Las zonas vacías generan soledad y escala, no la sensación de recorrer una cuadrícula generada al azar?
6. ¿Se distingue un descubrimiento memorable del tránsito sin depender de un aviso o música?

**Dirección de diseño:** explorar un mundo imposible que parece cotidiano, no sobrevivir en un catálogo de escenarios de terror. Las misiones dan una razón para entrar; el espacio da una razón para no querer salir todavía.
