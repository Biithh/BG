# Nivel 0 · Galerías 17

La ampliación ocupa x de 0 a 72 y z de -24 a 0 en Unity. El acceso desde Sala0 queda en (36, -24). Al oeste hay una galería de 16 columnas, al este un salón de 135 sillas de Poly Haven ya presentes en la revisión 15 y en el centro una planta de tabiques exentos. El nivel original empieza en z 0. El tablero y la antesala se desplazan juntos 24 m hacia el sur.

Para regenerar, ejecutar planta.py en Blender en segundo plano desde la raíz de BG. Copiar Salas.fbx a Assets/Salas17 y ejecutar Salas17.Montar en Unity. Salas17.Compilar solo compila la escena guardada. La prueba -salas17 recorre la conexión ida y vuelta y los ramales con el controlador, registra bloqueos y captura seis vistas del ejecutable. La última prueba terminó sin bloqueos. No se ha medido el rendimiento en juego interactivo ni completado cada misión.

Revisión 18. Techo a 4,20 m en las tres salas, puertas de 2,54 m y distribución conservada. Salida en Build/SalasAltas18. Prueba -salas17 sin bloqueos.

Revisión 19. Nave y resto del nivel original a 4,80 m. Sector sur a 4,20 m. Velos de luz sustituidos por tubos y rejillas. Se reutilizan las puertas, el mobiliario y la escalera. El generador necesita el archivo original de Blender y Nivel15.json. Salida Build/Salas19. Pruebas -prueba15 y -salas17 superadas, 52 cruces y 31 vistas del recorrido y 15 del mapa. Falta verificar las misiones completas y el rendimiento en juego interactivo.

Fluorescentes con fallos locales y zumbido espacial. La prueba -salas17 fuerza una caída de brillo en la captura Fallo. Volumen vinculado a Ambiente. Compilado en Build/Salas19.
