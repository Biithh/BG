# Escaleras infinitas · Nivel 0

El modelo aprobado está en Infinitas.blend. El módulo maestro comprende diez peldaños de 30 × 16 cm, un rellano, barandilla, luz y la pared exterior. Cada giro de 90 grados asciende 1,60 m. El recorrido de Blender muestra una vuelta de 6,40 m.

## Integración

- El generador infinitas.py reproduce el modelo. Para hornear el módulo, abrir Infinitas.blend en segundo plano con Blender y ejecutar exportar_infinitas.py. Se reutilizan las rutinas de exportar_juego.py. Se escriben Assets/Verticalidad/infinitas.bytes e infinitas.json.
- La escena Assets/Mapa/Mapa.unity incluye la pieza. Si se reconstruye el mapa, aplicar al final Cartografo > Mapa 22 > Escaleras infinitas. InfinitasMontaje.Aplicar busca una pared accesible y registra el vano y los dos destinos del panel F9. CompilarEquipo15.Ejecutar compila la escena guardada en Build/Windows.
- El acceso de la escalera está al este, en (161.5, 0, 43.2). El pasillo del Atrio empieza al norte, en (12, 0, 106.1). Se recorren a pie en ambos sentidos. La tienda conserva la cinta azul. El menú F9 lleva a las entradas y al primer descansillo.
- PasosAbiertos.Conectar se ejecuta tras el montaje inicial. Recorta los triángulos del perímetro y los rodapiés, conserva los atlas y conecta el módulo de acceso. Traslada las salas, sus destinos, las luces y los puntos del panel. Para recompilar el mapa ya conectado usar CompilarEquipo15.Ejecutar. Para regenerarlo desde cero aplicar InfinitasMontaje.Aplicar después del mapa base, las salas, la tienda y el panel.
- EscaleraInfinita.cs repite los tramos alrededor de un rellano conectado. Al completar una vuelta desplaza al jugador 6,40 m al rellano equivalente, respetando la orientación. El margen de 10 cm contempla la separación de 3 cm de la cápsula sobre el suelo.

## Verificación

El argumento -infinitas seguido de una carpeta de capturas prueba el pasillo del Atrio en ambos sentidos, entra a pie en la escalera, recorre 16 tramos de subida y 16 de bajada con CharacterController, comprueba los rellanos y sale por el acceso al Nivel 0. Los mensajes INFINITA del registro indican altura y resultado. La prueba termina cerrando el juego.
