# Comprueba que cada luminaria cuelga entera de un techo: python revisa.py
import mapa,math
V=mapa.V.construir()
for L in mapa.LUCES:
    w,d=(.5,1.) if L['rot'] else (1.,.5); f=lambda v,l:math.floor(v/.5)*.5+(.25 if l==.5 else 0)
    x,y,z=f(L['x'],w),f(L['y'],d),L['z']
    if not all(V.en(x+a,y+b,z-.1)>0 and V.en(x+a,y+b,z+.05)==0 for a in (-w/2-.03,w/2+.03) for b in (-d/2-.03,d/2+.03)): print('mal',x,y,z,L['rot'])
