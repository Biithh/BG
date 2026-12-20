import numpy as np,struct,json,collections
from pathlib import Path
p=Path(__file__).resolve().parents[1]
f=open(p/'Assets/Resources/Meshes/Nave.bytes','rb')
def i():return int.from_bytes(f.read(4),'little')
n=0
for _ in range(i()):
 k=f.read(f.read(1)[0]);v,t=i(),i();n+=t//3
 a=np.frombuffer(f.read(32*v),'<f4').reshape(v,8)
 idx=np.frombuffer(f.read(4*t),'<i4')
 assert idx.min()>=0 and idx.max()<v and np.isfinite(a).all()
B=np.frombuffer(f.read(24*i()),'<f4').reshape(-1,6)
assert not f.read() and np.allclose(B,json.loads((p/'Blender/volumenes.json').read_text()))
print(n,'triangles',len(B),'boxes')
x,z=np.meshgrid(np.arange(-180,181)/10,np.arange(-120,161)/10)
free=np.ones(x.shape,bool)
for a,b,c,w,h,d in B:
 if b+h/2<.01 or b-h/2>1.8:continue
 free&=(np.maximum(abs(x-a)-w/2,0)**2+np.maximum(abs(z-c)-d/2,0)**2>.32**2)
def cell(a,c):return round(c*10+120),round(a*10+180)
q=collections.deque([cell(0,-10.65)]);seen=set(q)
while q:
 u,v=q.popleft()
 for t in ((u-1,v),(u+1,v),(u,v+1),(u,v-1)):
  if free[t] and t not in seen:seen.add(t);q.append(t)
for point in [(0,0),(-4,4),(7,0),(9,0),(16,0),(-16,0),(13.5,8),(-13.5,8),(10,12),(-10,12),(-1,15),(1,15)]:
 print(point,cell(*point) in seen)
 assert cell(*point) in seen
for a in np.arange(-13.6,13.61,.04):
 rows=B[(abs(B[:,0]-a)<B[:,3]/2+.001)&(abs(B[:,2]-8)<B[:,5]/2+.32)]
 top=max(b+h/2 for _,b,_,_,h,_ in rows if b+h/2<3)
 if a>-13.59:assert abs(top-prev)<.2
 prev=top
 assert not any(b-h/2<top+1.8 and b+h/2>top+.01 for _,b,_,_,h,_ in rows)
print('Gallery traversable')
