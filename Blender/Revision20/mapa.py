# Cartógrafo · Revisión 20 · Plano dibujado a mano. Metros, x al este, y al norte, z arriba.
# Idea: planta abierta y continua, secciones a varias alturas, vistas de sitios a los que aún no se llega.
# Cada sitio memorable es una isla suelta (REGIONES); entre ellas solo hay un mar de salas que se parecen (laminas.py).
# Las coordenadas de cada sitio son locales: al final se lleva a su lugar del mapa.
# Una sola materia amarilla. Lo distinto queda detrás de una puerta. Un objeto, o muchos iguales, y mucho vacío.
from volumen import Volumen
V=Volumen(); aire,solido=V.aire,V.solido
LUCES=[]; ARCOS=[]; PUERTAS=[]; VENTANAS=[]; SPAWN=(8.6,8.4,0); MIRA=(22,17)
BRILLO=2.5
def luz(z,watts,*pts,on=True,rot=False,frio=False):
    for x,y in pts: LUCES.append(dict(x=x,y=y,z=z,watts=watts*BRILLO,on=on,rot=rot,frio=frio))
def pilar(x,y,z0,z1,a=.8,b=None): b=b or a; solido(x-a/2,y-b/2,z0,x+a/2,y+b/2,z1)
def escalera(eje,x0,y0,x1,y1,z0,z1,n,mat=None):
    """Peldaños macizos que suben en la dirección del eje: 'x+', 'x-', 'y+', 'y-'."""
    for k in range(n):
        a,b=k/n,(k+1)/n; h=z0+(z1-z0)*(k+1)/n
        if eje[1]=='-': a,b=1-b,1-a
        if eje[0]=='x': solido(x0+(x1-x0)*a,y0,z0,x0+(x1-x0)*b,y1,h,mat)
        else: solido(x0,y0+(y1-y0)*a,z0,x1,y0+(y1-y0)*b,h,mat)
def arco(zona,eje,c,p0,p1,w,arranque,z=0):
    """Vano con arco de medio punto. eje 'y': se cruza en y; c es el centro y p0-p1 el grueso del muro."""
    r=w/2; h=z+arranque+r+.06
    if eje=='y': aire(zona,c-r,p0,z,c+r,p1,h,True)
    else: aire(zona,p0,c-r,z,p1,c+r,h,True)
    ARCOS.append((zona,eje,c,p0,p1,r,z+arranque,h))
def puerta(zona,eje,c,p0,z=0,hoja=True):
    """Puerta en un muro de 20 cm que empieza en p0."""
    if eje=='y': aire(zona,c-.686,p0,z,c+.686,p0+.2,z+2.18,True)
    else: aire(zona,p0,c-.686,z,p0+.2,c+.686,z+2.18,True)
    PUERTAS.append((eje,c,p0+.1,z,hoja))
def ventana(zona,eje,a,b,p0,p1,z0,z1,nx=3,nz=2):
    if eje=='y': aire(zona,a,p0,z0,b,p1,z1,True)
    else: aire(zona,p0,a,z0,p1,b,z1,True)
    VENTANAS.append((eje,a,b,p0,p1,z0,z1,nx,nz))

def boca(x0,y0,x1,y1,reg=None): BOCAS.append((x0,y0,0,x1,y1,2.2,reg))
BOCAS=[]
for n,k in dict(Piscina=dict(pared='Azulejo',suelo='Suelo',rodapie=False),Casa=dict(pared='Rayas',suelo='Parquet',techo='Yeso'),
                Fachada=dict(pared='Revoco',suelo='Acera',rodapie=False),Patio=dict(suelo='Acera',rodapie=False),Calzada=dict(pared='Bordillo',suelo='Asfalto',rodapie=False),
                Bajo=dict(rodapie=False)).items(): V.zona(n,**k)

# 1 · Entrada. Baja y tranquila. Un muro que se adelgaza a saltos esconde la salida.
aire('Entrada',6,6,0,26,20,2.8)
solido(13.4,6,0,15,13,2.8); solido(15,6,0,16.1,10.6,2.8); solido(16.1,6,0,16.9,8.2,2.8)
solido(6,15.4,2.38,26,16.2,2.8); solido(6,15.4,0,6.6,16.2,2.8); solido(25.4,15.4,0,26,16.2,2.8)
pilar(20.6,12,0,2.8,.9); solido(22.5,6,0,26,8.6,2.8)
luz(2.8,62,(9.5,10.5),(11.5,18),(19.5,14)); luz(2.8,62,(23.5,18),(18.5,18),on=False)


# 2b · Masas: no son cuartos, es un mismo espacio con bloques dentro. Siempre se ve un trozo de lo siguiente.
aire('Masas',8,23,0,27,62,2.7); aire('Masas',17,20,0,21,23,2.4,True)
for b in ((8,27.6,12.4,29),(15.2,26.2,16.6,33.4),(16.6,31.8,22,33.4),(22.6,23,24,28.4),(8,33.4,10.2,34.4),(12.6,36.8,14,43.6),(14,42.4,18.2,43.6),
          (18.6,36.6,21.4,38.4),(24.6,33.4,27,40.2),(23.6,43.4,25,48.2),(8,45.6,11,46.6),(16,55.4,17.2,62),(22.4,56.4,27,57.8)): solido(b[0],b[1],0,b[2],b[3],2.7)
solido(8,49,0,20.6,62,.54); escalera('y+',12,48.1,16.4,49,0,.54,3); escalera('x-',20.6,51.5,21.5,54.2,0,.54,3)
solido(8,48.75,0,12,49,1.6); solido(16.4,48.75,0,20.6,49,1.6); solido(20.35,54.2,0,20.6,62,1.6)
solido(16,49,2.42,17.2,55.4,2.7); solido(8,38,2.36,12.6,38.8,2.7); solido(21.4,37,2.36,24.6,37.8,2.7)
for x,y in ((19.4,26.6),(11.4,31.6),(20.6,47)): pilar(x,y,0,2.7,.7)
luz(2.7,58,(18.5,25),(12,25.5),(19.5,40.5),(10,43.5),(21.5,46),(12.5,53),(25.5,60)); luz(2.7,58,(25.5,31),(12.5,35),(22.5,35),(18.5,58.5),(12.5,58.5),on=False)

