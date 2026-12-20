import numpy as np,wave
from pathlib import Path
out=Path(__file__).parents[2]/'Assets/Resources/Audio'
g=np.random.default_rng(131)
rate=24000
t=np.arange(rate//2)/rate
def roce(freq):
 x=g.standard_normal(len(t));f=np.fft.rfftfreq(len(t),1/rate)
 y=np.fft.irfft(np.fft.rfft(x)*(f/(freq+.001))*np.exp(-(f/freq)**2))
 return y/y.std()
for tipo in ('Tejido','Liso'):
 for i in range(6):
  k=1 if tipo=='Liso' else 0
  a=np.zeros_like(t)
  for delay,gain in [(0,1),(.09+g.uniform(-.018,.018),.51)]:
   u=np.maximum(0,t-delay)
   env=(1-np.exp(-u*(90+k*130)))*np.exp(-u*22)
   a+=gain*env*(.21*roce(g.uniform(122,195))+.078*roce(620+k*450)+.032*roce(1800))
  a*=np.minimum(1,(.5-t)*30)
  with wave.open(str(out/(tipo+str(i)+'.wav')),'wb') as f:
   f.setparams((1,2,rate,0,'NONE','NONE'));f.writeframes((a*26000).astype('<i2').tobytes())