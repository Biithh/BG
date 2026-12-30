"""Generar la sala del vac?o en el mapa de Unreal y registrar los accesos."""
import json
import traceback
from pathlib import Path
import unreal as ue

root = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
status = root / 'Saved/vacio.ok'
tag = ue.Name('SalaVacio')
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
load = ue.EditorAssetLibrary.load_asset
cube = load('/Engine/BasicShapes/Cube')
paper, cream, trim = [load('/Game/BG/Materiales/' + n) for n in
                            ('M_PapelNivel0','MI_LumCaja','M_ZocaloNivel0')]

def spawn(cls, name, x, z, y):
    a = actors.spawn_actor_from_class(cls, ue.Vector(z*100,x*100,y*100), ue.Rotator())
    a.set_editor_property('tags',[tag])
    a.set_actor_label(name)
    a.set_folder_path('Nivel0/Vacio/' + name)
    return a

# Coordenadas del juego en metros, altura de la cara superior.
def box(name,x,z,top,w,d,h,mat=paper):
    a = spawn(ue.StaticMeshActor,name,x,z,top-h/2)
    a.set_actor_transform(ue.Transform(ue.Vector(z*100,x*100,(top-h/2)*100),
                          ue.Rotator(),ue.Vector(d,w,h)),False,False)
    c = a.static_mesh_component
    c.set_static_mesh(cube)
    c.set_material(0,mat)
    c.set_collision_profile_name('BlockAll')
    return a

