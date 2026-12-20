import bpy, numpy as np, math, struct,json
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
res=root/'Assets/Resources'
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
B=[]; L=[]; solids=[]
def box(k,x,y,z,w,d,h,solid=True):
 B.append((k,x,y,z,w,d,h))
 if solid:solids.append([x,z,y,w,h,d])
def wall(x,y,w,d,h=2.8,z=0):
 box('Papel',x,y,z+h/2,w,d,h)
 if not z:
  box('Zocalo',x,y,.066,w+.035,d+.035,.132,False)
  box('Remate',x,y,.138,w+.04,d+.04,.014,False)
def roof(x,y,w,d,z=2.8):box('Techo',x,y,z+.08,w,d,.16,False)
def lamp(x,y,z=2.8,c=0):
 box('Metal',x,y,z-.036,1.26,.66,.07,False)
 box('Neon' if not c else 'Frio',x,y,z-.078,1.16,.556,.02,False)
 for i in [-1,0,1]:box('Rejilla',x+i*.295,y,z-.091,.012,.56,.012,False)
 L.append([x,y,z-.18,c])
box('Moqueta',0,-3,-.1,36,18,.2)
box('Moqueta',0,8,-.1,36,4,.2)
box('Goma',0,13,-.1,36,6,.2)
for i in [-1,1]:
 wall(i*18,2,.22,28,5.6)
 wall(0,2+i*14,36,.22,5.6)
roof(0,-9,36,6);roof(0,13,36,6)
for i in [-1,1]:
 roof(i*13,0,10,12)
 wall(i*8,0,.24,12,2.85,2.78)
 wall(i*13,6,10,.2,2.85,2.78)
roof(0,0,16,12,5.6);roof(0,8,36,4,5.6)
wall(0,-6,16,.22,2.85,2.78)
wall(0,10,36,.2,2.85,2.78)
# Vestíbulo
for x,w in [(-14,8),(-5,7),(6,9),(15.5,5)]:wall(x,-6,w,.24)
wall(-1.5,-10,.24,4);wall(1.5,-9,.24,6)
wall(-7,-9,8,.28);wall(9,-9,9,.28)
wall(14,-7.7,.3,3.4);wall(-14,-10,.28,4)
# Nave
wall(0,1,16,.56,1.45,4.16)
for x in [-4.6,4.6]:
 wall(x,1,.86,.86,4.17)
 wall(x,5.75,.65,.65,5.6)
wall(-2.7,-3.3,3.6,.32,2.55)
wall(2.1,4,3.5,.35,2.55)
for x in [-8,8]:
 for y,d in [(-5,2),(0,5),(5,2)]:
  if x!=8 or y!=0:wall(x,y,.25,d)
# Ventana interior
wall(8,0,.26,5,1.04,1.76)
# reducir tramo central para abrir ventana
wall(8,0,.26,5,1)
box('Roble',8,0,1.015,.44,5,.06)
for y in [-2.46,0,2.46]:box('Metal',8,y,1.39,.18,.08,.78)
box('Metal',8,0,1.745,.29,5,.045)
for y in [-2.5,2.5]:wall(11.6,y,7.2,.22)
for x in [10.5,12.6,14.7]:
 for y in [-1.6,1.6]:
  for dx in [-.24,.24]:box('Metal',x+dx,y,1.04,.04,.055,2.08)
 for i in range(6):box('Balda',x,0,.14+i*.38,.55,3.25,.04)
for y in [-.32,.08,.48]:box('Caja',10.5,y,.69,.46,.38,.30)
for y in [-.32,.08,.48]:
 box('Marfil',10.266,y,.705,.009,.21,.10,False)
 box('Tinta',10.258,y,.721,.008,.102,.017,False)
 box('Roble',10.5,y,.815,.478,.39,.027,False)
for x,y,row,count in [(10.5,.57,3,7),(10.5,-1.45,2,4),(12.6,-.65,3,12),(14.7,.3,1,7),(12.6,.48,4,5)]:
 for j in range(count):
  z=.16+.38*row
  yy=y+j*.083
  box('Verde' if j%5 else 'Roble',x,yy,z+.156,.31,.079,.312,False)
  box('Marfil',x-.158,yy,z+.191,.009,.059,.172,False)
  box('Tinta',x-.16,yy,z+.05,.012,.024,.024,False)