# 3 · Penumbra: galería a oscuras cuyas ventanas dan a la gran sala. Se ve antes de poder llegar.
aire('Penumbra',30,26,0,38,64,2.7)
for y in (29.4,35.2,41,46.8,52.6): solido(30,y,0,30.7,y+1,2.7); solido(30.7,y+.2,2.45,38,y+.8,2.7)
solido(30,55.5,0,34.2,57,2.7)
for y in (31.2,37,42.8,48.6): ventana('Penumbra','x',y,y+3,38,38.4,.95,2.35,4,2)
luz(2.7,40,(33.5,62.5)); luz(2.7,15,(34.5,33.5),(34.5,45),(34.5,54.5))

# 4 · Hondo: la gran sala hundida. Tres metros bajo el paseo y seis por encima.
aire('Hondo',38.4,28,0,84,58,2.9); aire('Hondo',45,32,0,80,58,6.0); aire('Hondo',48,35,-3,77,55,0)
for x in (55,62.5,70):
    for y in (41,49): pilar(x,y,-3,6,1.1)
for x in (45.4,79.6): pilar(x,44.5,0,2.9,.8,3)
for b in ((47.7,34.7,49.7,35),(54.3,34.7,77.3,35),(47.7,55,75.2,55.3),(47.7,35,48,55),(77,35,77.3,55)): solido(b[0],b[1],0,b[2],b[3],1.02)
escalera('y-',50,35,54,40.1,-3,0,17); escalera('y+',75.5,49.9,77,55,-3,0,17)
for x,y0,s in ((49.7,35,1),(54,35,1),(75.2,55,-1)):
    for k,h in enumerate((1.02,-.7,-1.9)):
        a,b=y0+s*1.7*k,y0+s*1.7*(k+1); solido(x,min(a,b)-(.3 if k==0 and s>0 else 0),-3,x+.3,max(a,b)+(.3 if k==0 and s<0 else 0),h)
luz(6,112,(51.5,38),(51.5,45),(51.5,52),(58.5,45),(66.5,52)); luz(6,112,(58.5,38),(66.5,38),(66.5,45),(74,45),(74,52),(74,38),on=False)
luz(2.9,46,(41.5,30.5),(82,36),(82,48.5)); luz(2.9,46,(41.5,40),(41.5,52),on=False)

# 5 · Rellano: una tarima sin función al fondo de la que hay una puerta de casa.
aire('Rellano',36,6,0,60,20,3.4)
solido(46,6,0,60,20,.9); escalera('x+',44.5,9.4,46,16.6,0,.9,5)
solido(45.75,6,0,46,9.4,1.95); solido(45.75,16.6,0,46,20,1.95)
pilar(41,10.2,0,3.4,.9); solido(36,6,0,38.6,8.4,3.4); solido(52,6,.9,53,12.2,3.4); solido(52,16,.9,53,20,3.4); solido(52,12.2,3,53,16,3.4)
luz(3.4,64,(39.5,15),(48.5,13),(56.5,12)); luz(3.4,64,(44,8),(56.5,18),on=False)

# 6 · Casa: un piso normal. Su ventana da a una pared.
aire('Rellano',60,11,.9,63.8,12.6,3.2,True); aire('Casa',64,11,.9,91.8,12.6,3.4); puerta('Casa','x',11.8,63.8,.9)
aire('Casa',66,4,.9,75,10.8,3.4); aire('Casa',78,4,.9,84,10.8,3.4); aire('Casa',66,12.8,.9,73,18.4,3.4)
puerta('Casa','y',70.5,10.8,.9,False); puerta('Casa','y',80.4,10.8,.9); puerta('Casa','y',69,12.6,.9,False); puerta('Casa','x',11.8,91.8,.9)
aire('Falso',66.5,2.4,.9,74.5,3.6,3.4); ventana('Casa','y',69.2,71.8,3.6,4,1.8,3.0,3,2)
luz(3.4,52,(70.5,3)); luz(3.4,20,(87.5,11.8)); luz(2.9,10,(71,66)); luz(3.4,24,(76.5,11.8)); luz(3.4,16,(66.5,11.8));

# 7 · Patio: se sale por el portal a una calle. La calle también está dentro.
aire('Patio',92.3,2,0,122,24,8); aire('Fachada',92,2,0,92.3,24,8); aire('Calzada',102,2,-.15,109,24,0)
solido(92,10.4,0,93.4,13.2,.9,'Acera'); escalera('x-',93.4,10.4,94.6,13.2,0,.72,4,'Acera')
FACHADA=[]
for p in range(3):
    for y in (3.4,6.7,15,18.3,21.1):
        z=1.35+p*2.3
        aire('Fachada',91.72,y,z,92,y+1.5,z+1.35,True); FACHADA.append((y,z,p))
luz(8,150,(114.5,18)); luz(8,150,(98,8),(98,18),(106,12),(114.5,6),on=False)
aire('Tubo',104,24,0,107,30,2.5); luz(2.5,34,(105.5,28),rot=True); luz(2.6,14,(87.8,48.5))

# 8 · Cruce y escalera oscura que sube.
aire('Cruce',86,38,0,92,50,2.6); aire('Cruce',84,40.4,0,86,44,2.4,True); solido(86,38,0,87.2,39.8,2.6); solido(90.6,46.5,0,92,50,2.6)
luz(2.6,52,(89.5,42.5))
aire('Subida',86.5,50,0,88.9,56.5,5.7); escalera('y+',86.5,50.9,88.9,56.5,0,3.3,19)
aire('Altos',84,56.5,3.3,88.9,62.5,5.7); aire('Altos',44,58.5,3.3,84,62.5,5.7)
for x in (48,55,62,69,76): ventana('Altos','y',x,x+3.4,58,58.5,4.2,5.4,5,2)
for x in (53,67,81): solido(x,58.5,3.3,x+.6,59.1,5.7); solido(x,61.9,3.3,x+.6,62.5,5.7); solido(x,59.1,5.4,x+.6,61.9,5.7)
aire('Bajada',38.6,59,0,44,61.4,5.7); aire('Bajada',38,59,0,38.6,61.4,2.3,True); escalera('x+',38.8,59,44,61.4,0,3.3,19)
luz(5.7,44,(86.5,60.5)); luz(5.7,9,(58,60.5),(72,60.5),(48,60.5))

