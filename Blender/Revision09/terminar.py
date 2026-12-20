from pathlib import Path
import numpy as np,struct
D=Path(__file__).parent
def I():return struct.unpack('<i',f.read(4))[0]
with (D/'Salas.bin').open('rb') as f,(D/'Acabado.bin').open('wb') as out:
 count=I();out.write(struct.pack('<i',count))
 for j in range(count):
  k=f.read(f.read(1)[0]);out.write(bytes([len(k)])+k+f.read(20))
  n=I();m=I();ar=np.fromfile(f,'f',n*8).reshape(-1,8)
  idx=np.fromfile(f,'i',m).reshape(-1,3)
  if k==b'1Satin':
   # Aplicar la corrección del medallón de Acabado.blend al índice de la malla ya iluminada
   mask=(abs(abs(ar[:,0]-55)-1.7079)<.00003)&(abs(ar[:,1]-1.67)<.063)&(abs(ar[:,3])>.999)
   faces=mask[idx].all(1)
   interior=(ar[:,0]-55)*ar[:,3]>0
   print('Tapas',faces.sum(),(faces&interior[idx[:,0]]).sum())
   idx=idx[~(faces&interior[idx[:,0]])]
   ar[mask,7]=-3
  out.write(struct.pack('<ii',n,idx.size));ar.tofile(out);idx.tofile(out)

