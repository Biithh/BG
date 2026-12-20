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
