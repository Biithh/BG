# Cartógrafo · Revisión 20 · Backrooms de planta abierta, trazados a mano (Blender 4.4)
# Uso: blender -b -P Blender/Revision20/backrooms.py -- [unity] [rapido] [vista1 vista2 ...]
# mapa.py contiene el plano, volumen.py lo convierte en superficies y piezas.py aporta materiales y muebles.
from pathlib import Path
import sys
AQUI=Path(__file__).resolve().parent; sys.path.insert(0,str(AQUI)); sys.dont_write_bytecode=True
exec(compile((AQUI/'piezas.py').read_text(encoding='utf8'),str(AQUI/'piezas.py'),'exec'))
import mapa
V=mapa.V.construir()
M.update({'Rodapie':mat_plain('Rodapie',(.36,.32,.165),.6),'Bordillo':mat_plain('Bordillo',(.42,.41,.38),.85),
          'Persiana':mat_plain('Persiana',(.50,.47,.38),.55),'Cristal':mat_plain('Cristal',(.012,.014,.016),.08),
          'VentanaLuz':mat_plain('VentanaLuz',(.9,.7,.4),.5,emit=(1,.66,.30),estr=2.2),
          'Claraboya':mat_plain('Claraboya',(.9,.9,.9),.3,emit=(.88,.96,1),estr=3),
          'Flotador':mat_plain('Flotador',(.80,.16,.05),.35),
          'Acera':mat_pbr('Acera','herringbone_concrete_tile',1.6),'Asfalto':mat_pbr('Asfalto','garage_floor',3.2),'Revoco':mat_pbr('Revoco','concrete_floor_worn_001',4.5)})
# Gresite blanco de 10 cm con junta clara, para las piscinas
def _gresite():
    n=1020; u,v=np.meshgrid(np.arange(n)/n,np.arange(n)/n); a,b=(u*6)%1,(v*6)%1
    e=np.minimum(np.minimum(a,1-a),np.minimum(b,1-b)); j=np.clip(1-(e-.018)/.02,0,1)
    r=np.random.default_rng(20).random((6,6)); t=r[np.floor(v*6).astype(int)%6,np.floor(u*6).astype(int)%6]
    c=np.array([.86,.875,.85])*(.955+.045*t[...,None]); c=c*(1-j[...,None])+j[...,None]*np.array([.56,.58,.55])
    return save('Gresite',c),save('GresiteBump',np.repeat((1-j)[...,None],3,2),False)
_g=_gresite()
for k in ('Gresite','Boveda','Columna'): M[k]=mat_tex(k,_g[0],_g[1],.6,.14,bump_s=.3,variation=.05)
FLAT.update(('Gresite','Boveda','Columna','Flotador','Claraboya','Rodapie','Bordillo','Persiana','Cristal','VentanaLuz','Acera','Asfalto','Revoco'))

# ------------------------------------------------------------- superficies
def cara(clave,ax,c,ring,sg,verts):
    if clave not in GEO: GEO[clave]=bmesh.new()
    bm=GEO[clave]; u,v=(ax+1)%3,(ax+2)%3
    def vv(p):
        q=[0,0,0]; q[ax]=c; q[u],q[v]=p; k=(clave,ax,sg,round(c,4),p)
        if k not in verts: verts[k]=bm.verts.new(q)
        return verts[k]
    r=[vv(p) for p in ring]
    if len(r)==4: bm.faces.new(r[::sg]); return
    xs=[p[0] for p in ring]; ys=[p[1] for p in ring]; o=vv(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2))
    for n in range(len(r)): bm.faces.new((o,r[n],r[(n+1)%len(r)])[::sg])
