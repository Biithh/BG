import json,numpy as np
from pathlib import Path
B=np.array(json.loads((Path(__file__).parent/'colisiones.json').read_text()))
for y in [6.56,6.85,8,9.12,9.49]:
 last=None
 for x in np.linspace(-14.35,14.35,1436):
  s=B[(abs(B[:,0]-x)<=B[:,3]/2+.0001)&(abs(B[:,2]-y)<=B[:,5]/2)]
  top=max(b+h/2 for _,b,_,_,h,_ in s if b+h/2<2.8)
  if last!=None:assert abs(top-last)<.16,(x,y,top,last)
  assert not any(b-h/2<top+1.8 and b+h/2>top+.01 for _,b,_,_,h,_ in s)
  last=top
for x in [-14.4,14.4]:
 for y in np.arange(4.5,11.7,.02):
  assert not any(abs(x-a)<w/2+.32 and abs(y-c)<d/2+.32 and b-h/2<1.8 and b+h/2>.01 for a,b,c,w,h,d in B),(x,y)
print('5 recorridos sin huecos y 2 accesos laterales libres')
from collections import deque
x,z=np.meshgrid(np.arange(-140,141)/10,np.arange(141,341)/10)
libre=np.ones_like(x,dtype=bool)
for a,b,c,w,h,d in B:
 if b+h/2<=.01 or b-h/2>1.8:continue
 libre &= np.maximum(abs(x-a)-w/2,0)**2+np.maximum(abs(z-c)-d/2,0)**2>.32**2
def cell(a,c):return round(c*10)-141,round(a*10)+140
q=deque([cell(9,14.7)]);v=set(q)
while q:
 i,j=q.popleft()
 for n,m in [(i+1,j),(i-1,j),(i,j-1),(i,j+1)]:
  if 0<=n<len(x) and 0<=m<x.shape[1] and libre[n,m] and (n,m) not in v and (z[n,m]>=16 or abs(x[n,m])>8):
   v.add((n,m));q.append((n,m))
for a,c in [(-9,14.7),(0,28),(2.5,16.5),(-13.5,31),(0,21),(10,32)]:
 assert cell(a,c) in v,(a,c)
print('Mostrador, archivo, dos marcas y salida alternativa conectados')
