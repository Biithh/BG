import numpy as np,wave
from PIL import Image
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Assets/Resources'
rng=np.random.default_rng(451)
n=1024
y,x=np.indices((n,n))/n
def noise(k):
 a=rng.standard_normal((k,k)).astype('f')
 a=np.tile(a,(3,3))
 return np.array(Image.fromarray(a).resize((3*n,3*n),Image.Resampling.BICUBIC))[n:2*n,n:2*n]
def save(name,col,b):
 Image.fromarray(np.clip(np.array(col)+b[...,None],0,255).astype('uint8')).save(p/'Textures'/(name+'.png'))
rough=noise(1024)
w=np.abs((x*14)%1-.5)
mot=np.abs((y*9+w*.87)%1-.5)
save('Papel',[222,198,128],noise(5)*3+rough*5+noise(112)*2-12*(mot<.092)-6*(w<.045)-10*(x%0.25<.0017))
save('Moqueta',[143,119,81],rough*16+noise(410)*10+noise(16)*4+noise(4)*7+np.sin(2*np.pi*x*208)*4)
d=np.minimum(abs(x*4-np.round(x*4)),abs(y*4-np.round(y*4)))
save('Techo',[210,204,182],rough*6-38*(rough>1.55)-93*(d<.016)+55*(d<.011)+noise(5)*3)
save('Goma',[87,101,96],rough*9+noise(58)*5-28*(d<.009)+8*(np.hypot(x*96%1-.5,y*96%1-.5)<.31))
def sound(name,a):
 with wave.open(str(p/'Audio'/(name+'.wav')),'wb') as f:
  f.setparams((1,2,24000,0,'NONE','NONE')); f.writeframes((np.clip(a,-1,1)*32000).astype('<i2').tobytes())
t=np.arange(24000*12)/24000
s=lambda f:np.sin(2*np.pi*t*f)
sound('Red',(.14*s(100)+.04*s(200)+.016*s(400)+.012*s(300))*(.85+.15*s(.25))+.032*s(101)+.013*s(150))
sound('Aire',np.convolve(rng.normal(size=len(t)),np.ones(84)/40,'same')+.07*s(50))
for i in range(6):
 t=np.arange(9600)/24000
 a=rng.normal(size=len(t))
 sound('Paso'+str(i),(1-np.exp(-t*160))*(np.convolve(a,np.ones(10)/6,'same')*np.exp(-t*13)+.36*s(78+i*3)*np.exp(-t*25)+.12*a*np.exp(-((t-.14)/.055)**2)))
