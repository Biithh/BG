from pathlib import Path
import json,sys
j=json.loads((Path(sys.argv[1])/'Assets/Backrooms17/Nivel17.json').read_text())
items=[t for t in j['colliders'] if t[2]+t[5]*.5>.15 and t[2]-t[5]*.5<1.6 and (t[0]>72 or t[1]>56)]
n=0
for i,b in enumerate(items):
    for c in items[i+1:]:
        if max(b[5],c[5])>2.14 and min(b[5],c[5])>2.14:continue
        if b[5]>2.14 and c[5]>.8 and min(c[3],c[4])<=.24:continue
        if c[5]>2.14 and b[5]>.8 and min(b[3],b[4])<=.24:continue
        if 44<=b[1]<=50.1 and (92<b[0]<95 or 127<b[0]<130):continue
        if all((b[k+3]+c[k+3])*.5-abs(b[k]-c[k])>.072 for k in range(3)):
            if n<12:print([round(x,3) for x in b],[round(x,3) for x in c])
            n+=1
print('Coincidencias',n)
