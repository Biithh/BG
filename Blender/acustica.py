"""Ambientes originales en bucle y pisadas de goma. Ejecutar con NumPy."""
import numpy as np, wave
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'Assets/Resources/Audio'
rng=np.random.default_rng(1263)
rate=24000
def save(name,x):
    assert np.isfinite(x).all() and np.max(np.abs(x))<1
    with wave.open(str(out/(name+'.wav')),'wb') as f:
        f.setparams((1,2,rate,0,'NONE','NONE'))
        f.writeframes((x*32767).astype('<i2').tobytes())
def noise(t,f,width):
    hz=np.fft.rfftfreq(len(t),1/rate)
    x=np.fft.irfft(np.fft.rfft(rng.normal(size=len(t)))*np.exp(-.5*((hz-f)/width)**2))
    return x/x.std()
t=np.arange(rate*24)/rate
def sin(freq):return np.sin(2*np.pi*t*freq)
save('Conducto',(.043*noise(t,175,90)+.012*noise(t,750,260)+.056*sin(73)+.018*sin(146))*(.82+.13*sin(5/24)+.05*sin(7/24)))
save('Balasto',(.066*sin(100)+.04*sin(200)+.021*sin(600)+.012*noise(t,1400,380))*(.68+.21*sin(1/8)+.11*sin(23/24)))
t=np.arange(int(rate*.55))/rate
for i in range(6):
    x=np.zeros_like(t)
    for delay,amp in [(0,.42),(.093+i*.004,.23)]:
        u=np.maximum(0,t-delay)
        x+=amp*(1-np.exp(-u*900))*np.exp(-u*27)*(
            np.sin(2*np.pi*(116+i*4)*u+2*(1-np.exp(-u*65)))+.33*noise(t,420,240)+.13*noise(t,1900,700))
    save('Suela'+str(i),x)