# 9 · Columnata: arcos hondos y una trama de pilares que se apaga hacia el este.
aire('Columnata',46,60,0,84,72,2.9)
for x in (50,57,64,71,78): arco('Columnata','y',x,58,60,2.6,1.36)
for x in (50.5,55.3,60.1,64.9,69.7,74.5,79.3):
    for y in (63.8,68.2): pilar(x,y,0,2.9,.95)
solido(82.6,60,0,84,65,2.9)
luz(2.9,58,(48.5,66),(57.5,66),(62.5,66)); luz(2.9,58,(67.5,66),(72,66),(77,66),(52.5,70),on=False)

# 10 · Medias: planta abierta cortada a media altura. Uno de los recintos no tiene entrada.
aire('Medias',8,66,0,40,94,2.75)
for b in ((12,70.6,20.2,70.85),(19.95,70.85,20.2,75.4),(24,80,29,80.25),(24,84.25,29,84.5),(24,80.25,24.25,84.25),(28.75,80.25,29,84.25),
          (13.5,90.8,26.2,91.05),(13.5,86.4,13.75,90.8),(17.6,86.4,17.85,90.8),(21.7,86.4,21.95,90.8),(25.95,86.4,26.2,90.8)): solido(b[0],b[1],0,b[2],b[3],1.15)
solido(29.6,69.4,0,33.4,71.8,2.75); solido(33.4,69.4,0,34.4,76.2,2.75); solido(14.6,78.6,0,15.8,84,2.75); solido(15.8,78.6,0,20,79.3,2.75)
solido(8,76.2,2.42,33.4,76.9,2.75); solido(33.5,84,0,40,85.4,2.75); solido(33.5,85.4,0,34.3,89.6,2.75)
for x,y in ((11,79.8),(23,76.55),(36.6,79.6),(30.6,90.4),(11,85.6)): pilar(x,y,0,2.75,.6)
luz(2.75,56,(10.5,68),(16.5,73),(24.5,73.5),(12.5,82),(22,82.5),(19.5,88.5),(31.5,79),(28.5,88)); luz(2.75,56,(24.5,68.5),(37.5,73),(37.5,90),(31.5,92.5),(10.5,92),on=False)

# 11 · Piscina seca, detrás de un pasillo sin luz.
aire('Piscina',46,78,0,66,96,3.6); aire('Piscina',50,83,-1.44,62,92.5,0)
escalera('x+',59.6,83,62,86,-1.44,0,8,'Suelo')
for y in (80.4,94.4):
    for x in (49,63): pilar(x,y,0,3.6,.7)
luz(3.6,66,(52.5,87.5),(59,87.5),frio=True); luz(3.6,66,(52.5,80.5),(59.5,94.5),on=False,frio=True)

# 12 · Lámparas: muchas iguales, encendidas para nadie.
aire('Lamparas',72,78,0,96,96,3.0)
for x in (72,95.4): solido(x,86.4,0,x+.6,87.6,3)
# Pasillo menguante: parece largo porque se encoge.
x=103
for k,(w,h) in enumerate(((3,2.4),(2.55,2.26),(2.15,2.14),(1.8,2.04),(1.5,1.96))): aire('Menguante',x,75.5-w/2,0,x+3.1,75.5+w/2,h); x+=3.1
luz(1.96,15,(116.75,75.5))

# 13 · Pozos: el suelo empieza a hundirse a cuadros y termina por faltar. Abajo hay salida.
aire('Pozos',92.5,30,0,118,60,3.2)
aire('Bajo',94,42.6,-3,114.6,58.4,-1)
for i in range(4):
    for j in range(5):
        x,y=95+5*i,33+5.2*j; aire('Pozos',x,y,(-.3,-.6,-1,-1,-1)[j],x+3.6,y+3.6,0)
        if j==1: solido(x,y,-.6,x+3.6,y+.7,-.3)
for i in range(3):
    for j in range(2): solido(98.6+5*i,47+5.2*j,-3,100+5*i,48.6+5.2*j,-1)
aire('Bajo',77,46.8,-3,94,49.2,-.8,True)
luz(3.2,70,(99.5,32),(109.5,37.5),(99.5,42.5),(104.5,53)); luz(3.2,70,(109.5,48),(114.5,58.5),(94.5,58.5),(114.5,32),on=False)

# 14 · Lo pequeño. Entre las zonas grandes hay pasillos de un metro y cuartos donde casi no cabes.
def cuarto(*b): aire('Angosto',*b)
def hueco(*b): aire('Angosto',*b,True)
# a) detrás de la columnata: se entra por una rendija y se sale al pasillo del este
hueco(84,69,0,87.2,70.3,2.2); cuarto(87.2,67.6,0,90,71.2,2.35); hueco(87.6,65.2,0,88.7,67.6,2.1); cuarto(85,63,0,88.7,65.2,2.25)
hueco(88.9,71.2,0,90,74,2.1); cuarto(86,74,0,90,77.2,2.3); hueco(90,68,0,93.2,69.1,2.05); cuarto(93.2,66.4,0,95.4,70.6,4.6)
hueco(90,75.4,0,94.3,76.5,2.1); cuarto(94.3,73.2,0,98,76.6,2.3); hueco(94.3,70.6,0,95.4,73.2,2.1); hueco(98,74,0,100,75.2,2.1)
hueco(95.4,69.4,0,97,70.5,2.05); cuarto(97,69.2,0,98.9,71.7,2.15)
luz(2.35,20,(88.6,69.5)); luz(2.25,9,(86.5,64)); luz(4.6,40,(94.3,68.5),rot=True); luz(2.3,16,(96,75)); luz(2.3,16,(88,75.5),on=False); luz(2.15,7,(98,70.5))
# b) trasteros entre las medias paredes y la piscina
hueco(40,73,0,41.6,74.1,2.1); cuarto(41.6,72,0,42.8,81,2.2); hueco(42.8,73.2,0,43.1,74.3,2.05); cuarto(43.1,72.6,0,45.4,75,2.2)
hueco(42.8,77.4,0,43.1,78.5,2.05); cuarto(43.1,76.6,0,45.4,79.6,2.2); cuarto(41.6,81,0,45.2,82.2,2.2); hueco(44,82.2,0,45.2,88,2.1); cuarto(40.6,88,0,45.2,91.4,2.3); hueco(45.2,89.6,0,46,90.8,2.1)
luz(2.2,14,(42.25,76.5),rot=True); luz(2.2,8,(44.3,73.8)); luz(2.2,12,(43.5,81.7)); luz(2.3,18,(42.5,89.7))
# c) una vuelta de cuartos mínimos entre el rellano y la gran sala
puerta('Angosto','x',23.5,61); cuarto(61.2,22.4,0,64,24.6,2.2); cuarto(64,21.4,0,67.4,25.6,2.3); hueco(65,20.6,0,66.1,21.4,2.05); cuarto(62.6,19,0,66.1,20.6,2.1)
hueco(67.4,24.4,0,69.6,25.5,2.1); cuarto(69.6,23.2,0,72,27,2.5); hueco(72,23.4,0,75.6,24.5,2.1); V.zona('Aseo',pared='Azulejo',suelo='Suelo',rodapie=False); aire('Aseo',75.6,21,0,78.6,25,2.3)
hueco(78.6,21.6,0,81,22.7,2.1); cuarto(81,21.6,0,82.2,27.6,2.2); hueco(81,27.6,0,82.2,28,2.2)
luz(2.3,18,(66,23.5)); luz(2.1,7,(64.2,19.8)); luz(2.5,16,(70.8,25)); luz(2.3,16,(77.2,23),frio=True); luz(2.2,8,(81.6,25),rot=True); luz(2.2,14,(62.5,23.5),on=False)
# d) junto a la entrada: un cuarto con puerta y un atajo bajo
puerta('Angosto','y',9.6,20); cuarto(8,20.2,0,11.4,22.6,2.2); hueco(22.8,20,0,23.9,20.4,2.05); cuarto(22.4,20.4,0,25.6,22.6,2.15); hueco(24.4,22.6,0,25.5,23,2.05)
luz(2.2,16,(9.7,21.5)); luz(2.15,12,(24,21.5))
# e) de la piscina a las lámparas sin pasar por ningún sitio grande
hueco(66,81,0,67,82.1,2.1); cuarto(67,80.4,0,69,84,2.2); hueco(67.8,84,0,68.9,88,2.05); cuarto(67,88,0,71,91,2.3); hueco(71,89,0,72,90.1,2.1)
luz(2.2,14,(68,82.3)); luz(2.3,7,(68.5,89.6))

