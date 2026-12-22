# Imagen de la pantalla del tablero (menú de misiones del Nivel 0).
# python Blender/Sala0/tablero_ui.py Assets/Resources/Misiones/Nivel0.json Assets/Sala0/Texturas/tablero_ui.png
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
d=json.load(open(sys.argv[1],encoding='utf-8')); out=sys.argv[2]
W,H=1600,1000
im=Image.new('RGB',(W,H),(9,16,26)); g=ImageDraw.Draw(im)
for y in range(H): g.line([(0,y),(W,y)],fill=(int(8+6*y/H),int(15+10*y/H),int(26+14*y/H)))
F=lambda s,b=False: ImageFont.truetype('C:/Windows/Fonts/segoeui'+('b' if b else '')+'.ttf',s)
g.rectangle([0,0,W,86],fill=(14,26,42)); g.text((48,20),'CARTÓGRAFO · OPERACIONES',font=F(34,True),fill=(150,190,235))
g.text((W-330,26),'NIVEL 0  ·  ENLACE OK',font=F(26),fill=(110,200,150))
g.text((48,120),'Encargos disponibles',font=F(44,True),fill=(225,235,245))
col={'Facil':(110,200,150),'Media':(230,190,90),'Dificil':(225,110,95)}
ms=d['misiones'] if isinstance(d,dict) else d
y=200
for i,m in enumerate(ms[:9]):
    sel=i==0
    g.rounded_rectangle([40,y,W-560,y+78],12,fill=(28,48,74) if sel else (16,28,44),outline=(90,140,200) if sel else None,width=2)
    g.text((66,y+10),m['id'],font=F(24),fill=(120,150,185))
    g.text((66,y+36),m['titulo'],font=F(30,True if sel else False),fill=(230,238,248))
    c=col.get(m['dificultad'],(200,200,200)); dd={'Facil':'Fácil','Dificil':'Difícil'}.get(m['dificultad'],m['dificultad'])
    g.rounded_rectangle([W-760,y+22,W-600,y+58],18,outline=c,width=2); g.text((W-742,y+24),dd,font=F(24),fill=c)
    y+=88
x0=W-520; g.rounded_rectangle([x0,200,W-40,y-10],14,fill=(16,28,44))
m=ms[0]; g.text((x0+28,220),'Detalle',font=F(26),fill=(120,150,185)); g.text((x0+28,256),m['titulo'],font=F(34,True),fill=(230,238,248))
import textwrap
t=m.get('descripcion') or m.get('briefing') or ''
yy=312
for ln in textwrap.wrap(t,34)[:10]: g.text((x0+28,yy),ln,font=F(26),fill=(185,200,218)); yy+=36
g.rounded_rectangle([x0+28,y-100,W-68,y-36],12,fill=(60,120,200)); g.text((x0+105,y-92),'ACEPTAR ENCARGO',font=F(30,True),fill=(240,246,255))
im=im.filter(ImageFilter.GaussianBlur(.6)); im.save(out); print(list(ms[0].keys()))
