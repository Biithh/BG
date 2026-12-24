"""Mapa de luz ambiental por estancia. R planta, G piso alto, B sótano, A reserva."""
from pathlib import Path
import json
import numpy as np
import plano, mapa, alturas, vacios, habitaciones

def construir():
    d=json.loads((Path(__file__).parent/'plano.json').read_text(encoding='utf-8'))
    v=mapa.V
    e=alturas.elevar(v,plano,mapa,d)
    vacios.abrir(v,d,plano,e)
    habitaciones.construir(v,d,e)
    return v,d

def ventana(a,r,op):
    for eje in (0,1):
        a=op.reduce([np.roll(a,k,eje) for k in range(-r,r+1)])
    return a

def zonas(v,d):
    # Una muestra cada 25 cm. El ancho libre se calcula sin atravesar tabiques.
    x,y=np.meshgrid((np.arange(880)+.5)/4,(np.arange(800)+.5)/4)
    ids=v.en(x,y,np.full_like(x,1.58))
    libre=ids!=0
    niveles=np.full(len(v.zonas)+1,.072,np.float32)
    mar=np.zeros(len(niveles),bool)
    for k,z in enumerate(v.zonas,1):
        n=z['n'].split('@')[0]
        if n.startswith('Mar'):
            mar[k]=True
        elif n in ('CajasVacio','SillaVacio','GaleriaVacio','CuartoAlto','Observatorio','Hondo','Columnata','Columnas','Piscina','Lamparas','Isla','Terrazas','Banos','Aseo','Pozo'):
            niveles[k]=.8
        elif n in ('Masas','Medias','Pozos','Menguante','Norte','Rellano','Casa','Patio','Fachada'):
            niveles[k]=.55
        elif n in ('Entrada','Vestibulo'):
            niveles[k]=.22
        elif n in ('GiroBajo','GiroAlto','Descanso','Subida','Bajada','Altos'):
            niveles[k]=.18
    base=niveles[ids]
    # En la red sin nombres, reconocer ensanchamientos y salas amuebladas.
    abiertos=ventana(ventana(libre,14,np.minimum),13,np.maximum)
    base[mar[ids]&abiertos]=.60
    for o in d['objetos']:
        if o['tipo'] not in ('sillas','sofas','cama','tele','estanterias'):continue
        region=((x-o['x'])**2+(y-o['y'])**2)<5.4**2
        base[mar[ids]&region]=.76
    for k,z in enumerate(v.zonas,1):
        n=z['n'].split('@')[0]
        if n in ('Angosto','Casa','Canal','Norte','Menguante','Banos'):
            for a,b,_,c,f,_ in z['cajas']:
                # Una habitación, aunque sea pequeña, conserva su iluminación.
                dentro=(ids==k)&(x>=a)&(x<c)&(y>=b)&(y<f)
                base[dentro]=.8 if min(c-a,f-b)>1.65 else .055
    # El descansillo y el tramo oculto deben seguir siendo transitables.
    base[(x>=50.25)&(x<=53)&(y>=77)&(y<=84.7)]=.18
    # Difusión restringida al aire. Las jambas bloquean el paso de luz.
    pares=[(i,s) for i in (0,1) for s in (-1,1)]
    vecinos=[np.roll(libre,s,i)&libre for i,s in pares]
    for _ in range(24):
        base=base+sum((np.roll(base,s,i)-base)*b for (i,s),b in zip(pares,vecinos))*.19
    # Dar continuidad a paredes y pilares sin perder el gradiente de las puertas.
    for _ in range(5):
        bordes=sum(np.roll(libre.astype(np.float32),s,i) for i,s in pares)
        valor=sum(np.roll(base*libre,s,i) for i,s in pares)
        base=np.where(libre,base,valor/np.maximum(bordes,1))
        libre|=bordes>0
    base[(x>=45.2)&(x<=53)&(y>=76.9)&(y<79.9)]=.18
    base[(x>=50.25)&(x<=53)&(y>=77)&(y<=84.7)]=.18
    # La escalera abierta ocupa la planta bajo el techo continuo de la sala.
    base[(x>=137)&(x<=141.25)&(y>=95)&(y<=107)]=.8
    alto=base.copy()
    alto[(x>=33.85)&(x<45.3)&(y>=75.85)&(y<87.15)]=.8
    alto[(x>=45.3)&(x<=53)&(y>=76.9)&(y<79.9)]=.18
    alto[(x>=120)&(x<=144)&(y>=95)&(y<=137)]=.8
    alto[(x>=128.85)&(x<=144.15)&(y>=83.85)&(y<95.15)]=.8
    bajo=base.copy()
    bajo[(x>186)&(x<215)&(y>36)&(y<70)]=.095
    return np.rint(np.stack([base,alto,bajo,np.ones_like(base)],axis=2)*255).astype('uint8')

if __name__=='__main__':
    v,d=construir()
    t=zonas(v,d)
    t.tofile(Path(__file__).resolve().parents[2]/'Assets/Resources/Ambiente22.bytes')
    for k,q in d['vistas'].items():
        x,y,z=q['ojo']
        print(k,round(t[int(y*4),int(x*4),int(z>5)]/255,2))
