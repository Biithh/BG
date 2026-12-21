from pathlib import Path
from PIL import Image
import re,sys,numpy as np
root=Path(sys.argv[1])
html=(root/'Comparar15.html').read_text(encoding='utf-8')
demo=root/'Build/Backrooms15/Prueba'
blender=root/'Blender/Revision15/Vistas'
def rgb(folder,name):
    with Image.open(folder/(name+'.png')) as im:
        assert im.width*9==im.height*16
        return np.asarray(im.convert('RGB')).astype('float32')
names=re.findall(r"([A-Za-z0-9]+):'",html.split('const views={')[1].split('}')[0])
flash=re.findall(r"'([A-Za-z0-9]+)'",html.split("light?[")[1].split(']')[0])
for n in names:
    for folder in (demo,blender):
        assert rgb(folder,n).std()>1,n
print(len(names),'pares Blender y Windows')
for n in flash:
    a,b=[rgb(demo,k) for k in (n,n+'F')]
    delta=(b-a).mean()
    print(n,round(float(delta),2))
    assert delta>0.1
closed=rgb(demo,'Paso2')
opened=rgb(demo,'Abierta')
print('Cambio puerta',round(float(np.abs(closed-opened).mean()),2))
assert np.abs(closed-opened).mean()>1
tube=rgb(demo,'Tubo')
print('Pixeles negros en el centro del tubo',int((tube[408:460,692:750].max(axis=2)<25).sum()))
assert len(set(f.read_bytes() for f in demo.glob('*.png')))==33
