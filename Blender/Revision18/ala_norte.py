# Cartógrafo · Revisión 18 · Quinta ala (norte), 184 × 60 m
# No se ejecuta sola: backrooms.py la incluye en tres partes con exec().
#   ZONAS    -> salas nuevas, antes de cerrar la cuadrícula
#   PASOS    -> huecos, puertas y ventanas entre salas
#   OBJETOS  -> mobiliario y atrezo de cada sala

# ===================================================================== ZONAS
def _zonas():
    M.update({
        'Hormigon': mat_pbr('Hormigon', 'concrete_floor_worn_001', 2.2, rough_mul=1.0),
        'HormigonPintado': mat_pbr('HormigonPintado', 'concrete_floor_worn_001', 2.6, rough_mul=1.05),
        'Garaje': mat_pbr('Garaje', 'garage_floor', 3.0),
        'Terrazo': mat_pbr('Terrazo', 'herringbone_concrete_tile', 1.6, rough_mul=.7),
        'Rack': mat_plain('Rack', (.07, .17, .42), .45, .6),
        'Larguero': mat_plain('Larguero', (.75, .32, .05), .4, .5),
        'Linea': mat_plain('Linea', (.74, .66, .28), .6),
        'Taquilla': mat_plain('Taquilla', (.42, .47, .45), .38, .55),
        'Pizarra': mat_plain('Pizarra', (.05, .11, .08), .7),
        'Producto1': mat_plain('Producto1', (.62, .12, .08), .5),
        'Producto2': mat_plain('Producto2', (.08, .25, .55), .45),
        'Producto3': mat_plain('Producto3', (.82, .70, .22), .5),
        'Producto4': mat_plain('Producto4', (.85, .84, .80), .4),
        'Gondola': mat_plain('Gondola', (.83, .82, .78), .35, .2),
        'Mampara': mat_plain('Mampara', (.36, .38, .37), .9),
    })
    FLAT.update(('Rack', 'Larguero', 'Linea', 'Taquilla', 'Pizarra', 'Producto1', 'Producto2', 'Producto3',
                 'Producto4', 'Gondola', 'Mampara'))
    # Espina transversal: un pasillo de 184 m que cose todas las salas del norte.
    zona('Travesia', 0, 84, 184, 88, 2.6, 'Papel')
    # Oeste: almacén de doble altura y aparcamiento subterráneo sin rampas.
    zona('Almacen', 0, 88, 40, 116, 7.2, 'HormigonPintado', 'Hormigon')
    zona('Aparcamiento', 0, 116, 40, 144, 2.9, 'HormigonPintado', 'Garaje')
    # Vestuarios y colegio.
    zona('Taquillas', 40, 88, 64, 98, 2.7, 'Azulejo', 'Suelo')
    zona('Vestuario', 40, 98, 64, 108, 2.7, 'Azulejo', 'Suelo')
    zona('AulaA', 40, 108, 64, 126, 3.0, 'Rayas', 'Parquet')
    zona('AulaB', 40, 126, 64, 144, 3.0, 'Lunares', 'Moqueta')
    # Piscina cubierta y comedor.
    zona('Piscina', 64, 88, 100, 120, 6.5, 'Azulejo', 'Mosaico')
    zona('Comedor', 64, 120, 100, 144, 3.2, 'Lino', 'Terrazo')
    # Hotel: habitaciones a ambos lados de un pasillo de 84 m.
    for i, x in enumerate(range(100, 180, 8)):
        if x == 140: zona('HallHotel', 140, 88, 148, 94, 2.7, 'Papel'); continue
        zona('HabS%d' % i, x, 88, x + 8, 94, 2.5, 'Lunares')
    zona('Armario', 180, 88, 184, 94, 2.4, 'Rayas')
    zona('PasilloHotel', 100, 94, 184, 96, 2.45, 'Lunares')
    for i, x in enumerate(range(100, 184, 12)):
        zona('HabN%d' % i, x, 96, x + 12, 104, 2.55, 'Papel' if i % 2 else 'Lunares')
    # Atrio, supermercado y oficinas.
    zona('Atrio', 100, 104, 132, 144, 9.0, 'Lino', 'Terrazo')
    zona('Supermercado', 132, 104, 184, 124, 4.2, 'HormigonPintado', 'Suelo')
    zona('Oficinas', 132, 124, 184, 144, 2.75, 'Rayas')

