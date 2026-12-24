"""Tres vacíos en el mar amarillo. Coordenadas de Blender, en metros."""
import numpy as np

SALAS = [
    ('Cajas',59,74,87,110,6.6,5,7,{(0,0),(4,6),(0,6),(4,0)}),
    ('Silla',120,95,144,137,8.1,5,7,set()),
    ('Galeria',148,105,212,121,7.2,16,2,{(11,1)}),
]
VISTAS = {
    'Cajas': ((61,76,1.61),(78,103,3.8)),
    'Silla': ((122,97,1.61),(137,132,5.1)),
    'Galeria': ((150,108,1.61),(193,115,5.6)),
    'Umbral': ((142,134,1.61),(128,99,4.7)),
    'Fondo': ((210,119,1.61),(179,109,3.8)),
}

def abrir(V,D,plano,elevadas):
    for nombre,a,b,c,d,h,nx,ny,huecos in SALAS:
        X,Y=np.meshgrid(np.arange(a+.05,c,.1),np.arange(b+.05,d,.1))
        z=V.en(X,Y,np.full_like(X,1.6))
        assert all(V.zonas[int(k)-1]['n'].startswith('Mar') for k in np.unique(z) if k), nombre
        print('SALA',nombre,'superficie', (c-a)*(d-b),'antes',round(np.count_nonzero(z)*.01,1),flush=True)
        V.aire(nombre+'Vacio',a,b,0,c,d,h)
        elevadas.add(V.id[nombre+'Vacio']-1)
        if nombre=='Silla':
            for x,y in [(124.8,107),(139.2,119)]:
                V.solido(x-.42,y-.42,0,x+.42,y+.42,h)
        paneles=[l for l in D['lamparas'] if a-.68<l['x']<c+.68 and b-.68<l['y']<d+.68]
        puntos=[(a+(i+.5)*(c-a)/nx,b+(j+.5)*(d-b)/ny)
                for j in range(ny) for i in range(nx) if (i,j) not in huecos]
        assert len(paneles)==len(puntos),(nombre,len(paneles),len(puntos))
        # Los tubos dañados conservan su caída, junto al perímetro.
        for l in sorted(paneles,key=lambda q:q['estado']!='rota'):
            opciones=[p for p in puntos if p[0]==min(t[0] for t in puntos)] if l['estado']=='rota' else puntos
            x,y=min(opciones,key=lambda p:(p[0]-l['x'])**2+(p[1]-l['y'])**2)
            puntos.remove((x,y))
            l.update(x=x,y=y,z=h)
    V.construir()
    for nombre,a,b,c,d,h,*_ in SALAS:
        for l in D['lamparas']:
            if a<l['x']<c and b<l['y']<d:
                assert plano.cabe_panel(l['x'],l['y'],h,.64,.64),l
        import mapa
        mapa.DESTINOS['Vacio_'+nombre]=((a+c)/2,(b+d)/2,0)
    for k,(ojo,mira) in VISTAS.items():
        D['vistas'][k]=dict(ojo=ojo,mira=mira)
