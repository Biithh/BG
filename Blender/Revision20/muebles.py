# Lo que hay dentro de las salas (naves.py). Se ejecuta desde backrooms.py, con sus mismas funciones.
# Regla: o un conjunto que parece tener un motivo, o una cosa sola, o nada. Cada conjunto sale una vez y es lo que se recuerda de la sala.
import naves
def girado(fn,x,y,a=0,z=0,f=1):
    """Ejecuta fn en el origen y lo lleva a (x,y) girado a: múltiplos de 90 grados."""
    a=round(a/(math.pi/2))*math.pi/2; T=Matrix.Translation((x,y,z))@Matrix.Rotation(a,4,'Z'); par=round(a/(math.pi/2))%2
    SITIO[:]=[x,y]; v0={k:len(b.verts) for k,b in GEO.items()}; c0,p0,o0=len(COLL),len(POINTS),len(PH_OBJS); fn()
    for k,b in GEO.items():
        for q in list(b.verts)[v0.get(k,0):]: q.co=T@q.co
    for q in COLL[c0:]:
        p=T@Vector(q[:3]); q[0],q[1],q[2]=p
        if par: q[3],q[4]=q[4],q[3]
    POINTS[p0:]=[(*(T@Vector((X,Y,h))),w*f,c) for X,Y,h,w,c in POINTS[p0:]]
    for o in PH_OBJS[o0:]: o.matrix_world=T@(o.matrix_world if o.parent or o.name.split('.')[0] not in ('Sofa','Colchon') else o.matrix_basis)
    SITIO[:]=[0,0]
OCUPADO=[]; PASOS=[(e,c,p) for e,c,p,z,h in mapa.PUERTAS]; PUESTOS=[]
def _cabe(b,x,y,w,d,z,pared=None):
    if x-w/2<b[0]+.05 or x+w/2>b[2]-.05 or y-d/2<b[1]+.05 or y+d/2>b[3]-.05: return False
    X,Y=np.meshgrid(np.linspace(x-w/2,x+w/2,max(3,int(w/.3)+1)),np.linspace(y-d/2,y+d/2,max(3,int(d/.3)+1)))
    k=lambda h:V.en(X,Y,np.full(X.shape,z+h))
    if (k(-.05)>0).any() or any((k(h)==0).any() for h in (.1,1,1.9)): return False
    if any(abs(x-a)<(w+W)/2+.5 and abs(y-c)<(d+D)/2+.5 for a,c,W,D in OCUPADO): return False
    if any(abs(x-q[0])<(w+q[3])/2+.1 and abs(y-q[1])<(d+q[4])/2+.1 and q[2]+q[5]/2>z and q[2]-q[5]/2<z+2 for q in COLL): return False
    if any(abs(x-(c if e=='y' else p))<w/2+1.3 and abs(y-(p if e=='y' else c))<d/2+1.3 for e,c,p in PASOS): return False
    if pared is not None:       # detrás tiene que haber muro en toda la anchura
        nx,ny=pared; t=np.linspace(-.5,.5,9); hx,hy=(np.full(9,x+nx*(w/2+.25)),y+t*d) if nx else (x+t*w,np.full(9,y+ny*(d/2+.25)))
        if any((V.en(hx,hy,np.full(9,z+h))>0).any() for h in (.4,1.2,1.9)): return False
    return True
def _busca(n,fx,fy,w,d,pared=None):
    b=naves.NAVES[n]['b']; X,Y=b[0]+(b[2]-b[0])*fx,b[1]+(b[3]-b[1])*fy
    P=sorted(((x,y) for x in np.arange(b[0]+.1,b[2],.25) for y in np.arange(b[1]+.1,b[3],.25)),key=lambda p:math.hypot(p[0]-X,p[1]-Y))
    for x,y in P:
        for z in (0,.6,1.2,-1.05,3.0):
            if _cabe(b,x,y,w,d,z,pared): return float(x),float(y),z
    return None
def pon(n,fx,fy,w,d,fn,a=0,f=1):
    """En medio de la sala, lo más cerca posible de (fx,fy). w y d son lo que ocupa sin girar."""
    par=round(a/(math.pi/2))%2; W,D=(d,w) if par else (w,d); q=_busca(n,fx,fy,W,D)
    if not q: print('NO CABE',n,fn.__name__); return
    girado(fn,q[0],q[1],a,q[2],f); OCUPADO.append((q[0],q[1],W,D)); PUESTOS.append((n,fn.__name__,*q))
