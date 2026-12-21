from pathlib import Path
import json,sys,math
root=Path(sys.argv[1])
j=json.loads((root/'Intercambio/Nivel17.json').read_text())
views=json.loads((root/'layout.json').read_text())['views']
marks=[
('Recepcion','Recepción','Aquí comienzas la visita. El vestíbulo conecta con la cafetería al sur, el aula al norte y las ventanillas al oeste.'),
('Cantina','Cafetería','El mostrador de servicio comunica con la recepción a través de un arco.'),
('Aula','Aula','La puerta que queda al lado de la pantalla conduce al distribuidor.'),
('Lectura','Sala de lectura','El suelo de parqué y las lámparas de sobremesa anuncian la zona de consulta.'),
('Hemeroteca','Hemeroteca','Sigue las estanterías hasta la puerta lateral.'),
('Socios','Salón','Busca la salida que apunta a la segunda cafetería.'),
('Reflejo','Otra cafetería','Las sillas van desapareciendo a medida que sigues las mesas.'),
('Tazas','Máquinas','Tres máquinas de bebidas esperan al otro lado de la pared.'),
('Galeria','Galería','Al sur hay arcos abiertos. Los del norte parecen iguales hasta que ves el gres al fondo.'),
('Mostrador','Ventanillas','Rodea el mostrador para mirar hacia la sala desde el otro lado del cristal.'),
('Atrio','Atrio','Las escaleras de ambos extremos se comunican por el balcón.'),
('Balcon','Balcón','La misma sala vista desde la planta superior.'),
('Anden','Bajo el balcón','Las salidas a ras del suelo llevan al claustro y al registro.'),
('Baldosas','Patio de gres','Busca el cambio de suelo al oeste del claustro.'),
('Espera','Espera','El sofá, la mesa y las dos lámparas forman la primera escena.'),
('Eco','Eco','El hueco de la mesa aparece entre lámparas repetidas.'),
('Ausencia','Ausencia','Usa la linterna para buscar los enchufes donde estaban las lámparas.'),
('Linea','Pasillo norte','El techo baja y las paredes se estrechan a intervalos.'),
('Esquina','Fondo','Las molduras pierden altura al avanzar.'),
('Rastro','Registro','Al otro lado de las ventanillas ciegas.'),
('Tele','Televisor','Una referencia para volver al sector original.'),
('Paso2','Puerta','Pulsa E cerca del pomo. Puedes abrirla desde ambos lados.')]
shapes=[]
def rect(x,y,w,b,col):
    shapes.append(f'<rect x="{x:.2f}" y="{84-y-b:.2f}" width="{w:.2f}" height="{b:.2f}" fill="{col}"/>')
rect(0,0,184,84,'#423929')
rect(156,0,28,84,'#593934')
rect(0,0,72,56,'#253537')
rect(92,50,38,6,'#60492f')
for x,y,z,w,b,h in j['colliders']:
    if z+h/2<.19 or z-h/2>1.8:continue
    if 44<y<50 and (92<x<95 or 127<x<130) and b<.32:continue
    w=max(w,.235);b=max(b,.235)
    rect(x-w/2,y-b/2,w,b,'#dcd3b9' if h>1.8 else '#8d836e')
for x in [92.1,127.45]:
    for k in range(20):rect(x,44+.3*k,2.45,.115,'#d4b377')
for x,y,z,a in j['leaves']:
    w,b=(1.34,.32) if abs(math.sin(math.radians(a)))<.5 else (.32,1.34)
    rect(x-w/2,y-b/2,w,b,'#da875d')
for x,y in [(72,10),(72,32),(72,47),(8,56),(20,56),(38,56),(58,56)]+[(156,y) for y in (12,21,34,52,70,80)]:
    shapes.append(f'<circle cx="{x}" cy="{84-y}" r=".76" stroke="#90eed5" stroke-width=".34" fill="#204339"/>')
