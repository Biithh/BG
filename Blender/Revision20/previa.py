# Plano, alcance y medidas de orientación sin Blender: python -B previa.py salida.png [layout.json]
import sys,json,numpy as np; from PIL import Image
from scipy import ndimage; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra,connected_components
import mapa; V=mapa.V.construir(); print('rejilla',V.g.shape,'zonas',len(V.zonas),'luces',len(mapa.LUCES),sum(L['on'] for L in mapa.LUCES))
col=json.load(open(sys.argv[2]))['colliders'] if len(sys.argv)>2 and sys.argv[2].endswith('json') else []
prev,ruta=V.alcance(mapa.SPAWN,col); N=V.nodos
MARES=np.array([False]+[z['n'].startswith('Nave') for z in V.zonas])
print('NO SE LLEGA:',[n for n,p in mapa.DESTINOS.items() if ruta(p) is None])
print('metros desde el inicio:',{n:round(len(ruta(p))*.2) for n,p in mapa.DESTINOS.items() if ruta(p)})
# de todo lo alcanzable se puede volver: una sola componente fuerte, salvo sitios desde los que solo se cae
q=np.flatnonzero(V.vec>=0); o,d=q%len(N),V.vec.ravel()[q]; G=coo_matrix((np.full(len(o),.2),(o,d)),shape=(len(N),)*2).tocsr()
_,c=connected_components(G,connection='strong'); k=lambda p:int(np.argmin(np.abs(N@[1,1,0]*0+np.hypot(V.x[N[:,0]]-p[0],V.y[N[:,1]]-p[1])+3*np.abs(V.z[N[:,2]]-.05-p[2]))))
base=c[k(mapa.SPAWN)]; vis=np.zeros(len(N),bool); ii=set(map(tuple,prev)); 
print('sin vuelta:',[n for n,p in mapa.DESTINOS.items() if c[k(p)]!=base])
im=np.zeros((len(V.x),len(V.y),3),np.uint8); im[V.en(V.x[:,None],V.y[None,:],np.full((1,1),1.3))>0]=(110,60,60)
for lo,hi,co in ((-9,-.7,(90,80,170)),(-.7,2,(215,205,110)),(2,99,(220,120,60))):
    h=V.z[prev[:,2]]; m=(h>=lo)&(h<hi); im[prev[m,0],prev[m,1]]=co
# cuánto se ve: rayos horizontales a la altura de los ojos desde puntos del mar
air=V.en(V.x[:,None],V.y[None,:],np.full((1,1),1.6))>0; P=prev[(V.z[prev[:,2]]<.2)&(V.z[prev[:,2]]>-.1)]
Z=V.en(V.x[P[:,0]],V.y[P[:,1]],np.full(len(P),1.0)); mar=(MARES if MARES.any() else np.array([False]+[z['pared']=='Papel' for z in V.zonas]))[Z]; P=P[mar]
P=P[np.random.default_rng(1).choice(len(P),3000,False)]; A=np.linspace(0,2*np.pi,90,endpoint=False); L=np.zeros((len(P),90)); viv=np.ones_like(L,bool)
for r in np.arange(.2,70,.2):
    X=np.clip((P[:,:1]+np.cos(A)*r/.2).astype(int),0,air.shape[0]-1); Y=np.clip((P[:,1:2]+np.sin(A)*r/.2).astype(int),0,air.shape[1]-1); viv&=air[X,Y]; L[viv]=r
f=L.max(1); print('mar alcanzable m2',round(mar.sum()*.04),'vista máxima por punto: mediana %.1f · p90 %.1f · peor %.1f m; de media se ven %.1f m'%(np.median(f),np.percentile(f,90),f.max(),L.mean()))
print('largas',sorted({(int(V.x[P[i,0]]//4*4),int(V.y[P[i,1]]//4*4),int(np.degrees(A[L[i].argmax()])//8*8),round(float(f[i]))) for i in np.argsort(-f)[:60]},key=lambda t:-t[3])[:45])
print('peores vistas',[(round(float(V.x[P[i,0]])),round(float(V.y[P[i,1]])),round(float(f[i]))) for i in np.argsort(-f)[:400:40]])
# autopistas: qué parte de los trayectos entre sitios pasa por el mismo punto
D=[k(p) for p in mapa.DESTINOS.values()]; dist,pre=dijkstra(G,indices=D,return_predecessors=True); uso=np.zeros(im.shape[:2]); pares=0; rod=[]
for a in range(len(D)):
    for b in range(len(D)):
        pa,pb=V.x[N[[D[a],D[b]],0]],V.y[N[[D[a],D[b]],1]]; rec=np.hypot(pa[0]-pa[1],pb[0]-pb[1])
        if a==b or rec<30 or not np.isfinite(dist[a,D[b]]): continue
        n=D[b]; S=[]
        while n!=D[a]: S.append(n); n=pre[a,n]
        u=np.unique(N[S,0]//10*1000+N[S,1]//10); uso[u//1000,u%1000]+=1; pares+=1; rod.append(dist[a,D[b]]/rec)
print('rodeo medio %.2f'%np.mean(rod),'· celdas de 2 m más transitadas:',[(int(i%1000 if 0 else i//im.shape[1])*2,int(i%im.shape[1])*2,round(uso.ravel()[i]/pares*100)) for i in np.argsort(-uso.ravel())[:200:20]])
u=np.kron(uso[:im.shape[0]//10+1,:im.shape[1]//10+1]/pares,np.ones((10,10)))[:im.shape[0],:im.shape[1]]
im=np.where((u>.12)[...,None]&(im.sum(2)>0)[...,None],(im*.5+np.array((255,0,0))*.5).astype(np.uint8),im)
for n,p in mapa.DESTINOS.items(): i,j=int((p[0]-V.x[0])/.2),int((p[1]-V.y[0])/.2); im[i-3:i+4,j-3:j+4]=(0,255,255)
Image.fromarray(im.transpose(1,0,2)[::-1]).resize((len(V.x)*2,len(V.y)*2),0).save(sys.argv[1])
