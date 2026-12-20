import numpy as np,json
from pathlib import Path
out=Path(__file__).parent
grid=np.zeros((32,256,384),np.float32)
with (out.parent/'Interior05.bin').open('rb') as f:
 def num():return int.from_bytes(f.read(4),'little')
 for _ in range(num()):
  f.read(f.read(1)[0]+20)
  f.seek(num()*32+num()*4,1)
 f.seek(num()*24,1)
 n,N=num(),num()
 lamps=np.fromfile(f,'f',n*4).reshape(-1,4)
 depth=np.fromfile(f,'f').reshape(n,N,N)
for (x,y,z,p),A in zip(lamps,depth):
 cx,cz=int((x+20)*5),int((z+16)*5)
 region=np.s_[0:int(y*5),max(0,cz-40):min(256,cz+41),max(0,cx-40):min(384,cx+41)]
 a,b,c=np.ogrid[region]
 h=y-.1-a*.2;u=c*.2-19.9-x;v=b*.2-15.9-z
 r2=h*h+u*u+v*v
 r=np.sqrt(r2)
 def ix(t):return np.clip(((t/(r+h)+1)*(N/2)).astype(int),0,N-1)
 grid[region]+=((r<A[ix(v),ix(u)]+.03)*abs(p)*.32*h/(r+.04)/(r2+.8)*np.maximum(0,1-r2/64)**2).astype('f')
air=np.ones_like(grid)
for x,y,z,w,h,d in json.loads((out/'colisiones.json').read_text()):
 if y+h/2<.01:continue
 a,b,c=np.maximum(0,np.floor((np.array([y,z+16,x+20])-.5*np.array([h,d,w]))*5)).astype(int)
 i,j,k=np.ceil((np.array([y,z+16,x+20])+.5*np.array([h,d,w]))*5).astype(int)
 air[a:i,b:j,c:k]=0
src=np.minimum(grid,1.3)*air
def around(v):
 a=np.zeros_like(v)
 for i in range(3):a+=np.roll(v,1,i)+np.roll(v,-1,i)
 return a
den=around(air)+.07
v=src.copy()
for i in range(38):v=air*(.034*src+.966*around(v)/den)
v=np.where(air,v,around(v)/den)
np.clip(np.sqrt(v)*270,0,255).astype('uint8').tofile(out/'rebote.bin')
print('Luces',n,'intensidad',np.percentile(v[v>0],[20,50,80]))