buttons=[]
for i,(k,name,desc) in enumerate(marks,1):
    x,y,z=views[k][0]
    buttons.append(f'<button style="left:{100*x/184:.3f}%;top:{100-100*y/84:.3f}%" title="{name}" aria-label="{i}. {name}" data-k="{k}" data-note="{desc}">{i}</button>')
out="""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Cartógrafo · Plano 17</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;width:min(96vw,1780px);background:#121410;color:#ece9d9;font:15px/1.55 system-ui}header,nav,footer{display:flex;align-items:center;flex-wrap:wrap;gap:12px 24px}header{justify-content:space-between;margin:22px 0 12px}a{color:#edd89c}h1{font-size:clamp(20px,2.2vw,34px);line-height:1.2;font-weight:510;margin:6px 0}small{color:#c3b187;letter-spacing:.18em}main{display:grid;grid-template-columns:1fr minmax(265px,24%);gap:22px;align-items:start;margin:16px 0}section{position:relative}section svg,img{display:block;width:100%}button{position:absolute;transform:translate(-50%,-50%);border-radius:50%;border:1px solid #fff4d3;background:#1f241ef2;color:white;width:clamp(19px,1.65vw,31px);aspect-ratio:1;cursor:pointer;font:bold clamp(11px,.88vw,16px) system-ui;padding:0;box-shadow:0 2px 6px #0008}button[aria-pressed=true],button:hover{background:#ffde8c;color:#241e11;outline:2px solid #080a0b;z-index:2}nav,footer,p{color:#c3c4b8}nav span:before{content:'';margin-right:8px;display:inline-block;width:11px;height:11px;background:var(--c)}aside{background:#1b1e19;border-radius:6px;overflow:hidden}article{padding:18px}h2{font-size:23px;margin:6px 0}p{margin:0 0 12px}footer{margin-bottom:20px;font-size:14px}img{aspect-ratio:16/9} @media(max-width:980px){main{grid-template-columns:1fr}aside{display:grid;grid-template-columns:1fr 1fr}article{padding:8px}nav{font-size:13px}}@media(max-width:640px){aside{display:block}section{min-width:800px}main{display:block;overflow:auto}aside{position:sticky;left:0;margin-top:12px}}
</style><header><div><small>CARTÓGRAFO · 0.17</small><h1>Backrooms · Planta principal</h1></div><a href="Comparar17.html">Comparar Blender y Unity</a></header>
<nav><span style="--c:#796546">Ampliación 0.16</span><span style="--c:#99554b">Centro de formación</span><span style="--c:#395b60">Núcleo anterior</span><span style="--c:#90eed5">Enlace</span><span style="--c:#da875d">Puerta</span></nav>
<main><section><svg viewBox="0 0 184 84" role="img" aria-label="Plano de los Backrooms con el norte arriba">"""+''.join(shapes)+'</svg>'+''.join(buttons)+"""</section><aside><a id="zoom" target="_blank"><img alt="Captura de la demo"></a><article><small id="number"></small><h2></h2><p></p><a id="full" target="_blank">Ampliar captura</a></article></aside></main>
<footer>Elige un número para ver la zona en Unity. El 1 marca la entrada. El balcón se superpone a la planta baja. <span>184 × 84 m</span></footer>
<script>
const q=s=>document.querySelector(s), all=document.querySelectorAll('button')
all.forEach(btn=>btn.onclick=()=>{
 all.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)))
 q('#number').textContent=btn.innerText.padStart(2,'0')+' / '+all.length+' · UNITY'
 q('h2').textContent=btn.title
 q('p').textContent=btn.dataset.note
 q('img').alt=btn.title
 q('img').src=q('#full').href=q('#zoom').href='Build/Backrooms17/Prueba/'+btn.dataset.k+'.png'
})
all[0].click()
</script></html>"""
Path('Plano17.html').write_text(out,encoding='utf-8')