def pared(n,lado,t,w,d,fn,f=1):
    """Pegado al muro norte, sur, este u oeste, mirando a la sala."""
    a={'n':math.pi,'s':0,'e':math.pi/2,'o':-math.pi/2}[lado]; W,D=(w,d) if lado in 'ns' else (d,w); nx,ny={'n':(0,1),'s':(0,-1),'e':(1,0),'o':(-1,0)}[lado]
    fx,fy={'n':(t,1),'s':(t,0),'e':(1,t),'o':(0,t)}[lado]; q=_busca(n,fx,fy,W,D,(nx,ny))
    if not q: print('NO CABE',n,fn.__name__); return
    girado(fn,q[0],q[1],a,q[2],f); OCUPADO.append((q[0],q[1],W,D)); PUESTOS.append((n,fn.__name__,*q))
h_=math.pi/2
# ---- conjuntos, siempre alrededor del origen y mirando a +y
def tertulia(): sofa(0,-1.7,0,k='Pana'); sofa(0,1.7,math.pi,k='TerciopeloOcre'); coffee_table(-.65,-.35,.65,.35); lampara(1.75,-1.7); ph('ArmChair_01',-2.1,0,-h_+.15,hmax=.9)
def fila_sofas():
    for i in range(5): sofa(-5+2.5*i,0,0 if i!=3 else math.pi,k='Pana',seats=2)
def esquina_tv(): ph('television_02',0,1.5,math.pi,z=0); ph('ArmChair_01',-.2,-1.1,.1,hmax=.9); lampara(1.2,-1.2)
def oficina():
    for i in range(3):
        for j in range(2):
            x,y=-3.2+3.2*i,-1.5+3*j; ph('metal_office_desk',x,y,math.pi,hmax=.8)
            if (i,j)!=(1,1): office_chair(x+.1,y-.95,.2*i-.1); COLL.append([x+.1,y-.95,.5,.6,.6,1])
def pupitres():
    for i in range(4):
        for j in range(4):
            if (i,j)==(2,1): continue
            x,y=-2.7+1.8*i,-2.7+1.7*j; ph('SchoolDesk_01',x,y+.45,math.pi); ph('SchoolChair_01',x,y-.2,0 if (i,j)!=(3,3) else math.pi)
def comedor():
    for y in (-1.6,1.6):
        mesa(0,y,4.4,.96)
        for i in range(5): silla(-1.7+.85*i,y-.85,0); silla(-1.7+.85*i,y+.85,math.pi)
def mesa_larga():
    mesa(0,0,6,1.0); silla(-3.6,0,-h_); silla(3.6,0,h_); taza(-2.4,.1); taza(2.4,-.1)
def biblioteca():
    for j in range(4): bank(-1.7,-3.3+2.2*j,3); bank(1.7,-3.3+2.2*j,3)
def biblioteca_corta():
    for j in range(2): bank(-1.7,-1.1+2.2*j,3); bank(1.7,-1.1+2.2*j,3)
def librerias():
    for i in range(4): ph('wooden_bookshelf_worn',-2.4+1.6*i,0,0)
def cajas():
    for x,y,z,a in ((0,0,0,.1),(.62,.1,0,.3),(.2,.05,.42,.7),(-.8,.4,0,1.1),(1.5,-.6,0,.5),(-.4,-.9,0,.2),(.9,.95,0,1.4)): ph('cardboard_box_01',x,y,a,z=z)
    papers(0,-.6,22,.8)
def papeleo(): papers(0,0,46,1.1); office_chair(.9,.5,2.2); COLL.append([.9,.5,.5,.6,.6,1])
def espera():
    for i in range(6): silla(-2.6+1.04*i,0,0)
def espera_larga():
    for i in range(4): ph('painted_wooden_bench',-4.2+2.8*i,0,0,hmax=.6)
def corro():
    for i in range(9): a=2*math.pi*i/9; silla(1.75*math.sin(a),-1.75*math.cos(a),a+math.pi)     # en corro y de espaldas
def bebedero(): water_cooler(-.4,0); ph('metal_trash_can',.5,0,0)
def recepcion(): mostrador(0,0,5); office_chair(.6,1.25,math.pi); COLL.append([.6,1.25,.5,.6,.6,1]); papers(-1,1.4,8,.3)
def dormitorio():
    for i in range(5):
        for j in range(2):
            if (i,j)!=(3,0): bed(-4.4+2.2*i,-1.6+3.2*j,0 if j==0 else math.pi)