def light(x,z,y,power,r):
    a = spawn(ue.PointLight,'Luz',x,z,y)
    c = a.get_component_by_class(ue.LightComponent)
    c.set_mobility(ue.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units',ue.LightUnits.LUMENS)
    c.set_editor_property('intensity',power)
    c.set_editor_property('attenuation_radius',100*r)
    c.set_cast_shadows(False)
    c.set_light_color(ue.LinearColor(1,.87,.63,1))
    return a

def deck(x,z,y,w,d):
    box('Descansillo',x,z,y-.055,w,d,.38)
    box('Huella',x,z,y,w+.035,d+.035,.055,cream)

def hall():
    box('Fondo',0,224,-6,48,48,.4,trim)
    box('Techo',0,224,13.4,48,48,.4,cream)
    for s in (-1,1):
        for k in (-1,1):
            box('Pared',24.2*s,224+k*12.75,13,.4,22.5,19)
        box('Dintel',24.2*s,224,13,.4,3,10)
        deck(27.75*s,224,0,16.5,3)
        for k in (-1,1):
            box('Paso',30.2*s,224+k*1.65,3,11.6,.3,3)
        box('Paso',30.2*s,224,3.3,11.6,3,.3,cream)
        for x in (26,34):
            fixture(x*s,224,3,1550,4)
        z=224+24.2*s
        for k in (-1,1):
            box('Pared',12.75*k,z,13,22.5,.4,19)
        box('Dintel',0,z,13,3,.4,10)
        box('Umbral',0,z,0,3,.4,6)
        z=224+27*s
        deck(0,z,0,3,5.2)
        for k in (-1,1):
            box('Pasillo',1.65*k,z,3,.3,5.2,3)
        box('Pasillo',0,z,3.3,3,5.2,.3,cream)
        box('Pasillo',0,224+29.75*s,3,3,.3,3)
        fixture(0,z,3,1450,4)
        deck(0,224+21.75*s,0,3,4.5)
    roof_obstacles=[]
    for x,z,w,d in [(-14,211,2,2),(-5,219,2,2.6),(5,211,1.8,2),
                    (14,219,2.5,2),(-14,229,1.7,2),(5,229,2,2),
                    (-5,238,2,2),(14,238,2,2.7)]:
        roof_obstacles.append((x,z,w/2+.63,d/2+.63))
        box('Pilar',x,z,13,w,d,19)
        box('Base',x,z,-5.75,w+.12,d+.12,.25,trim)
    # Red de islas. Cada enlace recorre seis metros entre bordes.
    nodes=set()
    def route(*path):
        for x,z,h in path:
            if (x,z,h) not in nodes and h>-6:
                deck(x,z,h,3,3)
            nodes.add((x,z,h))
        for a,b in zip(path,path[1:]):
            (x,z,h),(u,v,t)=sorted((a,b),key=lambda p:p[2])
            span=abs(u-x)+abs(v-z)
            dx,dz=(u-x)/span,(v-z)/span
            assert dx*dz==0 and ((span==9 and t-h in (0,3)) or (span==18 and t-h==6))
            if t==h:
                deck((u+x)/2,(v+z)/2,h,6 if dx else 2.65,6 if dz else 2.65)
            else:
                count=(span-3)*3
                for i in range(count):
                    l=1.5+(i+.5)/3
                    box('Escalon',x+l*dx,z+l*dz,h+(i+1)*(t-h)/count,
                        1/3 if dx else 2.65,1/3 if dz else 2.65,.46,cream)
    route((0,206,0),(0,215,3),(9,215,6),(9,224,6),(0,224,3),(0,233,0),(0,242,0))
    route((0,206,0),(-9,206,0),(-9,215,-3),(-9,224,-6))
    route((-9,206,0),(-18,206,3),(-18,215,6),(-18,224,6),(-9,224,9))
    route((0,215,3),(-9,215,3),(-9,224,0),(-18,224,0),(-18,233,3),(-9,233,6))
    route((0,233,0),(-9,233,-3),(-9,242,-6))
    route((0,242,0),(-9,242,3),(-18,242,6))
    route((0,206,0),(9,206,-3),(18,206,-6))
    route((9,215,6),(18,215,9),(18,224,9))
    route((9,224,6),(9,233,9),(0,233,9))
    route((0,242,0),(9,242,3),(18,242,6),(18,233,6))
    route((0,233,0),(9,233,-3),(18,233,-3),(18,224,0),(9,224,0),(9,215,-3),(0,215,-6))
    # Tramos largos y enlaces transversales a distintas alturas.
    route((0, 233, 9), (0, 215, 3))
    route((9, 224, 0), (9, 242, 6))
    route((-9, 224, 9), (-9, 206, 3))
    route((9, 206, -3), (9, 224, 3))
    route((9, 242, 3), (9, 224, -3))
    route((18, 233, 6), (18, 215, 0))
    route((-9, 206, 3), (9, 206, 9))
    route((-9, 242, 3), (-9, 224, -3))
    route((9, 215, 6), (9, 206, 9))
    route((9, 233, 9), (18, 233, 6))
    route((18, 215, 0), (9, 215, -3))
    route((-9, 233, 6), (-9, 224, 9))
    route((9, 224, 6), (18, 224, 9))
    route((0, 233, 9), (-9, 233, 6))
    route((0, 224, 3), (-9, 224, 0))
    route((-18, 233, 3), (-18, 242, 6))
    route((-18, 215, 6), (-9, 215, 3))
    route((9, 233, -3), (9, 242, 0))
    route((-9, 215, -3), (-18, 215, 0))
    route((-18, 215, 0), (-18, 224, 3))
    route((9, 242, 0), (18, 242, -3))
    route((18, 242, -3), (18, 233, 0))
    route((-18, 224, 6), (-18, 233, 9))
    route((18, 215, 9), (18, 206, 6))
    route((18, 206, 6), (9, 206, 9))
    route((-9, 224, -3), (0, 224, 0))
    route((9, 224, -3), (0, 224, 0))
    route((-9, 233, -3), (-18, 233, 0))
    route((-18, 233, 0), (-18, 224, -3))
    route((-9, 233, 6), (-9, 242, 9))
    route((9, 242, 6), (0, 242, 3))
    route((-18, 224, 0), (-18, 215, -3))
    route((-18, 215, -3), (-18, 206, 0))
    route((-18, 224, 3), (-18, 233, 6))
    for x,z,dx,dz in [(-11,208,1,0),(11,209,0,1),(-16,237,1,0),(4,239,0,-1)]:
        for i in range(12):
            roof_obstacles.append((x+dx*i/3,z+dz*i/3,.85 if dx else 1.85,.85 if dz else 1.85))
            box('Invertida',x+dx*i/3,z+dz*i/3,13,1/3 if dx else 2.4,
                1/3 if dz else 2.4,(i+1)/6,cream)
    for x in range(-21,22,6):
        for z in range(203,246,6):
            # Evitar los pilares y los peldaños invertidos del techo.
            if not any(abs(x-u)<a and abs(z-v)<b for u,v,a,b in roof_obstacles):
                fixture(x,z,13,17500,16)
    for x in range(-20,21,10):
        for z in range(204,245,10):
            light(x,z,1,5100,10)

def side_rooms():
    # Sala baja con hileras de pilares y luz alterna.
    box('Moqueta',-51,224,0,30,30,.4,trim)
    box('Plafon',-51,224,3.7,30,30,.3,cream)
    for k in (-1,1):
        box('Cierre',-66.15,224+k*8.25,3.4,.3,13.5,3.4)
    for k in (-1,1):
        box('Cierre',-51,224+k*15.15,3.4,30,.3,3.4)
        box('Cierre',-36.15,224+k*8.25,3.4,.3,13.5,3.4)
    box('Cierre',-36.15,224,3.4,.3,3,.4)
    for i in range(5):
        for j in range(6):
            x,z=-39-i*6,211.5+j*5
            box('Columna',x,z,3.4,1.25,1.25,3.4)
            box('Zocalo',x,z,.17,1.36,1.36,.17,trim)
            if j<5 and (i+j)%3:
                fixture(x,z+2.5,3.4,2300,6,1 if (i,j)==(2,2) else 0)

    # El Pozo: cuatro alas alrededor de un hueco de 48 x 48.
    # Galerias exteriores de 10 m, con un paso continuo al borde y otro detras.
    box('Cubierta',70,224,28.4,68,68,.4,cream)
    box('FondoPozo',70,224,-92,68,68,.5,trim)
    for k in (-1,1):
        box('Exterior',70,224+34.15*k,28,68,.3,120)
        box('Exterior',35.85,224+k*17.75,28,.3,32.5,120)
    box('Exterior',104.15,224,28,.3,68,120)
    box('Exterior',35.85,224,28,.3,3,25)
    box('Exterior',35.85,224,0,.3,3,89)
    import random
    rng=random.Random(301)
    for level in range(-23,7):
        y=level*4
        for side in range(4):
            sign=1 if side<2 else -1
            def pos(u,r):
                return (70+sign*r,224+u) if side%2==0 else (70+u,224+sign*r)
            def piece(n,u,r,top,w,d,h,mat=paper):
                if side%2==0:w,d=d,w
                box(n,*pos(u,r),top,w,d,h,mat)
            if level>-23 and side==2:
                piece('Galeria',-5,29,y,58,10,.4,cream)
            elif level>-23:
                piece('Galeria',0,29,y,68 if side%2==0 else 48,10,.4,cream)
            # Habitaciones de seis metros con huecos hacia el pasillo trasero.
            for i in range(9):
                u=6*i-24
                if not (side==2 and level in (0,-23) and i==4):
                    piece('Tabique',u,28.4,y+3.6,.16,5.6,3.6)
                if i==8:break
                mid=u+3
                if level in (0,-23) and side==2 and i in (3,4):
                    continue
                piece('FondoCuarto',mid+rng.choice([-1,1])*.86,31.2,y+3.6,4.28,.16,3.6)
                if rng.random() < (.70 if -4<=level<=3 else .36 if level>=-10 else .105):
                    fixture(*pos(mid,28),y+3.6,rng.choice([2750,3600,4200]),4.9)
            if level==0:
                for u in (-21,-9,9,21):
                    fixture(*pos(u,32.6),3.6,1750,4)
    # Esquina noroeste. El tramo de la derecha baja y el izquierdo sube.
    for floor in range(-23,7):
        y=4*floor
        if floor>-23:
            box('Rellano',41,249.75,y,10,3.5,.4,cream)
        if floor<6:
            box('MediaPlanta',40.5,256.75,y+2,6.2,2.5,.4,cream)
            for i in range(12):
                z=251.5+(i+.5)/3
                box('Subida',39,z,y+(i+1)/6,2.8,1/3,.38,cream)
                box('Bajada',42,z,y+4-i/6,2.8,1/3,.38,trim)
            light(40.5,257,y+4.5,980,4)
        if floor>-23:
            for x,w in [(36.7,1.4),(44.8,2.4)]:
                box('Lateral',x,254.75,y,w,6.5,.4,cream)
        if floor==6:
            box('Remate',39,251.6,y+3.6,2.8,.2,3.6)
        box('Separador',40.5,253.5,y+4,.2,4,4)
        for x in (37.5,43.5):
            box('CajaEscalera',x,254.75,y+4,.2,6.5,4)
        fixture(40.5,249.8,y+3.6,2400,5.5)
        # Luz de referencia en cada esquina, incluso en las plantas oscuras.
        for x,z in [(45,247),(95,247),(95,201),(45,201)]:
            light(x,z,y+2.7,850,5)
    for x,z in [(50,204),(90,244),(50,244),(90,204),(70,224)]:
        light(x,z,-86,6400,19)
    light(40,224,2.8,2100,5)
    light(44,224,2.8,1300,4)

# Mismo formato, escala y orientacion que las luminarias de Mapa22.
# ALamparas instancia la caja, el reflector, los cuatro tubos y la luz rectangular.
fixtures=[]
def fixture(x,z,ceiling,power,r,channel=0):
    fixtures.append(dict(p=[round(z*100,3),round(x*100,3),round(ceiling*100,3)],
                         q=[0,0,-.7071068,.7071067],s=[1,1,.55],e=[0,0,0,0],
                         g=0,zona=1,potencia=1,rota=0,vacio=True,
                         lumenes=power,radio=r*100,fallo=channel))

def lower_gallery():
    # Desde la pared oeste del Pozo hasta el extremo de la sala de columnas.
    # Dos salas intercaladas con pasillos, sin planos de colision en las uniones.
    for a,b,width,h in [(18,36,3,3),(-4,18,18,4.6),(-24,-4,3,3),
                         (-54,-24,24,6),(-66,-54,3,3)]:
        x=(a+b)/2
        top=-92+h
        box('SueloInferior',x,224,-92,b-a,width,.35,trim)
        box('TechoInferior',x,224,top+.3,b-a,width,.3,cream)
        for k in (-1,1):
            z=224+k*(width/2+.12)
            box('PapelInferior',x,z,top,b-a,.24,h)
            box('Zocalo',x,z-k*.145,-91.84,b-a,.05,.16,cream)
        if width==3:
            for i in range(3):
                fixture(a+(i+.5)*(b-a)/3,224,top,1350,5,2 if a==18 and i==1 else 0)
        else:
            for end in (a+.12,b-.12):
                for k in (-1,1):
                    box('PapelInferior',end,224+k*(width+3)/4,top,.24,(width-3)/2,h)
                box('Dintel',end,224,top,.24,3,h-3)
    # Tabiques desfasados con dos pasos laterales.
    for x,k in [(12,1),(6,-1),(0,1)]:
        box('Biombo',x,224+4*k,-87.4,.45,5,4.6)
        box('Retorno',x-1.6,224+6.3*k,-87.4,3,.4,4.6)
    for x in (15,9,3,-2):
        for z in (220,228):
            fixture(x,z,-87.4,5600,8,3 if (x,z)==(9,220) else 0)
    # Nave de vigas, con dos hileras de apoyos y el centro libre.
    for x in (-29,-39,-49):
        box('Viga',x,224,-86,1.6,24,.85)
        for z in (217,231):
            box('Apoyo',x,z,-86.85,1.55,1.55,5.15)
            box('Pie',x,z,-91.76,1.66,1.66,.24,cream)
    for x in (-26,-34,-44,-52):
        for z in (216,224,232):
            fixture(x,z,-86,9400,10,4 if (x,z)==(-34,224) else 0)
    fixture(41,224,-88.4,2700,6,5)
    # Escalera en U independiente del hueco principal: 23 plantas de cuatro metros.
    for k in (-1,1):
        box('CajaRetorno',-71,224+k*3.1,3.4,10,.2,95.4)
        box('Jamba',-66.12,224+k*2.25,0,.24,1.5,92)
    box('CierreRetorno',-76.1,224,3.4,.2,6,95.4)
    box('CierreRetorno',-66.12,224,0,.24,3,89)
    box('CubiertaRetorno',-71,224,3.7,10,6,.3,cream)
    box('BaseRetorno',-72.75,224,-92,6.5,6,.4,trim)
    box('SeparadorRetorno',-71.5,224,3.4,4,.2,95.4)
    box('RemateRetorno',-69.6,222.5,3.4,.2,2.8,3.4)
    for i in range(24):
        y=-92+i*4
        box('RellanoRetorno',-67.75,224,y,3.5,6,.4,cream)
        fixture(-67.75,224,y+(3.4 if i==23 else 3.6),1700,5)
        if i==23:break
        box('GiroRetorno',-74.75,224,y+2,2.5,6,.4,cream)
        light(-75,224,y+4.4,1050,4)
        for j in range(12):
            x=-69.5-(j+.5)/3
            box('SubidaRetorno',x,222.5,y+(j+1)/6,1/3,2.8,.38,cream)
            box('BajadaRetorno',x,225.5,y+4-j/6,1/3,2.8,.38,trim)

def register():
    lights=root/'Content/Datos/luminarias.json'
    base=[o for o in json.loads(lights.read_text(encoding='utf8')) if not o.get('vacio')]
    assert len(fixtures)>300 and sum(bool(o['fallo']) for o in fixtures)==5
    lights.write_text(json.dumps(base+fixtures),encoding='utf8')
    file=root/'Content/Datos/juego.json'
    j=json.loads(file.read_text(encoding='utf8'))
    places=j['PanelTP'][0]['campos']['lugares']
    group='Escaleras sin destino'
    places[:]=[p for p in places if p['grupo']!=group]
    i=next(i for i,p in enumerate(places) if p['nivel']=='Nivel 0')
    for name,p,yaw,pitch in [('El Pozo',[45.3,0,225.5],76,14),
                             ('Bajada del Pozo',[42,0,249.5],0,22),
                             ('Fondo del Pozo',[49,-92,244],135,-42),
                             ('Cima del Pozo',[45.2,24,233],110,35),
                             ('Pasillo del fondo',[47,-92,224],-90,0),
                             ('Sala de tabiques',[16,-92,224],-90,0),
                             ('Nave de vigas',[-26,-92,224],-90,-4),
                             ('Escalera de regreso',[-67,-92,222.5],-90,-10),
                             ('Sala de columnas',[-37,0,224],-90,0),
                             ('Entrada al vacio',[0,0,202],0,-6),
                             ('Pasarela alta',[9,6,224],-115,14),
                             ('Fondo del vacio',[0,-6,224],140,-26)]:
        places.insert(i,dict(nombre=name,pie=p,rumbo=yaw,cabeceo=pitch,nivel='Nivel 0',grupo=group))
        i+=1
    steps=j['Verticalidad'][0]['campos']['pasos']
    zig=next(s for s in steps if s['nombre']=='zigzag')
    if not any(s['nombre']=='vacio_salida' for s in steps):
        for n,z,dest in [('salida',253,zig['destino']),('volver',195,[21.6,.05,137])]:
            steps.append(dict(zig,nombre='vacio_'+n,caja=dict(centro=[0,1.15,z],tam=[3,2.3,1]),destino=dest,rumbo=180))
        zig.update(destino=[0,.05,197],rumbo=0)
    file.write_text(json.dumps(j,ensure_ascii=False),encoding='utf8')

try:
    assert all([cube,paper,cream,trim])
    ue.EditorLoadingAndSavingUtils.load_map('/Game/Nivel0/Nivel0')
    for a in actors.get_all_level_actors():
        if tag in a.get_editor_property('tags'):
            actors.destroy_actor(a)
    hall()
    side_rooms()
    lower_gallery()
    assert ue.get_editor_subsystem(ue.LevelEditorSubsystem).save_current_level()
    register()
    status.write_text('ok')
except Exception:
    status.write_text(traceback.format_exc())
ue.SystemLibrary.quit_editor()

