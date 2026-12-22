# Cada boca tiene que unir el sitio con el mar a pocos metros: python -B bocas.py [layout.json]
import sys,json,numpy as np,mapa
from scipy.ndimage import label
V=mapa.V.construir(); col=json.load(open(sys.argv[1]))['colliders'] if len(sys.argv)>1 else []
prev,ruta=V.alcance(mapa.SPAWN,col); N=V.nodos
bien=0
for b in mapa.BOCAS:
    n=b[6] or mapa.region(b[0],b[1],b[3],b[4]); (x0,y0),(x1,y1)=mapa.lugar(b[0],b[1],reg=n),mapa.lugar(b[3],b[4],reg=n)
    m=(V.x[prev[:,0]]>x0-2.5)&(V.x[prev[:,0]]<x1+2.5)&(V.y[prev[:,1]]>y0-2.5)&(V.y[prev[:,1]]<y1+2.5)&(np.abs(V.z[prev[:,2]]-.05)<.4)
    P=prev[m]; g=np.zeros((len(V.x),len(V.y)),bool); g[P[:,0],P[:,1]]=1
    i0,i1=P[:,0].min(),P[:,0].max()+1; j0,j1=P[:,1].min(),P[:,1].max()+1
    lab,_=label(g[i0:i1,j0:j1]); X,Y=np.meshgrid(V.x[i0:i1],V.y[j0:j1],indexing='ij')
    zz=np.array(['']+[z['n'] for z in V.zonas])[V.en(X,Y,np.full(X.shape,1.0))]
    boca=set(lab[(X>x0)&(X<x1)&(Y>y0)&(Y<y1)&(lab>0)]); mar=set(lab[np.char.startswith(zz,'Nave')&(lab>0)]); sit=set(lab[np.char.endswith(zz,'@'+n)&~np.char.startswith(zz,'Boca')&(lab>0)])
    if boca&mar&sit: bien+=1
    else: print('CERRADA',n,(x0,y0,x1,y1),'mar',bool(boca&mar),'sitio',bool(boca&sit))
print('bocas abiertas',bien,'/',len(mapa.BOCAS))
