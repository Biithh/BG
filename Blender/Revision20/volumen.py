# Volumen del nivel: se parte de un bloque macizo y se excava. Las paredes son lo que queda.
# Así no hay solapes, ni papel de una sala asomando en otra, ni caras duplicadas. Solo NumPy.
import numpy as np

class Volumen:
    def __init__(s): s.ops=[]; s.zonas=[]; s.id={}
    def zona(s,n,pared='Papel',suelo='Moqueta',techo='Techo',rodapie=True):
        s.id[n]=len(s.zonas)+1; s.zonas.append(dict(n=n,pared=pared,suelo=suelo,techo=techo,rodapie=rodapie,cajas=[]))
    def aire(s,n,x0,y0,z0,x1,y1,z1,paso=False):
        assert x1>x0 and y1>y0 and z1>z0,(n,x0,y0,z0,x1,y1,z1)
        if n not in s.id: s.zona(n)
        s.ops.append((s.id[n],(x0,y0,z0,x1,y1,z1),None))
        if not paso: s.zonas[s.id[n]-1]['cajas'].append((x0,y0,z0,x1,y1,z1))
    def solido(s,x0,y0,z0,x1,y1,z1,mat=None):
        assert x1>x0 and y1>y0 and z1>z0,(x0,y0,z0,x1,y1,z1)
        s.ops.append((0,(x0,y0,z0,x1,y1,z1),mat))
    def construir(s):
        s.ejes=[np.array(sorted({round(v,4) for _,b,_ in s.ops for v in (b[i],b[i+3])})) for i in range(3)]
        s.ejes=[np.concatenate([[a[0]-1],a,[a[-1]+1]]) for a in s.ejes]
        s.mats=sorted({m for *_,m in s.ops if m})
        g=np.zeros([len(a)-1 for a in s.ejes],np.uint8); t=np.zeros_like(g)
        for z,b,m in s.ops:
            sl=tuple(slice(np.searchsorted(s.ejes[i],round(b[i],4)),np.searchsorted(s.ejes[i],round(b[i+3],4))) for i in range(3))
            g[sl]=z; t[sl]=s.mats.index(m)+1 if m else 0
        s.g=g; s.t=t; return s
    def en(s,x,y,z):
        i=[np.clip(np.searchsorted(s.ejes[k],v,side='right')-1,0,s.g.shape[k]-1) for k,v in enumerate((x,y,z))]
        return s.g[i[0],i[1],i[2]]
    def caras(s):
        """Rectángulos (zona, material, eje, signo, cota, u0, v0, u1, v1, anillo) entre aire y macizo."""
        g=s.g; t=s.t.astype(np.int64); E=s.ejes; nm=len(s.mats)+1; out=[]
        for ax in range(3):
            u,v=(ax+1)%3,(ax+2)%3; G=np.transpose(g,(ax,u,v)); Tt=np.transpose(t,(ax,u,v))
            for p in range(1,G.shape[0]):
                a,b=G[p-1].astype(np.int64),G[p].astype(np.int64)
                for sg,mk in ((1,np.where((a==0)&(b>0),b*nm+Tt[p-1],0)),(-1,np.where((b==0)&(a>0),a*nm+Tt[p],0))):
                    if not mk.any(): continue
                    rects=[]
                    for i,j in zip(*np.nonzero(mk)):
                        k=mk[i,j]
                        if not k: continue
                        je=j+1; ie=i+1
                        while je<mk.shape[1] and mk[i,je]==k: je+=1
                        while ie<mk.shape[0] and np.all(mk[ie,j:je]==k): ie+=1
                        mk[i:ie,j:je]=0; rects.append((int(k),i,j,ie,je))
                    esq={}
                    for k,i,j,ie,je in rects: esq.setdefault(k,set()).update(((i,j),(ie,j),(ie,je),(i,je)))
                    for k,i,j,ie,je in rects:
                        P=esq[k]
                        r=sorted(q for q in P if q[1]==j and i<=q[0]<ie)+sorted(q for q in P if q[0]==ie and j<=q[1]<je)
                        r+=sorted((q for q in P if q[1]==je and i<q[0]<=ie),reverse=True)+sorted((q for q in P if q[0]==i and j<q[1]<=je),reverse=True)
                        z=s.zonas[k//nm-1]; m=s.mats[k%nm-1] if k%nm else (z['pared'] if ax!=2 else z['suelo'] if sg>0 else z['techo'])
                        out.append((k//nm-1,m,ax,sg,float(E[ax][p]),[(float(E[u][q]),float(E[v][w])) for q,w in r]))
        return out
    def molduras(s,z0,z1,fondo,zonas):
        """Listones pegados a la pared a una altura del suelo (rodapié o friso)."""
        X,Y,Z=s.ejes; g=s.g; out=[]; ok=np.array([False]+[z['n'] in zonas for z in s.zonas])
        for k in range(1,len(Z)-1):
            piso=ok[g[:,:,k]]&(g[:,:,k-1]==0)
            if not piso.any(): continue
            kk=[np.searchsorted(Z,Z[k]+h,side='right')-1 for h in (z0+.001,max(z1,.35))]
            muro=(g[:,:,kk[0]]==0)&(g[:,:,kk[1]]==0); aire=(g[:,:,kk[1]]>0)
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                m=piso&aire&np.roll(muro,(-dx,-dy),(0,1))
                M=m if dx else m.T
                for c in range(M.shape[0]):
                    f=np.flatnonzero(np.diff(np.concatenate([[0],M[c].astype(int),[0]])))
                    L=Y if dx else X; A=X if dx else Y; p=float(A[c+1] if dx+dy>0 else A[c])
                    for a,b in zip(f[::2],f[1::2]):
                        l0,l1=float(L[a]),float(L[b])
                        if l1-l0<.34: continue
                        q0,q1=(p-fondo,p) if dx+dy>0 else (p,p+fondo)
                        B=(q0,l0-fondo,q1,l1+fondo) if dx else (l0-fondo,q0,l1+fondo,q1)
                        out.append((B[0],B[1],float(Z[k])+z0,B[2],B[3],float(Z[k])+z1))
        return out
    def alcance(s,inicio,cajas=(),R=.2):
        """Recorre el nivel con la cápsula del jugador. Devuelve suelos alcanzables y ruta a un punto."""
        from collections import deque
        X,Y,Z=s.ejes; x=np.arange(X[0]+1,X[-1]-1,R)+R/2; y=np.arange(Y[0]+1,Y[-1]-1,R)+R/2; dz=.1; z=np.arange(Z[0]+.05,Z[-1],dz)
        ix,iy,iz=[np.searchsorted(E,w,side='right')-1 for E,w in zip(s.ejes,(x,y,z))]
        oc=s.g[np.ix_(ix,iy,iz)]==0
        for cx,cy,cz,w,d,h in cajas:
            oc[np.abs(x-cx)<w/2,None,None] if 0 else None
            a=np.flatnonzero(np.abs(x-cx)<=w/2); b=np.flatnonzero(np.abs(y-cy)<=d/2); c=np.flatnonzero(np.abs(z-cz)<=h/2)
            if len(a) and len(b) and len(c): oc[a[0]:a[-1]+1,b[0]:b[-1]+1,c[0]:c[-1]+1]=True
        gordo=oc.copy()
        for dx in (-1,0,1):
            for dy in (-1,0,1): gordo|=np.roll(oc,(dx,dy),(0,1))
        # apoyo: macizo debajo y 1,8 m libres por encima del escalón
        libre=np.ones_like(oc)
        for q in range(3,18): libre&=~np.roll(gordo,-q,2)
        ap=np.zeros_like(oc); ap[:,:,1:]=oc[:,:,:-1]&~oc[:,:,1:]
        for q in (0,1,2): libre&=~np.roll(oc,-q,2)
        ap&=libre
        suelos={}
        for i,j,k in zip(*np.nonzero(ap)): suelos.setdefault((i,j),[]).append(k)
        def cerca(p):
            i,j=int((p[0]-x[0])/R+.5),int((p[1]-y[0])/R+.5); c=suelos.get((i,j),[])
            return min(((i,j,k) for k in c),key=lambda q:abs(z[q[2]]-.05-p[2]),default=None)
        a=cerca(inicio); prev={a:None}; Q=deque([a])
        while Q:
            i,j,k=Q.popleft()
            for d in ((1,0),(-1,0),(0,1),(0,-1)):
                c=[q for q in suelos.get((i+d[0],j+d[1]),[]) if q-k<=3 and (q-k>=-3 or not oc[i+d[0],j+d[1],q:k].any())]
                if c:
                    n=(i+d[0],j+d[1],max(c))
                    if n not in prev: prev[n]=(i,j,k); Q.append(n)
        s.x,s.y,s.z=x,y,z
        def ruta(p):
            n=cerca(p)
            if n not in prev: return None
            r=[]
            while n: r.append((float(x[n[0]]),float(y[n[1]]),float(z[n[2]]-.05))); n=prev[n]
            return r[::-1]
        return prev,ruta
