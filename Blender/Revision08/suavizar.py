import numpy as np,struct
from pathlib import Path
D=Path(__file__).parent
def I():return struct.unpack('<i',f.read(4))[0]
with (D/'Salas.bin').open('rb') as f,(D/'Vertices.bin').open('rb') as colors,(D/'Suave.bin').open('wb') as out:
 for j in range(I()):
  k=f.read(f.read(1)[0]).decode();f.read(20);n=I();m=I();ar=np.fromfile(f,'f',n*8).reshape(-1,8)
  idx=np.fromfile(f,'i',m).reshape(-1,3)
  p=np.fromfile(colors,'uint8',3*n).reshape(n,3)
  if k[1:] in ['Butaca','Merlot','Red','Piel','Vino','Oxford','Esfera','Onix','Jaspe','Teal','Pin','Terciopelo','Negro','Cine']:
   # Unificar las costuras de luz de un mismo perfil
   _,ix,inv=np.unique(np.ascontiguousarray(ar[:,:6]).view('V24').ravel(),return_index=True,return_inverse=True)
   inv=inv.ravel();cnt=np.bincount(inv)
   y=np.stack([np.bincount(inv,p[:,c])/cnt for c in range(3)],axis=1)
   t=inv[idx]
   a=t.ravel();b=t[:,[1,2,0]].ravel()
   v=ar[ix,:3];nr=ar[ix,3:6]
   sel=(np.linalg.norm(v[a]-v[b],axis=1)<.7)&(np.sum(nr[a]*nr[b],axis=1)>.55)
   a=a[sel];b=b[sel];w=np.bincount(a,minlength=len(y))+3
   for step in range(4):
    for c in range(3):y[:,c]=(y[:,c]*3+np.bincount(a,y[b,c],minlength=len(y)))/w
   p=np.rint(y[inv]).astype('uint8')
  p.tofile(out)