# ================================================================ 15 · Las piscinas
# Todo de azulejo pequeño y blanco. La piscina seca es la antesala: detrás de ella el agua sigue ahí.
AGUA=[]; CLARABOYAS=[]; COLUMNAS=[]; FOCOS=[]
for n in ('Canal','Columnas','Pozo','Terrazas','Isla','Banos'): V.zona(n,pared='Gresite',suelo='Gresite',techo='Gresite',rodapie=False)
def vaso(zona,x0,y0,x1,y1,fondo,agua,z=0): aire(zona,x0,y0,fondo,x1,y1,z,True); AGUA.append((x0,y0,x1,y1,fondo,agua))
def claraboya(zona,x0,y0,x1,y1,z,watts,h=1.5): aire(zona,x0,y0,z,x1,y1,z+h,True); CLARABOYAS.append((x0,y0,x1,y1,z+h,watts))
def columna(x,y,z0,z1,r=.4775): COLUMNAS.append((x,y,z0,z1,r))
# Túnel desde la piscina seca: a mitad de camino el suelo ya está mojado
arco('Canal','y',56,96,103,2.6,1.3); vaso('Canal',54.7,98,57.3,102,-.3,-.12)
# Sala de las columnas, con el agua por la cintura
aire('Columnas',44,103,0,74,121,4.4); vaso('Columnas',47,106,71,118,-.95,-.15)
escalera('y-',53,106,59,107.8,-.95,0,6); escalera('x+',69.2,110.4,71,113.6,-.95,0,6)
for x in (51,59,67):
    for y in (110,115): columna(x,y,-.95,4.4)
for x in (49.5,57.5,65.5): claraboya('Columnas',x,108.5,x+3,115.5,4.4,1150)
# Pozo azul: casi a oscuras, honda, iluminada desde dentro
aire('Pozo',78,97.2,0,94,121,7); vaso('Pozo',80.5,101,92,121,-3.2,-.15); escalera('y-',80.5,101,82.3,106.8,-3.2,0,19)
arco('Pozo','x',112,74,78,2.6,1.5); ventana('Lamparas','y',80,83.4,96,97.2,.95,2.35,3,2)
for y in (104,109,114,119): FOCOS.append((92,y,-1.3,-1,34))
for y in (110,116): FOCOS.append((80.5,y,-1.3,1,34))
claraboya('Pozo',79,98,80.4,99.4,7,120)
# Terrazas: cuatro láminas de agua, cada una por encima de la anterior
aire('Terrazas',46,125,0,72,146,6.6)
for k in range(4):
    y=129+4*k; z=.6*(k+1); solido(46,y,0,72,y+4 if k<3 else 146,z); escalera('y+',46.6,y-1.2,49.4,y,z-.6,z,4)
for k in range(4):
    y=129.6+4*k; z=.6*(k+1); vaso('Terrazas',50.4,y,70,y+2.6,z-.5,z-.1,z); solido(69.4,y,z-.5,70,y+2.6,z-.25)