def cama(): bed(0,0,0); lampara(1.1,-.8)
def cama_desnuda(): ph('old_bed_frame',0,0,0,hmax=1.0)
def macetas():
    for i,(x,y) in enumerate(((0,0),(.7,.3),(-.6,.5),(.2,-.8),(1.1,-.5),(-1,-.4),(.4,1.1),(-.3,1.3))): ph(('potted_plant_01','potted_plant_02')[i%2],x*1.25,y*1.25,i*.9)
def maceta(): ph('potted_plant_01',0,0,0)
def almacen():
    pallet(-1.2,0,0,0); COLL.append([-1.2,0,.08,1.3,.9,.16]); pallet(-1.2,0,0,.145); pallet(-1.15,.03,0,.29); ph('hand_truck',.4,.2,.3); ph('plastic_crate_03',1.3,0,.1); ph('plastic_crate_03',1.35,.7,.4); ph('Barrel_01',1.9,-.6,0)
def baldas():
    for i in range(3): ph('steel_frame_shelves_01',-2+2*i,0,0)
def veladores():
    for x,y in ((-1.9,-1.7),(1.8,-1.5),(-1.6,1.8),(2,1.7)): girado_local(lambda:cafe(0,0,2 if x<0 else 3,x>0),x,y)
def girado_local(fn,x,y):
    v0={k:len(b.verts) for k,b in GEO.items()}; c0,o0=len(COLL),len(PH_OBJS); fn()
    for k,b in GEO.items():
        for q in list(b.verts)[v0.get(k,0):]: q.co+=Vector((x,y,0))
    for q in COLL[c0:]: q[0]+=x; q[1]+=y
    for o in PH_OBJS[o0:]: o.matrix_world=Matrix.Translation((x,y,0))@o.matrix_world
def coche(): ph('covered_car',0,0,0)
def taburetes():
    for i in range(6): ph('bar_chair_round_01',-3+1.2*i,0,0)
def sillon_solo(): ph('mid_century_lounge_chair',0,0,.35); lampara(1.1,-.2)
def silla_sola(): silla(0,0,.6)
def escritorio(): ph('metal_office_desk',0,.4,math.pi,hmax=.8); office_chair(.1,-.6,0); COLL.append([.1,-.6,.5,.6,.6,1]); lampara(1.4,.5)
def cabina(): ph('korean_public_payphone_01',0,0,0)
def maniquies():
    for x,y,a in ((-1.5,0,0),(-.7,.2,.1),(.1,-.1,-.1),(.9,.1,0),(1.8,.4,2.9)): mannequin(x,y,a)
def carrito(): ph('CoffeeCart_01',0,0,0)
def neumaticos():
    for x,y,z in ((0,0,0),(.9,.2,0),(.35,.95,0)): ph('old_tyre',x,y,x,z=z)
def tumbadas():
    for x,y,a in ((-1.5,0,.3),(-.4,.6,2),(.5,-.5,4),(1.4,.5,1.2),(.2,1.5,5.2),(-1.1,-1.2,3),(1.6,-1.1,.2)): plastic_chair(x,y,a,tilt=True); COLL.append([x,y,.3,.8,.8,.6])
def lamparas3(): lampara(-.8,0); lampara(0,.3); lampara(.9,-.1)
def comoda(): ph('drawer_cabinet',0,0,0)
def expendedoras():
    for i in range(3): vending(-1.2+1.2*i,0,0)
