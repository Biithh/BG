# Naves: todo lo que hay entre los sitios memorables. Cada fila es una sala de verdad, con su planta, su altura y su forma.
# No hay paredes sueltas: lo que divide una sala es siempre arquitectura (pilares, arcadas, niveles, galerías, cuartos).
# Las familias se repiten a propósito en puntos alejados del mapa: la forma de una sala no dice dónde estás; lo que hay dentro, sí.
# nombre x0 y0 x1 y1 alto tipo eje luz papel
# tipo: S lisa · P pilares · A arcada · H hundida · G galería alta · N nichos · C cuarto dentro · T tarima · B bahías · V ventanal
# K techo escalonado · E escalinata · X cruz · M pasaplatos · L cuarto en esquina · Z medios muros · Y muro escalonado
# luz: t toda · m media · i una isla de luz · p casi a oscuras
TABLA='''
a1  100 1   109.5 11.5 2.7 S x i Papel
a2  100 13  122.5 30.5 3.4 P x m Papel
a3  124 13  141 30.5   4.2 N y t Papel
a4  134 1   158 12     2.7 B x m Papel
a5  142 13  158 30.5   3.4 H y m Papel
a6  159 1   187 18     4.2 A x t Papel
a7 159 19 187 30.5 2.7 M x i Papel
a8  188 1   200 30.5   3.4 V y m Papel
a9 201 1 239 14 5.7 K x m Papel
a10 201 15  217 30.5   3.4 C y m Papel
a11 218 15  239 44     5.7 G y t Papel
e1  217.5 45 239 62    3.4 A y m Papel
e2  217.5 63 226 83    2.7 S y p Rayas
e3 227 63 239 92 3.4 L y m Papel
e4  200 84  226 104    4.2 H x t Papel
e5  227 93  239 117    2.7 B y i Papel
e6 200 105 226 126.5 3.4 E x m Papel
e7  217.5 127.5 239 146 3.4 P x p Papel
e8 217.5 147 239 170 3.4 X y t Papel
e9  217.5 171 239 196  5.7 G y m Papel
n1 1 196 24 219 3.4 Z y m Papel
n2  25  196 50 219     4.2 A y t Papel
n3  51  196 78 219     3.4 T x m Papel
n4  79  197.5 112 219  5.7 G x t Papel
n5  113 204 135 219    3.4 V x i Papel
n6 136 198 161 219 3.4 M x m Papel
n7 162 198.5 190 219 4.2 E x m Papel
n8  191 198.5 214 219  3.4 H x t Papel
n9  215 198.5 239 219  3.4 C x p Papel
m1  114.5 83 138 100   3.4 A x m Papel
m2  139 83  156.5 104  4.2 H y m Papel
m3  171 83 180.5 108 2.7 V y m Papel
m4 182 98.5 199 126.5 4.2 Z y m Papel
m5  114.5 101 138 127  3.4 P y t Papel
m6  139 105 157 127    3.4 C y i Papel
m7 158 109.5 181 126.5 3.4 A x t Papel
e10 187 70.5 216 82     3.4 B x m Papel
m8  113.5 70 123 82     2.7 S x t Papel
w1 1 24.5 24 42.5 5.7 K x m Papel
w2  25  24.5 50 42.5   5.7 G x m Papel
w3 51 24.5 79 42.5 4.2 L x t Papel
w4  84.5 24.5 99 45    2.7 B y m Papel
w5  100 32 122.5 50    4.2 N x m Papel
w6  1   43.5 18.8 73   3.4 A y i Papel
w7  57.5 43.5 83 60    3.4 H x t Papel
w8  84  46  99 68.5    3.4 P y p Papel
w9  100 51 122.5 68.5  3.4 A x t Papel
w10 57.5 61 83 84      5.7 G x t Papel
w11 1 75.5 22 98.5 3.4 X y m Papel
w12 23  75.5 38.5 98.5 3.4 C y m Papel
w13 39.5 75.5 56.5 87  2.7 S x t Lunares
w14 39.5 94 56.5 110   3.4 V x m Papel
w15 58 85 86.5 105   3.4 P x t Papel
w16 30  99.5 38.5 128  2.7 S y m Papel
w17 39.5 111 60 128.5  3.4 H y m Papel
w18 61  106 86.5 128.5 4.2 N x p Papel
w19 1 118 29 133 3.4 Y x t Papel
w20 1 134 29 148 2.7 Z x p Papel
w21 30  129.5 55 148   5.7 G x m Papel
w22 36  149 54 170     3.4 T y m Papel
w23 36 171 62.5 195 3.4 E x i Papel
w24 55  152 62.8 170   2.7 S y m Rayas
w25 72  152 98 172     3.4 A x m Papel
w26 72  173 100 196    4.2 H x t Papel
w27 81.5 130 98 151    2.7 B y t Papel
w28 99  129.5 125 150  5.7 G x m Papel
w29 99  151 124.5 173  4.2 N x t Papel
w30 126.5 153 145 173  3.4 C y m Papel
w31 133.5 128.5 160.5 151 2.7 M x m Papel
w32 146.5 152 160.5 161 2.7 S x p Papel
w33 112.5 174.5 135 203 3.4 Y y m Papel
w34 101.5 189.5 111.5 196.5 2.7 S x t Papel
w35 136 174 160.5 197 4.2 H x m Papel
w36 64  181 71 195     2.7 S y t Papel
'''
import math
NAVES={}
for f in TABLA.strip().split('\n'):
    n,*r=f.split(); NAVES[n]=dict(n=n,b=tuple(map(float,r[:4])),h=float(r[4]),t=r[5],e=r[6],l=r[7],p=r[8])