# Pasillos escalonados
for x,y,d in [(-11,-3.4,5.2),(-14,1.3,5.6),(-11,4.4,3.2),(-16,4.6,2.8)]:wall(x,y,.32,d)
wall(-15.9,-3.6,4.2,.32)
for x,w in [(-16.5,3),(0,23),(16.5,3)]:wall(x,6,w,.25,2.8)
# Galería
box('Moqueta',0,8,2.54,12,3,.32)
for sign in [-1,1]:
 for j in range(18):
  x=sign*(13-(j+.5)*7/18)
  box('Moqueta',x,8,.075*(j+1),7/18,2.4,.15*(j+1))
  box('Remate',x+sign*.17,8,.15*(j+1)+.004,.04,2.4,.008,False)
  for y in [6.82,9.18]:
   box('Metal',x,y,.15*(j+1)+.48,.036,.036,.96)
   box('Roble',x,y,.15*(j+1)+.93,.394,.073,.085)
for y in [6.55,9.45]:
 box('Roble',0,y,3.7,12,.09,.08)
 for i in range(49):box('Metal',-6+i*.25,y,3.2,.035,.035,1,False)
 box('Metal',0,y,3.17,12,.05,.95,True); B.pop()
# Galería técnica
for x,w in [(-16,4),(0,11),(16,4)]:wall(x,10,w,.24)
wall(-10,13,10,.24);wall(9,13,12,.24)
wall(0,14,.22,4)
for x in range(-14,-5,2):
 box('Balda',x,12.85,1.35,.17,.07,.25)
 box('Metal',x,12.805,1.35,.064,.03,.046)
box('Metal',-10,12.76,1.36,.32,.19,.52)
box('Roble',-10.13,12.63,1.36,.09,.09,.45)
for z in [1.17,1.55]:box('Roble',-10.13,12.58,z,.13,.16,.1)
for i in range(3):
 for j in range(4):box('Balda',-10+i*.052,12.654,1.41-j*.056,.04,.035,.038,False)
for y in [11.4,14.6]:
 box('Metal',0,y,2.56,35.6,.4,.32,False)
 for x in range(-16,17,3):box('Balda',x,y,2.55,.072,.44,.37,False)
# Cable helicoidal del teléfono
for j in range(80):
 t=j/79
 box('Metal',-10.13+.20*t+.008*math.cos(j*2.2),12.59+.066*t+.009*math.sin(j*2.2),1.125-.47*math.sin(math.pi*t),.021,.021,.027,False)
# Banco
for x in [-5,-3]:box('Metal',x,5,.22,.07,.51,.44)
for y in [4.78,4.95,5.12]:box('Roble',-4,y,.45,2.3,.15,.06)
for x in [-16,-12,-6,0,6,12,16]:lamp(x,-10.5)
for x in [-12,-4,4,16]:lamp(x,-7.5)
for x in [-16.6,-12.5,-9.5,9.6,13.4,16.6]:
 for y in [-4.5,0,4.5]:
  if (x,y) not in [(-12.5,0),(13.4,4.5),(-16.6,4.5)]:lamp(x,y,2.8,int(x>9 and y==0))
for x in [-6,-2,2,6]:
 for y in [-4,-.9,3.5,8]:lamp(x,y,5.6)
for x in [-16,-10,10,16]:lamp(x,8,5.6)
for x in [-15,-7,4,12,16]:lamp(x,12.15,2.8,1)
for x in [-12,-3,8,14]:lamp(x,15.25,2.8,1)
# Reloj de fichar sobre el banco, detenido a las tres en punto.
box('Roble',-3.5,5.83,1.98,.62,.095,.62,False)
box('Marfil',-3.5,5.775,1.98,.545,.018,.545,False)
for j in range(12):
 a=j*math.pi/6
 box('Tinta',-3.5+.226*math.sin(a),5.759,1.98+.226*math.cos(a),.024,.012,.024,False)
box('Tinta',-3.5,5.75,2.073,.016,.01,.202,False)
box('Tinta',-3.44,5.74,1.98,.145,.01,.026,False)
# Rejillas en los conductos y difusores de techo.
for y in [11.4,14.6]:
 for x in [-12,-3,9]:
  box('Metal',x,y,2.39,.96,.34,.04,False)
  for j in range(22):
   box('Balda',x-.42+j*.04,y,2.36,.017,.30,.026,False)
