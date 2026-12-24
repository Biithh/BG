"""Habitaciones a las que sólo se llega a pie desde las nuevas salas."""
import mapa
COTA=5.44
RECORTE=(45.0,76,59,87)
CAMARAS={
    'Vestibulo':((56.1,86.2,1.61),(51.4,81,2.1)),
    'Giro':((51.55,78.4,4.33),(44,78.4,6.65)),
    'Cuarto':((44.8,78.45,7.05),(37,83,6.65)),
    'Subida':((131.5,112.5,1.61),(139.2,99,4.7)),
    'Tramo':((139.2,109,1.61),(139.2,98,5.75)),
    'Mirador':((131,88,7.05),(134.3,96,6.6)),
    'Ventana':((134,94.1,7.05),(133,114,1.5)),
}

def construir(V,D,elevadas):
    def aire(n,*args):
        V.aire(n,*args)
        elevadas.add(V.id[n]-1)
    def foco(x,y,z,estado='encendida'):
        D['lamparas'].append(dict(x=x,y=y,z=z,estado=estado,estrecha=False,giro=0,sala=0,suelo=0))
    # Vestíbulo con caja de escalera cerrada y salida perpendicular al acceso.
    aire('Vestibulo',45,76,0,59,87,4.2)
    V.solido(45,76.94,0,53,79.86,8.65)
    V.solido(50.24,79.86,0,53,84.68,6.05)
    # Dos tiros de 16 peldaños de 17 x 33 cm, anchura útil 2.24 m.
    for i in range(16):
        h=round((i+1)*.17,2)
        y=round(84.68-i*.33,2)
        aire('GiroBajo',50.5,round(y-.33,2),h,52.74,y,5.95)
        x=round(50.5-i*.33,2)
        aire('GiroAlto',round(x-.33,2),77.16,round(h+2.72,2),x,79.4,8.55)
    aire('Descanso',50.5,77.16,2.72,52.74,79.4,6.15)
    aire('CuartoAlto',34,76,5.44,45.22,87,8.55)
    # Encuentro con la planta baja: dintel y dos aletas cortas.
    V.solido(58.7,76,0,59,78,4.2)
    V.solido(58.7,83.5,0,59,87,4.2)
    V.solido(58.7,78,2.65,59,83.5,4.2)
    for l in D['lamparas']:
        if 45<l['x']<59 and 76<l['y']<87:
            if l['y']<80 and l['x']<53.7:
                l.update(x=47.4,y=78.3,z=8.55) if l['x']<50 else l.update(x=51.6,y=78.3,z=6.15)
            if 49<l['x']<54 and l['y']>84:
                l.update(x=53.6,y=85.9)
    foco(51.6,82,5.95)
    foco(55.8,78.4,4.2)
    foco(37.1,80.1,8.55)
    foco(42.4,84.3,8.55,'parcial')
    # Escalera abierta sobre el lateral de la sala de la silla.
    # El peto sigue la pendiente y protege ambos bordes del descansillo.
    def escalon(a,b,h):
        V.solido(137.78,a,0,140.62,b,h)
        for x in (137.78,140.44):
            V.solido(x,a,h,round(x+.18,2),b,round(h+1.05,2))
    for k in range(16):
        escalon(round(106.6-(k+1)*.3,2),round(106.6-k*.3,2),round(.17*(k+1),2))
        escalon(round(99.8-(k+1)*.3,2),round(99.8-k*.3,2),round(2.72+.17*(k+1),2))
    escalon(99.8,101.8,2.72)
    aire('Observatorio',129,84,5.44,144,94.72,8.65)
    aire('PasoMirador',137.96,94.72,5.44,140.44,95,7.95)
    # Paños y machones en la ventana interior, antepecho de 1.05 m.
    for a,b in [(129.8,132.05),(132.23,134.48),(134.66,136.91)]:
        aire('Huecos',a,94.72,6.49,b,95,7.94)
    for x,y in [(132,87),(140.4,90.8),(133,92.4)]:
        foco(x,y,8.65)
    V.construir()
    mapa.DESTINOS.update(CuartoAlto=(39,82,5.44),Observatorio=(134,93.6,5.44))
    for k,(ojo,mira) in CAMARAS.items():
        D['vistas'][k]=dict(ojo=ojo,mira=mira)
