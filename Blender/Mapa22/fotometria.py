"""Fotometría compartida por las cámaras y los atlas. Unidades de escena en metros."""
import math

def panel(a, x, y, h, potencia, estrecha, horizontal, canal=None):
    # Diferencias estables entre reactancias y entre sectores del edificio.
    edad = .5 + .5 * math.sin(x * 13.17 + y * 31.71)
    zona = math.sin(.154 * x + .087 * y) * math.cos(.117 * y)
    ancho = .49 if estrecha else 1.04
    a.shape = 'RECTANGLE'
    a.size, a.size_y = (1.09, ancho) if horizontal else (ancho, 1.09)
    a.color = canal or (1., .978 - .046 * edad, .935 - .155 * edad)
    a.energy = 184 * potencia * (.92 + .16 * edad + .12 * zona) * (h / 2.7) ** 1.24
    if estrecha:
        a.energy *= .71
