from pathlib import Path
import numpy as np,sys,json
from scipy.ndimage import label
d=Path(sys.argv[1])
j=json.loads((d/'Nivel17.json').read_text())
N=20
m=np.ones((184*N,84*N),bool)
def obstacle(x,y,w,b,a):
    dr=np.hypot(w/2,b/2)+.32
    u,v=slice(max(0,int((x-dr)*N)),int((x+dr)*N+1)),slice(max(0,int((y-dr)*N)),int((y+dr)*N+1))
    u,v=slice(*u.indices(m.shape[0])),slice(*v.indices(m.shape[1]))
    xx,yy=np.ogrid[u,v];X=(xx+.5)/N-x;Y=(yy+.5)/N-y
    co,si=np.cos(a),np.sin(a)
    m[u,v]&=np.maximum(0,abs(X*co+Y*si)-w/2)**2+np.maximum(0,abs(Y*co-X*si)-b/2)**2>.29**2
for x,y,z,w,b,h in j['colliders']:
    if z+h/2>.12 and z-h/2<1.78:obstacle(x,y,w,b,0)
for x,y,z,a in j['leaves']:
    s=1 if len(sys.argv)<3 else -1
    t=np.radians(a);x+=-.64*np.cos(t)-.64*s*np.sin(t);y+=-.64*np.sin(t)+.64*s*np.cos(t)
    obstacle(x,y,1.28,.065,t+s*np.pi/2)
a,num=label(m)
i,jj,_=j['spawn']
start=a[int(i*N),int(jj*N)]
print('Componentes por area', sorted(np.bincount(a.ravel())[1:]/N**2,reverse=True)[:8],'inicio',start)
ok=0
for r in j['rooms']:
    if any((a[x*2*N:(x+1)*2*N,y*2*N:(y+1)*2*N]==start).any() for x,y in r['cells']):ok+=1
    else:print('Sin acceso',r['kind'],r['cells'][:3])
print('Accesibles',ok,len(j['rooms']))
assert start>0 and ok==len(j['rooms'])
for x,y in [(72,10),(72,32),(72,47),(8,56),(20,56),(38,56),(58,56)]+[(156,y) for y in (12,21,34,52,70,80)]:
    w,h=(1.15,.22) if x>=72 else (.22,1.15)
    espacio=a[round((x-w)*N):round((x+w)*N),round((y-h)*N):round((y+h)*N)]
    print('Enlace',x,y,(espacio==start).all())
