# Volumen de oclusión ambiental a partir de las colisiones del edificio
import numpy as np,json
from pathlib import Path
out=Path(__file__).parent
grid=np.zeros((80,512,768),np.float32)
for x,y,z,w,h,d in json.loads((out/'colisiones.json').read_text()):
 if y+h/2<.01:continue
 if w>1.8 and .35<d<.65 and h<=.9:y=.43;h=.12
 lo=np.maximum([0,0,0],np.floor((np.array([y,z+16,x+20])-.5*np.array([h,d,w]))*10)).astype(int)
 hi=np.ceil((np.array([y,z+16,x+20])+.5*np.array([h,d,w]))*10).astype(int)
 grid[lo[0]:hi[0],lo[1]:hi[1],lo[2]:hi[2]]=1
def blur(a,r):
 for ax in range(3):
  b=np.moveaxis(a,ax,0)
  c=np.cumsum(np.pad(b,((r+1,r),(0,0),(0,0)),mode='constant'),axis=0)
  a=np.moveaxis((c[2*r+1:]-c[:-2*r-1])/(2*r+1),0,ax)
 return a
ao=blur(grid,1)*.52+blur(grid,4)*.31+blur(grid,9)*.17
np.clip(ao*255,0,255).astype('uint8').tofile(out/'contacto.bin')