for x,y,z in [(0,-7.2,2.8),(-4,-2.5,5.6),(4,2,5.6),(11.7,0,2.8),(-12.3,1,2.8)]:
 box('Balda',x,y,z-.015,.62,.62,.03,False)
 for j in range(13):
  box('Metal',x,y-.24+j*.04,z-.034,.51,.023,.012,False)
# Sombras sobre los colores de vértice, sin luces de tiempo real.
from mathutils.bvhtree import BVHTree
corners=[]; polygons=[]
for name,x,y,z,w,d,h in B:
 if name not in ['Papel','Techo','Moqueta','Balda','Caja','Roble','Metal'] or max(w,d,h)<.5:continue
 base=len(corners)
 corners.extend([(x+i*w/2,y+j*d/2,z+k*h/2) for i in [-1,1] for j in [-1,1] for k in [-1,1]])
 for face in [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)]:
  polygons.append(tuple(base+i for i in face))
tree=BVHTree.FromPolygons(corners,polygons)
def blocked(point,delta):
 return tree.ray_cast(point,delta,delta.length-.01)[0] is not None
colors={'Verde':'43605a','Marfil':'ffedc5','Tinta':'201d16','Papel':'ffffff','Techo':'ffffff','Moqueta':'ffffff','Goma':'ffffff','Metal':'49483e','Roble':'815034','Zocalo':'715638','Remate':'ad9066','Balda':'b3b1a2','Caja':'b19772','Rejilla':'cdcaaa','Neon':'fffde0','Frio':'ecffff'}
data=open(res/'Meshes/Nave.bytes','wb')
data.write(struct.pack('<i',len(colors)))
def emit(a,fmt):data.write(np.ascontiguousarray(a,dtype=fmt).tobytes())
for k,col in colors.items():
 verts=[];faces=[];uv=[];norm=[];offset=0
 for name,*v in B:
  if k!=name:continue
  mid=np.array(v[:3]);size=np.array(v[3:])
  for axis in range(3):
   u=(axis+1)%3;v2=(axis+2)%3
   a,b=[max(1,math.ceil(size[j]/(.25 if max(size)>1 else 1))) for j in [u,v2]]
   for sign in [-1,1]:
    A,D=np.meshgrid(np.linspace(-.5,.5,a+1),np.linspace(-.5,.5,b+1))
    pt=np.zeros((A.size,3));pt[:,axis]=sign*.5;pt[:,u]=A.ravel();pt[:,v2]=D.ravel()
    pt=pt*size+mid;verts.append(pt)
    if k=="Roble" and abs(size[0]-.394)<.00001: pt[:,2]-=np.sign(mid[0])*(pt[:,0]-mid[0])*2.7/7
    uv.append(pt[:,sorted([u,v2])]/2.4)
    norm.append(np.tile(np.eye(3)[axis]*sign,(len(pt),1)))
    i=np.arange(A.size).reshape(A.shape)[:-1,:-1].ravel()+offset
    f=np.stack([i,i+1,i+a+2,i+a+1],axis=1)
    faces.append(f if sign==1 else f[:,::-1]);offset+=len(pt)
 P=np.vstack(verts);F=np.vstack(faces);U=np.vstack(uv);N=np.vstack(norm)
 light=np.full(P.shape,[.102,.088,.062])
 for x,y,z,c in L:
  delta=[x,y,z]-P
  d2=(delta**2).sum(1)
  idx=np.where(d2<81)[0];r=d2[idx];d=delta[idx]
  cos=(N[idx]*d).sum(1)/np.sqrt(r+.01)
  # Dos extremos del tubo y rebote difuso en las zonas ocultas.
  direct=np.maximum(0,cos)
  visible=np.where((direct>.001)&(r<64))[0]
  origin=P[idx[visible]]+.006*N[idx[visible]]
  for dx in [-.36,.36]:
   target=Vector((x+dx,y,z))
   hit=np.fromiter((blocked(o,target-o) for o in map(Vector,origin)),bool,len(origin))
   direct[visible[hit]]*=.45
  power=(.115+direct)*(.25+.75*np.clip(d[:,2]*2,0,1))*np.maximum(0,1-r/81)**2/(r+1.6)
  if (x,y) in [(-4,-.9),(6,3.5),(-12,-7.5),(4,12.15)]:power*=.28
  light[idx]+=power[:,None]*([2.85,4.55,5.6] if c else [5.45,4.93,3.9])
  if k=='Techo':
   glow=np.maximum(0,1-r/3)**3
   light[idx]+=glow[:,None]*([.28,.45,.56] if c else [.52,.45,.28])
 if k=='Papel':
  edge=np.abs(P[:,2]-.16)
  light*=1-.19*np.exp(-edge[:,None]*4)
 if k in ['Moqueta','Goma']:
  for bx,by,bw,bd in [(-4,5,1.9,.27),*[(xx,0,.4,3.1) for xx in (10.5,12.6,14.7)]]:
   gap=np.maximum(0,np.abs(P[:,:2]-[bx,by])-[bw/2,bd/2])
   light*=1-.52*np.exp(-np.sum(gap**2,axis=1)[:,None]*9)
 ao=np.ones(len(P))
 for name,x,y,z,w,d,h in B:
  if name not in ['Papel','Techo','Goma','Moqueta']:continue
  dist=np.maximum(0,np.abs(P+N*.04-[x,y,z])-[w/2,d/2,h/2])
  r=(dist**2).sum(1)
  ao=np.minimum(ao,np.where(r<.0017,1,.43+.57*np.minimum(1,np.sqrt(r)*1.9)))
 light*=ao[:,None]
 tint=(np.array(list(bytes.fromhex(col)))/255)**2.2
 C=np.minimum(1,light*tint)
 if k in ['Neon','Frio']:C[:]=tint
 mesh=bpy.data.meshes.new(k);mesh.from_pydata(P.tolist(),[],F.tolist());mesh.update()
 obj=bpy.data.objects.new(k,mesh);S.collection.objects.link(obj)
 mesh.uv_layers.new().data.foreach_set('uv',U[F.ravel()].astype('f').ravel())
 attr=mesh.color_attributes.new(name='Lux',type='FLOAT_COLOR',domain='POINT')
 attr.data.foreach_set('color',np.c_[C,np.ones(len(C))].astype('f').ravel())
 m=bpy.data.materials.new(k);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 def node(n):return nt.nodes.new('ShaderNode'+n)
 vc=node('VertexColor');vc.layer_name='Lux';out=node('OutputMaterial');em=node('Emission');src=vc.outputs[0]
 if (res/'Textures'/(k+'.png')).exists():
  tex=node('TexImage');tex.image=bpy.data.images.load(str(res/'Textures'/(k+'.png')))
  mix=node('MixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
  nt.links.new(src,mix.inputs[1]);nt.links.new(tex.outputs[0],mix.inputs[2]);src=mix.outputs[0]
 nt.links.new(src,em.inputs[0]);nt.links.new(em.outputs[0],out.inputs[0]);mesh.materials.append(m)
 data.write(bytes([len(k)])+k.encode());emit([len(P),len(F)*6],'i')
 emit(np.c_[P[:,[0,2,1]],U,C**(1/2.2)],'f');emit(F[:,[0,1,2,0,2,3]],'i')
 print(k,len(P),flush=True)
emit([len(solids)],'i');emit(solids,'f');data.close()
(root/'Blender/volumenes.json').write_text(json.dumps(solids))
cam=bpy.data.cameras.new('35mm');cam.lens=21
o=bpy.data.objects.new('Vista',cam);S.collection.objects.link(o);S.camera=o
S.render.engine='CYCLES';S.cycles.use_denoising=False;S.cycles.samples=4;S.render.resolution_x=960;S.render.resolution_y=540;S.render.resolution_percentage=100;S.view_settings.view_transform='Standard'
bpy.ops.file.pack_all()
for j,(pos,target) in enumerate([((1,-5.51,1.61),(0,5,1.95)),((-4,7.1,4.31),(1,-1,1.6)),((5.65,-1.7,1.6),(10,0,1.3)),((-6,11.1,1.61),(-11,12.6,1.5)),((-1,1.8,1.61),(-4,5.8,1.51)),((0,-10.65,1.61),(0,4,1.61))]):
 o.location=pos;o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
 S.render.filepath=str(root/('Vista%d.png'%j))
 if j==0:bpy.ops.wm.save_as_mainfile(filepath=str(root/'Blender/Edificio.blend'))
 bpy.ops.render.render(write_still=True)
