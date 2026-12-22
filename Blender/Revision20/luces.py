# Luces de refuerzo del mar: python -B luces.py → refuerzo.json. Se cuelgan donde el plano dejaba un rincón a oscuras.
import json,os,math,numpy as np
if os.path.exists('refuerzo.json'): os.remove('refuerzo.json')
import mapa; V=mapa.V.construir(); H=mapa.ALTO
mar=np.array([False]+[z['n'].startswith('Mar') for z in V.zonas])
gx,gy=np.arange(1,220,.5)+.02,np.arange(1,200,.5)+.02
X,Y=np.meshgrid(gx,gy,indexing='ij'); air=V.en(X,Y,np.full_like(X,1.2)); M=mar[air]; libre=V.en(X,Y,np.full_like(X,2.5))>0
E=np.zeros(X.shape)
def suma(x,y,w):
    i,j=int((x-1)/.5),int((y-1)/.5); a,b,c,d=max(i-22,0),i+23,max(j-22,0),j+23
    x2,y2=X[a:b,c:d],Y[a:b,c:d]; r=np.hypot(x2-x,y2-y); ok=np.ones(r.shape,bool)
    for t in np.arange(.08,1,.05): ok&=V.en(x+(x2-x)*t,y+(y2-y)*t,np.full(r.shape,2.0))>0
    E[a:b,c:d]+=np.where(ok,w*1.5/(r*r+2.2),0)
for L in mapa.LUCES:
    if L['on'] and L['z']<3.2 and 1<L['x']<219 and 1<L['y']<199: suma(L['x'],L['y'],L['watts']/145)
def cabe(x,y,rot):
    w,d=(.5,1.) if rot else (1.,.5); f=lambda v,l:math.floor(v/.5)*.5+(.25 if l==.5 else 0); x,y=f(x,w),f(y,d)
    q=[(x+a*(w/2+.12),y+b*(d/2+.12)) for a in (-1,0,1) for b in (-1,0,1)]
    return all(mar[V.en(p,r,H-.05)] and V.en(p,r,H+.05)==0 for p,r in q)
print('zona a oscuras antes %.1f %%'%(100*(E[M]<.045).mean())); N=[]
ocup=[(L['x'],L['y']) for L in mapa.LUCES]
from scipy.ndimage import uniform_filter
while len(N)<700:
    osc=uniform_filter(((E<.06)&M).astype(float),9)*M; k=0
    for q in np.argsort(-osc.ravel())[:4000:7]:
        x,y=X.ravel()[q],Y.ravel()[q]
        if osc.ravel()[q]<.22: break
        if min((abs(x-a)+abs(y-b) for a,b in ocup[-60:]),default=9)<8 or min(math.hypot(x-a,y-b) for a,b in ocup)<2.5: continue
        for rot in (False,True):
            if cabe(x,y,rot): N.append((round(float(x)-.02,2),round(float(y)-.02,2),rot)); ocup.append((x,y)); suma(x,y,1); k+=1; break
        if k>=12: break
    if not k: break
print('luces nuevas',len(N),'· a oscuras después %.1f %%'%(100*(E[M]<.045).mean()))
json.dump(N,open('refuerzo.json','w'))
