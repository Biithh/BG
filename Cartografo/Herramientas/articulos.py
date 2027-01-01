"""Lo que se vende en el ordenador de la Sala 0. Para añadir un artículo basta una línea aquí.

`clave` es lo que recibe el código al recoger el paquete (FTienda::alRecibir); no debe cambiar una vez enlazada.
`imagen` está vacía a la espera de las fotos de los objetos definitivos: nombre de una textura de /Game/BG/TexturasNuevas
o ruta entera (/Game/Carpeta/Textura), en formato 4:3. Mientras esté vacía, la tienda deja el hueco en blanco.
"""
SECCIONES = ['Todo', 'Iluminación', 'Imagen', 'Protección', 'Dispositivos', 'Accesos']


def _a(clave, nombre, seccion, precio, texto, *ficha):
    return dict(clave=clave, nombre=nombre, seccion=seccion, precio=precio, texto=texto, ficha=list(ficha), imagen='')


ARTICULOS = [
    _a('linterna', 'Linterna', 'Iluminación', 45, 'Linterna de mano de cuerpo metálico. Ilumina las zonas sin luz. Funciona con dos pilas, incluidas.',
       'Peso: 320 g', 'Alcance: 25 m', 'Uso: personal autorizado'),
    _a('pilas', 'Pilas', 'Iluminación', 10, 'Dos pilas de recambio para la linterna.',
       'Contenido: 2 unidades', 'Tipo: alcalinas', 'No recargables'),
    _a('bengalas', 'Bengalas', 'Iluminación', 25, 'Se encienden y se tiran al suelo. Dan luz roja durante un rato y sirven para marcar el camino.',
       'Contenido: 3 unidades', 'Un solo uso', 'No encender en la mano'),
    _a('linterna_cabeza', 'Linterna de cabeza', 'Iluminación', 140, 'Linterna con cinta para la frente. Alumbra hacia donde mira y deja las dos manos libres.',
       'Alcance: 30 m', 'Cinta ajustable', 'Sustituye a la de mano'),
    _a('camara_instantanea', 'Cámara instantánea', 'Imagen', 90, 'Hace una foto y la imprime al momento. Útil para dejar prueba de lo que encuentre.',
       'Carga: 10 fotos', 'Flash incorporado', 'Revelado: 1 minuto'),
    _a('camara_video', 'Cámara de vídeo', 'Imagen', 180, 'Cámara de mano para grabar durante la expedición. Graba imagen y sonido en cinta.',
       'Formato: cinta VHS-C', 'Zoom óptico', 'Pantalla lateral'),
    _a('camara_vigilancia', 'Cámara de vigilancia', 'Imagen', 150, 'Se fija a una pared y envía la imagen a la base. Permite vigilar una zona sin estar en ella.',
       'Visión con poca luz', 'Montaje en pared', 'Señal: inalámbrica'),
    _a('vision_nocturna', 'Gafas de visión nocturna', 'Imagen', 320, 'Permiten ver a oscuras sin encender ninguna luz que le delate. La imagen se ve en verde.',
       'Alcance: 40 m', 'Batería interna', 'No mirar a las lámparas'),
    _a('botiquin', 'Botiquín', 'Protección', 60, 'Material de primeros auxilios para curar heridas durante la expedición.',
       'Vendas y desinfectante', 'Un solo uso', 'Maletín rígido'),
    _a('mascara_gas', 'Máscara de gas', 'Protección', 120, 'Protege la cara y los pulmones en zonas con humo, gases o esporas.',
       'Filtros: 2, incluidos', 'Visor panorámico', 'Talla única'),
    _a('traje_mejorado', 'Traje protector mejorado', 'Protección', 480, 'Traje de nivel superior al reglamentario. Aguanta mejor los golpes y los ambientes peligrosos.',
       'Protección: nivel 2', 'Placas de refuerzo', 'Cierre hermético'),
    _a('dron', 'Dron explorador', 'Dispositivos', 450, 'Aparato volador con cámara. Se adelanta a usted y enseña lo que hay antes de entrar.',
       'Cámara en directo', 'Autonomía: 10 minutos', 'Mando incluido'),
    _a('sensor_movimiento', 'Sensor de movimiento', 'Dispositivos', 80, 'Se deja en el suelo. Si algo pasa por delante, le manda un aviso.',
       'Alcance: 8 m', 'Aviso a distancia', 'Recuperable'),
    _a('emisor_sonido', 'Emisor de sonido', 'Dispositivos', 70, 'Se deja en el suelo y hace ruido para atraer a las entidades hacia otro sitio.',
       'Retardo regulable', 'Volumen: 95 dB', 'Recuperable'),
    _a('proyector_holografico', 'Proyector holográfico', 'Dispositivos', 380, 'Proyecta una imagen de usted a tamaño real. Sirve de señuelo mientras se aleja.',
       'Imagen: cuerpo entero', 'Duración: 30 segundos', 'La imagen no responde'),
    _a('bloqueador_puertas', 'Bloqueador de puertas', 'Dispositivos', 65, 'Barra de acero que se encaja bajo el pomo. Impide que abran la puerta desde el otro lado.',
       'Largo regulable', 'Base antideslizante', 'Recuperable'),
    _a('tarjeta_nivel1', 'Tarjeta de acceso, nivel 1', 'Accesos', 5000, 'Abre las puertas reservadas al personal de nivel 1. Es personal y no se puede prestar.',
       'Acceso: nivel 1', 'Banda magnética', 'Su nivel actual: 0'),
]
for _i, _x in enumerate(ARTICULOS):
    _x['ref'] = f'SUM-{_i + 1:04d}'
