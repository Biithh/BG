"""Transferir sólo iluminación, respetando los índices y la geometría del juego."""
import json, struct, sys, math
from pathlib import Path
src, bake, out = map(Path, sys.argv[1:4])
def meshes(folder):
    items = json.loads((folder/'mapa22.json').read_bytes())['mallas']
    return {m['nombre']:m for m in items if m['tipo'] != 'L'}
old, new = meshes(src), meshes(bake)
assert old.keys() == new.keys(), old.keys() ^ new.keys()
data = bytearray((src/'mapa22.bytes').read_bytes())
light = (bake/'mapa22.bytes').read_bytes()
xyz = struct.Struct('<3f').unpack_from
changed = 0
for name,m in old.items():
    b = new[name]
    i,j,n,k = m['desde'],b['desde'],m['nv'],b['nv']
    if m['tipo']=='E':
        assert n==k and m['atlas']==b['atlas'] and data[i:i+40*n]==light[j:j+40*k],name
        continue
    a,c = i+32*n,j+32*k
    if n==k and data[i:a]==light[j:c]:
        data[a:a+24*n] = light[c:c+24*k]
        continue
    # El decimador de distintas versiones de Blender puede variar la triangulación.
    # Buscar la muestra de la misma superficie más cercana dentro de la misma malla.
    def key(p):
        return tuple(round(v*100000) for v in p)
    lookup = {}
    for q in range(k):
        lookup.setdefault(key(xyz(light,j+12*q)),[]).append(q)
    def score(q):
        return math.dist(p,xyz(light,j+12*q)) + .045*math.dist(normal,xyz(light,j+12*(q+k)))
    for t in range(n):
        p,normal = xyz(data,i+12*t),xyz(data,i+12*(t+n))
        candidates = lookup.get(key(p))
        if not candidates:
            changed += 1
            candidates = range(k)
        q = min(candidates,key=score)
        if math.dist(p,xyz(light,j+12*q)) > .12:
            raise ValueError((name,t,p))
        for channel in (0,1):
            start,end = a+12*(t+channel*n),c+12*(q+channel*k)
            data[start:start+12]=light[end:end+12]
    print(name,n,k,changed,flush=True)
(out/'mapa22.bytes').write_bytes(data)
print('Verificados',len(old),'bloques. Posiciones aproximadas:',changed)