def cartel(): ph('WetFloorSign_01',0,0,.4)
# ---- reparto a mano. Las salas que no salen aquí están vacías a propósito.
C,P=pon,pared
P('a1','o',.5,2.6,2.2,cama); C('a2',.55,.5,6,6.4,comedor); P('a3','n',.3,5,.9,espera); C('a4',.6,.55,2.6,2.6,tumbadas)
C('a6',.4,.75,11.6,1.2,fila_sofas); C('a6',.85,.2,1.4,1.4,maceta); C('a7',.5,.5,8,1,taburetes); C('a8',.7,.35,5.2,5.4,tertulia)
C('a9',.25,.6,5,5,macetas); C('a9',.8,.5,2.6,1.6,escritorio); C('a10',.5,.12,4,1.4,maniquies); C('a11',.55,.7,8.4,8,biblioteca); P('a11','e',.2,2,.9,bebedero)
P('e1','n',.6,5.6,.9,espera); C('e2',.5,.3,2.6,3.6,esquina_tv); C('e3',.4,.55,5.4,2.6,recepcion); C('e4',.08,.5,1,1,silla_sola); C('e5',.4,.6,3.4,2.4,almacen)
C('e6',.8,.75,10.4,1.4,espera_larga); C('e7',.5,.5,4.2,4.2,corro); P('e8','s',.5,7,.8,librerias); C('e9',.5,.55,11,6.2,dormitorio); C('e9',.7,.15,5.2,5.4,tertulia)
C('n1',.35,.5,1.6,2.2,cama_desnuda); C('n2',.7,.5,8.4,7.6,pupitres); C('n3',.6,.25,8,2,mesa_larga); C('n4',.55,.35,5,2.4,coche); P('n4','s',.8,2,.9,bebedero)
P('n5','n',.2,1.6,.9,comoda); C('n6',.5,.5,8,1,taburetes); C('n7',.25,.5,10,5.6,oficina); C('n7',.8,.3,2.6,2,papeleo); C('n8',.5,.5,2.6,2,sillon_solo); C('n9',.2,.7,2.8,2.4,cajas)
C('m1',.3,.7,5.6,5.6,veladores); C('m2',.5,.5,1.4,1.4,maceta); C('m3',.5,.3,2.4,1.4,lamparas3); C('m4',.6,.4,2.6,2.6,tumbadas); C('m5',.5,.5,7,2,mesa_larga); C('m6',.8,.15,3.4,2.4,almacen); P('m7','n',.4,4,1.2,expendedoras); P('m8','n',.4,3,2.6,esquina_tv)
C('w1',.2,.5,5.6,5.6,veladores); C('w2',.5,.6,10,5.6,oficina); C('w3',.75,.4,5.2,5.4,tertulia); P('w4','n',.5,1.4,1,cabina); C('w5',.4,.4,2.8,2.4,cajas); P('w5','e',.6,5.6,.9,espera)
C('w6',.6,.5,7.6,7.6,pupitres); C('w7',.12,.2,1.2,1.2,maceta); C('w8',.6,.5,3,3,neumaticos); C('w9',.6,.3,8.4,4,biblioteca_corta); C('w10',.5,.3,6,6.4,comedor); P('w10','s',.8,2,.9,bebedero); C('w11',.5,.55,1.2,1.2,silla_sola)
C('w12',.5,.12,2.6,2,sillon_solo); P('w13','n',.7,1.6,.9,comoda); C('w14',.7,.6,2.6,2,papeleo); C('w15',.5,.5,5.4,2.6,recepcion); C('w16',.5,.4,1.2,1.2,cartel); C('w17',.85,.85,2.6,1.6,escritorio); C('w18',.5,.6,8.4,8,biblioteca)
C('w19',.35,.4,4.2,4.2,corro); C('w20',.45,.6,2.2,1.4,carrito); C('w21',.5,.5,11.6,1.2,fila_sofas); C('w21',.8,.3,2.4,1.4,lamparas3); P('w22','e',.7,6,.9,baldas); C('w23',.8,.5,5.2,5.4,tertulia); P('w24','n',.5,2.6,2.2,cama)
C('w25',.6,.5,6,6.4,comedor); C('w26',.5,.5,1.2,1.2,silla_sola); C('w27',.5,.7,2.8,2.4,cajas); C('w28',.5,.45,8.4,8,biblioteca); C('w28',.85,.8,4,1.4,maniquies); P('w29','n',.7,10.4,1.4,espera_larga); C('w29',.3,.4,5,5,macetas)
C('w30',.2,.2,3,2.6,esquina_tv); C('w31',.5,.5,8,1,taburetes); C('w32',.5,.6,1.2,1.2,maceta); C('w33',.45,.6,11,6.2,dormitorio); P('w34','s',.4,1.3,.8,comoda); C('w35',.5,.5,5.6,5.6,veladores); C('w36',.5,.6,2.6,1.6,escritorio); C('e10',.5,.6,3,3,neumaticos)
print('Conjuntos',len(PUESTOS))
# lo que se ha ido alejando de cada conjunto: una o dos piezas iguales a unos metros
def silla_ida(): silla(0,0,1.9)
def silla_caida(): plastic_chair(0,0,.8,tilt=True); COLL.append([0,0,.3,.8,.8,.6])
def silla_oficina(): office_chair(0,0,2.4); COLL.append([0,0,.5,.6,.6,1])
def silla_clase(): ph('SchoolChair_01',0,0,2.2)
def hojas(): papers(0,0,14,.5)
def caja(): ph('cardboard_box_01',0,0,.5)
def cajas2(): ph('cardboard_box_01',0,0,.2); ph('cardboard_box_01',.05,.02,.9,z=.42); ph('cardboard_box_01',.7,.2,1.3)
def lampara_ida(): lampara(0,0)
def estante(): bank(0,0,1.6)
def sofa_ido(): sofa(0,0,0,k='TerciopeloOcre',seats=2)
def taburete(): ph('bar_chair_round_01',0,0,.4)
def papelera(): ph('metal_trash_can',0,0,0)
def cajon(): ph('plastic_crate_03',0,0,.3)
def rueda(): ph('old_tyre',0,0,.3)
IDAS=dict(comedor=(silla_ida,silla_caida),tumbadas=(silla_ida,),fila_sofas=(sofa_ido,lampara_ida),taburetes=(taburete,papelera),tertulia=(lampara_ida,caja),macetas=(maceta,),escritorio=(silla_oficina,hojas),maniquies=(caja,),
 biblioteca=(estante,cajas2,hojas),biblioteca_corta=(estante,caja),espera=(silla_ida,papelera),esquina_tv=(silla_ida,),recepcion=(silla_oficina,hojas),almacen=(cajas2,cajon),espera_larga=(papelera,),corro=(silla_ida,),librerias=(cajas2,hojas),
 dormitorio=(lampara_ida,silla_ida),pupitres=(silla_clase,hojas),mesa_larga=(silla_caida,),bebedero=(silla_ida,),oficina=(silla_oficina,hojas,caja),papeleo=(silla_oficina,cajas2),veladores=(silla_ida,papelera),expendedoras=(papelera,silla_caida),neumaticos=(rueda,),baldas=(cajas2,),cajas=(caja,hojas),carrito=(taburete,))
