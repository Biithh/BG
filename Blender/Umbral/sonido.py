import numpy as np,wave
from pathlib import Path
out=Path(__file__).parents[2]/'Assets/Resources/Audio'
rate=44100
rng=np.random.default_rng(128)
t=np.arange(rate*11)/rate
def band(freq,width):
 f=np.fft.rfftfreq(len(t),1/rate)
 a=np.fft.irfft(np.fft.rfft(rng.standard_normal(len(t)))*np.exp(-.5*((f-freq)/width)**2))
 return a/a.std()
def tone(x):return np.sin(2*np.pi*np.cumsum(x+0*t)/rate)
def hit(x,s):
 u=np.maximum(t-x,0)
 return (1-np.exp(-u*460))*np.exp(-u/s)
def save(name,a):
 a=np.tanh(a*1.35)
 with wave.open(str(out/(name+'.wav')),'wb') as f:
  f.setparams((1,2,rate,0,'NONE','NONE'));f.writeframes((a*26300).astype('<i2').tobytes())
a=0
for x in [.05,.34,2.9,3.04]:
 a+=hit(x,.19)*(.32*tone(67)+.13*band(430,400)+.045*band(2300,850)+.15*tone(170))
slide=np.clip((t-.45)*5,0,1)*np.clip((3-t)*3,0,1)
a+=slide*(.092*band(210,130)+.035*band(1430,720)+.09*tone(84+slide*38))
e=np.clip((t-3)/5,0,1)*np.clip((8-t)*16,0,1)
a+=e*(.15*tone(78+300*e**3)+.12*tone(81+301*e**3)+.12*band(410,310)+.05*band(2400,1050))
for x in [4.1,5.1,6.1,7.1]:
 a+=hit(x,.31)*(.37*tone(47+70*np.exp(-np.maximum(t-x,0)*25))+.104*band(190,100))
boom=hit(8,.74)*(.47*band(74,49)+.44*tone(42+36*np.exp(-np.maximum(t-8,0)*9)))+hit(8,.2)*.24*band(1440,1300)+hit(8,1.02)*.054*band(730,540)
a+=boom+.21*np.roll(boom,7850)+.12*np.roll(boom,12350)
save('Induccion',a*np.clip(11-t,0,1))
save('Desfase',((.19*band(154,108)+.09*tone(84+450*np.exp(-t*9))+.038*band(1900,610))*hit(.01,.26))[:rate*2])
