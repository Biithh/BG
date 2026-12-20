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
