"""Un bloque de cuatro salas unidas para romper la monotonía del mar amarillo.

Solo usa `V.aire` y `V.solido` del generador del mapa (Revision20/volumen.py), más una lista de extras
(lámparas, muebles, barandillas, arcos, rótulo), para que la maqueta aprobada sea lo que entre en el mapa.
Coordenadas en metros dentro del bloque de 27 x 27; `o` es su esquina suroeste.
"""


class Extras:
    def __init__(s):
        s.lamparas, s.muebles, s.barandillas, s.arcos, s.molduras, s.cajas, s.sillas, s.percheros = [], [], [], [], [], [], [], []
        s.rotulos = []


def bloque(V, E, o=(0, 0)):
    ox, oy = o

    def aire(n, x0, y0, z0, x1, y1, z1, paso=False):
        V.aire(n, ox + x0, oy + y0, z0, ox + x1, oy + y1, z1, paso)

    def macizo(x0, y0, z0, x1, y1, z1):
        V.solido(ox + x0, oy + y0, z0, ox + x1, oy + y1, z1)

    def lampara(x, y, z, on=True, lado=.64):
        E.lamparas.append((ox + x, oy + y, z, on, lado))

    def mueble(nombre, x, y, z, giro, escala=1.0, vuelco=0.0):
        E.muebles.append((nombre, ox + x, oy + y, z, giro, escala, vuelco))

    def moldura(x0, y0, z0, x1, y1, z1, mat='Friso'):
        E.molduras.append((ox + x0, oy + y0, z0, ox + x1, oy + y1, z1, mat))

    # ---------------- la galería del laberinto alrededor, para que las salidas den a algo
    for r in ((-3.6, -3.6, 30.6, -.4), (-3.6, 27.4, 30.6, 30.6), (-3.6, -.4, -.4, 27.4), (27.4, -.4, 30.6, 27.4)):
        aire('Ronda', r[0], r[1], 0, r[2], r[3], 2.7)
    for x, y in [(x, y) for x in (-2, 5, 13, 21, 29) for y in (-2, 29)] + [(x, y) for x in (-2, 29) for y in (6, 14, 22)]:
        lampara(x, y, 2.7, on=(x + y) % 3 != 1)

    # ---------------- A · salón hundido
    aire('Salon', .4, .4, 0, 12.4, 12.4, 3.6)
    aire('Salon', 2.8, 2.4, -.45, 10.0, 9.4, 0)                      # el foso del salón
    for k, h in ((0, -.15), (1, -.30)):                              # dos peldaños al norte y al este
        macizo(2.8, 9.4 - .35 * (k + 1), -.45, 10.0, 9.4 - .35 * k, h)
        macizo(10.0 - .35 * (k + 1), 2.4, -.45, 10.0 - .35 * k, 9.4 - .35 * (k + 1), h)
    for x in (.4, 3.0, 8.9, 12.28):                                  # pilastras y friso
        for y in (.4, 12.28):
            macizo(x, y, 0, x + .12 + (.1 if x in (3.0, 8.9) else 0), y + .12, 3.6)
    for y in (3.0, 6.2, 9.4):
        macizo(.4, y, 0, .52, y + .24, 3.6)
        macizo(12.28, y - .9 if y == 6.2 else y, 0, 12.4, (y - .9 if y == 6.2 else y) + .24, 3.6)
    moldura(.4, .4, 1.02, .43, 12.4, 1.09)
    moldura(.4, 12.37, 1.02, 4.5, 12.4, 1.09)
    moldura(7.5, 12.37, 1.02, 12.4, 12.4, 1.09)
    moldura(12.37, .4, 1.02, 12.4, 4.4, 1.09)
    moldura(12.37, 7.6, 1.02, 12.4, 12.4, 1.09)
    mueble('sofa_02', 11.5, 5.6, 0, -90, 1.35)
    mueble('plastic_monobloc_chair_01', 1.3, 11.1, 0, 35)
    mueble('plastic_monobloc_chair_01', 1.25, 11.15, .34, 35)
    E.percheros.append((ox + 9.4, oy + 11.6, 0))
    for x, y, on in ((3.4, 3.4, True), (9.8, 3.8, True), (3.4, 9, False), (9, 9, True), (6.2, 6.2, True)):
        lampara(x, y, 3.6, on)

    # ---------------- B · galería con barandilla
    aire('Galeria', 12.9, 7.0, 0, 26.8, 12.4, 5.4)
    aire('Galeria', 12.9, .4, -.6, 26.8, 7.0, 5.4)                   # la parte de abajo
    for k in range(3):                                               # escalera centrada
        macizo(18.4, 7.0 - .34 * (k + 1), -.6, 21.4, 7.0 - .34 * k, -.15 * (k + 1))
    E.barandillas += [((ox + 13.1, oy + 7.12), (ox + 18.3, oy + 7.12), 0), ((ox + 21.5, oy + 7.12), (ox + 26.6, oy + 7.12), 0)]
    for x0, y0, x1, y1, abre in ((15.0, 8.7, 17.4, 10.7, 's'), (22.2, 9.0, 24.8, 11.1, 'o')):   # cajones abiertos
        for lado, r in dict(s=(x0, y0, x1, y0 + .16), n=(x0, y1 - .16, x1, y1),
                            o=(x0, y0, x0 + .16, y1), e=(x1 - .16, y0, x1, y1)).items():
            if lado != abre:
                macizo(r[0], r[1], 0, r[2], r[3], 1.15)
    macizo(12.9, .4, 3.0, 14.3, 9.0, 3.45)                           # la repisa volada de la izquierda
    for y in (.4, 3.3, 6.2):
        macizo(26.5, y, -.6, 26.8, y + .9, 5.4)                      # pilastras profundas a la derecha
    macizo(13.6, 2.2, -.6, 15.4, 4.6, -.15)                          # tarimas
    macizo(23.2, 1.6, -.6, 25.4, 3.6, -.15)
    E.sillas.append((ox + 17.4, oy + 11.3, 0, 160))
    mueble('wooden_ladder_02', 25.4, 12.05, 0, 0)
    for x in (15.6, 19.9, 24.2):
        for y in (3.4, 9.6):
            lampara(x, y, 5.4, on=not (x == 24.2 and y == 3.4))

    # ---------------- C · nave de columnas y nichos
    aire('Nichos', 12.9, 12.9, 0, 26.8, 26.8, 4.2)
    for x in (16.2, 20.2):
        for y in (16.0, 19.8, 23.6):
            macizo(x, y, 0, x + .5, y + .5, 4.2)
    for r in ((13.9, 15.6, 16.2, 15.82), (15.98, 15.82, 16.2, 19.8), (13.9, 21.6, 16.2, 21.82), (13.9, 21.82, 14.12, 24.8),
              (17.6, 24.2, 20.2, 24.42)):                            # medios muros
        macizo(r[0], r[1], 0, r[2], r[3], 1.25)
    for y in (14.0, 16.4, 18.8, 21.2, 23.6):                         # nichos con arco en la pared este
        aire('Nichos', 26.8, y, 1.25, 27.25, y + 1.7, 3.05, True)
        E.arcos.append((ox + 26.8, oy + y, oy + y + 1.7, 2.1, 3.05))
    for y in (13.5, 15.9, 18.3, 20.7, 23.1, 25.5):
        macizo(26.66, y, 0, 26.8, y + .26, 4.2)
    moldura(26.62, 12.9, 1.16, 26.8, 26.8, 1.25)
    mueble('ArmChair_01', 25.4, 25.3, 0, -35)
    E.sillas.append((ox + 24.4, oy + 14.6, 0, -40))
    for i, x in enumerate((14.7, 18.4, 22.4, 25.2)):
        for j, y in enumerate((14.4, 17.9, 21.8, 25.4)):
            lampara(x, y, 4.2, on=(i + 2 * j) % 5 != 0 and not (j == 3 and i < 2))

    # ---------------- D · plaza del escaparate
    aire('Plaza', .4, 12.9, 0, 12.4, 26.8, 6.0)
    macizo(.4, 23.6, 0, 2.2, 26.8, 6.0)                              # la fachada
    macizo(10.6, 23.6, 0, 12.4, 26.8, 6.0)
    macizo(2.2, 23.6, 3.0, 10.6, 24.1, 6.0)
    for x in (2.2, 10.15):
        macizo(x, 23.35, 0, x + .45, 23.6, 6.0)
    macizo(.4, 22.5, 0, 12.4, 23.35, .14)                            # el bordillo
    moldura(2.2, 23.45, 3.0, 10.6, 23.6, 3.18, 'Metal')
    for x in (2.7, 4.3, 5.6, 7.2, 8.5, 10.1):                        # carpintería del escaparate
        moldura(x - .035, 23.78, .14, x + .035, 23.86, 3.0, 'Metal')
    for z in (.14, 1.0, 2.35, 2.96):
        moldura(2.65, 23.78, z - .035, 10.15, 23.86, z + .035, 'Metal')
    E.rotulos.append((ox + 6.4, oy + 23.5, 4.15, 'ALMACENES LUCERO', 'ABIERTO  24  H'))
    for x in (3.2, 5.9, 8.6):
        mueble('steel_frame_shelves_01', x, 26.3, 0, 0)
        for k, (dx, z) in enumerate(((-.5, .08), (.2, .08), (-.2, .62), (.45, 1.16))):
            mueble('cardboard_box_01', x + dx, 26.25, z, 17 * k + x * 9, .9)
    lampara(6.4, 24.9, 3.0, lado=.5)
    for x in (1.5, 11.3):
        mueble('street_lamp_01', x, 21.6, 0, 90 if x < 6 else -90)
    mueble('WetFloorSign_01', 8.3, 20.2, 0, 25)
    mueble('vintage_suitcase', 3.4, 21.4, 0, 70)
    mueble('metal_trash_can', 11.4, 20.0, 0, 0)
    for x, y in ((3.4, 16.0), (9.4, 16.0), (6.4, 19.6)):
        lampara(x, y, 6.0, on=x < 8, lado=.9)

    # ---------------- los pasos: entre las cuatro y hacia fuera
    aire('Paso', 12.4, 8.4, 0, 12.9, 11.2, 2.8, True)                # A - B
    aire('Paso', 15.4, 12.4, 0, 24.4, 12.9, 3.0, True)               # B - C, vano ancho con dos pilares
    for x in (18.0, 21.4):
        macizo(x, 12.4, 0, x + .5, 12.9, 3.0)
    aire('Paso', 12.4, 16.6, 0, 12.9, 20.4, 3.0, True)               # C - D
    aire('Paso', 12.4, 14.0, 0, 12.9, 15.2, 2.25, True)
    aire('Paso', 4.5, 12.4, 0, 7.5, 12.9, 2.8, True)                 # D - A
    aire('Paso', 5.2, -.4, 0, 7.4, .4, 2.7, True)                    # salidas
    aire('Paso', 26.8, 9.0, 0, 27.4, 11.0, 2.7, True)
    aire('Paso', 21.6, 26.8, 0, 24.4, 27.4, 2.7, True)
    aire('Paso', -.4, 16.5, 0, .4, 19.5, 2.7, True)
