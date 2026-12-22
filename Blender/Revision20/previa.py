# Plano y alcance sin Blender: python -I no sirve (importa módulos vecinos); uso: python previa.py salida.png [layout.json]
import sys,json,numpy as np; from PIL import Image
import mapa; V=mapa.V.construir(); print('rejilla',V.g.shape)
col=json.load(open(sys.argv[2]))['colliders'] if len(sys.argv)>2 else []
prev,ruta=V.alcance(mapa.SPAWN,col)
for n,p in mapa.DESTINOS.items():
    r=ruta(p); print(n,'NO SE LLEGA' if r is None else round(len(r)*.2),end=' · ')
print()
for n in ('Bajo','Fondo','Piscina','Patio','Altos'):
    _,r2=V.alcance(mapa.DESTINOS[n],col); print('vuelta desde',n,bool(r2(mapa.SPAWN)),end=' · ')
n=V.g.shape; im=np.zeros((len(V.x),len(V.y),3),np.uint8)
for z,c in ((-2,(60,50,90)),(1.3,(110,105,70))): im[V.en(V.x[:,None],V.y[None,:],np.full((1,1),z))>0]=c
for i,j,k in prev:
    h=V.z[k]; im[i,j]=(90,80,170) if h<-.7 else (220,120,60) if h>2 else (215,205,110)
for cx,cy,cz,w,d,h in col: im[(abs(V.x-cx)<w/2+.05)[:,None]&(abs(V.y-cy)<d/2+.05)[None,:]]=(200,60,40)
Image.fromarray(im.transpose(1,0,2)[::-1]).resize((len(V.x)*3,len(V.y)*3),0).save(sys.argv[1]); print()