def montar(m):
    """m es el módulo mapa ya con todos los sitios en su lugar."""
    A,Sd=m.V.aire,m.V.solido; BAR=m.BARANDAS; q=lambda v:round(v*2)/2
    ob=[(o[1],) for o in m.V.ops if o[0]]
    mal=[(n,b) for n,s in NAVES.items() for (b,) in ob if b[0]<s['b'][2]+.25 and s['b'][0]-.25<b[3] and b[1]<s['b'][3]+.25 and s['b'][1]-.25<b[4]]
    for n,b in mal: print('SOLAPE',n,[round(v,1) for v in b])
    def pil(x,y,z0,z1,a=.8):
        Sd(x-a/2,y-a/2,z0,x+a/2,y+a/2,z1); c=a/2+.08; Sd(x-c,y-c,z0,x+c,y+c,z0+.24); Sd(x-c,y-c,z1-.2,x+c,y+c,z1)
    def cj(e,u0,v0,z0,u1,v1,z1,mat=None):   # caja en ejes de la sala: u a lo largo, v a lo ancho
        Sd(*((u0,v0,z0,u1,v1,z1) if e=='x' else (v0,u0,z0,v1,u1,z1)),mat)
    def reparto(a,b,paso): n=max(1,round((b-a)/paso)); return [a+(b-a)*(i+.5)/n for i in range(n)],(b-a)/n
    for k,(n,s) in enumerate(NAVES.items()):
        x0,y0,x1,y1=s['b']; h=s['h']; e=s['e']; Z='Nave_'+n
        m.V.zona(Z,pared=s['p'],techo='Techo'); A(Z,x0,y0,0,x1,y1,h)
        u0,v0,u1,v1=(x0,y0,x1,y1) if e=='x' else (y0,x0,y1,x1); L,W=u1-u0,v1-v0; otro='y' if e=='x' else 'x'; lado=k%2; s['uv']=(u0,v0,u1,v1)
        XY=lambda u,v:(u,v) if e=='x' else (v,u)
        if s['t']=='P':
            us,_=reparto(u0,u1,5.5); vs,_=reparto(v0,v1,5.5)
            for i,u in enumerate(us):
                for j,v in enumerate(vs):
                    if k%3==1 and 0<i<len(us)-1 and 0<j<len(vs)-1: continue      # solo el anillo: centro despejado
                    if k%3==2 and (i>=len(us)/2): continue                      # solo media sala
                    pil(*XY(q(u),q(v)),0,h if k%3!=2 else 2.7,(.7,.9)[k%2])
            if k%3==2 and h>3: cj(e,u0,v0,2.7,q((u0+u1)/2),v1,h)
            if k%3!=2: Sd(*( (x0,q(vs[0])-.3,h-.4,x1,q(vs[0])+.3,h) if e=='x' else (q(vs[0])-.3,y0,h-.4,q(vs[0])+.3,y1,h)))
        elif s['t']=='A':
            c=q(v0+W*(.36 if lado else .62)); us,p=reparto(u0+.4,u1-.4,4.2); w=min(3.,p-.9); cj(e,u0,c-.25,0,u1,c+.25,h)
            libre={1,len(us)-2} if len(us)>4 else {len(us)//2}
            for i,u in enumerate(us):
                m.arco(Z,otro,u,c-.25,c+.25,w,1.15 if h<4 else 1.6)
                if i not in libre: cj(e,u-w/2,c-.25,0,u+w/2,c+.25,.95)
        elif s['t']=='H':
            d=1.05; mu,mv=q(min(5,L*.24)),q(min(4,W*.22)); a0,a1,b0,b1=u0+mu,u1-mu,v0+mv,v1-mv
            A(Z,*(lambda a,b:(a[0],a[1],-d,b[0],b[1],0))(XY(a0,b0),XY(a1,b1)),True)
            c=q((a0+a1)/2); g=1.5
            m.escalera(otro+'-',*(lambda a,b:(a[0],a[1],b[0],b[1]))(XY(c-g-2,b0),XY(c+g-2,b0+2.1)),-d,0,7)
            m.escalera(otro+'+',*(lambda a,b:(a[0],a[1],b[0],b[1]))(XY(c-g+2,b1-2.1),XY(c+g+2,b1)),-d,0,7)
            for a,b in ((a0,c-g-2),(c+g-2,a1)): cj(e,a,b0-.25,0,b,b0,.9)
            for a,b in ((a0,c-g+2),(c+g+2,a1)): cj(e,a,b1,0,b,b1+.25,.9)
            cj(e,a0-.25,b0-.25,0,a0,b1+.25,.9); cj(e,a1,b0-.25,0,a1+.25,b1+.25,.9)
            for a in (a0+.8,a1-.8):
                for b in (b0+.8,b1-.8): x,y=XY(a,b); pil(x,y,-d,h,.7)
        elif s['t']=='G':
            F=3.; t=3.4; b0,b1=(v1-t,v1) if lado else (v0,v0+t); fr=b0 if lado else b1
            cj(e,u0,b0,2.7,u1,b1,F)
            us,_=reparto(u0+1,u1-1,5.5); fi=fr+.35*(1 if lado else -1)
            for u in us: x,y=XY(q(u),fi); pil(x,y,0,2.7,.5); pil(x,y,F,h,.5)
            es=u0+.0; r=5.6; ini,fin=(fr-r,fr) if lado else (fr,fr+r)      # escalera pegada al muro corto
            m.escalera(otro+('+' if lado else '-'),*(lambda a,b:(a[0],a[1],b[0],b[1]))(XY(es,ini),XY(es+2,fin)),0,F,20)
            for i in range(20):
                f=(i+1)/20; a=ini+r*i/20 if lado else fin-r*(i+1)/20; cj(e,es+2,a,0,es+2.2,a+r/20,F*f+.9)
            (xa,ya),(xb,yb)=XY(es+2.2,fr+(.08 if lado else -.08)),XY(u1,fr+(.08 if lado else -.08)); BAR.append((xa,ya,xb,yb,F))
            s['fr']=fr; s['bal']=(b0,b1)
        elif s['t']=='N':
            b0,b1=(v1-1.4,v1) if lado else (v0,v0+1.4); cj(e,u0,b0,0,u1,b1,h); us,p=reparto(u0+.5,u1-.5,5); w=min(3.6,p-1)
            for i,u in enumerate(us):
                a,b=(b0,b1) if lado else (b0,b1)
                m.arco(Z,otro,u,a,b,w,1.5); cj(e,u-w/2,b0+.7 if lado else b0,0,u+w/2,b1 if lado else b1-.7,.45)
            for i in (0,len(us)-1): x,y=XY(q(us[i]),q((v0+v1)/2)); pil(x,y,0,h,.9)
        elif s['t']=='C':
            cu,cv=q((u0+u1)/2),q((v0+v1)/2); a,b=3.5,2.75
            (xa,ya),(xb,yb)=XY(cu-a,cv-b),XY(cu+a,cv+b); Sd(xa,ya,0,xb,yb,h); g=.2; ZC='Cuarto_'+n
            m.V.zona(ZC,pared='Lunares' if k%2 else 'Rayas',suelo='Parquet' if k%3==0 else 'Moqueta',techo='Yeso'); A(ZC,xa+g,ya+g,0,xb-g,yb-g,2.4)
            m.puerta(ZC,otro,cu-2,cv-b); m.ventana(ZC,otro,cu,cu+2.6,cv-b,cv-b+g,.95,2.1); m.ventana(ZC,e,cv-1.2,cv+1.2,cu+a-g,cu+a,.95,2.1); s['cuarto']=(xa+g,ya+g,xb-g,yb-g)
        elif s['t']=='T':
            c=q(v0+W*.55); cj(e,u0,c,0,u1,v1,.6); a=q(u0+L*.3)
            m.escalera(otro+'+',*(lambda a,b:(a[0],a[1],b[0],b[1]))(XY(a,c-1.2),XY(a+4,c)),0,.6,4)
            for i,(p0,p1) in enumerate(((u0,a),(a+4,u1))):
                (xa,ya),(xb,yb)=XY(p0+.05,c+.1),XY(p1-.05,c+.1); BAR.append((xa,ya,xb,yb,.6))
            us,_=reparto(u0,u1,7)
            for u in us: x,y=XY(q(u),c+1.); pil(x,y,.6,h,.7) if not a-.5<u<a+4.5 else None
        elif s['t']=='B':
            us,p=reparto(u0,u1,5.5); f=min(4.5,W*.42)
            for i in range(1,len(us)): u=q(u0+p*i); cj(e,u-.25,*((v1-f) if lado else v0,0),u+.25,*((v1 if lado else v0+f),h))
        elif s['t']=='K':        # el techo baja a saltos y la sala se comprime
            n_=4; p=L/n_
            for i,hh in enumerate((h,4.2,3.4,2.7)):
                a,b=q(u0+p*i) if i else u0,q(u0+p*(i+1)) if i<3 else u1
                if i: cj(e,a,v0,hh,b,v1,h); cj(e,a,v0,hh-.35,a+.5,v1,hh); [pil(*XY(a+.25,v),0,hh-.35,.7) for v in (q(v0+W*.25),q(v0+W*.75))]
        elif s['t']=='E':        # escalinata: media sala queda a 1,2 m
            c=q(u0+L*(.55 if lado else .5)); a,b=q(v0+W*.22),q(v0+W*.72); cj(e,c,v0,0,u1,v1,1.2)
            m.escalera(e+'+',*(lambda a,b:(a[0],a[1],b[0],b[1]))(XY(c-2.8,a),XY(c,b)),0,1.2,8)
            for p0,p1 in ((v0,a),(b,v1)): (xa,ya),(xb,yb)=XY(c+.1,p0+.05),XY(c+.1,p1-.05); BAR.append((xa,ya,xb,yb,1.2))
            for v in (a-.45,b+.45): pil(*XY(c-3.2,v),0,h,.7)
            pil(*XY(q((c+u1)/2),q((v0+v1)/2)),1.2,h,.8)
        elif s['t']=='X':        # cruz: dos esquinas son cuartitos, dos son macizas
            a,b=q(L*.29),q(W*.31); g=.2
            for i,(p,r) in enumerate(((u0,v0),(u1-a,v1-b),(u0,v1-b),(u1-a,v0))):
                cj(e,p,r,0,p+a,r+b,h)
                if i<2 and min(a,b)>=3:
                    ZC=f'Cuarto_{n}{i}'; m.V.zona(ZC,pared=('Rayas','Papel','Lunares')[(k+i)%3],techo='Yeso')
                    (xa,ya),(xb,yb)=XY(p+(g if i==0 else g),r+g),XY(p+a-g,r+b-g); A(ZC,xa,ya,0,xb,yb,2.4)
                    m.puerta(ZC,otro,p+a/2,r+b-g if i==0 else r,hoja=i==0)
        elif s['t']=='M':        # pasaplatos: muros abiertos a la altura del mostrador
            for r,(d0,d1) in ((.33,(2.6,0)),(.67,(0,2.6))):
                c=q(v0+W*r); a,b=u0+d0,u1-d1; cj(e,a,c-.15,0,b,c+.15,1.05); cj(e,u0,c-.15,2.2,u1,c+.15,h); us,_=reparto(a,b,3.2)
                for i in range(len(us)+1): u=a+(b-a)*i/len(us); u=min(max(u,a+.25),b-.25); cj(e,u-.25,c-.25,0,u+.25,c+.25,2.2)
        elif s['t']=='L':        # un cuarto ocupa la esquina y deja la sala en ele
            a,b=q(L*.42),q(W*.42); p,r=(u0,v0) if lado else (u1-a,v1-b); g=.2; cj(e,p,r,0,p+a,r+b,h); ZC='Cuarto_'+n
            m.V.zona(ZC,pared='Lunares' if k%2 else 'Rayas',techo='Yeso'); (xa,ya),(xb,yb)=XY(p+g,r+g),XY(p+a-g,r+b-g); A(ZC,xa,ya,0,xb,yb,2.4); pc=r+b-g if lado else r
            m.puerta(ZC,otro,p+1.4,pc); m.ventana(ZC,otro,p+3,p+a-.8,pc,pc+g,.95,2.1,max(2,round((a-3.8)/1.1))); s['cuarto']=(xa,ya,xb,yb)
            for u in reparto(u0,u1,6)[0]: pil(*XY(q(u),q(r+b+1.6) if lado else q(r-1.6)),0,h,.7)
        elif s['t']=='Z':        # medios muros y barandillas que obligan a dar la vuelta
            us,p=reparto(u0,u1,5.2)
            for i in range(1,len(us)):
                u=q(u0+p*i); a,b=(v0,v1-3) if i%2 else (v0+3,v1)
                if i%3==2: (xa,ya),(xb,yb)=XY(u,a+.05),XY(u,b-.05); BAR.append((xa,ya,xb,yb,0))
                else: cj(e,u-.15,a,0,u+.15,b,1.05)
                pil(*XY(u,b if i%2 else a),0,h,.6)
        elif s['t']=='Y':        # el muro retrocede a saltos en dos esquinas
            n_=5; a,b=1.5,q(W*.5)
            for i in range(n_): cj(e,u0+a*i,v0,0,u0+a*(i+1),v0+max(1,b*(1-i/n_)),h); cj(e,u1-a*(i+1),v1-max(1,b*(1-i/n_)),0,u1-a*i,v1,h)
            pil(*XY(q((u0+u1)/2),q((v0+v1)/2)),0,h,1.2)
        elif s['t']=='V':
            c=q((u0+u1)/2); cj(otro,v0,c-.15,0,v1,c+.15,h); g=q(v0+W*(.3 if lado else .62)); w=2.6
            A(Z,*(lambda a,b:(a[0],a[1],0,b[0],b[1],2.4))(XY(c-.15,g-w/2),XY(c+.15,g+w/2)),True)
            for a,b in ((v0+.6,g-w/2-.5),(g+w/2+.5,v1-.6)):
                if b-a>1.4: m.ventana(Z,e,a,b,c-.15,c+.15,.9,2.3,max(2,round((b-a)/1.1)),2)

def techo(m,x,y,z=1.7):
    Z=m.V.ejes[2]; import numpy as np
    k=int(np.searchsorted(Z,z,side='right')-1); i=int(np.searchsorted(m.V.ejes[0],x,side='right')-1); j=int(np.searchsorted(m.V.ejes[1],y,side='right')-1)
    while m.V.g[i,j,k]>0: k+=1
    return float(Z[k])
# salas que se funden: sin muro entre ellas, para que no todo sean rectángulos
FUNDIDAS=[('w2','w3'),('w9','w5'),('w18','w17'),('w15','m1'),('w28','w29'),('w26','w25'),('n1','w23'),('n3','n4'),('a5','a7'),('a2','a3'),('e8','e9'),('e4','e6'),('m5','m6'),('n6','w35'),('n7','n8'),('w20','w21')]

ORDEN='gran vano arco gran doble vano gran arco puerta gran vano doble arco gran vano'.split()
def huecos(m):
    """Une salas vecinas. Cada sala se queda con unas tres salidas; ninguna reparte a todas partes."""
    A=m.V.aire; m.V.construir(); en=m.V.en; import numpy as np
    K=list(NAVES.values()); P=[]
    for i,a in enumerate(K):
        for b in K[i+1:]:
            for ax in (0,1):
                p,s=(a,b) if a['b'][ax]<b['b'][ax] else (b,a); g=s['b'][ax]-p['b'][ax+2]
                o0,o1=max(a['b'][1-ax],b['b'][1-ax]),min(a['b'][3-ax],b['b'][3-ax])
                if .2<g<2.6 and o1-o0>3.2: P.append((o1-o0,ax,p,s,o0,o1))
    P.sort(key=lambda t:-t[0]); gr={s['n']:0 for s in K}; con={s['n']:s['n'] for s in K}; m.ENLACES=[]
    def raiz(n):
        while con[n]!=n: n=con[n]
        return n
    def libre(ax,p,s,c,w,zt):
        t=np.arange(c-w/2-.1,c+w/2+.11,.2)
        for d in (.15,.5,.9,1.3):
            for v in (p['b'][ax+2]-d,s['b'][ax]+d):
                x,y=(np.full(len(t),v),t) if ax==0 else (t,np.full(len(t),v))
                if not (en(x,y,np.full(len(t),.1))>0).all() or not (en(x,y,np.full(len(t),1.7))>0).all() or (en(x,y,np.full(len(t),-.05))>0).any(): return False
        return True
    P.sort(key=lambda t:((t[2]['n'],t[3]['n']) not in FUNDIDAS and (t[3]['n'],t[2]['n']) not in FUNDIDAS,-t[0]))
    j=0; ab={}
    def tapa(ax,p,s,c,w):   # cuánto se alinea un hueco con los de enfrente: así no se ven tres salas de un tirón
        return sum(max(0,(w+w2)/2+1.5-abs(c-c2)) for k in ((p['n'],ax,0),(s['n'],ax,1)) for c2,w2 in ab.get(k,()))
    for vuelta in (0,1):
        for L,ax,p,s,o0,o1 in P:
            a,b=p['n'],s['n']
            if (a,b) in m.ENLACES or ((a,b) not in FUNDIDAS and (b,a) not in FUNDIDAS and vuelta==0 and min(gr[a],gr[b])>=2 and raiz(a)==raiz(b)) or (vuelta==1 and max(gr[a],gr[b])>=3): continue
            tipo=ORDEN[j%len(ORDEN)]; hecho=False; ht=min(p['h'],s['h'])
            for tp in ((('todo','gran') if (a,b) in FUNDIDAS or (b,a) in FUNDIDAS else ())+(tipo,'vano','estrecho')):
                w={'todo':L-1.2,'gran':min(9,L*.5),'vano':2.6,'arco':2.6,'doble':4.2,'puerta':2.,'estrecho':1.7}[tp]; w=math.floor(w*2)/2 if tp in ('todo','gran') else w
                if w>L-1 and tp!='todo': continue
                cs=sorted(np.arange(math.ceil((o0+w/2+.5)*4)/4,o1-w/2-.4,.5),key=lambda c:abs(c-(o0+L*(.3 if j%2 else .68)))+20*tapa(ax,p,s,c,w))
                for c in cs:
                    if libre(ax,p,s,c,w,2.2):
                        q0,q1=p['b'][ax+2],s['b'][ax]; ej='x' if ax==0 else 'y'; Z='Nave_'+a
                        def car(c0,c1,zt,q0=q0,q1=q1): A(Z,*((q0,c0,0,q1,c1,zt) if ax==0 else (c0,q0,0,c1,q1,zt)),True)
                        if tp=='arco': m.arco(Z,ej,float(c),q0,q1,w,1.25)
                        elif tp=='doble': car(c-2.1,c-.5,2.3); car(c+.5,c+2.1,2.3)
                        elif tp=='puerta' and q1-q0>=.5: car(c-1,c+1,2.4,q0,q1-.2); m.puerta(Z,ej,float(c),q1-.2)
                        else:
                            ts=[techo(m,*((v,o) if ax==0 else (o,v))) for v in (q0-.6,q1+.6) for o in np.arange(c-w/2+.1,c+w/2,.4)]
                            car(c-w/2,c+w/2,max(2.3,round(min(ts)-(.35 if min(ts)>2.8 else .3),2)) if tp in ('todo','gran') else 2.35)
                        hecho=True; ab.setdefault((p['n'],ax,1),[]).append((c,w)); ab.setdefault((s['n'],ax,0),[]).append((c,w)); break
                if hecho: break
            if hecho: m.ENLACES.append((a,b)); gr[a]+=1; gr[b]+=1; con[raiz(a)]=raiz(b); j+=1
    # ventanas a la sala de al lado: se ve por dónde seguir antes de saber llegar
    nv=0
    for n_,(L,ax,p,s,o0,o1) in enumerate(P):
        if n_%2 or L<7: continue
        w=(3.4,2.4,4.4)[n_//2%3]; q0,q1=p['b'][ax+2],s['b'][ax]
        if q1-q0>2: continue
        for c in sorted(np.arange(math.ceil(o0+w/2+.6),o1-w/2-.6,.5),key=lambda c:abs(c-(o0+L*(.25 if n_%4 else .75)))):
            if libre(ax,p,s,c,w+.6,2.2) and all(abs(c-c2)>(w+w2)/2+.8 for c2,w2 in ab.get((p['n'],ax,1),[])+ab.get((s['n'],ax,0),[])):
                m.ventana('Nave_'+p['n'],'x' if ax==0 else 'y',float(c-w/2),float(c+w/2),q0,q1,.95,2.2,round(w/1.1),2); ab.setdefault((p['n'],ax,1),[]).append((c,w)); ab.setdefault((s['n'],ax,0),[]).append((c,w)); nv+=1; break
    print('ventanas',nv)
    print('enlaces',len(m.ENLACES),'islas',len({raiz(n) for n in con}),'salidas por sala',sorted(gr.values()))

def tuneles(m,bocas):
    """Prolonga cada entrada de un sitio hasta la sala más cercana."""
    m.V.construir(); en=m.V.en; nom=[None]+[z['n'] for z in m.V.zonas]; import numpy as np
    for n,x0,y0,x1,y1 in bocas:
        op=[]
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            c=((x0+x1)/2,(y0+y1)/2); lon=(x1-x0)/2 if dx else (y1-y0)/2; anc=(y1-y0) if dx else (x1-x0)
            for d in np.arange(0,14,.1):
                t=np.linspace(-anc/2+.05,anc/2-.05,7); X=c[0]+dx*(lon+d)+(0 if dx else t); Y=c[1]+dy*(lon+d)+(t if dx else 0); X,Y=np.broadcast_arrays(X,Y)
                z=en(X,Y,np.full(7,1.)); r={nom[v] or '' for v in z}
                if any(v and not v.startswith(('Nave','Boca')) for v in r): break
                if all(v.startswith('Nave') for v in r) and not (en(X,Y,np.full(7,.1))==0).any() and not (en(X,Y,np.full(7,-.05))>0).any(): op.append((d,dx,dy,lon,anc,c)); break
        if not op: print('SIN SALIDA',n,(x0,y0,x1,y1)); continue
        d,dx,dy,lon,anc,c=min(op,key=lambda o:o[0]); e=lon+d
        if d>0:
            a,b=(c[0]+dx*e,c[1]+dy*e); b_=(min(c[0],a)-(0 if dx else anc/2),min(c[1],b)-(0 if dy else anc/2),0,max(c[0],a)+(0 if dx else anc/2),max(c[1],b)+(0 if dy else anc/2),2.2)
            m.V.aire('Boca@'+n,*[round(float(v),2) for v in b_],True)

def luces(m):
    import numpy as np
    m.V.construir(); en=m.V.en; out=[]
    def cabe(x,y,h,rot):
        w,d=(.5,1.) if rot else (1.,.5); f=lambda v,l:math.floor(v/.5)*.5+(.25 if l==.5 else 0); x,y=f(x,w),f(y,d)
        return all(en(x+a*(w/2+.1),y+b*(d/2+.1),h-.1)>0 and en(x+a*(w/2+.1),y+b*(d/2+.1),h+.05)==0 for a in (-1,0,1) for b in (-1,0,1))
    for k,(n,s) in enumerate(NAVES.items()):
        x0,y0,x1,y1=s['b']; h=s['h']; paso=4.5 if h<4 else 5.5; rot=k%3==0
        nx,ny=max(1,round((x1-x0)/paso)),max(1,round((y1-y0)/paso)); isla=((k*7)%5/4*(nx-1),(k*3)%4/3*(ny-1))
        for i in range(nx):
            for j in range(ny):
                x,y=x0+(x1-x0)*(i+.5)/nx,y0+(y1-y0)*(j+.5)/ny; hh=h
                for dx,dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1)):
                    if en(x+dx,y+dy,1.7)==0: continue
                    hh=techo(m,x+dx,y+dy)
                    if cabe(x+dx,y+dy,hh,rot): x+=dx; y+=dy; break
                else: continue
                d=math.hypot(i-isla[0],j-isla[1]); on={'t':(i*2+j*3+k)%4!=0,'m':(i+j+k)%2==0 or d<1.1,'i':d<1.6 or (i+2*j+k)%5==0,'p':d<1.1 or (i+2*j+k)%4==0}[s['l']]
                W={0:30,1:40,2:40,3:48,4:62}[sum(hh>v for v in (2.5,3,4,5))]
                out.append(dict(x=x,y=y,z=hh,watts=(W if on else 58)*m.BRILLO,on=on,rot=rot,frio=False,mar=True))
        if s['t']=='G':      # debajo de la galería
            u0,v0,u1,v1=s['uv']; b=sum(s['bal'])/2
            for t in (.2,.5,.8):
                u=u0+(u1-u0)*t; x,y=(u,b) if s['e']=='x' else (b,u)
                if cabe(x,y,2.7,rot): out.append(dict(x=x,y=y,z=2.7,watts=24*m.BRILLO,on=t!=.5,rot=rot,frio=False,mar=True))
        if s['t'] in 'CL':
            a,b,c,d=s['cuarto']; x,y=(a+c)/2,(b+d)/2
            if cabe(x,y,2.4,False): out.append(dict(x=x,y=y,z=2.4,watts=30*m.BRILLO,on=True,rot=False,frio=False,mar=True))
    return out

def centro(m,s):
    """Punto despejado de la sala, a cota de suelo, para comprobar que se llega."""
    import numpy as np
    x0,y0,x1,y1=s['b']; cx,cy=(x0+x1)/2,(y0+y1)/2; en=m.V.en
    P=sorted(((x,y) for x in np.arange(x0+1,x1-.9,.5) for y in np.arange(y0+1,y1-.9,.5)),key=lambda p:math.hypot(p[0]-cx,p[1]-cy))
    for x,y in P:
        for z in (0,.6,-1.05):
            X,Y=np.meshgrid(x+np.linspace(-.6,.6,9),y+np.linspace(-.6,.6,9))
            if (en(X,Y,np.full((9,9),z-.05))==0).all() and (en(X,Y,np.full((9,9),z+.1))>0).all() and (en(X,Y,np.full((9,9),z+1.7))>0).all() and 'Nave' in m.V.zonas[en(x,y,z+1.)-1]['n']: return (float(x),float(y),z)
    raise ValueError(s['n'])
VISTAS={}
