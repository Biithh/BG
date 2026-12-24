"""Propuesta de techos altos. No alterar la planta, mobiliario ni cotas transitables."""
import re

def elevar(V, plano, mapa, D):
    def altura(i,j):
        return 5.4 if (i//2 + 2*(j//2)) % 4 == 2 else 4.2
    zonas = {}
    for i, zona in enumerate(V.zonas):
        m = re.fullmatch(r'Mar(\d+)_(\d+)', zona['n'])
        if m:
            zonas[i+1] = altura(*map(int,m.groups()))
        elif zona['n'].startswith('Entrada@'):
            zonas[i+1] = 3.9
    assert len(zonas)==111, len(zonas)
    mar = True
    entrada = False
    for i,(z,b,mat) in enumerate(V.ops):
        if z:
            nombre = V.zonas[z-1]['n']
            if not nombre.startswith('Mar'):
                mar = False
            entrada = nombre.startswith('Entrada@')
        x,y,p,X,Y,q = b
        if mar and q == 2.7:
            if z:
                q = zonas[z]
            else:
                q = 5.4
                if p == 2.25:
                    p = altura(int((x+X)//40),int((y+Y)//40)) - .48
        elif entrada and q == 2.8:
            q = 3.9
            if p==2.38:
                p=3.48
        V.ops[i] = (z,(x,y,p,X,Y,q),mat)
    plano.ALTO=5.4
    plano.abrir_base(V)
    cuenta = {}
    for l in D['lamparas']:
        x,y,z = l['x'],l['y'],l['z']
        zona = int(V.en(x,y,z-.16))
        if zona in zonas and z in (2.7,2.8):
            h = zonas[zona]
            a,b = (.64,.64) if not l['estrecha'] else ((.64,.32) if l['sala']==1 else (.32,.64))
            if not plano.cabe_panel(x,y,h,a,b):
                # Una placa puede cruzar el salto de altura. Buscar sitio en el mismo techo.
                posibles = sorted((i*i+j*j,i*.25,j*.25) for i in range(-9,10) for j in range(-9,10))
                for _,dx,dy in posibles:
                    if not plano.cabe_panel(x+dx,y+dy,h,a,b):
                        continue
                    if any(otra is not l and abs(otra['x']-x-dx)<1.32 and abs(otra['y']-y-dy)<1.32 for otra in D['lamparas']):
                        continue
                    l['x'],l['y']=x+dx,y+dy
                    break
                else:
                    raise ValueError(('Panel sin sitio',x,y,h))
            l['z']=h
            cuenta[h]=cuenta.get(h,0)+1
    print('ALTURAS',cuenta,flush=True)
    for k,(ojo,mira) in mapa.VISTAS.items():
        if k.startswith('Mar'):
            D['vistas'][k]=dict(ojo=ojo,mira=(*mira[:2],1.85))
    return {i-1 for i in zonas}