# ===================================================================== PASOS
def _pasos():
    # Desde las salas del norte de la revisión 17 a la Travesía
    Hh(84, (8, 4), (40, 4), (66, 4), (86, 4), (104, 4), (136, 4), (170, 4))
    # De la Travesía a la quinta ala
    Hh(88, (10, 4), (30, 2, 'door'), (50, 2, 'door'), (80, 4), (142, 4))
    # Almacén, aparcamiento y vestuarios
    Hh(116, (16, 8))
    V(40, (92, 2, 'door'), (102, 2), (120, 2, 'door'), (136, 2, 'door'))
    Hh(98, (52, 2))
    V(64, (102, 2, 'door'), (122, 2, 'door'), (134, 4))
    Hh(108, (58, 2, 'door'))
    Hh(126, (44, 2, 'door'))
    # Piscina
    Hh(120, (72, 4), (90, 2, 'window'))
    V(100, (94, 2), (110, 4), (116, 2, 'window'), (128, 4), (140, 2, 'door'))
    # Hotel
    for x in range(100, 180, 8):
        if x == 140: Hh(94, (142, 4)); continue
        Hh(94, (x + 2, 2, 'door'))
    Hh(94, (180, 2, 'door'))
    for x in range(100, 184, 12):
        Hh(96, (x + 4, 2, 'door'))
    Hh(104, (104, 2, 'door'), (140, 4), (176, 2, 'door'))
    # Atrio, supermercado y oficinas
    V(132, (110, 6), (118, 2, 'window'), (134, 4))
    Hh(124, (140, 4), (170, 2, 'door'))

# =================================================================== OBJETOS
atr = random.Random(1818)

def placa(k, x0, y0, x1, y1, z=.002):
    box(k, x0, y0, z - .002, x1, y1, z)