arco('Terrazas','y',50,121,125,2.2,1.4); arco('Terrazas','y',66,121,125,2.2,1.4)
for x in (52,60,68): claraboya('Terrazas',x,130,x+1.8,142,6.6,1150)
# Desde la última terraza, un pasillo que termina en el aire, sobre el agua honda
aire('Canal',72,142.6,2.4,86,144.4,4.7); aire('Canal',84,121,2.4,86,142.6,4.7)
# La isla
aire('Isla',94,128,0,116,148,5); vaso('Isla',95.2,129.2,114.8,146.8,-.5,-.12)
solido(102.4,129.2,-.5,108,129.7,-.25); solido(103.4,136.4,-.5,106.6,139.6,0); solido(104.2,135.9,-.5,105.8,136.4,-.25); claraboya('Isla',103.4,136.4,106.6,139.6,5,1050,2.4)
# Baños: lo pequeño también se ha inundado
puerta('Banos','y',101.5,90); aire('Banos',100.6,90.2,0,102.4,97.4,2.4); aire('Banos',94,98.4,0,97,99.8,2.2,True)
aire('Banos',97,97.4,0,103,103.4,2.7); vaso('Banos',98.4,99.4,101.6,102.4,-.7,-.12); escalera('x-',98.4,99.4,99.6,100.6,-.7,0,4)
aire('Banos',100,105,0,107,108,2.4); aire('Banos',99.2,106.2,0,100,107.3,2.1,True); aire('Banos',96,105.4,0,99.2,108.6,2.2)
vaso('Banos',96.3,105.7,98.4,108.3,-.5,-.1); solido(98.1,105.7,-.5,98.4,108.3,-.25)
aire('Banos',104,108,0,106.4,128,2.8); vaso('Banos',104,110,106.4,126,-.5,-.12); solido(104,110,-.5,106.4,110.4,-.25); solido(104,125.6,-.5,106.4,126,-.25)
for y in (112,117.5,123): claraboya('Banos',104.7,y,105.7,y+1,2.8,105,1)
# Vestuario y canal estrecho, por el lado de las medias paredes
puerta('Canal','y',33.2,94); aire('Canal',32,94.2,0,41,99.5,2.4); aire('Canal',38.5,99.5,0,40.7,108,2.3)
vaso('Canal',38.5,101,40.7,108,-.5,-.12); solido(38.5,101,-.5,40.7,101.4,-.25)
aire('Canal',37.5,104,-.5,38.5,105.2,2.1,True); escalera('x-',37.5,104,38.5,105.2,-.5,0,2); AGUA.append((38,104,38.5,105.2,-.25,-.12)); aire('Canal',31.6,102,0,37.5,107.4,2.5); vaso('Canal',32.8,103,36.2,106.4,-.8,-.12); escalera('x+',35,103,36.2,104,-.8,0,4)
luz(2.4,30,(36.5,97),frio=True); luz(2.3,16,(39.7,103),frio=True,rot=True); luz(2.5,26,(34.5,104.7),frio=True); luz(2.4,18,(101.5,94),frio=True,rot=True); luz(2.7,34,(100,100.8),frio=True); luz(2.4,18,(103,106.5),frio=True)
luz(2.2,12,(97.7,107),frio=True); luz(4.7,22,(78,143.5),(85,132),frio=True)

# ================================================================ 16 · Más amarillo, al noroeste
# Un hoyo con gradas y un televisor al fondo, mirado por nadie
aire('Norte',6,98,0,28,116,2.7)
for k in range(4): aire('Norte',11+k,101+k,-.3*(k+1),23-k,113-k,0,True)
solido(6,104,0,8.4,110,2.7); solido(24.8,98,0,28,103.4,2.7); solido(12.6,98,0,13.8,99.6,2.7); solido(6,115.2,2.4,28,116,2.7)
for x,y in ((9.6,100),(24.6,106.6),(10,114.4)): pilar(x,y,0,2.7,.7)
luz(2.7,90,(17,107)); luz(2.7,45,(26.8,109)); luz(2.7,40,(7.4,99.5)); luz(2.7,40,(21,99.8),(9.5,107),on=False)
# Escalera a un mirador ciego: solo sirve para ver el agua
V.zona('Mirador'); aire('Mirador',28,112,0,43.6,114,5.1); escalera('x+',28,112,33.2,114,0,2.7,16); solido(33.2,112,0,43.6,114,2.7); ventana('Mirador','x',112.2,113.8,43.6,44,3.55,4.3,2,1)
luz(5.1,50,(37,113))
# Pasillo de puertas: detrás de casi todas no hay nada
aire('Norte',6,117.4,0,30,119,2.3)
for x in (9,13,17,21,25): puerta('Norte','y',x,119,hoja=x!=21); aire('Norte',x-.8,119.2,0,x+.8,123 if x==21 else 120.8,2.3)
aire('Norte',14,123,0,28,132,2.6); solido(23.4,126.4,0,28,127.6,2.6); pilar(17.6,127.2,0,2.6,.6)
luz(2.3,16,(8.5,118.2),(19,118.2)); luz(2.6,55,(20,130.6)); luz(2.6,36,(25.5,125),(25.5,130.6)); luz(2.6,24,(16,125),on=False)

# Refuerzos: los grupos claros se ven desde lejos y dejan entre medias tramos en penumbra
luz(2.8,50,(22.5,11),(8.5,14)); luz(2.7,50,(13.5,30.5),(18.5,30),(25.5,42),(16.5,47),(9.5,59),(18.5,52.5),(25.5,52),(25.5,25.5))
luz(6,100,(58.5,52),(58.5,38),(74,52),(66.5,45)); luz(2.9,44,(41.5,46),(56,29.5),(70,29.5),(82,55))
luz(2.9,52,(52.5,62),(57.5,62),(48.5,70),(57.5,70),(53,66),(68,62)); luz(2.75,52,(37.5,68),(17,68),(31,74),(22,79.5),(10.5,77),(16,85),(26.5,82.3),(31.5,85),(37.5,82),(22,92.6))
luz(3.2,62,(94,37.5),(104.5,32),(109.5,32),(116.5,45),(94,55),(109.5,58.8),(99.5,58.8)); luz(3.4,56,(39.5,8.8),(49,17.5),(56.5,8))
luz(-1,30,(96.7,47.8),(106.7,53)); luz(-.8,24,(86,48)); luz(8,130,(98,8),(106,12)); luz(2.6,46,(88.8,40)); luz(3.6,60,(48.5,87),(63.5,86),frio=True)