verts={}; nc=0
for z,m,ax,sg,c,ring in V.caras(): cara((m,1000+z,0),ax,c,ring,sg,verts); nc+=1
print('Caras',nc,'rejilla',V.g.shape)
from volumen import Volumen
con=[z['n'] for z in V.zonas if z['rodapie']]
FRISO=['Nave_'+n for n in 'a3 a8 a10 e2 e7 e10 n2 n5 n9 m1 m6 w4 w9 w12 w16 w20 w25 w30 w34'.split()]
for lista,mat in ((V.molduras(0,.09,.014,con),'Rodapie'),(V.molduras(.86,.93,.018,[z['n'] for z in V.zonas if z['n'].startswith('Penumbra') or z['n'] in FRISO]),'Rodapie')):
    R_=Volumen(); R_.zona('x')
    if not lista: continue
    lo=[min(b[i] for b in lista)-1 for i in range(3)]; hi=[max(b[i+3] for b in lista)+1 for i in range(3)]
    R_.aire('x',*lo,*hi)
    for b in lista: R_.solido(*b)
    vs={}
    for z,m,ax,sg,c,ring in R_.construir().caras():
        if ring[0][0]<lo[(ax+1)%3]+.5 or c in (lo[ax],hi[ax]): continue
        cara((mat,2000+int((c if ax==0 else ring[0][0] if ax==2 else ring[0][1])//24),int((c if ax==1 else ring[0][1] if ax==2 else ring[0][0])//24)),ax,c,ring,sg,vs)

# --------------------------------------------- arcos, puertas y ventanas interiores
for zona,eje,c,p0,p1,r,arr,hi in mapa.ARCOS:
    z=V.id[zona]-1; clave=(V.zonas[z]['pared'],1000+z,0); n=48
    F=frame(c,p0) if eje=='y' else frame(p0,c,0,-math.pi/2)@Matrix.Scale(-1,4,(1,0,0))
    def forma(b):
        prev=None
        anillos=[]
        for i in range(n+1):
            t=math.pi*i/n; x=r*math.cos(t); h=arr+r*math.sin(t)
            ring=[b.verts.new((x,y,k)) for y,k in ((0,h),(p1-p0,h),(p1-p0,hi),(0,hi))]
            if prev:
                for j in range(4): b.faces.new((prev[j],prev[(j+1)%4],ring[(j+1)%4],ring[j])).smooth=j==0
            prev=ring; anillos.append(ring)
        b.faces.new(anillos[0]); b.faces.new(anillos[-1])
    t_=bmesh.new(); forma(t_); bmesh.ops.transform(t_,matrix=F,verts=t_.verts); bmesh.ops.recalc_face_normals(t_,faces=t_.faces)
    bmesh.ops.split_edges(t_,edges=[e for e in t_.edges if len({f.smooth for f in e.link_faces})>1])
    if V.zonas[z]['pared']=='Gresite':     # el intradós lleva su propia UV para que las piezas sigan la curva
        t2=t_.copy(); bmesh.ops.delete(t2,geom=[f for f in t2.faces if not f.smooth],context='FACES'); bmesh.ops.delete(t_,geom=[f for f in t_.faces if f.smooth],context='FACES')
        GEO[('Boveda',1900,mapa.ARCOS.index((zona,eje,c,p0,p1,r,arr,hi)))]=t2
    me=bpy.data.meshes.new('t'); t_.to_mesh(me); t_.free(); GEO[clave].from_mesh(me); bpy.data.meshes.remove(me)
for eje,c,p,z,hoja in mapa.PUERTAS:
    F=frame(c,p,z) if eje=='y' else frame(p,c,z,math.pi/2)
    doorway(F,None)
    if hoja: door_leaf(F)
for eje,a,b,p0,p1,z0,z1,nx,nz in mapa.VENTANAS:
    F=frame((a+b)/2,(p0+p1)/2,0) if eje=='y' else frame((p0+p1)/2,(a+b)/2,0,math.pi/2); w=b-a; d=p1-p0
    part('Yeso',F,(0,0,z0+.02),(w+.16,d+.12,.04),.006); part('Yeso',F,(0,0,z1-.025),(w,.09,.05),.004)
    for s in (-1,1): part('Yeso',F,(s*(w/2-.025),0,(z0+z1)/2),(.05,.09,z1-z0),.004)
    for i in range(1,nx): part('Yeso',F,(-w/2+w*i/nx,0,(z0+z1)/2),(.035,.05,z1-z0),.003)
    for i in range(1,nz): part('Yeso',F,(0,0,z0+(z1-z0)*i/nz),(w,.05,.035),.003)

for i,(x,y,z0,z1,r) in enumerate(mapa.COLUMNAS):
    b=GEO[('Columna',1900,i)]=bmesh.new(); n=40; an=[[b.verts.new((x+r*math.cos(2*math.pi*k/n),y+r*math.sin(2*math.pi*k/n),z)) for k in range(n)] for z in (z0,z1)]
    for k in range(n): b.faces.new((an[0][k],an[0][(k+1)%n],an[1][(k+1)%n],an[1][k])).smooth=True
# ----------------------------------------------------------------- objetos
def a_cota(z,fn,dx=0,dy=0,f=1):
    """Ejecuta fn y sube (o lleva a su sitio) todo lo que haya creado."""
    v0={k:len(b.verts) for k,b in GEO.items()}; c0,p0,o0=len(COLL),len(POINTS),len(PH_OBJS); fn()
    for k,b in GEO.items():
        for q in list(b.verts)[v0.get(k,0):]: q.co+=Vector((dx,dy,z))
    for q in COLL[c0:]: q[0]+=dx; q[1]+=dy; q[2]+=z
    POINTS[p0:]=[(x+dx,y+dy,h+z,w*f,c) for x,y,h,w,c in POINTS[p0:]]
    for o in PH_OBJS[o0:]: o.matrix_world=Matrix.Translation((dx,dy,z))@(o.matrix_world if o.parent or o.name.split('.')[0] not in ('Sofa','Colchon') else o.matrix_basis)
def sitio(reg,fn,f=1):
    """Amuebla un sitio en sus coordenadas locales y lo lleva a su lugar del mapa."""
    SITIO[:]=mapa.REGIONES[reg][1]; a_cota(0,fn,*SITIO,f); SITIO[:]=[0,0]
# Hondo: cincuenta y tantas sillas atentas a una pared vacía. Una se ha girado.
def publico():
    for i in range(7):
        for j in range(8):
            x,y=57.1+1.5*i,42.6+1.32*j
            if any(abs(x-a)<1 and abs(y-b)<1 for a in (62.5,70) for b in (41,49)) or (i,j)==(5,6): continue
            silla(x,y,-math.pi/2 if (i,j)==(2,5) else math.pi/2)
sitio('GRANSALA',lambda:a_cota(-3,publico))
# Recinto sin entrada
sitio('MEDIAS',lambda:(office_chair(26.7,82.1,2.4),COLL.append([26.7,82.1,.5,.66,.66,1])))
# Una figura junto a la ventana alta: desde abajo parece alguien
sitio('GRANSALA',lambda:mannequin(74.2,59.3,math.pi,3.3))
# Cruce: un sofá que mira a la escalera a oscuras
sitio('GRANSALA',lambda:sofa(90.6,45.2,math.pi*.5,k='TerciopeloOcre',seats=2))
# Piscina
sitio('PISCINAS',lambda:a_cota(-1.44,lambda:silla(52.2,87.8,-math.pi/2)))
# Lámparas: empezaron en fila y han ido perdiendo el orden. Posiciones puestas a mano.
def lampara(x,y,on=True): floor_lamp(x,y,on); COLL.append([x,y,.84,.35,.35,1.68])
def sala_lamparas():
  for x,y in ((74.9,80.4),(77.5,80.4),(80.1,80.4),(82.7,80.4),(85.3,80.5),(88.1,80.2),(91.6,80.9),   # la fila que aún aguanta
            (74.8,83.1),(77.6,83.2),(80.5,82.7),(84.4,83.6),(90.2,82.6),(94.6,82.1),
            (73.6,85.2),(79.0,85.9),(82.1,86.4),(87.3,85.0),
            (76.1,91.3),(76.8,91.8),(76.3,92.4),(75.4,92.1),(77.2,92.9),(75.9,93.3),(76.9,94.0),   # apiñadas
            (81.0,89.3),(83.9,92.9),(84.4,89.0),(87.9,94.9),(91.2,91.8),(94.5,94.3),(94.9,91.0),(77.9,95.0)): lampara(x,y)
  lampara(86.4,87.7,False); lampara(89.6,87.4,False)
sitio('PISCINAS',sala_lamparas,.6)
def atraviesa(x,y,z,giro=0,vuelco=0,luz=None,choque=None):
    """Lámpara que no respeta la geometría: hundida, tumbada dentro de un muro o colgada del revés."""
    v0={k:len(q.verts) for k,q in GEO.items()}; p0=len(POINTS); floor_lamp(x,y)
    T=Matrix.Translation((x,y,z))@Matrix.Rotation(giro,4,'Z')@Matrix.Rotation(vuelco,4,'X')@Matrix.Translation((-x,-y,0))
    for k,q in GEO.items():
        for w in list(q.verts)[v0.get(k,0):]: w.co=T@w.co
    p=T@Vector(POINTS[p0][:3]); del POINTS[p0:]
    if luz: p=Vector(luz)
    assert V.en(p.x+SITIO[0],p.y+SITIO[1],p.z)>0,('la luz queda dentro del muro',x,y,tuple(p))
    POINTS.append((*p,70,(1,.72,.45)))
    if choque: COLL.append(choque)
R=math.radians
def torcidas():
  atraviesa(88.2,89.8,-.95,luz=(88.2,89.8,.9),choque=[88.2,89.8,.4,.5,.5,.8])            # hundida hasta la tulipa
  atraviesa(82.3,84.6,-.62,.6,R(13),choque=[82.3,84.6,.55,.5,.5,1.1])                    # hundida y torcida
  atraviesa(79.6,91.6,3.05,0,R(180))                                                       # del techo, como si fuera el suelo
  atraviesa(85.6,82.2,3.62,.4,R(168),luz=(85.6,82.2,1.95))                                 # sale a medias del techo
  atraviesa(92.4,96.55,.75,0,R(62),luz=(92.4,95.1,1.4),choque=[92.4,95.4,1.4,.5,1.2,.6]) # cruza el muro del fondo
  atraviesa(71.6,83.0,1.15,math.pi/2,R(-90)+math.pi,luz=(72.95,83.0,1.15),choque=[72.6,83,1.15,1.2,.5,.5]) # asoma tumbada por el muro oeste
sitio('PISCINAS',torcidas,.6)
# Una se ha ido de la sala
sitio('CUARTOS_A',lambda:atraviesa(98.35,70.2,2.2,0,R(180)),.6)
# Cuartos pequeños: como mucho una cosa en cada uno
sitio('CUARTOS_A',lambda:silla(85.5,63.5,math.pi*.25)); sitio('CUARTOS_B',lambda:(sofa(42.3,90.5,math.pi,k='Pana',seats=2),ph('television_02',44.95,78.9,2.4)))
sitio('CUARTOS_C',lambda:(ph('potted_plant_01',78.1,21.5,0),ph('ArmChair_01',63.3,19.8,math.pi/2,hmax=.9)))
# Piscinas
sitio('ISLA',lambda:silla(105,138.2,math.pi)); sitio('PISCINAS',lambda:lathe_loop('Flotador',[(.42+.13*math.cos(2*math.pi*i/20),.13*math.sin(2*math.pi*i/20)) for i in range(20)],Matrix.Translation((88.4,113.4,-.09)),seg=48))
sitio('VESTUARIO',lambda:ph('painted_wooden_bench',34.4,99.0,math.pi,hmax=.6))
# Hoyo: un televisor. Sala de relojes: quince, todos a la misma hora.
sitio('HOYO',lambda:a_cota(-1.2,lambda:ph('television_02',17,107.2,math.pi)))
for i,(x,z) in enumerate(((15.1,1.7),(16.2,1.45),(17.0,1.95),(17.9,1.6),(18.6,1.2),(19.1,1.9),(20.1,1.55),(20.9,1.95),(21.5,1.3),(22.3,1.7),(23.4,1.95),(23.9,1.4),(24.9,1.75),(25.8,1.35),(26.7,1.8))): sitio('RELOJES',lambda:ph('wall_clock',x,131.97,math.pi,z=z,coll=False))
# Menguante: la silla del fondo es pequeña
sitio('MENGUANTE',lambda:ph('plastic_monobloc_chair_01',117.6,75.5,math.pi/2,s=.62))
# Casa
def casa():
    box('Alfombra',68.6,5.6,0,72.6,8.2,.012)
    sofa(70.6,9.9-.2,math.pi,k='Pana'); coffee_table(69.9,6.9,71.3,7.6); ph('ArmChair_01',67.3,7.4,-math.pi/2+.2,hmax=.9)
    floor_lamp(67.2,9.9); COLL.append([67.2,9.9,.84,.35,.35,1.68]); ph('television_02',73.9,5.0,.65,z=.0); ph('potted_plant_01',67,4.7,0)
    bed(82.9,6.4,math.pi/2*0); ph('drawer_cabinet',78.6,8,-math.pi/2)
    ph('round_wooden_table_01',69.4,15.8,0); silla(68.3,15.8,-math.pi/2); silla(70.5,15.8,math.pi/2)
sitio('CASA',lambda:(a_cota(.9,casa),POINTS.append((69.4,15.8,3.1,26,(1,.80,.52))),POINTS.append((81,7.4,2.6,85,(1,.8,.55)))))
# Patio: coche, farola y banco. Fachada con persianas y una sola ventana encendida.
def patio():
    a_cota(-.15,lambda:ph('covered_car',107.4,17.6,0)); street_lamp(100.6,6.6,-math.pi/2,4.2); ph('painted_wooden_bench',100.2,19.2,-math.pi/2,hmax=.6); ph('metal_trash_can',100.9,21.6,0)
    for n,(y,z,p) in enumerate(mapa.FACHADA):
        enc=n==8; F=frame(92,y+.75,z,-math.pi/2)
        part('VentanaLuz' if enc else 'Cristal',F,(0,-.24,.675),(1.5,.02,1.35))
        for s in (-1,1): part('Marfil',F,(s*.72,-.2,.675),(.06,.05,1.35),.004)
        part('Marfil',F,(0,-.2,.675),(.05,.05,1.35),.004); part('Bordillo',F,(0,.02,-.03),(1.7,.36,.06),.006)
        baja=(1,.55,.3,1,.8,1,.2,1,.25,.7,1,1,.45,1,.6)[n]
        part('Persiana',F,(0,-.13,1.35-1.35*baja/2),(1.5,.03,1.35*baja),.004)
        if enc: POINTS.append((92.6,y+.75,z+.6,16,(1,.68,.36)))
    for z in (3.3,5.6): part('Bordillo',frame(92.3,13,z),(0.02,0,0),(.12,22,.14),.01)
sitio('CASA',patio)
# Detalles escasos en las paredes amarillas
for r,o,x,s_,l in (('ENTRADA','h',6,20.4,1),('GRANSALA','v',38,36,-1),('MEDIAS','h',66,30,1),('MEDIAS','v',40,87,-1)): sitio(r,lambda:outlet(o,x,s_,l))

exec(compile((AQUI/'muebles.py').read_text(encoding='utf8'),str(AQUI/'muebles.py'),'exec'))

# ------------------------------------------------------------- luminarias
LIGHTS=[]
for L in mapa.LUCES:
    w,d=(.5,1.) if L['rot'] else (1.,.5); f=lambda v,l:math.floor(v/.5)*.5+(.25 if l==.5 else 0)
    x,y,z=f(L['x'],w),f(L['y'],d),L['z']
    assert V.en(x,y,z-.1)>0 and V.en(x,y,z+.05)==0,('luminaria mal colgada',L)
    a,b=w/2,d/2
    for s in (-1,1):
        box('Marco',x-a-.03,y+s*(b+.015)-.015,z-.05,x+a+.03,y+s*(b+.015)+.015,z); box('Marco',x+s*(a+.015)-.015,y-b,z-.05,x+s*(a+.015)+.015,y+b,z)
    box(('DifusorFrio' if L['frio'] else 'Difusor') if L['on'] else 'Apagado',x-a,y-b,z-.035,x+a,y+b,z-.03)
    LIGHTS.append(dict(L,x=x,y=y,w=w,d=d))
for x0,y0,x1,y1,z,w in mapa.CLARABOYAS:
    box('Claraboya',x0,y0,z-.03,x1,y1,z-.01)
for x,y,z,s,w in mapa.FOCOS: box('DifusorFrio',min(x,x+s*.03),y-.35,z-.2,max(x,x+s*.03),y+.35,z+.2)
if 'unity' not in ARGS:
    for x0,y0,x1,y1,f,a in mapa.AGUA: box('AguaReal',x0,y0,a-.001,x1,y1,a)
objs=finish()
for k in ('Difusor','DifusorFrio','Panel','VentanaLuz'):
    for o in objs.get(k,[]): o.visible_diffuse=False; o.visible_shadow=False
def area(x,y,z,w,d,power,col):
    ld=bpy.data.lights.new('Luz','AREA'); ld.shape='RECTANGLE'; ld.size=w; ld.size_y=d; ld.energy=power; ld.color=col; ld.spread=math.radians(150)
    o=bpy.data.objects.new('Luz',ld); o.location=(x,y,z); S.collection.objects.link(o)
for L in LIGHTS:
    if L['on']: area(L['x'],L['y'],L['z']-.06,L['w'],L['d'],L['watts'],(.84,.95,1) if L['frio'] else (1,.95,.76))
for x0,y0,x1,y1,z,w in mapa.CLARABOYAS: area((x0+x1)/2,(y0+y1)/2,z-.06,x1-x0-.02,y1-y0-.02,w,(.90,.98,1))
for x,y,z,s,w in mapa.FOCOS:
    area(x+s*.06,y,z,.4,.7,w,(.62,.93,1)); o=S.collection.objects[-1]; o.rotation_euler=(0,-s*math.pi/2,0)
for x,y,z,pw,col in POINTS:
    ld=bpy.data.lights.new('Punto','POINT'); ld.energy=pw; ld.color=col; ld.shadow_soft_size=.1
    o=bpy.data.objects.new('Punto',ld); o.location=(x,y,z); S.collection.objects.link(o)
bpy.context.view_layer.update()
world=bpy.data.worlds.new('W'); S.world=world; world.use_nodes=True
next(n for n in world.node_tree.nodes if n.type=='BACKGROUND').inputs['Color'].default_value=(0,0,0,1)
S.render.engine = 'CYCLES'
cy = S.cycles
prefs = bpy.context.preferences.addons['cycles'].preferences
for dev in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = dev; prefs.get_devices()
        if any(d.type == dev for d in prefs.devices):
            for d in prefs.devices: d.use = d.type == dev
            cy.device = 'GPU'; print('Dispositivo', dev); break
    except TypeError: pass
cy.samples = 24 if QUICK else 96
cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02
cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except TypeError: pass
cy.max_bounces = 8; cy.diffuse_bounces = 5; cy.glossy_bounces = 3; cy.transmission_bounces = 6
cy.sample_clamp_indirect = 8
S.render.resolution_x, S.render.resolution_y = (640, 360) if QUICK else (1600, 900)
S.view_settings.view_transform = 'AgX'
try: S.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
S.view_settings.exposure = .3
# composición: halo suave de las luminarias y viñeta
S.use_nodes = True; ct = S.node_tree
rl = next(n for n in ct.nodes if n.type == 'R_LAYERS'); comp = next(n for n in ct.nodes if n.type == 'COMPOSITE')
gl = ct.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.quality = 'MEDIUM'; gl.threshold = 2.0; gl.mix = -.75; gl.size = 7
ld = ct.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = .001; ld.inputs['Distortion'].default_value = -.01
ct.links.new(rl.outputs['Image'], gl.inputs['Image']); ct.links.new(gl.outputs['Image'], ld.inputs['Image'])
em = ct.nodes.new('CompositorNodeEllipseMask'); em.width = .95; em.height = .95
bl = ct.nodes.new('CompositorNodeBlur'); bl.use_relative = True; bl.factor_x = bl.factor_y = .25; bl.filter_type = 'GAUSS'
ct.links.new(em.outputs['Mask'], bl.inputs['Image'])
vg = ct.nodes.new('CompositorNodeMixRGB'); vg.blend_type = 'MULTIPLY'; vg.inputs[0].default_value = .45
ct.links.new(bl.outputs['Image'], vg.inputs[2])
ct.links.new(ld.outputs['Image'], comp.inputs['Image'])  # la viñeta se hace en Unity

cam_d = bpy.data.cameras.new('Ojo'); cam_d.sensor_fit = 'VERTICAL'; cam_d.angle_y = math.radians(62)
cam_d.dof.use_dof = False; cam_d.dof.aperture_fstop = 9
cam = bpy.data.objects.new('Ojo', cam_d); S.collection.objects.link(cam); S.camera = cam
EYE = 1.61
def look_at(p, t):
    d = Vector(t) - Vector(p)
    cam.location = p; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

VIEWS=mapa.VISTAS
cols=[[x,y,(a+b)/2,2*r,2*r,b-a] for x,y,a,b,r in mapa.COLUMNAS]; 
hojas=[(c-1.04,p-1.6,c-.24,p+1.6) if e=='y' else (p-1.6,c-1.04,p+1.6,c-.24) for e,c,p,z,h in mapa.PUERTAS if h]
prev,ruta=V.alcance(mapa.SPAWN,COLL+cols,caros=hojas); RUTAS=[]; fallos=[]
_px,_py,_pz=V.x[prev[:,0]],V.y[prev[:,1]],V.z[prev[:,2]]
for n,s in naves.NAVES.items():     # el destino de cada sala se aparta de los muebles
    b=s['b']; i=np.flatnonzero((_px>b[0]+.4)&(_px<b[2]-.4)&(_py>b[1]+.4)&(_py<b[3]-.4)&(np.abs(_pz-.05)<.1)); a=(b[2]-b[0])*(b[3]-b[1])
    if len(i)*.04<.2*a: print('sala casi cerrada',n,round(len(i)*.04),round(a))
    if len(i): p=mapa.DESTINOS['N_'+n]; k=i[np.argmin(np.hypot(_px[i]-p[0],_py[i]-p[1]))]; mapa.DESTINOS['N_'+n]=(float(_px[k]),float(_py[k]),0)
for n,p in mapa.DESTINOS.items():
    r=ruta(p)
    if r is None: fallos.append(n)
    else: RUTAS.append(dict(n=n,p=[r[i] for i in range(0,len(r),2)]+[r[-1]]))
print('No se llega a:',fallos)
ZONAS=[dict(n=z['n'],cajas=z['cajas']) for z in V.zonas]
(HERE/'layout.json').write_text(json.dumps(dict(views=VIEWS,colliders=COLL,lights=LIGHTS),default=list))
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Backrooms.blend'))
exec(compile((AQUI/'exportar.py').read_text(encoding='utf8'),str(AQUI/'exportar.py'),'exec'))
if 'unity' in ARGS: export_unity()
for k in [a for a in ARGS if a in VIEWS]:
    look_at(*VIEWS[k]); S.render.filepath=str(OUT/(k+'.png')); bpy.ops.render.render(write_still=True)