for i,(n,g,x,y,z) in enumerate(PUESTOS[:]):
    b=naves.NAVES[n]['b']
    for j,fn in enumerate(IDAS.get(g,())):
        a=2.4*i+2.1*j+.5; r=5.5+1.7*((i+j)%3); fx,fy=((x+r*math.cos(a)-b[0])/(b[2]-b[0]),(y+r*math.sin(a)-b[1])/(b[3]-b[1])); fx,fy=min(max(fx,.08),.92),min(max(fy,.08),.92)
        w=dict(estante=1.7,sofa_ido=1.9,cajas2=1.7,hojas=1.4).get(fn.__name__,.9); pon(n,fx,fy,w,1.1,fn,((i+j)%4)*h_)
print('Con sueltos',len(PUESTOS))
# barandillas de roble de galerías, tarimas y medios muros
NEWEL_TOP=False
for x0,y0,x1,y1,z in mapa.BARANDAS:
    if abs(x1-x0)+abs(y1-y0)<.5: continue
    SITIO[:]=[(x0+x1)/2,(y0+y1)/2]; girado(lambda:rail(0,0,abs(x1-x0)+abs(y1-y0),0,0),x0,y0,0 if y0==y1 else h_,z)

# vistas de control de las salas: desde la esquina más despejada hacia lo que hay dentro
for n in 'a2 a4 a6 a7 a9 a11 e3 e4 e6 e8 e9 n1 n2 n4 n7 m1 m4 m5 w1 w2 w3 w10 w11 w17 w18 w19 w22 w23 w28 w29 w31 w33 w35'.split():
    b=naves.NAVES[n]['b']; q=next((q for q in PUESTOS if q[0]==n),None); T=(q[2],q[3],q[4]+.7) if q else ((b[0]+b[2])/2,(b[1]+b[3])/2,1.); M_=[]
    for i in range(9):
        for j in range(9):
            x,y=b[0]+1.2+(b[2]-b[0]-2.4)*i/8,b[1]+1.2+(b[3]-b[1]-2.4)*j/8; d=math.hypot(x-T[0],y-T[1])
            if d<5 or V.en(x,y,.1)==0 or V.en(x,y,-.05)>0 or V.en(x,y,1.6)==0 or any(abs(x-c[0])<c[3]/2+.5 and abs(y-c[1])<c[4]/2+.5 for c in COLL): continue
            t_=np.linspace(0,1,60); ok=(V.en(x+(T[0]-x)*t_,y+(T[1]-y)*t_,1.61+(T[2]-1.61)*t_)>0).mean(); M_.append((ok*20-abs(d-11),x,y))
    if M_: _,x,y=max(M_); mapa.VISTAS['N_'+n]=((float(x),float(y),1.61),tuple(map(float,T)))