# Vistas de control (ojo, objetivo)
VISTAS=dict(Tunel=((56,93.5,1.61),(56,104,1.2)),Columnas=((45.3,104.4,1.61),(68,116,.6)),Vado=((56,109,.7),(70,116,.9)),Pozo=((79.2,99,1.61),(89,116,-.8)),PozoAlto=((85,123,4.01),(86,108,-1)),VentanaPozo=((79.9,93.4,1.61),(82.6,99,1.1)),
 Terrazas=((58,126,1.61),(62,141,1.9)),TerrazaAlta=((70.8,145,4.01),(55,130,.3)),Isla=((105.2,128.6,1.61),(105,138,.6)),CanalAgua=((105.2,108.6,1.61),(105.2,126,.9)),Bano=((102.4,97.9,1.61),(98.5,102.5,-.2)),Banito=((99,105.8,1.61),(96.6,108,-.2)),Vestuario=((40.4,94.8,1.61),(34,99,.8)),Canal=((39.6,99.9,1.61),(39.4,108,.6)),
 Hoyo=((9.2,113.2,1.61),(18,106,-.8)),Mirador2=((41.2,113,4.31),(50,112.6,2.2)),Puertas=((6.6,118.6,1.61),(26,118.1,1.3)),Relojes=((20.4,125.2,1.61),(20.8,132,1.5)),Noclip1=((85.9,88,1.61),(88.2,89.8,.35)),Noclip2=((90.6,92.8,1.61),(92.4,96,1)),Noclip3=((75.6,84.4,1.61),(72,83,1.1)),Noclip4=((82.9,81.2,1.61),(85.6,82.2,2.2)),Rendija=((85.4,69.65,1.61),(90,69.4,1.3)),Alto=((93.5,66.8,1.61),(95,70.6,2.9)),Rincon=((88.3,65,1.61),(85.6,63.4,.7)),Trastero=((42.2,72.4,1.61),(42.2,81,1.2)),SofaCuarto=((44.9,88.4,1.61),(41.5,90.8,.6)),
 Mini=((64.4,25.2,1.61),(67.2,22.2,1)),Aseo=((76,24.6,1.61),(78.2,21.4,.6)),Nicho=((65.8,20.3,1.61),(63,19.5,.7)),Atajo=((25.2,22.3,1.61),(22.6,20.4,1.1)),Lampara2=((93,93,1.61),(76,84,.9)),Lampara3=((84.5,85.5,1.61),(79.5,95.5,1.6)),Cruzada=((97.2,71.4,1.61),(98.4,69.6,1.7)),Masas=((18.7,23.6,1.61),(20,42,1.2)),Tarima=((20.6,50,1.61),(10,57,1.3)),Entrada=((8.6,8.4,1.61),(22,17,1.2)),Penumbra=((33,28,1.61),(38,46,1.4)),
 Ventana=((36.4,37.6,1.61),(56,44,-.6)),Hondo=((46.3,33.6,1.61),(66,50,-.6)),Sillas=((73,52.5,-1.39),(50,45,-1.6)),Muro=((54.6,46.9,-1.39),(48,45,-1.3)),
 Altos=((52,60.8,4.91),(80,59.6,4.6)),Mirador=((63.7,59.4,4.91),(60,46,-2.5)),Rellano=((37.5,16.5,1.61),(56,11.5,1.6)),Casa=((65,11.8,2.51),(91,11.8,2.3)),
 Salon=((74.3,10,2.51),(68.5,4,1.7)),Dormitorio=((83.4,10.2,2.51),(79,4.6,1.5)),Portal=((93.5,11.8,2.51),(110,16,1.2)),Patio=((116,19.5,1.61),(92,10,3.2)),
 Cruce=((91.3,39,1.61),(87.4,52,1.9)),Columnata=((48,61.5,1.61),(76,67.5,1.2)),Arcos=((60.5,67,1.61),(56,56,1.2)),Medias=((9.2,67.4,1.61),(30,84,1)),Recinto=((22,85.9,1.61),(27,81.6,.6)),
 Piscina=((51.5,79.5,1.61),(60,90,-.6)),Lamparas=((73,79,1.61),(90,91,1.2)),Menguante=((103.3,75.5,1.61),(118,75.5,1.0)),
 Pozos=((94,31.3,1.61),(110,52,-.4)),Bajo=((97,45,-1.39),(112,56,-1.6)),Galeria=((92.5,48,-1.39),(77,48,-1.6)),Escalon=((87.7,49.4,1.61),(87.7,57,4.2)))
DESTINOS=dict(Columnas=(56,112,-.95),PozoFondo=(88,112,-3.2),PozoBorde=(93,115,0),Terraza=(60,144.6,2.4),Trampolin=(85,122.5,2.4),Isla=(104,137.2,0),CanalAgua=(105.2,118,-.5),Bano=(102.3,98.2,0),Banito=(98.8,106.8,0),Vestuario=(33,97,0),BanoOeste=(32.2,104.5,0),
 Hoyo=(17,105.4,-1.2),Mirador=(42.6,113,2.7),Relojes=(20,129,0),Armario=(13,120.2,0),Cuartito=(9,22,0),Atajo=(24,21.5,0),Rincon=(87.6,64.6,0),Alto=(94.3,68,0),Celda=(97.6,70.2,0),Trastero=(44.3,78,0),CuartoSofa=(43.8,89,0),Nicho=(65.4,19.8,0),Aseo=(77,22,0),Conducto=(68.3,86,0),Masas=(14,46.5,0),Tarima=(12,56,.54),Penumbra=(35,30,0),PaseoHondo=(43,45,0),Fondo=(56,38,-3),EscaleraEste=(76.2,54,-.5),Altos=(65,60.5,3.3),Bajada=(36,60.2,0),Rellano=(56,14,.9),Salon=(73,8,.9),
 Dormitorio=(82,9,.9),Cocina=(70,14,.9),Patio=(115,12,0),Tubo=(105.5,27,0),Columnata=(66,66,0),Medias=(22,84,0),Piscina=(56,88,-1.44),Lamparas=(76,82,0),Menguante=(116,75.5,0),Pozos=(94,50,0),Bajo=(97,50,-3),Cruce=(88,45,0))


# ================================================================ Bocas: por dónde se entra a cada sitio. Todas iguales, sin nada que avise.
for b in ((34.3,14,36,15.6),(41.5,20,43.1,21.7),(104.7,30,106.3,31.7),                                                             # casa
          (33,24.3,34.6,26),(28.3,51,30,52.6),(88.5,36.3,90.1,38),(76.2,72,77.8,73.7),(57,26.3,58.6,28),(32,64,33.6,65.7),          # gran sala
          (118,36,119.7,37.6),(100,60,101.6,61.7),(106,28.3,107.6,30),                                                             # pozos
          (44.3,89.6,46,91),(56,76.3,57.4,78),(76.2,76.3,77.8,78),(96,84,97.7,85.6),(26.3,112.2,28,113.8,'PISCINAS'),(44.3,126.5,46,128),   # piscinas y lámparas
          (26,17.4,27.7,19),(4.3,17.2,6,18.8),(6.3,39,8,40.6),(27,51,28.7,52.6),(22,62,23.6,63.7),                                 # entrada
          (6.3,71,8,72.6),(6.3,88.6,8,90.2),(40,78,41.7,79.6),(32,64.3,33.6,66,'MEDIAS'),(22,94,23.6,95.7,'MEDIAS'),                                 # medias paredes
          (102,103.3,103.6,105),(92.3,140,94,141.6,'ISLA'),                                                                               # isla
          (4.3,111.6,6,113.2),(10.4,96.3,12,98),(28,108.4,29.7,110,'HOYO'),                                                               # hoyo
          (6.4,115.7,7.8,117.4),(28,129,29.7,130.6),                                                                               # relojes
          (32.4,92.3,34,94,'VESTUARIO'),(100.7,88.3,102.3,90),(92.3,98.4,94,99.8,'BANO'),(101.3,74.8,103,76.2),                                       # vestuario, baños, menguante
          (82.3,69,84,70.3,'CUARTOS_A'),(100,74,101.7,75.2,'CUARTOS_A'),(38.3,73,40,74.1,'CUARTOS_B'),(46,89.6,47.7,90.8,'CUARTOS_B'),                                             # cuartos
          (59.3,22.8,61,24.2,'CUARTOS_C'),(81,28,82.2,29.7,'CUARTOS_C'),(64.3,81,66,82.1,'CUARTOS_E'),(72,89,73.7,90.1,'CUARTOS_E')): boca(*b)