def rack(x, y0, y1, levels=(1.55, 3.1, 4.65), h=6.0):
    """Estantería de palés: largueros naranjas, bastidores azules y palés con cajas."""
    bays = max(1, round((y1 - y0) / 2.7)); step = (y1 - y0) / bays
    for b in range(bays + 1):
        y = y0 + b * step
        for sx in (-.52, .52):
            box('Rack', x + sx - .045, y - .045, 0, x + sx + .045, y + .045, h)
        for z in (.3, 2.0, 3.8, 5.5):
            box('Rack', x - .52, y - .02, z, x + .52, y + .02, z + .04)
    for z in levels:
        for sx in (-.52, .52):
            box('Larguero', x + sx - .03, y0, z - .14, x + sx + .03, y1, z)
    for b in range(bays):
        yc = y0 + (b + .5) * step
        for lev, z in enumerate((0.0,) + tuple(levels)):
            for half in (-.65, .65):
                if atr.random() < .22: continue
                py = yc + half * step / 2.7
                pallet(x, py, math.pi / 2, z)
                top = z + .144; hh = 0
                nb = atr.choice((2, 4, 4, 6))
                for q in range(nb):
                    bx = x + (-.28 if q % 2 else .28); by = py + (-.25 if (q // 2) % 2 else .25)
                    bh = atr.uniform(.28, .48); bz = top + (q // 4) * .5
                    box(atr.choice(('Carton', 'Carton', 'Fardo')), bx - .26, by - .23, bz, bx + .26, by + .23, bz + bh,
                        rot=atr.uniform(-.06, .06), piv=(bx, by, 0))
    COLL.append([x, (y0 + y1) / 2, h / 2, 1.18, y1 - y0 + .1, h])

def pilar(x, y, h, w=.6, bandas=True):
    tab(x - w / 2, y - w / 2, x + w / 2, y + w / 2, h, 'HormigonPintado', skirt=False)
    if bandas:
        box('Maquina', x - w / 2 - .006, y - w / 2 - .006, 0, x + w / 2 + .006, y + w / 2 + .006, .45)
        box('Blanco', x - w / 2 - .006, y - w / 2 - .006, .45, x + w / 2 + .006, y + w / 2 + .006, .6)

def taquillas(x, y, n, a, alto=1.85):
    """Fila de taquillas metálicas con rejillas y tiradores."""
    f = frame(x, y, 0, a); w = .4
    for i in range(n):
        g = f @ frame((i - (n - 1) / 2) * w, 0)
        part('Taquilla', g, (0, 0, alto / 2 + .1), (w - .012, .48, alto), .006)
        part('Grafito', g, (0, .242, alto / 2 + .1), (w - .035, .006, alto - .04))
        part('Taquilla', g, (0, .246, alto / 2 + .1), (w - .045, .01, alto - .055), .004)
        for v in range(5): part('Grafito', g, (0, .252, alto - .12 - v * .035), (.2, .004, .012))
        part('Acero', g, (.13, .256, alto / 2 + .05), (.02, .02, .11), .006)
        if atr.random() < .12:   # una puerta mal cerrada
            part('Taquilla', g @ frame(-w / 2, .25, 0, -.5), (w / 2, 0, alto / 2 + .1), (w - .05, .012, alto - .06), .004)
    part('Grafito', f, (0, 0, .05), (n * w, .46, .1))
    c = f @ Vector((0, 0, 0)); ww, dd = (n * w, .5) if abs(math.cos(a)) > .5 else (.5, n * w)
    COLL.append([c.x, c.y, (alto + .1) / 2, ww, dd, alto + .1])

def banco(x, y, a, w=2.4):
    f = frame(x, y, 0, a)
    part('Barniz', f, (0, 0, .44), (w, .36, .045), .01)
    for i in (-1, 1): part('Acero', f, (i * (w / 2 - .2), 0, .21), (.05, .3, .42), .01)
    c = f @ Vector((0, 0, 0)); ww, dd = (w, .4) if abs(math.cos(a)) > .5 else (.4, w)
    COLL.append([c.x, c.y, .23, ww, dd, .46])

def pizarra(x, y, a, w=4.0):
    f = frame(x, y, 0, a)
    part('Marco', f, (0, .02, 1.55), (w + .08, .04, 1.28), .006)
    part('Pizarra', f, (0, .045, 1.55), (w, .012, 1.2))
    part('Marco', f, (0, .08, .92), (w, .09, .03), .005)
    for i in range(3): part('Blanco', f, (-w / 3 + i * .3, .1, .945), (.08, .012, .012), .004)

def gondola(x, y0, y1, h=1.75):
    """Estantería de supermercado de doble cara con productos de cuatro colores."""
    part('Gondola', frame(x, (y0 + y1) / 2), (0, 0, h / 2), (.06, y1 - y0, h))
    part('Gondola', frame(x, (y0 + y1) / 2), (0, 0, .08), (1.0, y1 - y0, .16), .01)
    for z in (.45, .85, 1.25, 1.62):
        for s in (-1, 1):
            part('Gondola', frame(x + s * .26, (y0 + y1) / 2), (0, 0, z), (.46, y1 - y0, .025))
            y = y0 + .05
            while y < y1 - .2:
                if atr.random() < .14: y += .4; continue
                k = atr.choice(('Producto1', 'Producto2', 'Producto3', 'Producto4', 'Carton'))
                bw = atr.uniform(.12, .32); bh = atr.uniform(.12, .3); bd = atr.uniform(.16, .36)
                n = atr.randint(1, 4)
                for q in range(n):
                    yy = y + q * (bw + .01)
                    if yy + bw > y1 - .05: break
                    box(k, x + s * (.06 + .02), yy, z + .013, x + s * (.06 + .02 + bd), yy + bw, z + .013 + bh)
                y += n * (bw + .01) + .03
    COLL.append([x, (y0 + y1) / 2, h / 2, 1.02, y1 - y0, h])

def caja_super(x, y):
    mostrador(x, y, 2.4)
    ph('CashRegister_01', x - .5, y - .05, math.pi, z=1.115, coll=False)
    part('Negro', frame(x + .45, y - .05), (0, 0, 1.12), (1.1, .5, .01))

def mampara(x0, y0, x1, y1, h=1.25):
    box('Mampara', x0, y0, 0, x1, y1, h)
    box('Acero', x0 - .005, y0 - .005, h, x1 + .005, y1 + .005, h + .025)
    COLL.append([(x0 + x1) / 2, (y0 + y1) / 2, h / 2, x1 - x0, y1 - y0, h])

def tumbona(x, y, a):
    f = frame(x, y, 0, a)
    part('Blanco', f, (0, 0, .32), (.62, 1.4, .05), .02)
    part('Blanco', f @ frame(0, .7, .32, 0) @ Matrix.Rotation(.9, 4, 'X'), (0, 0, .36), (.62, .05, .72), .02)
    for i in (-1, 1):
        for j in (-1, 1): part('Acero', f, (i * .27, j * .6, .16), (.03, .03, .32), .01)
    c = f @ Vector((0, .2, 0)); ww, dd = (.66, 1.9) if abs(math.cos(a)) > .5 else (1.9, .66)
    COLL.append([c.x, c.y, .35, ww, dd, .7])

def escalerilla(x, y, a):
    f = frame(x, y, 0, a)
    for s in (-.25, .25):
        wire('Acero', f, [(s, .35, 0), (s, .35, .9), (s, .2, 1.25), (s, -.05, 1.25), (s, -.18, .9)], .02, 12)
    for z in (.3, .55, .8): part('Acero', f, (0, .35, z), (.5, .05, .02), .008)

def piscina():
    x0, y0, x1, y1 = 70, 95, 94, 113
    t, h = .3, .92
    for a, b, c, d in ((x0 - t, y0 - t, x1 + t, y0), (x0 - t, y1, x1 + t, y1 + t), (x0 - t, y0, x0, y1), (x1, y0, x1 + t, y1)):
        box('Azulejo', a, b, 0, c, d, h)
        box('Blanco', a - .05, b - .05, h, c + .05, d + .05, h + .05)
    box('Azulejo', x0, y0, 0, x1, y1, .02)
    box('AguaReal', x0, y0, .03, x1, y1, h - .1)
    for x in range(x0 + 2, x1, 4):
        for y in (y0 + .005, y1 - .016):
            box('Cian', x - .15, y, .35, x + .15, y + .011, .45)
    for y in range(y0 + 3, y1, 4):
        box('Cian', x0 + .005, y - .15, .35, x0 + .016, y + .15, .45)
    # calles: cuerdas con flotadores
    for y in range(y0 + 3, y1 - 1, 3):
        for i in range(int((x1 - x0) / .25)):
            xx = x0 + .12 + i * .25
            box('GrifoRojo' if (i // 4) % 2 else 'Blanco', xx - .06, y - .06, h - .14, xx + .06, y + .06, h - .04)
    COLL.append([(x0 + x1) / 2, (y0 + y1) / 2, (h + .05) / 2, x1 - x0 + 2 * t + .1, y1 - y0 + 2 * t + .1, h + .05])
    escalerilla(x0 + 4, y0 - t, math.pi); escalerilla(x1 - 4, y1 + t, 0)
    # silla de socorrista
    f = frame(x1 + 2.2, (y0 + y1) / 2, 0, math.pi / 2)
    for i in (-1, 1):
        for j in (-1, 1): part('Blanco', f, (i * .35, j * .35, .9), (.07, .07, 1.8), .02)
    part('Blanco', f, (0, 0, 1.8), (.8, .8, .06), .02); part('Blanco', f, (0, .35, 2.15), (.8, .06, .7), .02)
    for z in (.4, .8, 1.2): part('Blanco', f, (0, -.36, z), (.7, .04, .04), .01)
    COLL.append([x1 + 2.2, (y0 + y1) / 2, 1.2, .9, .9, 2.4])
    for i, x in enumerate(range(x0 + 1, x1, 3)):
        tumbona(x, y1 + 2.4, math.pi if i % 3 else math.pi + .25)
    for x in (66.5, 67.5): silla(x, 92.0, math.pi / 2)
    plastic_chair(68.4, 93.2, 1.2, tilt=True)
    for x, y in ((x0 + 2, y0 - 1.3), (x1 - 6, y0 - 1.1), (97.6, 99)):
        ph('WetFloorSign_01', x, y, atr.uniform(0, 6.28), coll=False)
    ph('metal_trash_can', 98.8, 90.2, 0)
    reloj(82, 119.89, 3.4, math.pi)

def habitacion(x, y0, y1, i, norte):
    """Habitación de hotel. Algunas se repiten, otras se vacían, una está llena de televisores."""
    cx = x + (6 if norte else 4); dy = y1 - y0
    tipo = ['cama', 'cama', 'vacia', 'vacia', 'cama', 'sillas', 'cama', 'vacia', 'cama', 'cama'][i % 10] if not norte else \
           ['cama', 'teles', 'cama', 'vacia', 'cama', 'cama', 'sillas'][i % 7]
    yb = y0 + (1.15 if norte else 1.1) if norte else y1 - 1.1
    a = 0 if norte else math.pi
    if tipo == 'cama':
        bed(cx + 1.2, yb, a)
        lampara(cx - .5, yb + (-.4 if norte else .4))
        mesa(cx - 1.8, (y0 + y1) / 2 + (.8 if norte else -.6), .9, .5)
        ph('television_02', cx - 1.8, (y0 + y1) / 2 + (.8 if norte else -.6), a + math.pi, z=.76, coll=False)
        silla(cx + 2.8, (y0 + y1) / 2, -math.pi / 2)
    elif tipo == 'teles':
        # una habitación casi llena de televisores apagados, mirando todos a la puerta
        for gx in range(16):
            for gy in range(8):
                xx = x + .9 + gx * .6; yy = y0 + 2.4 + gy * .65
                for z in range(atr.choice((1, 1, 2))):
                    ph('television_02', xx, yy, math.pi + atr.uniform(-.2, .2), z=z * .41, coll=False)
        COLL.append([x + 5.4, y0 + 4.68, .45, 9.7, 5.4, .9])
    elif tipo == 'sillas':
        for q in range(14):
            xx = cx + atr.uniform(-2.5, 2.5); yy = (y0 + y1) / 2 + atr.uniform(-1.6, 1.2)
            plastic_chair(xx, yy, atr.uniform(0, 6.28), tilt=atr.random() < .4)
        for z in range(6): plastic_chair(x + 1.2, y0 + 1.2 if norte else y1 - 1.6, .1, z=z * .045 * 1.0)

def escritorio(x, y, a):
    ph('metal_office_desk', x, y, a, hmax=.8)
    asiento(x + .75 * math.sin(a), y - .75 * math.cos(a), a)

def _objetos():
    # --- Travesía: casi vacía. Cuatro objetos en 184 m.
    silla(58.4, 86.9, math.pi * .9)
    ph('WetFloorSign_01', 121.3, 85.6, .7, coll=False)
    ph('korean_public_payphone_01', 26.0, 87.75, math.pi, z=1.15, s=.01, coll=False)
    ph('metal_trash_can', 152.7, 87.55, 0)
    fuente(.4, 86)
    # --- Almacén
    for x in (5, 11, 17, 23, 29, 35):
        rack(x, 90.5, 101.2); rack(x, 103.2, 113.8)
    for x, y, a in ((8.1, 102.2, .3), (19.6, 102.4, 1.9), (32.4, 89.6, 0)):
        ph('hand_truck', x, y, a)
    ph('industrial_storage_cart', 14, 102.2, math.pi / 2)
    for x, y in ((1.6, 90.4), (2.3, 90.9), (1.5, 91.5), (38.3, 114.6), (37.6, 114.7)):
        ph('Barrel_01', x, y, atr.uniform(0, 6))
    for q in range(4):
        ph('plastic_crate_03', 38.6, 97 + q * .3 if q < 4 else 97 + (q - 4) * .3, math.pi / 2, z=0 if q < 4 else .27, coll=False)
    COLL.append([38.6, 97.45, .27, .3, 1.3, .54])
    for x in (2, 4.2): ph('cardboard_box_01', x, 114.8, atr.uniform(0, 3), z=.18)
    street_lamp(20, 108.3, 0, 3.4)
    # --- Aparcamiento
    for x in range(4, 40, 8):
        for y in (124, 134):
            pilar(x, y, 2.9)
    for x in range(0, 41, 3):
        if x in (0, 39): continue
        placa('Linea', x - .06, 117.4, x + .06, 122.4); placa('Linea', x - .06, 137.6, x + .06, 142.6)
    placa('Linea', 0, 129.9, 40, 130.1)
    autos = [(4.5, 120.0, 0), (10.5, 140.0, 0), (13.5, 120.0, .04), (22.5, 140.1, -.03), (28.5, 119.9, 0), (34.5, 140.0, .05),
             (37.5, 120.2, 0)]
    for x, y, a in autos:
        ph('covered_car', x, y, a, z=.3)
    for x, y in ((16.4, 129.4), (16.9, 128.9), (25.5, 131.1)):
        ph('old_tyre', x, y, atr.uniform(0, 3), z=.3)
    ph('concrete_road_barrier', 20, 133.0, 0)
    ph('metal_trash_can', 39.3, 125.3, 0)
    # --- Taquillas y vestuario
    for y in (90.9, 94.9):
        taquillas(47.5, y, 12, 0); taquillas(57.5, y, 12, math.pi)
    banco(47.5, 92.9, 0, 3.6); banco(57.5, 92.9, 0, 3.6); banco(52.5, 96.8, 0, 3.6)
    for x in (41.2, 42.6, 44.0, 45.4, 46.8):
        box('Azulejo', x - .03, 106.2, 0, x + .03, 107.98, 2.1)
        COLL.append([x, 107.09, 1.05, .06, 1.78, 2.1])
        cyl('Acero', x + .7, 107.8, 1.9, 2.2, .02, 8)
        part('Acero', frame(x + .7, 107.7), (0, 0, 2.0), (.12, .12, .03), .01)
    banco(55, 102.5, math.pi / 2, 3.0); banco(59, 102.5, math.pi / 2, 3.0)
    for x, y in ((48.5, 101.6), (61.2, 106.3)):
        ph('WetFloorSign_01', x, y, atr.uniform(0, 6), coll=False)
    reloj(52, 97.89, 2.2, math.pi)
    # --- Aulas
    for i in range(5):
        for j in range(4):
            x = 44.5 + i * 3.4; y = 112.5 + j * 2.4
            ph('SchoolDesk_01', x, y, math.pi)
            if (i, j) not in ((1, 2), (4, 0)): ph('SchoolChair_01', x, y - .62, math.pi, coll=False)
    mesa(52, 122.7, 1.8, .8); asiento(52, 123.6, math.pi)
    pizarra(52, 125.87, math.pi)
    ph('wall_clock', 60, 125.9, 0, z=2.3, coll=False)
    for i in range(4):
        for j in range(4):
            x = 44.8 + i * 4.3; y = 129.5 + j * 3.2
            mesa(x, y, 1.6, .62)
            for s in (-.4, .4):
                if atr.random() < .8: silla(x + s, y - .62, math.pi)
                else: plastic_chair(x + s, y, math.pi, z=.76, tilt=False)
    pizarra(52, 143.87, math.pi)
    for q in range(5): plastic_chair(62.8, 128.2, 0, z=q * .045)
    # --- Piscina
    piscina()
    # --- Comedor
    for i in range(4):
        for j in range(3):
            cafe(69 + i * 6.2, 124.5 + j * 5, 4 if (i + j) % 3 else 2, (i * j) % 4 == 1)
    mostrador(90.5, 142.9, 6)
    ph('CashRegister_01', 89.5, 142.85, 0, z=1.115, coll=False)
    ph('CoffeeCart_01', 96.5, 133.5, -math.pi / 2)
    for x in (93.4, 94.5):
        q = vending(x, 120.19, 0); POINTS.append((q.x, q.y + .245, 1.31, 7, (1, .85, .67)))
    reloj(78, 143.89, 2.4, math.pi)
    cartelera(70, 143.895, 1.5, math.pi)
    # --- Hotel
    for i, x in enumerate(range(100, 180, 8)):
        if x != 140: habitacion(x, 88, 94, i, False)
    for i, x in enumerate(range(100, 184, 12)):
        habitacion(x, 96, 104, i, True)
    mostrador(144, 90.2, 4.4)
    ph('wall_clock', 144, 88.12, math.pi, z=2.1, coll=False)
    ph('potted_plant_02', 147.3, 93.2, 0)
    ph('industrial_storage_cart', 134, 95.0, 0, s=.7)
    ph('WetFloorSign_01', 166.2, 94.6, 1, coll=False)
    for z in range(7): plastic_chair(182, 90.5, .2, z=z * .045)
    # --- Atrio
    for x, y in ((104, 108), (128, 108), (104, 140), (128, 140)):
        ph('potted_plant_01' if x < 110 else 'potted_plant_02', x, y, atr.uniform(0, 6))
    for x in (109, 116, 123):
        ph('painted_wooden_bench', x, 116, 0); ph('painted_wooden_bench', x, 132, math.pi)
    for x, y, a in ((113, 124, .5), (119, 124, -.6), (116, 121.2, math.pi)):
        ph('mid_century_lounge_chair', x, y, a)
    for x, y, a in ((108, 125, 1.2), (124, 123.5, -1.3)):
        ph('modern_arm_chair_01', x, y, a)
    sala(116, 137.5)
    mostrador(116, 110.6, 4.0)
    mannequin(116, 126.2, math.pi * .85)
    ph('korean_public_payphone_01', 100.25, 120.5, -math.pi / 2, z=1.15, s=.01, coll=False)
    fuente(100.4, 136)
    ph('metal_trash_can', 101, 106, 0); ph('metal_trash_can', 131, 141.5, 0)
    # --- Supermercado
    for x in range(136, 182, 4):
        gondola(x, 107, 119)
    for x in (139, 146, 153, 160):
        caja_super(x, 121.6)
    for x in (167, 170, 173):
        ph('steel_frame_shelves_02', x, 104.3, 0)
    for x, y in ((165.5, 122.3), (176.2, 106.1)):
        ph('WetFloorSign_01', x, y, atr.uniform(0, 6), coll=False)
    for q in range(3): ph('plastic_crate_03', 182.6, 108 + q * .6, math.pi / 2, coll=False)
    COLL.append([182.6, 108.75, .14, .3, 1.8, .28])
    ph('hand_truck', 181.5, 122.6, 2.2)
    # --- Oficinas: islas de cuatro mesas con mamparas
    for gx in range(5):
        for gy in range(3):
            x = 138 + gx * 9.4; y = 129 + gy * 5.6
            if (gx, gy) == (2, 1):   # un hueco donde falta una isla
                continue
            mampara(x - 2.05, y - .03, x + 2.05, y + .03)
            mampara(x - .03, y - 1.6, x + .03, y + 1.6)
            for sx, sy, a in ((-1, -1, 0), (1, -1, 0), (-1, 1, math.pi), (1, 1, math.pi)):
                if atr.random() < .15: continue
                escritorio(x + sx * 1.08, y + sy * .58, a)
    for x in (134.5, 136.0):
        ph('wooden_bookshelf_worn', x, 143.65, math.pi)
    ph('drawer_cabinet', 182.9, 128, math.pi / 2)
    ph('potted_plant_02', 183, 142.8, 0)
    ph('wall_clock', 158, 143.9, math.pi, z=2.2, coll=False)
    fuente(132.4, 140.5)