# ================================================================ Lugar de cada sitio: recuadro local (x0,y0,x1,y1) y desplazamiento
REGIONES=dict(CUARTOS_A=((84,62.9,100,77.3),(98,20)), CUARTOS_B=((40,71.9,46,91.5),(24,88)), CUARTOS_C=((61,18.95,82.3,28),(50,-17)), CUARTOS_E=((66,80.3,72,91.1),(60,60)),
    ENTRADA=((4.2,5.9,28.8,63.8),(84,64)), CASA=((34.2,1.9,122.5,24.3),(-24,-1.2)), TUBO=((103.9,23.9,107.1,31.8),(-24,-1.2)), GRANSALA=((28.2,24.2,119.8,73.8),(96,8)), MENGUANTE=((101.2,73,119,78),(-61,15)),
    MEDIAS=((6.2,64.2,41.8,94),(14,-20)), HOYO=((4.2,96.2,28,116.1),(52,34)), RELOJES=((4.2,115.6,31,132.5),(-2,-16)), VESTUARIO=((31.55,93.9,41.1,108.4),(70,80)),
    BANO=((93.9,88.2,103.6,103.6),(64,0)), ISLA=((93.9,103.2,116.5,148.5),(-82,46)), PISCINAS=((26.2,76.2,97.8,147),(118,50)))
def region(x,y,x1=None,y1=None):
    x1=x if x1 is None else x1; y1=y if y1 is None else y1
    for n,((a,b,c,d),_) in REGIONES.items():
        if n=='GRANSALA' and x1<=42 and y>=65.9: continue   # eso ya es Medias
        if a<=x and x1<=c and b<=y and y1<=d: return n
    raise ValueError(('fuera de toda región',x,y,x1,y1))
def lugar(x,y,z=None,reg=None):
    d=REGIONES[reg or region(x,y)][1]; return (round(x+d[0],4),round(y+d[1],4)) if z is None else (round(x+d[0],4),round(y+d[1],4),z)

# El mar: 11 × 10 láminas de 20 m elegidas una a una. Letra = lámina, cifra = giro (0-3) o reflejo (4-7). Arriba, el norte.
MAR='''
A3 F1 C6 H2 B0 J5 D7 E4 I1 K0 G2
N0 G5 K2 A4 E1 F6 C3 N7 H0 B5 J2
D4 B7 I3 N1 J6 G0 A2 K5 E3 C1 F4
H1 E6 A0 F3 C5 D2 H7 B4 J0 N6 I2
K7 C0 J4 E2 G6 I5 N3 F0 A6 D1 H5
B2 I7 D0 H4 K1 A5 E7 C2 G3 J1 N4
F5 N2 E0 B6 D3 C7 J3 I0 H6 A1 K4
C4 H3 G1 I6 N5 E5 B1 A7 F2 D6 J7
J1 A5 K3 C2 F7 H0 G4 D5 I4 E2 B3
E4 D6 B0 G7 A3 N2 K6 H4 C0 I2 F1
'''
from laminas import leer
from pathlib import Path
import json
_c=Path(__file__).with_name('cortes.json'); CORTES=json.loads(_c.read_text()) if _c.exists() else []
ALTO=2.7; MURO=.6
_ops=[]; _props={z['n']:z for z in V.zonas}; _luces=LUCES[:]; LUCES[:]=[]
W=Volumen()
for j,fila in enumerate(MAR.split('\n')[1:-1][::-1]):
    for i,t in enumerate(fila.split()):
        W.aire(f'Mar{i}_{j}',20*i,20*j,0,20*i+20,20*j+20,ALTO)
        r,d,l=leer(t[0],int(t[1]))
        for b in r: W.solido(20*i+b[0],20*j+b[1],0,20*i+b[2],20*j+b[3],ALTO)
        for b in d: W.solido(20*i+b[0],20*j+b[1],2.25,20*i+b[2],20*j+b[3],ALTO)
        for x,y,on,rot in l: LUCES.append(dict(x=20*i+x,y=20*j+y,z=ALTO,watts=58*BRILLO if on else 58,on=on,rot=rot,frio=False,mar=True))
# tabiques sueltos que cortan las vistas largas, y bolsas sin entrada que se macizan (cerrado.json lo escribe previa.py)
for b in CORTES: W.solido(b[0],b[1],0,b[2],b[3],ALTO)
_f=Path(__file__).with_name('cerrado.json')
for b in (json.loads(_f.read_text()) if _f.exists() else ()): W.solido(b[0],b[1],0,b[2],b[3],ALTO)
# borde del mapa y huella maciza de cada sitio
for b in ((-1,-1,.5,201),(219.5,-1,221,201),(-1,-1,221,.5),(-1,199.5,221,201)): W.solido(b[0],b[1],0,b[2],b[3],ALTO)
_reg=[region(b[0],b[1],b[3],b[4]) for _,b,_ in V.ops]
for (z,b,m),n in zip(V.ops,_reg):
    if z:
        (x0,y0),(x1,y1)=lugar(b[0],b[1],reg=n),lugar(b[3],b[4],reg=n); W.solido(round(x0-MURO,2),round(y0-MURO,2),0,round(x1+MURO,2),round(y1+MURO,2),ALTO)
def _zona(n,reg):
    k=n+'@'+reg
    if k not in W.id: p=_props[n]; W.zona(k,p['pared'],p['suelo'],p['techo'],p['rodapie'])
    return k
for b in BOCAS:
    n=b[6] or region(b[0],b[1],b[3],b[4]); (x0,y0),(x1,y1)=lugar(b[0],b[1],reg=n),lugar(b[3],b[4],reg=n)
    W.aire('Boca@'+n,x0,y0,b[2],x1,y1,b[5],True)
_cajas={}
for z in V.zonas:
    for c in z['cajas']: _cajas.setdefault((z['n'],c),0)
for (z,b,m),n in zip(V.ops,_reg):
    (x0,y0),(x1,y1)=lugar(b[0],b[1],reg=n),lugar(b[3],b[4],reg=n)
    if z: k=V.zonas[z-1]['n']; W.aire(_zona(k,n),x0,y0,b[2],x1,y1,b[5],(k,b) not in _cajas)
    else: W.solido(x0,y0,b[2],x1,y1,b[5],m)
def _astillas():
    """Muros de menos de 19 cm que quedan donde una boca o un sitio corta un tabique por un canto."""
    W.construir(); X,Y,Z=W.ejes; k=int(np.searchsorted(Z,1.0,side='right')-1); L=[]
    for eje,(E,G) in enumerate(((X,W.g[:,:,k]),(Y,W.g[:,:,k].T))):
        s0=G==0
        for i in range(1,len(E)-1):
            for n in (1,2,3):
                if i+n>=len(E)-1 or E[i+n]-E[i]>.19: break
                m=s0[i:i+n].all(0)&~s0[i-1]&~s0[i+n]; O=Y if eje==0 else X
                for j in np.flatnonzero(m): L.append((E[i],O[j],E[i+n],O[j+1],int(G[i-1,j])) if eje==0 else (O[j],E[i],O[j+1],E[i+n],int(G[i-1,j])))
    return L
import numpy as np
ASTILLAS=_astillas()
for a,b,c,d,z in ASTILLAS: W.aire(W.zonas[z-1]['n'],float(a),float(b),0,float(c),float(d),2.2,True)
V=W; aire,solido=V.aire,V.solido
# las luces del mar que caen dentro de un sitio o de su muro se descartan
def _cabe(L):
    w,d=(.5,1.) if L['rot'] else (1.,.5); x,y=L['x'],L['y']; ok=True
    for z,b,m in _tapas:
        if b[0]<x+w/2+.1 and x-w/2-.1<b[3] and b[1]<y+d/2+.1 and y-d/2-.1<b[4]: return False
    return True
_tapas=[o for o in V.ops if o[0]==0 and o[1][5]==ALTO]
LUCES[:]=[L for L in LUCES if _cabe(L)]
_f=Path(__file__).with_name('refuerzo.json')   # luces.py: rincones que quedaban a oscuras
for x,y,rot in (json.loads(_f.read_text()) if _f.exists() else ()): LUCES.append(dict(x=x,y=y,z=ALTO,watts=58*BRILLO,on=True,rot=rot,frio=False,mar=True))
for L in _luces: x,y=lugar(L['x'],L['y']); LUCES.append(dict(L,x=x,y=y,mar=False))
def _lin(eje,c,p,reg):
    d=REGIONES[reg][1]; return (round(c+d[0],4),[round(v+d[1],4) for v in p]) if eje=='y' else (round(c+d[1],4),[round(v+d[0],4) for v in p])
def _r(eje,c,p): return region(c,p) if eje=='y' else region(p,c)
for k,(z,e,c,p0,p1,r,a,h) in enumerate(ARCOS):
    n=_r(e,c,(p0+p1)/2); c,(p0,p1)=_lin(e,c,(p0,p1),n); ARCOS[k]=(z+'@'+n,e,c,p0,p1,r,a,h)
for k,(e,c,p,z,h) in enumerate(PUERTAS): n=_r(e,c,p); c,(p,)=_lin(e,c,(p,),n); PUERTAS[k]=(e,c,p,z,h)
for k,(e,a,b,p0,p1,*o) in enumerate(VENTANAS): n=_r(e,(a+b)/2,(p0+p1)/2); a,(p0,p1)=_lin(e,a,(p0,p1),n) if 1 else 0; b=_lin(e,VENTANAS[k][2],(0,),n)[0]; VENTANAS[k]=(e,a,b,p0,p1,*o)
AGUA[:]=[(*lugar(a,b,reg=region(a,b,c,d)),*lugar(c,d,reg=region(a,b,c,d)),f,g) for a,b,c,d,f,g in AGUA]
CLARABOYAS[:]=[(*lugar(a,b),*lugar(c,d),z,w) for a,b,c,d,z,w in CLARABOYAS]
COLUMNAS[:]=[(*lugar(x,y),*o) for x,y,*o in COLUMNAS]; FOCOS[:]=[(*lugar(x,y),*o) for x,y,*o in FOCOS]
_t=lambda e,t:(lambda d:((e[0]+d[0],e[1]+d[1],e[2]),(t[0]+d[0],t[1]+d[1],t[2])))(REGIONES[region(e[0],e[1])][1])
VISTAS={k:_t(*v) for k,v in VISTAS.items()}
SPAWN=lugar(*SPAWN); MIRA=lugar(*MIRA)
SITIOS=[k for k in DESTINOS]; DESTINOS={k:lugar(*v) for k,v in DESTINOS.items()}
VISTAS.update(Mar1=((109,113,1.61),(102.1,117,1.35)),Mar2=((22.5,123,1.61),(14.5,123,1.35)),Mar3=((152.5,15.5,1.61),(158.2,21.2,1.35)),Mar4=((71,104.5,1.61),(71,96.5,1.35)),Mar5=((128,171.5,1.61),(134.9,167.5,1.35)),Mar6=((197.5,103.5,1.61),(205.2,101.4,1.35)),Mar7=((98,150,1.61),(90,150,1.35)),Mar8=((56,57.5,1.61),(62.9,61.5,1.35)),Mar9=((33.5,41,1.61),(41.5,41,1.35)))
_l={}
for L in LUCES:
    k=(round(L['x']),round(L['y']),L['z']); _l[k]=L if k not in _l or L['on'] else _l[k]
LUCES[:]=_l.values()
SONIDO=[lugar(*p) for p in ((59,112,1.5),(86,111,1),(60,135,2.5),(105,138,1.5),(39.6,104,1))]
VADO=[lugar(*p) for p in ((88,113),(83.2,107.6),(81.4,106.4),(81.4,99.4))]   # prueba de nado: del centro del pozo azul a la orilla
