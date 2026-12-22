# Cartógrafo · Revisión 19 · Backrooms con el ala norte sin lógica aparente (Blender 4.4)
# Uso: blender -b -P Blender/Revision19/backrooms.py -- [unity] [vista1 vista2 ...]
# Genera el nivel (184 × 144 m), texturas, materiales, luces y modelos, guarda
# Backrooms.blend y layout.json. Con «unity» exporta el nivel a Blender/Revision19/Intercambio (Backrooms19).
# Solo renderiza las vistas que se pidan.
import bpy, bmesh, math, random, json, sys
import numpy as np
from mathutils import Vector, Matrix, Euler
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEX = HERE / 'Texturas'; TEX.mkdir(exist_ok=True)
OUT = HERE / 'Vistas'; OUT.mkdir(exist_ok=True)
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'rapido' in ARGS
ARGS = [a for a in ARGS if a != 'rapido']
rng = random.Random(1019)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

# ---------------------------------------------------------------- texturas
def pnoise(n, scale, seed):
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((n, n)))
    k = np.fft.fftfreq(n) * n
    kk = np.sqrt(k[:, None] ** 2 + k[None, :] ** 2)
    f *= np.exp(-(kk / scale) ** 2)
    a = np.real(np.fft.ifft2(f)); a -= a.min(); a /= a.max()
    return a

def save(name, rgb, srgb=True):
    n = rgb.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False)
    px = np.ones((n, n, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px[::-1].ravel())
    img.filepath_raw = str(TEX / (name + '.png')); img.file_format = 'PNG'; img.save()
    img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    return img

def textures():
    n = 1024; u, v = np.meshgrid(np.arange(n) / n, np.arange(n) / n)
    T = {}
    # Papel pintado: 0,5 m por tesela, chevrones tenues y fibra
    tri = np.abs((u * 5) % 1 - .5) * 2
    w = (v * 7 + tri * .52) % 1
    line = np.exp(-((w - .5) / .035) ** 2)
    fib = pnoise(n, 180, 1) * .5 + pnoise(n, 40, 2) * .5
    base = np.array([.731, .679, .481])
    c = base * (0.9 + .1 * fib[..., None]) - line[..., None] * np.array([.08, .075, .045])
    fiber=pnoise(n,360,87)-.5
    seam=np.exp(-(np.minimum(u,1-u)/.0018)**2)
    c*=1+(.09*fiber-.07*seam+.064*(pnoise(n,8,89)-.5))[...,None]
    # Fibras continuas con modulación de impresión, sin bandas oscuras en las juntas
    c/=1-.07*seam[...,None]
    T['Papel'] = save('Papel', c)
    T['PapelBump'] = save('PapelBump', np.repeat((0.6 - line * .4 + fib * .2)[..., None], 3, 2), False)
    # Moqueta: 1 m por tesela, bucles finos
    g = pnoise(n, 400, 3) * .6 + pnoise(n, 90, 4) * .4
    loops = (np.sin(u * np.pi * 2 * 160) * np.sin(v * np.pi * 2 * 160)) * .5 + .5
    m = g * .75 + loops * .25
    c = np.array([.45, .43, .29]) * (0.7 + .5 * m[..., None])
    T['Moqueta'] = save('Moqueta', c)
    T['MoquetaBump'] = save('MoquetaBump', np.repeat(m[..., None], 3, 2), False)
    # Placa de techo 0,6 m: perforaciones y canto
    e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    groove = np.clip(1 - (e - .006) / .012, 0, 1)
    rr = np.random.default_rng(5).random((n, n))
    pits = (rr > .985).astype(float); pits = np.maximum(pits, np.roll(pits, 1, 0))
    tex = pnoise(n, 120, 6)
    h = 1 - groove * .7 - pits * .35 + tex * .1
    c = np.array([.80, .77, .64]) * (0.88 + .12 * tex[..., None]) * (1 - groove[..., None] * .55) * (1 - pits[..., None] * .25)
    T['Techo'] = save('Techo', c)
    T['TechoBump'] = save('TechoBump', np.repeat(h[..., None], 3, 2), False)
    # Azulejo blanco 0,6 m = 4 × 4 piezas
    uu, vv = (u * 4) % 1, (v * 4) % 1
    ee = np.minimum(np.minimum(uu, 1 - uu), np.minimum(vv, 1 - vv))
    jo = np.clip(1 - (ee - .02) / .02, 0, 1)
    tex = pnoise(n, 60, 7)
    c = np.array([.86, .88, .87]) * (0.96 + .04 * tex[..., None]) * (1 - jo[..., None]) + jo[..., None] * np.array([.42, .42, .38])
    T['Azulejo'] = save('Azulejo', c)
    T['AzulejoBump'] = save('AzulejoBump', np.repeat((1 - jo)[..., None], 3, 2), False)
    # Papel de rayas verticales (0,5 m)
    st = (np.sin(u * np.pi * 2 * 10) > .55).astype(float) * .6 + (np.sin(u * np.pi * 2 * 40) > .8) * .3
    fib = pnoise(n, 160, 8)
    c = np.array([.708, .658, .50]) * (0.92 + .08 * fib[..., None]) - st[..., None] * np.array([.07, .07, .05])
    T['Rayas'] = save('Rayas', c)
    T['RayasBump'] = save('RayasBump', np.repeat((.6 - st * .2 + fib * .2)[..., None], 3, 2), False)
    # Papel de lunares (0,5 m): dos rejillas desfasadas
    d1 = np.hypot((u * 6) % 1 - .5, (v * 6) % 1 - .5)
    d2 = np.hypot((u * 6 + .5) % 1 - .5, (v * 6 + .5) % 1 - .5)
    dots = np.clip(1 - (np.minimum(d1, d2) - .09) / .02, 0, 1)
    c = np.array([.70, .70, .44]) * (0.92 + .08 * fib[..., None]) * (1 - dots[..., None] * .18)
    T['Lunares'] = save('Lunares', c)
    T['LunaresBump'] = save('LunaresBump', np.repeat((.6 - dots * .2 + fib * .2)[..., None], 3, 2), False)
    # Parquet (1 m): tablas de 0,1 × 0,5 m con juntas
    row = np.floor(v * 10); off = (row % 2) * .5
    plank = np.floor((u * 2 + off) % 2)
    gr = pnoise(n, 300, 9); vein = np.sin((u * 40 + gr * 6) * np.pi) * .5 + .5
    jv = np.minimum(np.abs((v * 10) % 1 - 0), np.abs((v * 10) % 1 - 1)) < .04
    ju = np.minimum(np.abs((u * 2 + off) % 1), np.abs((u * 2 + off) % 1 - 1)) < .006
    tone = .85 + .3 * ((np.sin(row * 12.9898 + plank * 78.233) * 43758.5453) % 1)[..., None]
    c = np.array([.42, .25, .12]) * tone * (0.85 + .15 * vein[..., None])
    c *= 1 - (jv | ju)[..., None] * .6
    T['Parquet'] = save('Parquet', c)
    T['ParquetBump'] = save('ParquetBump', np.repeat((1 - (jv | ju) * .8 + vein * .05)[..., None], 3, 2), False)
    # Tela de sofá con rayas (0,25 m)
    sr = np.sin(v * np.pi * 2 * 8) * .5 + .5; weave = (np.sin(u * np.pi * 2 * 200) * np.sin(v * np.pi * 2 * 200)) * .5 + .5
    c = np.array([.36, .45, .50])[None, None] * (0.75 + .25 * sr[..., None]) * (.9 + .1 * weave[..., None])
    T['Tapiz'] = save('Tapiz', c)
    T['TapizBump'] = save('TapizBump', np.repeat(weave[..., None], 3, 2), False)
    return T

TX = textures()

# --------------------------------------------------------------- materiales
def node(nt, kind, loc=(0, 0), **kw):
    n = nt.nodes.new(kind); n.location = loc
    for k, v in kw.items():
        n.inputs[k].default_value = v
    return n

def principled(nt):
    return next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')

def mat_tex(name, img, bump, tile, rough, damp=0.0, low_dirt=0.0, bump_s=.25, variation=.12):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    p = principled(nt); L = nt.links
    uv = node(nt, 'ShaderNodeTexCoord', (-1200, 0))
    mp = node(nt, 'ShaderNodeMapping', (-1000, 0)); mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
    L.new(uv.outputs['UV'], mp.inputs['Vector'])
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.location = (-750, 100); L.new(mp.outputs[0], it.inputs[0])
    col = it.outputs['Color']
    # variación a gran escala (manchas, envejecimiento)
    nz = node(nt, 'ShaderNodeTexNoise', (-750, -250), Scale=.35, Detail=6.0, Roughness=.6)
    L.new(uv.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-500, -250)
    ramp.color_ramp.elements[0].position = .35; ramp.color_ramp.elements[1].position = .75
    L.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.location = (-250, 100)
    mix.inputs['Factor'].default_value = variation
    L.new(ramp.outputs['Color'], mix.inputs['B']); L.new(col, mix.inputs['A']); col = mix.outputs['Result']
    rough_out = None
    if damp:
        # manchas de humedad: más oscuras y menos rugosas
        nz2 = node(nt, 'ShaderNodeTexNoise', (-750, -500), Scale=.18, Detail=8.0, Roughness=.65)
        L.new(uv.outputs['Object'], nz2.inputs['Vector'])
        r2 = nt.nodes.new('ShaderNodeValToRGB'); r2.location = (-500, -500)
        r2.color_ramp.elements[0].position = .58; r2.color_ramp.elements[1].position = .66
        L.new(nz2.outputs['Fac'], r2.inputs['Fac'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.location = (-50, 100)
        mx.inputs['B'].default_value = (.20, .15, .07, 1)
        mt = node(nt, 'ShaderNodeMath', (-250, -500)); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = damp
        L.new(r2.outputs['Color'], mt.inputs[0]); L.new(mt.outputs[0], mx.inputs['Factor'])
        L.new(col, mx.inputs['A']); col = mx.outputs['Result']
        mr = node(nt, 'ShaderNodeMath', (-50, -400)); mr.operation = 'MULTIPLY_ADD'
        mr.inputs[1].default_value = -.12; mr.inputs[2].default_value = rough
        L.new(mt.outputs[0], mr.inputs[0]); rough_out = mr.outputs[0]
    if low_dirt:
        # suciedad cerca del zócalo y algo bajo el techo
        sx = nt.nodes.new('ShaderNodeSeparateXYZ'); sx.location = (-750, -750)
        L.new(uv.outputs['Object'], sx.inputs[0])
        mr2 = nt.nodes.new('ShaderNodeMapRange'); mr2.location = (-500, -750)
        mr2.inputs['From Min'].default_value = .0; mr2.inputs['From Max'].default_value = .55
        mr2.inputs['To Min'].default_value = low_dirt; mr2.inputs['To Max'].default_value = 0
        L.new(sx.outputs['Z'], mr2.inputs['Value'])
        nz3 = node(nt, 'ShaderNodeTexNoise', (-500, -950), Scale=3.0, Detail=4.0)
        L.new(uv.outputs['Object'], nz3.inputs['Vector'])
        m3 = node(nt, 'ShaderNodeMath', (-300, -800)); m3.operation = 'MULTIPLY'
        L.new(mr2.outputs[0], m3.inputs[0]); L.new(nz3.outputs['Fac'], m3.inputs[1])
        mx3 = nt.nodes.new('ShaderNodeMix'); mx3.data_type = 'RGBA'; mx3.location = (100, 100)
        mx3.inputs['B'].default_value = (.30, .22, .10, 1)
        L.new(m3.outputs[0], mx3.inputs['Factor']); L.new(col, mx3.inputs['A']); col = mx3.outputs['Result']
    obj = uv.outputs['Object']
    if name in ('Papel', 'Rayas', 'Lunares'):
        # cada tira de papel (0,53 m) tiene un tono ligeramente distinto
        sx = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(obj, sx.inputs[0])
        ad = node(nt, 'ShaderNodeMath', (-600, 400)); ad.operation = 'ADD'
        L.new(sx.outputs['X'], ad.inputs[0]); L.new(sx.outputs['Y'], ad.inputs[1])
        dv = node(nt, 'ShaderNodeMath', (-450, 400)); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = .53
        L.new(ad.outputs[0], dv.inputs[0])
        fl = node(nt, 'ShaderNodeMath', (-300, 400)); fl.operation = 'FLOOR'; L.new(dv.outputs[0], fl.inputs[0])
        wn = nt.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '1D'; L.new(fl.outputs[0], wn.inputs['W'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .93; mr.inputs['To Max'].default_value = 1.05
        L.new(wn.outputs['Value'], mr.inputs['Value'])
        mt = nt.nodes.new('ShaderNodeMix'); mt.data_type = 'RGBA'; mt.blend_type = 'MULTIPLY'; mt.inputs['Factor'].default_value = 1
        L.new(col, mt.inputs['A']); L.new(mr.outputs[0], mt.inputs['B']); col = mt.outputs['Result']
        # churretones de humedad que bajan del techo
        mpz = nt.nodes.new('ShaderNodeMapping'); mpz.inputs['Scale'].default_value = (9, 9, .5); L.new(obj, mpz.inputs['Vector'])
        nzs = node(nt, 'ShaderNodeTexNoise', (-500, 600), Scale=1.4, Detail=6.0, Roughness=.55); L.new(mpz.outputs[0], nzs.inputs['Vector'])
        rs = nt.nodes.new('ShaderNodeValToRGB'); rs.color_ramp.elements[0].position = .62; rs.color_ramp.elements[1].position = .72
        L.new(nzs.outputs['Fac'], rs.inputs['Fac'])
        gz = nt.nodes.new('ShaderNodeMapRange'); gz.inputs['From Min'].default_value = 1.0; gz.inputs['From Max'].default_value = 2.7
        gz.inputs['To Min'].default_value = 0; gz.inputs['To Max'].default_value = .5
        L.new(sx.outputs['Z'], gz.inputs['Value'])
        ms = node(nt, 'ShaderNodeMath'); ms.operation = 'MULTIPLY'; L.new(rs.outputs['Color'], ms.inputs[0]); L.new(gz.outputs[0], ms.inputs[1])
        mxs = nt.nodes.new('ShaderNodeMix'); mxs.data_type = 'RGBA'; mxs.inputs['B'].default_value = (.36, .30, .14, 1)
        L.new(ms.outputs[0], mxs.inputs['Factor']); L.new(col, mxs.inputs['A']); col = mxs.outputs['Result']
    # suciedad en rincones: oclusión ambiental
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = .45
    mra = nt.nodes.new('ShaderNodeMapRange'); mra.inputs['To Min'].default_value = .55; mra.inputs['To Max'].default_value = 1.0
    L.new(ao.outputs['AO'], mra.inputs['Value'])
    mao = nt.nodes.new('ShaderNodeMix'); mao.data_type = 'RGBA'; mao.blend_type = 'MULTIPLY'; mao.inputs['Factor'].default_value = 1
    L.new(col, mao.inputs['A']); L.new(mra.outputs[0], mao.inputs['B']); col = mao.outputs['Result']
    if name in ('Moqueta', 'Sofa'):
        p.inputs['Sheen Weight'].default_value = .15; p.inputs['Sheen Tint'].default_value = (.9, .85, .6, 1); p.inputs['Sheen Roughness'].default_value = .6
    L.new(col, p.inputs['Base Color'])
    if rough_out: L.new(rough_out, p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = rough
    bt = nt.nodes.new('ShaderNodeTexImage'); bt.image = bump; bt.location = (-750, -100); L.new(mp.outputs[0], bt.inputs[0])
    bn = node(nt, 'ShaderNodeBump', (-250, -100), Strength=bump_s, Distance=.002)
    L.new(bt.outputs['Color'], bn.inputs['Height']); L.new(bn.outputs['Normal'], p.inputs['Normal'])
    if name in ('Moqueta', 'Papel', 'Techo'): p.inputs['Specular IOR Level'].default_value = .15
    m['tile'] = tile
    return m

def mat_plain(name, color, rough=.5, metal=0., emit=None, estr=0., trans=0., alpha=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = principled(m.node_tree)
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = estr
    if trans: p.inputs['Transmission Weight'].default_value = trans; p.inputs['IOR'].default_value = 1.45
    if alpha < 1: p.inputs['Alpha'].default_value = alpha
    m['tile'] = 1.0
    return m

M = {
    'Papel': mat_tex('Papel', TX['Papel'], TX['PapelBump'], .5, .82, low_dirt=.55, variation=.2),
    'Moqueta': mat_tex('Moqueta', TX['Moqueta'], TX['MoquetaBump'], 1.0, .96, damp=.85, bump_s=1.0, variation=.3),
    'Techo': mat_tex('Techo', TX['Techo'], TX['TechoBump'], .5, .9, bump_s=.35, variation=.2),
    'Azulejo': mat_tex('Azulejo', TX['Azulejo'], TX['AzulejoBump'], .6, .18, low_dirt=.25, bump_s=.4, variation=.08),
    'Suelo': mat_tex('Suelo', TX['Azulejo'], TX['AzulejoBump'], .9, .3, damp=.35, bump_s=.4, variation=.1),
    'Zocalo': mat_plain('Zocalo', (.16, .10, .05), .55),
    'Marco': mat_plain('Marco', (.78, .76, .70), .45, .3),
    'Difusor': mat_plain('Difusor', (.9, .9, .85), .3, emit=(1, .97, .76), estr=5),
    'DifusorFrio': mat_plain('DifusorFrio', (.9, .9, .9), .3, emit=(.88, .96, 1), estr=5),
    'Apagado': mat_plain('Apagado', (.55, .54, .48), .35),
    'Vidrio': mat_plain('Vidrio', (.85, .9, .88), .04, trans=1.0),
    'Roble': mat_plain('Roble', (.36, .22, .11), .5),
    'Metal': mat_plain('Metal', (.42, .43, .42), .4, 1.0),
    'Gris': mat_plain('Gris', (.30, .31, .32), .6, .6),
    'Negro': mat_plain('Negro', (.03, .03, .03), .5),
    'Plastico': mat_plain('Plastico', (.62, .58, .48), .45),
    'Silla': mat_plain('Silla', (.12, .20, .30), .4),
    'Tela': mat_plain('Tela', (.08, .08, .09), .9),
    'Carton': mat_plain('Carton', (.48, .34, .19), .85),
    'Agua': mat_plain('Agua', (.55, .75, .92), .05, trans=.9),
    'Pantalla': mat_plain('Pantalla', (.02, .02, .02), .2, emit=(.65, .75, 1.0), estr=6),
    'Maquina': mat_plain('Maquina', (.55, .07, .06), .35, .3),
    'Panel': mat_plain('Panel', (.9, .9, .9), .2, emit=(1, .95, .85), estr=5),
    'Salida': mat_plain('Salida', (.05, .6, .2), .3, emit=(.15, 1, .35), estr=8),
    'Led': mat_plain('Led', (.1, .9, .2), .3, emit=(.2, 1, .3), estr=20),
    'Cian': mat_plain('Cian', (.2, .8, .9), .3, emit=(.25, .85, 1), estr=1.6),
    'Reloj': mat_plain('Reloj', (.93, .92, .88), .4),
    'Mancha': mat_plain('Mancha', (.45, .36, .2), .9),
    'Rayas': mat_tex('Rayas', TX['Rayas'], TX['RayasBump'], .5, .8, low_dirt=.5, variation=.2),
    'Lunares': mat_tex('Lunares', TX['Lunares'], TX['LunaresBump'], .5, .8, low_dirt=.5, variation=.2),
    'Parquet': mat_tex('Parquet', TX['Parquet'], TX['ParquetBump'], 1.0, .45, bump_s=.5, variation=.15),
    'Sofa': mat_tex('Sofa', TX['Tapiz'], TX['TapizBump'], .25, .95, bump_s=.6, variation=.1),
    'SofaMarron': mat_plain('SofaMarron', (.22, .12, .07), .85),
    'Madera': mat_plain('Madera', (.33, .22, .12), .65),
    'Tulipa': mat_plain('Tulipa', (.9, .8, .6), .6, emit=(1, .72, .42), estr=4),
    'Hoja': mat_plain('Hoja', (.85, .84, .78), .7),
    'Maniqui': mat_plain('Maniqui', (.55, .53, .50), .35),
    'Colchon': mat_plain('Colchon', (.70, .68, .60), .9),
    'Alfombra': mat_plain('Alfombra', (.30, .10, .08), .95),
    'Farola': mat_plain('Farola', (1, .85, .6), .3, emit=(1, .72, .4), estr=12),
}
for kd in ('Difusor', 'DifusorFrio'):
    nt_ = M[kd].node_tree; p_ = principled(nt_)
    tc_ = node(nt_, 'ShaderNodeTexCoord'); ck = node(nt_, 'ShaderNodeTexChecker', Scale=1.0)
    mp_ = node(nt_, 'ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (60, 60, 60)
    nt_.links.new(tc_.outputs['Object'], mp_.inputs['Vector']); nt_.links.new(mp_.outputs[0], ck.inputs['Vector'])
    ck.inputs['Color1'].default_value = (1, 1, 1, 1); ck.inputs['Color2'].default_value = (.72, .72, .72, 1)
    mm_ = node(nt_, 'ShaderNodeMath'); mm_.operation = 'MULTIPLY'; mm_.inputs[1].default_value = 5.0
    nt_.links.new(ck.outputs['Fac'], mm_.inputs[0])
    mr_ = nt_.nodes.new('ShaderNodeMapRange'); mr_.inputs['To Min'].default_value = 3.6; mr_.inputs['To Max'].default_value = 5.0
    nt_.links.new(ck.outputs['Fac'], mr_.inputs['Value']); nt_.links.new(mr_.outputs[0], p_.inputs['Emission Strength'])
# Cristal con trama de fósforo y pérdida de señal analógica.
pn=M['Pantalla'].node_tree;pp=principled(pn)
v0,u0=np.mgrid[0:1024,0:1024]/1024
tvnoise=np.random.default_rng(42).standard_normal((1024,1024))
tvs=(.526+.165*tvnoise+.088*np.cos(v0*math.tau*249)+.046*np.sin(v0*math.tau*6.4))
tvs*=np.clip(1.05-1.6*((u0-.5)**2+(v0-.5)**2),.23,1)
tvs*=1-.56*np.exp(-((v0-.692)/.037)**2)
trama=save('Fosforo',tvs[...,None]*np.array([.708,.898,1]))
it=node(pn,'ShaderNodeTexImage');it.image=trama
pn.links.new(it.outputs['Color'],pp.inputs['Emission Color'])
pn.links.new(it.outputs['Color'],pp.inputs['Base Color'])
pp.inputs['Emission Strength'].default_value=1.46
pp.inputs['Roughness'].default_value=.143

# ---------------------------------------------------------------- geometría
GEO = {}   # material -> bmesh
COLL = []  # cajas de colisión [cx, cy, cz, w, d, h] en Blender (Z arriba)

CH = 12.0   # trozos de 12 m para que Unity pueda descartar lo que no se ve
MOVING=None
def bm_for(k, x=0.0, y=0.0):
    key = (k, int(x // CH), int(y // CH))
    if MOVING is not None:key=(k,-101-MOVING,0)
    if key not in GEO: GEO[key] = bmesh.new()
    return GEO[key]

def box(k, x0, y0, z0, x1, y1, z1, solid=False, rot=0.0, piv=None):
    bm = bm_for(k, *(piv[:2] if piv else ((x0 + x1) / 2, (y0 + y1) / 2)))
    if x0 > x1: x0, x1 = x1, x0
    if y0 > y1: y0, y1 = y1, y0
    if z0 > z1: z0, z1 = z1, z0
    P = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    if rot:
        c = Vector(piv) if piv else Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
        R = Matrix.Rotation(rot, 3, 'Z')
        P = [R @ (p - c) + c for p in P]
    vs = [bm.verts.new(p) for p in P]
    for f in [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]:
        bm.faces.new([vs[i] for i in f])
    if solid: COLL.append([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0])

def add_mesh(k, mesh_fn, M4):
    """Añade la geometría de un bmesh auxiliar transformado."""
    tmp = bmesh.new(); mesh_fn(tmp)
    bmesh.ops.transform(tmp, matrix=M4, verts=tmp.verts)
    me = bpy.data.meshes.new('t'); tmp.to_mesh(me); tmp.free()
    bm_for(k, M4.translation.x, M4.translation.y).from_mesh(me); bpy.data.meshes.remove(me)

def cyl(k, x, y, z0, z1, r, seg=12):
    add_mesh(k, lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1 - z0),
             Matrix.Translation((x, y, (z0 + z1) / 2)))

# ------------------------------------------------- piezas torneadas y perfiles
def _closed(fn):
    def g(b):
        fn(b); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return g

def lathe(k, prof, M4, seg=16, smooth=True):
    """Pieza de revolución: prof = [(radio, z), ...] de abajo arriba."""
    def fn(b):
        rings = [[b.verts.new((r * math.cos(2 * math.pi * s / seg), r * math.sin(2 * math.pi * s / seg), z)) for s in range(seg)] for r, z in prof]
        for a_, b_ in zip(rings, rings[1:]):
            for s in range(seg):
                f = b.faces.new((a_[s], a_[(s + 1) % seg], b_[(s + 1) % seg], b_[s])); f.smooth = smooth
        b.faces.new(list(reversed(rings[0]))); b.faces.new(rings[-1])
    add_mesh(k, _closed(fn), M4)

def sweep(k, prof, p0, p1, smooth=True):
    """Extruye un perfil cerrado [(lado, alto), ...] a lo largo del segmento p0-p1."""
    p0 = Vector(p0); p1 = Vector(p1); d = (p1 - p0).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(d).normalized()
    def fn(b):
        loops = [[b.verts.new(tuple(c + side * s_ + up * u_)) for s_, u_ in prof] for c in (p0 - (p0 + p1) / 2, p1 - (p0 + p1) / 2)]
        n = len(prof)
        for i in range(n):
            f = b.faces.new((loops[0][i], loops[0][(i + 1) % n], loops[1][(i + 1) % n], loops[1][i])); f.smooth = smooth
        b.faces.new(loops[0]); b.faces.new(list(reversed(loops[1])))
    add_mesh(k, _closed(fn), Matrix.Translation((p0 + p1) / 2))

def prism_x(k, pts, x0, x1):
    """Polígono [(y, z), ...] extruido entre x0 y x1."""
    cy_ = sum(p[0] for p in pts) / len(pts); cx_ = (x0 + x1) / 2
    def fn(b):
        A = [b.verts.new((x0 - cx_, y_ - cy_, z_)) for y_, z_ in pts]; B = [b.verts.new((x1 - cx_, y_ - cy_, z_)) for y_, z_ in pts]
        n = len(pts)
        for i in range(n): b.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
        b.faces.new(A); b.faces.new(list(reversed(B)))
    add_mesh(k, _closed(fn), Matrix.Translation((cx_, cy_, 0)))

def rounded_rect(w, h, r, n=4):
    """Perfil de rectángulo con esquinas redondeadas (lado, alto), centrado."""
    out = []
    for cx_, cy_, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for q in range(n + 1):
            t = math.radians(a0 + 90 * q / n); out.append((cx_ + r * math.cos(t), cy_ + r * math.sin(t)))
    return out

# pasamanos de madera torneado: perfil "seta" (lado, alto)
HANDRAIL = [(.035, -.03), (.035, -.012), (.042, -.004), (.040, .012), (.030, .026), (.014, .034), (-.014, .034), (-.030, .026),
            (-.040, .012), (-.042, -.004), (-.035, -.012), (-.035, -.03)]
def baluster(k, x, y, z0, h):
    """Balaustre torneado de madera, con dados cuadrados arriba y abajo."""
    s = h / .86
    box(k, x - .022, y - .022, z0, x + .022, y + .022, z0 + .12 * s)
    box(k, x - .022, y - .022, z0 + h - .07 * s, x + .022, y + .022, z0 + h)
    prof = [(.016, .12), (.019, .14), (.013, .17), (.011, .26), (.016, .36), (.021, .44), (.017, .52), (.012, .62), (.011, .70), (.015, .74), (.018, .77), (.016, .79)]
    lathe(k, [(r_, z_ * s) for r_, z_ in prof], Matrix.Translation((x, y, z0)), seg=12)

def newel(k, x, y, z0, h=1.12):
    box(k, x - .055, y - .055, z0, x + .055, y + .055, z0 + h - .08)
    box(k, x - .065, y - .065, z0, x + .065, y + .065, z0 + .08)
    box(k, x - .068, y - .068, z0 + h - .1, x + .068, y + .068, z0 + h - .07)
    lathe(k, [(.05, 0), (.052, .015), (.035, .03), (.045, .07), (.03, .1), (.012, .115)], Matrix.Translation((x, y, z0 + h - .07)), seg=16)

# ------------------------------------------- materiales escaneados (Poly Haven)
PHD = HERE.parent / 'Recursos' / 'PolyHaven'
def mat_pbr(name, tex, tile, rough_mul=1.0, sheen=0.0, nstr=1.0, ao=True):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = principled(nt); L = nt.links
    uv = node(nt, 'ShaderNodeTexCoord', (-1200, 0)); mp = node(nt, 'ShaderNodeMapping', (-1000, 0))
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1); L.new(uv.outputs['UV'], mp.inputs['Vector'])
    def img(suf, color):
        f = PHD / 'Texturas' / f'{tex}_{suf}.jpg'
        if not f.exists(): return None
        it = nt.nodes.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(str(f), check_existing=True)
        if not color: it.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs[0], it.inputs[0]); return it
    d = img('diff', True); col = d.outputs['Color']
    a = img('ao', False) if ao else None
    if a:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = .8
        L.new(col, mx.inputs['A']); L.new(a.outputs['Color'], mx.inputs['B']); col = mx.outputs['Result']
    L.new(col, p.inputs['Base Color'])
    r = img('rough', False); mr = node(nt, 'ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = rough_mul
    L.new(r.outputs['Color'], mr.inputs[0]); L.new(mr.outputs[0], p.inputs['Roughness'])
    n = img('nor', False); nm = node(nt, 'ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
    L.new(n.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], p.inputs['Normal'])
    if sheen:
        p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Roughness'].default_value = .5
    m['tile'] = tile; m['pbr'] = tex; m['rough_mul'] = rough_mul
    return m
M.update({
    'Pana': mat_pbr('Pana', 'ribbed_corduroy', .45, sheen=.3),
    'Terciopelo': mat_pbr('Terciopelo', 'velour_oliva', .5, sheen=.5),
    'TerciopeloOcre': mat_pbr('TerciopeloOcre', 'velour_ocre', .5, sheen=.5),
    'Lana': mat_pbr('Lana', 'poly_wool_herringbone', .6, sheen=.2),
    'Barniz': mat_pbr('Barniz', 'oak_veneer_01', 1.2, rough_mul=.55),
    'Pintura': mat_plain('Pintura', (.80, .76, .62), .55),
    'Blanco': mat_plain('Blanco', (.80, .79, .74), .32),
    'GrifoRojo': mat_plain('GrifoRojo', (.6, .04, .03), .3),
    'GrifoAzul': mat_plain('GrifoAzul', (.03, .12, .55), .3),
    'PET': mat_plain('PET', (.696, .869, .995), .058, trans=1.0),
    'AguaReal': mat_plain('AguaReal', (.76, .917, .99), .03, trans=1.0),
})
principled(M['PET'].node_tree).inputs['IOR'].default_value = 1.5
principled(M['AguaReal'].node_tree).inputs['IOR'].default_value = 1.33

# ----------------------------------------------- modelos escaneados (Poly Haven)
PH_T = {}; PH_M = {}
def ph_template(name):
    """Carga una vez los objetos de un modelo de Poly Haven (sin enlazarlos a la escena)."""
    if name in PH_T: return PH_T[name]
    f = PHD / name / f'{name}.blend'; imgs0 = set(bpy.data.images)
    if f.exists():
        with bpy.data.libraries.load(str(f), link=False) as (src, dst): dst.objects = src.objects
        obs = [o for o in dst.objects if o and o.type == 'MESH']
        if any(o.name.endswith('_LOD0') for o in obs): obs = [o for o in obs if '_LOD' not in o.name or o.name.endswith('_LOD0')]
    else:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(PHD / name / f'{name}.gltf'))
        obs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        for o in list(bpy.data.objects):
            if o not in before:
                for c in list(o.users_collection): c.objects.unlink(o)
    for im in set(bpy.data.images) - imgs0:   # rutas de textura absolutas
        fn = Path(im.filepath.replace('\\', '/')).name
        cand = PHD / name / 'textures' / fn
        if cand.exists(): im.filepath = str(cand); im.reload()
    # Sin enlazar a la escena, Blender no aplica la jerarquía: las piezas hijas quedarían en el origen.
    def mundo(o): return (mundo(o.parent) @ o.matrix_parent_inverse if o.parent else Matrix()) @ o.matrix_basis
    if f.exists():
        for o in obs: PH_M[o.name] = mundo(o)
        if any((PH_M[o.name].translation - o.matrix_world.translation).length > .001 for o in obs): print('Jerarquía corregida:', name)
    else:
        for o in obs: PH_M[o.name] = o.matrix_world.copy()
    pts = [PH_M[o.name] @ Vector(c) for o in obs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    PH_T[name] = (obs, lo, hi); return PH_T[name]

PH_OBJS = []
def ph(name, x, y, a, z=0.0, s=1.0, coll=True, hmax=None, tilt=False):
    """Coloca un modelo: su frente (−Y en Poly Haven) mira hacia +Y local, como los muebles propios."""
    obs, lo, hi = ph_template(name)
    T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a + math.pi, 4, 'Z') @ Matrix.Scale(s, 4)
    if tilt: T = T @ Matrix.Translation((0, 0, hi.y)) @ Matrix.Rotation(-math.pi / 2, 4, 'X')
    for o in obs:
        n = bpy.data.objects.new(f'{name}', o.data); n.matrix_world = T @ PH_M[o.name]
        S.collection.objects.link(n); PH_OBJS.append(n)
    if coll:
        cs = [T @ Vector((px, py, pz)) for px in (lo.x, hi.x) for py in (lo.y, hi.y) for pz in (lo.z, hi.z)]
        mn = [min(c[i] for c in cs) for i in range(3)]; mx = [max(c[i] for c in cs) for i in range(3)]
        top = min(mx[2], z + hmax) if hmax else mx[2]
        COLL.append([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (max(mn[2], 0) + top) / 2, mx[0] - mn[0], mx[1] - mn[1], top - max(mn[2], 0)])
    return T, lo, hi

# ------------------------------------------------ tapicería modelada (blanda)
def uv_box(bm):
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nrm = f.normal; ax = max(range(3), key=lambda i: abs(nrm[i]))
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = (co.x, co.y) if ax == 2 else ((co.y, co.z) if ax == 0 else (co.x, co.z))

def pillow(b, c, hs, bul, rx=0.0, cuts=4):
    t = bmesh.new()
    bmesh.ops.create_cube(t, size=2.0)
    bmesh.ops.subdivide_edges(t, edges=list(t.edges), cuts=cuts, use_grid_fill=True)
    R = Matrix.Rotation(rx, 3, 'X')
    for v in t.verts:
        n = v.co.copy(); p = Vector((0, 0, 0))
        for i in range(3):
            j, k = [q for q in range(3) if q != i]
            p[i] = n[i] * hs[i] + bul[i] * math.copysign(abs(n[i]) ** 6, n[i]) * max(0, 1 - n[j] ** 2) * max(0, 1 - n[k] ** 2)
        v.co = R @ p + Vector(c)
    me = bpy.data.meshes.new('p'); t.to_mesh(me); t.free(); b.from_mesh(me); bpy.data.meshes.remove(me)

def coffee_table(x0, y0, x1, y1, h=.42):
    """Mesa baja de roble: tablero con canto redondeado, faldón, patas torneadas y balda."""
    cx_, cy_ = (x0 + x1) / 2, (y0 + y1) / 2
    sweep('Barniz', rounded_rect(y1 - y0, .035, .012, 3), (x0, cy_, h - .0175), (x1, cy_, h - .0175), smooth=False)
    box('Barniz', x0 + .06, y0 + .06, h - .11, x1 - .06, y0 + .08, h - .035); box('Barniz', x0 + .06, y1 - .08, h - .11, x1 - .06, y1 - .06, h - .035)
    box('Barniz', x0 + .06, y0 + .06, h - .11, x0 + .08, y1 - .06, h - .035); box('Barniz', x1 - .08, y0 + .06, h - .11, x1 - .06, y1 - .06, h - .035)
    for lx in (x0 + .08, x1 - .08):
        for ly in (y0 + .08, y1 - .08):
            lathe('Barniz', [(.018, 0), (.022, .03), (.026, .25), (.03, h - .1), (.03, h - .035)], Matrix.Translation((lx, ly, 0)), seg=12)
    box('Barniz', x0 + .1, y0 + .1, .1, x1 - .1, y1 - .1, .12)
    COLL.append([cx_, cy_, h / 2, x1 - x0, y1 - y0, h])

ARRUGAS = None
def soft_object(name, mat, build, x, y, a, z, bevel=.03):
    global ARRUGAS
    b = bmesh.new(); build(b); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces: f.smooth = True
    b.normal_update(); uv_box(b)
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(M[mat])
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    o.location = (x, y, z); o.rotation_euler = (0, 0, a)
    bv = o.modifiers.new('Bisel', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(35)
    sd = o.modifiers.new('Suave', 'SUBSURF'); sd.levels = sd.render_levels = 2
    if ARRUGAS is None:
        ARRUGAS = bpy.data.textures.new('Arrugas', 'CLOUDS'); ARRUGAS.noise_scale = .07; ARRUGAS.noise_depth = 3
    dp = o.modifiers.new('Arrugas', 'DISPLACE'); dp.texture = ARRUGAS; dp.strength = .009; dp.texture_coords = 'LOCAL'
    PH_OBJS.append(o); return o

def sofa(x, y, a, z=0.0, k='Pana', seats=3, legs='Roble'):
    """Sofá de sala de espera: cojines mullidos, costuras redondeadas y patas torneadas. Frente hacia +Y local."""
    L_ = .7 * seats + .36; h = L_ / 2
    def build(b):
        pillow(b, (0, 0, .27), (h, .45, .14), (0, .01, .01))
        pillow(b, (0, -.37, .62), (h - .17, .08, .27), (0, .012, .02))
        for sx in (-h + .09, h - .09): pillow(b, (sx, 0, .43), (.09, .45, .23), (.014, .005, .018))
        for q in range(seats):
            cx_ = -h + .18 + .35 + q * .7
            pillow(b, (cx_, .04 + rng.uniform(-.015, .01), .48), (.345, .39, .075), (.008, .02, .035 - rng.uniform(0, .025)), cuts=5)
            pillow(b, (cx_, -.2, .76), (.345, .085, .2), (.01, .035, .012), rx=.2 + rng.uniform(-.06, .05), cuts=5)
    soft_object('Sofa', k, build, x, y, a, z)
    for q in range(seats):
        center=frame(x,y,z,a)@frame(-h+.53+.70*q,-.203,.758)@Matrix.Rotation(.2,4,'X')
        pts=[(xk,.083,zk) for xk,zk in rounded_rect(.634,.367,.053,7)]
        wire('Vivo',center,pts+[pts[0]],.0048,8)
        for ii in (-.144,.144):face('Vivo',center,(ii,.102,.016),.013,.009,20)
    for sx in (-h + .07, h - .07):
        for sy in (-.38, .38):
            px_, py_ = R2(x, y, a, sx, sy)
            lathe(legs, [(.022, 0), (.026, .02), (.03, .1), (.034, .13)], Matrix.Translation((px_, py_, z)), seg=12)
    COLL.append([x, y, z + .45, (L_ if abs(math.sin(a)) < .7 else .9) + .1, (.9 if abs(math.sin(a)) < .7 else L_) + .1, .9])

def mattress(x, y, a, z, w=.86, l=1.92, t=.18):
    soft_object('Colchon', 'Lana', lambda b: pillow(b, (0, 0, t / 2), (w / 2, l / 2, t / 2), (.01, .01, .02), cuts=6), x, y, a, z, bevel=.04)

def finish():
    objs = {}
    for (k, ci, cj), bm in GEO.items():
        me = bpy.data.meshes.new(k); bm.normal_update()
        uvl = bm.loops.layers.uv.new('UV')
        t = M[k].get('tile', 1.0) if k in M else 1.0
        for f in bm.faces:
            nrm = f.normal; ax = max(range(3), key=lambda i: abs(nrm[i]))
            for lp in f.loops:
                co = lp.vert.co
                if ax == 2: uv = (co.x, co.y)
                elif ax == 0: uv = (co.y * (1 if nrm.x > 0 else -1), co.z)
                else: uv = (co.x * (-1 if nrm.y > 0 else 1), co.z)
                if k in ('Papel','Rayas','Lunares','Azulejo','Zocalo','Lino','Mosaico') and ax!=2: uv=(co.x+co.y,co.z)
                if k=='Pantalla':
                    local=gcrt.inverted()@co
                    uv=(.5-(local.x-.041)/.499,.5+(local.z-1.015)/.382)
                lp[uvl].uv = uv
        bm.to_mesh(me); bm.free()
        me.materials.append(M[k])
        o = bpy.data.objects.new(f'Movil{-ci-101:03d}_{k}' if ci<=-101 else f'{k}_{ci}_{cj}', me); S.collection.objects.link(o); objs.setdefault(k, []).append(o)
        if k not in FLAT:
            bv = o.modifiers.new('Bisel', 'BEVEL'); bv.width = .002 if k in ('Papel', 'Rayas', 'Lunares', 'Azulejo') else .006
            bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40); bv.harden_normals=True
            if k in ('Sofa', 'SofaMarron', 'Colchon', 'Maniqui'): bv.width = .045; bv.segments = 4
    return objs
FLAT = {'Hoja', 'Difusor', 'DifusorFrio', 'Apagado', 'Panel', 'Cian', 'Salida', 'Pantalla', 'Led', 'Vidrio', 'Mancha', 'Negro',
        'Alfombra', 'Moqueta', 'Suelo', 'Parquet', 'Techo', 'Tulipa', 'Farola', 'Reloj', 'Agua'}

# ------------------------------------------------------------------- planta
C = 2.0; W, H = 36, 28                     # celdas de 2 m: 72 × 56 m
ZONES = {   # nombre: (x0, y0, x1, y1) celdas inclusivas, altura, suelo, pared
    'inicio':   ((16, 1, 19, 3), 2.7, 'Moqueta', 'Papel'),
    'nave':     ((14, 10, 25, 19), 4.8, 'Moqueta', 'Papel'),
    'pasillo':  ((2, 23, 29, 23), 2.4, 'Moqueta', 'Papel'),
    'sillas':   ((28, 2, 32, 5), 2.7, 'Moqueta', 'Papel'),
    'archivo':  ((4, 12, 8, 15), 2.7, 'Moqueta', 'Papel'),
    'azulejo':  ((31, 21, 35, 23), 2.6, 'Suelo', 'Azulejo'),
    'rejilla':  ((33, 24, 35, 27), 2.5, 'Suelo', 'Azulejo'),
    'sofas':    ((20, 4, 24, 7), 2.7, 'Moqueta', 'Papel'),
    'almacen':  ((0, 17, 6, 21), 3.6, 'Moqueta', 'Papel'),
    'casa':     ((26, 12, 29, 15), 2.7, 'Parquet', 'Rayas'),
    'dormitorio': ((9, 2, 12, 5), 2.6, 'Moqueta', 'Lunares'),
    'oscuro':   ((0, 0, 6, 6), 2.7, 'Moqueta', 'Papel'),   # se subdivide; solo luces
}
cell_room = [[-1] * H for _ in range(W)]
rooms = []   # dict(cells, h, floor, wall, kind)

def new_room(cells, h, fl, wl, kind):
    rid = len(rooms); rooms.append(dict(cells=cells, h=h, floor=fl, wall=wl, kind=kind))
    for i, j in cells: cell_room[i][j] = rid
    return rid

for name, ((x0, y0, x1, y1), h, fl, wl) in ZONES.items():
    if name == 'oscuro': continue
    new_room([(i, j) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1)], h, fl, wl, name)

def bsp(x0, y0, x1, y1, depth=0):
    w, h = x1 - x0 + 1, y1 - y0 + 1
    mx = rng.choice([3, 4, 4, 5, 6, 7])
    if (w <= mx and h <= mx) or depth > 12:
        free = [(i, j) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1) if cell_room[i][j] < 0]
        while free:     # componentes conexas
            st = [free[0]]; comp = set(st)
            while st:
                a, b = st.pop()
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (a + d[0], b + d[1])
                    if q in free and q not in comp: comp.add(q); st.append(q)
            free = [c for c in free if c not in comp]
            hh = rng.choice([2.7, 2.7, 2.7, 2.55, 3.0])
            new_room(sorted(comp), hh, 'Moqueta', 'Papel', 'matriz')
        return
    if w > h or (w == h and rng.random() < .5):
        s = rng.randint(x0 + 1, x1); bsp(x0, y0, s - 1, y1, depth + 1); bsp(s, y0, x1, y1, depth + 1)
    else:
        s = rng.randint(y0 + 1, y1); bsp(x0, y0, x1, s - 1, depth + 1); bsp(x0, s, x1, y1, depth + 1)

bsp(0, 0, W - 1, H - 1)

# fusiones ocasionales: salas en L y plantas abiertas
for _ in range(40):
    a = rng.randrange(len(rooms))
    if rooms[a]['kind'] != 'matriz' or not rooms[a]['cells']: continue
    nb = set()
    for i, j in rooms[a]['cells']:
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p, q = i + d[0], j + d[1]
            if 0 <= p < W and 0 <= q < H and cell_room[p][q] != a and rooms[cell_room[p][q]]['kind'] == 'matriz':
                nb.add(cell_room[p][q])
    if nb and len(rooms[a]['cells']) < 30:
        b = rng.choice(sorted(nb))
        for c in rooms[b]['cells']: cell_room[c[0]][c[1]] = a
        rooms[a]['cells'] += rooms[b]['cells']; rooms[b]['cells'] = []
for r in rooms:
    if r['cells']:
        cx = sum(c[0] for c in r['cells']) / len(r['cells']); cy = sum(c[1] for c in r['cells']) / len(r['cells'])
        r['dark'] = (r['kind'] == 'matriz' and (cx <= 7 and cy <= 7 or rng.random() < .12)) or r['kind'] == 'dormitorio'
        if r['kind'] == 'matriz' and not r['dark'] and rng.random() < .1: r['wall'] = rng.choice(['Rayas', 'Lunares'])

# aristas entre celdas: ('v', i, j) separa (i-1,j)|(i,j); ('h', i, j) separa (i,j-1)|(i,j)
edges = {}
pairs = {}
for i in range(W + 1):
    for j in range(H):
        a = cell_room[i - 1][j] if i > 0 else -1; b = cell_room[i][j] if i < W else -1
        if a != b:
            edges[('v', i, j)] = 'wall'
            if a >= 0 and b >= 0: pairs.setdefault((min(a, b), max(a, b)), []).append(('v', i, j))
for i in range(W):
    for j in range(H + 1):
        a = cell_room[i][j - 1] if j > 0 else -1; b = cell_room[i][j] if j < H else -1
        if a != b:
            edges[('h', i, j)] = 'wall'
            if a >= 0 and b >= 0: pairs.setdefault((min(a, b), max(a, b)), []).append(('h', i, j))

def ends(e):
    o, i, j = e
    if o == 'v': return (cell_room[i - 1][j] if i > 0 else -1, cell_room[i][j] if i < W else -1)
    return (cell_room[i][j - 1] if j > 0 else -1, cell_room[i][j] if j < H else -1)
rid = {r['kind']: n for n, r in enumerate(rooms) if r['kind'] != 'matriz'}
# ventana interior: borde este del archivo
WIN = [('v', 9, 13), ('v', 9, 14)]
win_pair = tuple(sorted((rid['archivo'], cell_room[9][13])))
for e in WIN: edges[e] = 'window'
forbid = {win_pair}

parent = list(range(len(rooms)))
def find(a):
    while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
    return a
plist = sorted(pairs); rng.shuffle(plist)
doors = []
def open_between(pr, n=1):
    cand = [e for e in pairs[pr] if edges[e] == 'wall']
    rng.shuffle(cand)
    for e in cand[:n]:
        kind = rng.choice(['open', 'open', 'door', 'door', 'arch', 'arch'])
        if min(rooms[pr[0]]['h'], rooms[pr[1]]['h']) < 2.69 and kind == 'arch': kind = 'door'
        if rooms[pr[0]]['kind'] in ('pasillo', 'sillas', 'archivo', 'casa', 'dormitorio') or rooms[pr[1]]['kind'] in ('pasillo', 'sillas', 'archivo', 'casa', 'dormitorio'):
            kind = 'door'
        edges[e] = kind; doors.append(e)
for pr in plist:
    if pr in forbid: continue
    if find(pr[0]) != find(pr[1]):
        parent[find(pr[0])] = find(pr[1]); open_between(pr)
    elif rng.random() < .33:
        open_between(pr)      # bucles
# el pasillo largo y la nave tienen más accesos
for pr in plist:
    if pr in forbid: continue
    ks = {rooms[pr[0]]['kind'], rooms[pr[1]]['kind']}
    if 'nave' in ks and rng.random() < .5: open_between(pr, 1)
    if 'pasillo' in ks and rng.random() < .25: open_between(pr, 1)
# grandes aberturas dentro de la matriz: tramos completos sin pared
for e, t in list(edges.items()):
    if t == 'wall':
        a, b = ends(e)
        if min(a, b) >= 0 and rooms[a]['kind'] == rooms[b]['kind'] == 'matriz' and rng.random() < .07:
            edges[e] = 'open'
for n, r in enumerate(rooms):
    if r['kind'] != 'matriz' or len(r['cells']) < 12 or rng.random() < .4: continue
    cs = set(r['cells'])
    inner = [c for c in r['cells'] if all((c[0] + d[0], c[1] + d[1]) in cs for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))]
    if inner:
        i, j = rng.choice(inner)
        e = rng.choice([('v', i, j), ('h', i, j)])
        edges[e] = 'wall'
for n, r in enumerate(rooms):
    if r['kind'] not in ('matriz', 'sofas') or len(r['cells']) < 10 or rng.random() < .35: continue
    cs = set(r['cells'])
    inner = [c for c in r['cells'] if all((c[0] + d[0], c[1] + d[1]) in cs for d in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    if not inner: continue
    i, j = rng.choice(inner); o = rng.choice('vh')
    for k in range(rng.randint(1, 3)):
        e = (o, i + k, j) if o == 'h' else (o, i, j + k)
        a, b = ends(e)
        if a == b == n and e not in edges: edges[e] = 'half'
roots = {find(n) for n, r in enumerate(rooms) if r['cells']}
print('Salas', sum(1 for r in rooms if r['cells']), 'componentes', len(roots))

# ------------------------------------------------------------- construcción
T = .2   # espesor de tabique
def room_h(a): return rooms[a]['h'] if a >= 0 else 0

M.update({
    'Vivo':mat_plain('Vivo',(.116,.108,.073),.94),
    'Marfil':mat_plain('Marfil',(.68,.613,.484),.32),
    'Porcelana':mat_plain('Porcelana',(.62,.589,.504),.38),
    'Grafito':mat_plain('Grafito',(.014,.016,.018),.49),
    'Acero':mat_plain('Acero',(.54,.55,.53),.29,.83),
    'Laton':mat_plain('Laton',(.71,.42,.158),.285,.88),
    'Yeso':mat_plain('Yeso',(.608,.538,.375),.77),
})
for key,tex,til,rm in [('Moqueta','dirty_carpet',1.08,1.04),('Madera','fine_grained_wood',1.7,.74),('Roble','oak_veneer_01',1.5,.75),('Zocalo','fine_grained_wood',1.28,.8),('Tela','poly_wool_herringbone',.6,1),('Alfombra','velour_ocre',.8,.94),('PlasticoSillon','fabric_leather_02',.7,.88)]:
    if key in M:M[key].name=key+'_anterior'
    M[key]=mat_pbr(key,tex,til,rough_mul=rm,nstr=.72)
# El mismo escaneo de bucle con fibras claras tanto en Cycles como en Unity
mat=M['Moqueta']; mat['tint']=[.464,.42,.335]
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and 'diff' in n.image.name:
        im=n.image; arr=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32); im.pixels.foreach_get(arr)
        arr=arr.reshape(im.size[1],im.size[0],4)
        light=arr[::-1,:,:3].mean(axis=-1)
        band=np.clip((light-.18)*2.1,-.28,.34)
        n.image=save('Bucle',(1+band[...,None])*np.array(mat['tint']),True)
        break
FLAT.update(('Vivo','Grafito','Marfil','Porcelana','Acero','Laton','Yeso','Maniqui','AguaReal','PET','GrifoRojo','GrifoAzul','Blanco'))

# Ejes locales de taller. X a lo largo del frente, Y hacia el usuario, Z arriba.
def frame(x,y,z=0,a=0):
    return Matrix.Translation((x,y,z)) @ Matrix.Rotation(a,4,'Z')
def part(k,F,p,size,r=0,steps=3):
    def build(b):
        bmesh.ops.create_cube(b,size=1)
        bmesh.ops.scale(b,vec=Vector(size),verts=b.verts)
        if r:
            bmesh.ops.bevel(b,geom=list(b.edges),offset=min(r,min(size)*.48),segments=steps,profile=.5,affect='EDGES')
            b.normal_update()
            for f in b.faces: f.smooth=max(map(abs,f.normal))<.99999
    add_mesh(k,build,F @ Matrix.Translation(p))
def knob(k,F,p,profile,n=32):
    lathe(k,profile,F @ Matrix.Translation(p) @ Matrix.Rotation(-math.pi/2,4,'X'),seg=n)
def face(k,F,p,r,h,n=32):
    knob(k,F,p,[(r*.93,0),(r,min(.001,h*.2)),(r,h*.8),(r*.93,h)],n)
def wire(k,F,points,r,n=10):
    for p,q in zip(points,points[1:]):
        p,q=F @ Vector(p),F @ Vector(q)
        lathe(k,[(r,0),(r,(q-p).length)],Matrix.Translation(p) @ (q-p).to_track_quat('Z','Y').to_matrix().to_4x4(),n)
def screw(F,p):
    face('Acero',F,p,.0037,.0017,16)
    part('Grafito',F,(p[0],p[1]+.00175,p[2]),(.0048,.00035,.0008))
def outlet(o,x,s,side):
    f=frame(x,s,.33,-side*math.pi/2) if o=='v' else frame(s,x,.33,0 if side>0 else math.pi)
    part('Grafito',f,(0,.0013,0),(.071,.003,.114),.0014)
    part('Marfil',f,(0,.0056,0),(.073,.010,.116),.0049,5)
    for dz in (-.024,.024):
        face('Grafito',f,(0,.010,dz),.020,.0014,24)
        knob('Porcelana',f,(0,.011,dz),[(.0194,0),(.0195,.002),(.019,.0035),(.018,.004)],28)
        for side in (-1,1):
            part('Grafito',f,(side*.0064,.0152,dz+.004),(.0023,.0009,.008 if side>0 else .0067),.0004)
        face('Grafito',f,(0,.0149,dz-.007),.0029,.00065,12)
        part('Grafito',f,(0,.0152,dz-.0085),(.0057,.0007,.0025))
    screw(f,(0,.0107,0))
LEAVES=[]
ARCHES=[]
def arch(f,r,h,hi,wm):
    # Sección de yeso continua. Los vértices se comparten entre caras, sin peldaños.
    count=64
    def shape(b):
        prev=None
        for i in range(count+1):
            a=math.pi*i/count
            x=r*math.cos(a); z=h+r*math.sin(a)
            ring=[b.verts.new((x,y,v)) for y,v in ((-.10,z),(.10,z),(.10,hi),(-.10,hi))]
            if prev:
                for j in range(4):
                    face0=b.faces.new((prev[j],prev[(j+1)%4],ring[(j+1)%4],ring[j]))
                    face0.smooth=j==0
            else:b.faces.new(ring)
            prev=ring
        b.faces.new(prev)
    lados=[]
    for y in (-.4,.4):
        p=f@Vector((0,y,0));q=sala_en(p.x,p.y)
        lados.append(rooms[q]['wall'] if q>=0 and rooms[q]['wall'] in PARED else wm)
    if lados[0]==lados[1]:add_mesh(lados[0],_closed(shape),f)
    else:
        for sg,k in ((-1,lados[0]),(1,lados[1])):
            tmp=_closed(shape)
            def cara(b,sg=sg,tmp=tmp):
                tmp(b);b.normal_update()
                bmesh.ops.delete(b,geom=[g for g in b.faces if g.normal.y*sg<-.5 or (abs(g.normal.y)<.5 and sg>0)],context='FACES')
            add_mesh(k,cara,f)
    # Moldura de sección escalonada barrida por jambas y arco en una pieza.
    profile=[(-.013,-.009),(.066,-.009),(.066,.007),(.063,.011),(.056,.013),(.051,.013),(.048,.011),(.043,.008),(.023,.008),(.015,.012),(.011,.017),(.003,.019),(-.006,.018),(-.012,.013)]
    for sign in (-1,1):
        def trim(b):
            rows=[(1,0,0)]+[(math.cos(math.pi*i/count),math.sin(math.pi*i/count),h) for i in range(count+1)]+[(-1,0,0)]
            last=None
            for c,s,z in rows:
                now=[b.verts.new(((r+dr)*c,sign*(.10+y),z+(r+dr)*s)) for dr,y in profile]
                if last:
                    for j in range(len(now)):
                        b.faces.new((last[j-1],last[j],now[j],now[j-1])).smooth=True
                else:b.faces.new(now)
                last=now
            b.faces.new(last)
        add_mesh('Yeso',_closed(trim),f)
    ARCHES.append((f,h,r))
    # Faja de colisión superior, por encima de la cápsula
    p=f @ Vector((0,0,(hi+h+r)/2))
    if hi-h-r>.02: COLL.append([*p,2*r if abs(f[0][0])>.5 else .2,.2 if abs(f[0][0])>.5 else 2*r,hi-h-r])
def doorway(f,ang):
    # Paso libre de 1.30 m y cerco a ras de las dos caras
    for side in (-1,1):
        part('Roble',f,(side*.667,0,1.085),(.038,.216,2.17),.003)
        part('Roble',f,(0,side*.112,2.18),(1.524,.027,.077),.004)
        for sx in (-1,1):
            part('Roble',f,(sx*.71,side*.11,1.071),(.096,.028,2.142),.004)
            part('Barniz',f,(sx*.741,side*.124,1.071),(.012,.009,2.142),.004)
            part('Barniz',f,(sx*.71,side*.111,.079),(.105,.036,.158),.004)
    part('Roble',f,(0,0,2.16),(1.295,.208,.039),.003)
    part('Laton',f,(0,0,.003),(1.295,.185,.006),.002)
    FRAMES.append((f,ang is not None))
def door_leaf(f):
    global MOVING
    g=f@frame(-.64,0)
    MOVING=len(LEAVES)
    part('Madera',g,(.64,0,1.073),(1.28,.046,2.116),.004)
    for z in (.22,1.03,1.85):
        lathe('Laton',[(.005,0),(.009,.002),(.009,.088),(.006,.091)],g @ frame(0,0,z),24)
    for sign in (-1,1):
        for z,height in ((.503,.655),(1.55,.877)):
            part('Barniz',g,(.64,sign*.022,z),(.985,.009,height),.004)
            for e in (-1,1):
                part('Roble',g,(.64+e*.496,sign*.027,z),(.023,.019,height+.022),.008)
                part('Roble',g,(.64,sign*.027,z+e*height/2),(.974,.019,.023),.008)
        hand=g @ frame(1.188,sign*.021,.964,0 if sign==1 else math.pi)
        knob('Laton',hand,(0,0,0),[(.038,0),(.038,.004),(.036,.007),(.031,.009),(.031,.011),(.026,.013),(.016,.014),(.014,.019),(.011,.04),(.014,.046),(.024,.050),(.029,.057),(.03,.065),(.029,.072),(.023,.079),(.012,.084),(.002,.085)],48)
        for z in (-.027,.027):screw(hand,(0,.012,z))
        face('Laton',hand,(0,.001,-.077),.016,.006)
        part('Grafito',hand,(0,.007,-.077),(.003,.0007,.011))
    c=g @ Vector((.64,0,1.073))
    LEAVES.append([*c,math.degrees(math.atan2(g[1][0],g[0][0]))])
    MOVING=None

def surfaces(room):
    left=set(room['cells'])
    while left:
        i,j=min(left); x=i+1; y=j+1
        while (x,j) in left:x+=1
        while all((u,y) in left for u in range(i,x)):y+=1
        left.difference_update((a,b) for a in range(i,x) for b in range(j,y))
        box(room['floor'],i*C,j*C,-.10,x*C,y*C,0,solid=True)
        box('Techo',i*C,j*C,room['h'],x*C,y*C,room['h']+.08)

# Unión ortogonal de los tabiques por planos de corte exactos, sin solapes.
SOLIDS=[]; SKIRTS=[]
PARED=('Papel','Lunares','Rayas','Azulejo','Lino')
def sala_en(x,y):
    ii,jj=int(x//C),int(y//C)
    return cell_room[ii][jj] if 0<=ii<W and 0<=jj<H else -1
def envelope(parts):
    """Piel exterior de los tabiques. El acabado se decide celda a celda según la sala a la que mira,
    y las caras contiguas comparten vértices para que Unity no corte ahí el mapa de luz."""
    axes=[sorted(set(round(p[i+j],5) for p in parts for j in (0,3))) for i in range(3)]
    for a,n in ((0,W),(1,H)):axes[a]=sorted(set(axes[a])|{i*C for i in range(n+1)})
    ix=[{v:i for i,v in enumerate(ax)} for ax in axes]
    tags=sorted({p[6] for p in parts}|set(PARED))
    grid=np.zeros(tuple(len(a)-1 for a in axes),np.uint8)
    for p in parts:
        sl=tuple(slice(ix[i][round(p[i],5)],ix[i][round(p[i+3],5)]) for i in range(3))
        grid[sl]=tags.index(p[6])+1
    pared=np.array([False]+[t in PARED for t in tags]);nt=len(tags)+1
    acab=np.array([tags.index(r['wall'])+1 if r['wall'] in tags else 0 for r in rooms]+[0])
    nfaces=0;verts={}
    for axis in range(3):
        u=(axis+1)%3;v=(axis+2)%3
        cells=np.transpose(grid,(axis,u,v))
        zero=np.zeros_like(cells[0])
        for pos,c in enumerate(axes[axis]):
            a=cells[pos-1] if pos else zero
            b=cells[pos] if pos<len(cells) else zero
            for sign,mat in ((1,np.where(b==0,a,0)),(-1,np.where(a==0,b,0))):
                if not mat.any():continue
                mat=mat.astype(np.int64)
                if axis!=2:
                    hor=axes[1-axis];hay=mat>0
                    if axis==1:hay=hay.T            # primera dimensión: la horizontal
                    def sala_c(w):return sala_en(c+.05*sign,w) if axis==0 else sala_en(w,c+.05*sign)
                    ids=np.empty(hay.shape,np.int64)
                    for t in range(len(hor)-1):
                        m=(hor[t]+hor[t+1])*.5;g=round(m/C)*C
                        ids[t]=sala_c(m)
                        if abs(m-g)>=T/2:continue
                        # Junto al eje de un tabique manda el paño que continúa; una testa suelta lleva un solo papel.
                        a_=[q for q in range(len(hor)-1) if hor[q+1]<=g-T/2+1e-4];b_=[q for q in range(len(hor)-1) if hor[q]>=g+T/2-1e-4]
                        izq=hay[a_[-1]] if a_ else np.zeros(hay.shape[1],bool)
                        der=hay[b_[0]] if b_ else np.zeros(hay.shape[1],bool)
                        si,sd=sala_c(g-.2),sala_c(g+.2)
                        if si<0:si=sd
                        if sd<0:sd=si
                        ids[t]=np.where(izq&der,ids[t],np.where(der,sd,si))
                    if axis==1:ids=ids.T
                    esp=pared[mat]&(ids>=0)&(acab[ids]>0)
                    mat=np.where(esp,(ids+1)*nt+acab[ids],mat)
                rects=[]
                for i,j in zip(*np.nonzero(mat)):
                    k=mat[i,j]
                    if not k:continue
                    ie=i+1;je=j+1
                    while je<mat.shape[1] and mat[i,je]==k:je+=1
                    while ie<mat.shape[0] and np.all(mat[ie,j:je]==k):ie+=1
                    mat[i:ie,j:je]=0
                    rects.append((int(k),i,j,ie,je))
                esq={}
                for k,i,j,ie,je in rects:esq.setdefault(k,set()).update(((i,j),(ie,j),(ie,je),(i,je)))
                for k,i,j,ie,je in rects:
                    P=esq[k]
                    ring=sorted(p for p in P if p[1]==j and i<=p[0]<ie)
                    ring+=sorted(p for p in P if p[0]==ie and j<=p[1]<je)
                    ring+=sorted((p for p in P if p[1]==je and i<p[0]<=ie),reverse=True)
                    ring+=sorted((p for p in P if p[0]==i and j<p[1]<=je),reverse=True)
                    def pt(cu,cv):
                        q=[0.,0.,0.];q[axis]=c;q[u]=cu;q[v]=cv;return tuple(q)
                    room_=k//nt-1;name=tags[k%nt-1]
                    mid=pt((axes[u][i]+axes[u][ie])*.5,(axes[v][j]+axes[v][je])*.5)
                    if room_>=0:
                        key=(name,1000+room_,0)
                        if key not in GEO:GEO[key]=bmesh.new()
                        bm=GEO[key]
                    else:bm=bm_for(name,mid[0],mid[1])
                    def vv(q):
                        key=(id(bm),axis,sign,q)
                        if key not in verts:verts[key]=bm.verts.new(q)
                        return verts[key]
                    ring=[vv(pt(axes[u][p],axes[v][q])) for p,q in ring]
                    if len(ring)==4:bm.faces.new(ring[::sign])
                    else:
                        o=vv(mid)
                        for n in range(len(ring)):bm.faces.new((o,ring[n],ring[(n+1)%len(ring)])[::sign])
                    nfaces+=1
    print('Union:',len(parts),'solidos,',nfaces,'caras exteriores')
FLAT.update(('Papel','Lunares','Rayas','Azulejo','Zocalo'))
def widen():
    small=[i for i,r in enumerate(rooms) if r['kind']=='matriz' and 0<len(r['cells'])<=6]
    for i in small:
        options=[]
        for pair,ee in pairs.items():
            if i not in pair: continue
            j=pair[0] if pair[1]==i else pair[1]
            if rooms[j]['kind']!='matriz' or rooms[j].get('dark')!=rooms[i].get('dark'):continue
            if any(edges[e]=='arch' for e in ee): continue
            options.append((len(ee),len(rooms[j]['cells']),ee))
        if options:
            for e in max(options)[2]:edges[e]='open'
    # Eliminar apéndices sueltos y ensanchar los pasos del trazado interior.
    for e,t in list(edges.items()):
        a,b=ends(e)
        if a==b and a>=0 and t in ('half','wall'):del edges[e]
        elif min(a,b)>=0 and t=='door' and min(len(rooms[a]['cells']),len(rooms[b]['cells']))<=3:edges[e]='open'
    print('Salas pequenas',len(small),'pasos de dos metros',list(edges.values()).count('open'))
widen()
FRAMES=[]
def place_doors():
    # Reserva en ambos lados del umbral todo el barrido, incluido el pomo.
    obstacles=[q for q in COLL if q[2]+q[5]/2>.06 and q[2]-q[5]/2<2.04]
    chosen=[]
    for f,prefer in sorted(FRAMES,key=lambda pair:not pair[1]):
        p=f.translation
        if not prefer and ((round(p.x)+3*round(p.y))%7>1):continue
        if any((p-e).length<2.8 for e in chosen):continue
        inv=f.inverted()
        def clashes(q):
            a=inv@Vector(q[:3]); w,b=(q[3],q[4]) if abs(f[0][0])>.5 else (q[4],q[3])
            return abs(a.x)-w*.5<.64 and abs(a.y)-b*.5<1.38
        if any(clashes(q) for q in obstacles):continue
        chosen.append(p.copy());door_leaf(f)
    print('Hojas con giro libre:',len(LEAVES),'de',len(FRAMES),'vanos')

def edge_geom(e, t):
    o, i, j = e
    if o == 'v':
        a = cell_room[i - 1][j] if i > 0 else -1; b = cell_room[i][j] if i < W else -1
        x = i * C; seg = (j * C, (j + 1) * C)
    else:
        a = cell_room[i][j - 1] if j > 0 else -1; b = cell_room[i][j] if j < H else -1
        x = j * C; seg = (i * C, (i + 1) * C)
    hi = max(room_h(a), room_h(b)); lo = min(room_h(x_) for x_ in (a, b) if x_ >= 0)
    wm = rooms[a]['wall'] if a >= 0 else rooms[b]['wall']
    if b >= 0 and rooms[b]['wall'] == 'Azulejo': wm = 'Azulejo'
    def wbox(s0, s1, z0, z1, k=None, base=True):
        k = k or wm
        def bounds(ext):
            return (x-ext,s0,z0,x+ext,s1,z1) if o=='v' else (s0,x-ext,z0,s1,x+ext,z1)
        if z1-z0<.0001:return
        p=bounds(T/2)
        SOLIDS.append((*p,k))
        COLL.append([(p[i]+p[i+3])*.5 for i in range(3)]+[p[i+3]-p[i] for i in range(3)])
        if base and z0==0 and k!='Azulejo':
            q=bounds(T/2+.015)
            SKIRTS.append((*q[:5],.10,'Zocalo'))
    s0, s1 = seg
    # Los tramos consecutivos comparten un solo paño, sin solapes coplanares
    if t=='wall':
        prev=(o,i,j-1) if o=='v' else (o,i-1,j)
        if edges.get(prev)=='wall' and ends(prev)==(a,b):return
        for da in range(1,80):
            nex=(o,i,j+da) if o=='v' else (o,i+da,j)
            if edges.get(nex)!='wall' or ends(nex)!=(a,b):break
            s1+=C
    if t == 'wall':
        wbox(s0 - T / 2, s1 + T / 2, 0, hi)
    elif t == 'open':
        if hi > lo + .01: wbox(s0, s1, lo, hi, base=False)
        # Sin postes superpuestos en los pasos abiertos
    elif t == 'door':
        g0, g1 = s0 + .34, s1 - .34
        wbox(s0 - T / 2, g0, 0, hi); wbox(g1, s1 + T / 2, 0, hi)
        wbox(g0, g1, 2.16, hi, base=False)
        ang=None
        if rng.random()<.35:
            ang=rng.choice([-1,1])*math.radians(rng.uniform(65,105))
        f=frame(x,(g0+g1)/2,0,math.pi/2) if o=='v' else frame((g0+g1)/2,x)
        doorway(f,ang)
    elif t == 'half':
        wbox(s0 - T / 2, s1 + T / 2, 0, 1.1)
        if o == 'v': box('Roble', x - T / 2 - .03, s0 - T / 2 - .03, 1.1, x + T / 2 + .03, s1 + T / 2 + .03, 1.14)
        else: box('Roble', s0 - T / 2 - .03, x - T / 2 - .03, 1.1, s1 + T / 2 + .03, x + T / 2 + .03, 1.14)
    elif t == 'arch':
        g0, g1 = s0 + .235, s1 - .235; mid = (g0 + g1) / 2; rr = (g1 - g0) / 2; spring = 1.95
        spring=min(spring,lo-rr-.106)
        wbox(s0-T/2,g0,0,hi); wbox(g1,s1+T/2,0,hi)
        f=frame(x,mid,0,math.pi/2) if o=='v' else frame(mid,x)
        arch(f,rr,spring,hi,wm)
    elif t == 'window':
        wbox(s0 - T / 2, s1 + T / 2, 0, .95); wbox(s0 - T / 2, s1 + T / 2, 2.05, hi, base=False)
        if o == 'v':
            box('Roble', x - .16, s0 - T / 2, .95, x + .16, s1 + T / 2, 1.0)
            box('Vidrio', x - .004, s0, 1.0, x + .004, s1, 2.05, solid=True)
            for s in (s0, s1): box('Gris', x - .05, s - .03, 1.0, x + .05, s + .03, 2.05)
        else:
            box('Roble', s0 - T / 2, x - .16, .95, s1 + T / 2, x + .16, 1.0)
            box('Vidrio', s0, x - .004, 1.0, s1, x + .004, 2.05, solid=True)

for e,t in edges.items():
    if (e[0]=='v' and e[1]==36) or (e[0]=='h' and e[2]==28):continue
    edge_geom(e,t)
print('Huecos:',len(FRAMES),'arcos:',len(ARCHES))

LIGHTS = []
for n, r in enumerate(rooms):
    if not r['cells']: continue
    surfaces(r)
    ox, oy = rng.randint(0, 1), rng.randint(0, 1)
    for i, j in r['cells']:
        x0, y0 = i * C, j * C

        for tt in range(2):
            q = rng.random()
            if q < .05 or (q < .07 and r['kind'] == 'matriz'):
                tx0 = x0 + rng.choice([0, .6, 1.2]) + .2; ty0 = y0 + rng.choice([0, .6, 1.2]) + .2
                # Difusor de retorno en lugar de cuadrados flotantes, ajustado a la retícula
                if q>=.05:
                    vx0=x0+.5;vy0=y0+.5;h0=r['h']
                    if tt==0 and r['kind']!='pasillo':
                        box('Marco',vx0-.228,vy0-.228,h0-.021,vx0+.228,vy0+.228,h0)
                        box('Grafito',vx0-.206,vy0-.206,h0-.024,vx0+.206,vy0+.206,h0-.021)
                        for q0 in range(13):
                            yy=vy0-.185+q0*.03
                            box('Marco',vx0-.203,yy,h0-.029,vx0+.203,yy+.019,h0-.023)
        step = 2
        if (i + ox) % step == 0 and (j + oy) % step == 0 and r['kind'] != 'pasillo' or (r['kind'] == 'pasillo' and i % 2 == 0):
            if rng.random() < .22 and r['kind'] == 'matriz': continue
            state = 'on'
            if r.get('dark'): state = 'off' if rng.random() < .9 else 'on'
            elif rng.random() < .1: state = 'off'
            elif rng.random() < .05: state = 'flicker'
            cx, cy = x0 + C / 2, y0 + C / 2
            rot = (r['kind'] in ('pasillo',) or rng.random() < .5)
            if r['kind'] == 'casa': state = 'off'
            if r['kind'] == 'nave' and j >= 18: state = 'off'
            sq = r['kind'] in ('matriz', 'sofas', 'almacen') and (n % 2 == 0)
            LIGHTS.append(dict(x=cx, y=cy, z=r['h'], state=state, rot=rot, sq=sq, cold=r['wall'] == 'Azulejo', room=r['kind']))

# pilares de la nave
x0, y0, x1, y1 = ZONES['nave'][0]
for i in range(x0 + 2, x1, 2):
    for j in range(y0 + 2, y1, 2):
        px, py = i * C, j * C
        box('Papel', px - .35, py - .35, 0, px + .35, py + .35, 4.8, solid=True)
        box('Zocalo', px - .365, py - .365, 0, px + .365, py + .365, .1)

# galería alta en la nave con escalera que sube a la penumbra
GX0, GX1, GY0, GY1, GZ = 28.0, 52.0, 36.0, 40.0, 2.4
box('Moqueta', GX0, GY0, GZ - .15, GX1, GY1, GZ, solid=True)
box('Techo', GX0, GY0, GZ - .2, GX1, GY1, GZ - .15)
box('Papel', GX0 + 1.4, GY0 - .1, GZ - .3, GX1, GY0, GZ)
box('Barniz', GX0 + 1.4, GY0 - .125, GZ - .05, GX1, GY0 - .095, GZ + .006)       # canto de roble de la galería
def rail(x0, y0, x1, y1, z0, h=.95):
    """Barandilla de roble: zócalo, balaustres torneados, pasamanos moldurado y postes."""
    L_ = math.hypot(x1 - x0, y1 - y0); n_ = max(1, int(L_ / .13))
    for kk in range(1, n_):
        baluster('Barniz', x0 + (x1 - x0) * kk / n_, y0 + (y1 - y0) * kk / n_, z0 + .06, h - .1)
    sweep('Barniz', rounded_rect(.075, .06, .012, 2), (x0, y0, z0 + .03), (x1, y1, z0 + .03), smooth=False)
    sweep('Barniz', HANDRAIL, (x0, y0, z0 + h - .03), (x1, y1, z0 + h - .03))
    np_ = max(1, int(L_ / 4.0))
    for kk in range(np_ + 1):
        if kk == 0 and NEWEL_TOP: continue
        newel('Barniz', x0 + (x1 - x0) * kk / np_, y0 + (y1 - y0) * kk / np_, z0, h + .17)
    COLL.append([(x0 + x1) / 2, (y0 + y1) / 2, z0 + .55, abs(x1 - x0) + .12, abs(y1 - y0) + .12, 1.1])
SX0, SX1, SY0, NST = 28.1, 29.4, 31.4, 16
tread = (GY0 - SY0) / NST; rise = GZ / NST; slope = rise / tread
SXR = SX1 + .022                       # eje de la zanca y de la barandilla
NEWEL_TOP = True
newel('Barniz', SXR, GY0 + .05, GZ, 1.12)
rail(SXR, GY0 + .05, GX1 - .1, GY0 + .05, GZ)
# escalera: huellas de roble con mamperlán, contrahuellas pintadas, alfombra central y zanca cerrada
prism_x('Papel', [(SY0, 0), (GY0, 0), (GY0, GZ - .02)], SX0, SX1)
for k in range(NST):
    y0_ = SY0 + k * tread; y1_ = y0_ + tread; zt = (k + 1) * rise
    box('Pintura', SX0, y0_, k * rise, SX1, y1_, zt - .03)
    sweep('Barniz', rounded_rect(.03, .03, .012, 2), (SX0, y0_ - .012, zt - .015), (SX1 + .0, y0_ - .012, zt - .015), smooth=True)
    box('Barniz', SX0, y0_, zt - .03, SX1, y1_, zt)
    box('Moqueta', SX0 + .2, y0_ - .028, zt, SX1 - .2, y1_, zt + .008)
    box('Moqueta', SX0 + .2, y0_ - .006, k * rise, SX1 - .2, y0_, zt - .03)
    cyl('Metal', SX0 + .17, y0_ + .005, zt - .045, zt - .035, .006, 6); cyl('Metal', SX1 - .17, y0_ + .005, zt - .045, zt - .035, .006, 6)
    COLL.append([(SX0 + SX1) / 2, y0_ + tread / 2, zt / 2, SX1 - SX0, tread, zt])
ztop = lambda y: slope * (y - SY0) + .2
prism_x('Barniz', [(SY0 - .04, 0), (GY0, GZ - .1), (GY0, GZ + .05), ((GZ + .05 - .2) / slope + SY0, GZ + .05), (SY0 - .04, ztop(SY0 - .04))], SX1, SX1 + .045)
for k in range(NST):
    for f_ in (.25, .75):
        yy = SY0 + (k + f_) * tread
        if yy < SY0 + .12: continue
        baluster('Barniz', SXR, yy, ztop(yy), rise + .87 - .2)
newel('Barniz', SXR, SY0 + .02, 0, 1.12)
sweep('Barniz', HANDRAIL, (SXR, SY0 + .02, slope * .02 + rise + .87), (SXR, GY0 + .05, slope * (GY0 + .05 - SY0) + rise + .87))
# pasamanos de pared en el lado del muro, con soportes
circ = [(.022 * math.cos(2 * math.pi * q / 12), .022 * math.sin(2 * math.pi * q / 12)) for q in range(12)]
hz = lambda y: slope * (y - SY0) + rise + .86
sweep('Metal', circ, (SX0 + .07, SY0 + .3, hz(SY0 + .3)), (SX0 + .07, GY0 - .2, hz(GY0 - .2)))
for yy in (SY0 + .5, SY0 + 2.3, GY0 - .4):
    box('Metal', SX0 + .0, yy - .01, hz(yy) - .045, SX0 + .07, yy + .01, hz(yy) - .03)
    cyl('Metal', SX0 + .01, yy, hz(yy) - .07, hz(yy) - .01, .025, 12)
COLL.append([SXR, (SY0 + GY0) / 2, 1.75, .1, GY0 - SY0, 3.5])
box('Zocalo', SX1, SY0 - .04, 0, SX1 + .05, GY0, .1)

# luminarias
for L in LIGHTS:
    w, d = (1.2, .6) if not L['rot'] else (.6, 1.2)
    if L.get('sq'): w = d = .6
    z = L['z']
    # Reborde interior del plafón
    box('Grafito',L['x']-w/2-.009,L['y']-d/2-.009,z-.062,L['x']+w/2+.009,L['y']+d/2+.009,z-.058)
    box('Marco', L['x'] - w / 2 - .03, L['y'] - d / 2 - .03, z - .06, L['x'] + w / 2 + .03, L['y'] + d / 2 + .03, z)
    k = 'Apagado' if L['state'] == 'off' else ('DifusorFrio' if L['cold'] else 'Difusor')
    box(k, L['x'] - w / 2, L['y'] - d / 2, z - .066, L['x'] + w / 2, L['y'] + d / 2, z - .06)

# ----------------------------------------------------------------- atrezzo
def wall_spots(kind, side):
    """Puntos junto a paredes macizas de una sala: side en N,S,E,O."""
    r = rooms[rid[kind]] if isinstance(kind, str) else kind
    out = []
    for i, j in r['cells']:
        e = {'S': ('h', i, j), 'N': ('h', i, j + 1), 'O': ('v', i, j), 'E': ('v', i + 1, j)}[side]
        if edges.get(e) == 'wall':
            cx, cy = i * C + 1, j * C + 1
            off = {'S': (0, -1 + T / 2), 'N': (0, 1 - T / 2), 'O': (-1 + T / 2, 0), 'E': (1 - T / 2, 0)}[side]
            out.append((cx + off[0], cy + off[1]))
    return out
ROT = {'S': 0, 'N': math.pi, 'O': -math.pi / 2, 'E': math.pi / 2}   # mirar hacia el interior

def office_chair(x, y, a):
    R = lambda px, py: (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))
    for k in range(5):
        t = a + k * 2 * math.pi / 5
        box('Negro', x - .02, y, .06, x + .02, y + .3, .09, rot=t, piv=(x, y, 0))
        cyl('Negro', x + .3 * math.cos(t + math.pi / 2), y + .3 * math.sin(t + math.pi / 2), 0, .05, .025, 8)
    cyl('Gris', x, y, .08, .45, .025)
    g=frame(x,y,0,a)
    def seat(b):
        pillow(b,(0,0,.485),(.254,.245,.052),(.008,.002,.025),cuts=5)
        pillow(b,(0,-.224,.761),(.227,.053,.231),(.012,.024,.026),rx=.12,cuts=6)
    soft_object('Respaldo','PlasticoSillon',seat,x,y,a,0,.042)
    part('Grafito',g,(0,0,.42),(.38,.39,.036),.015)
    for s in (-1,1):
        wire('Acero',g,[(s*.17,0,.42),(s*.27,.02,.47),(s*.27,.015,.657)],.014)
        part('Grafito',g,(s*.27,.018,.664),(.053,.277,.034),.016,6)
    part('Grafito',g,(0,-.236,.573),(.079,.039,.297),.016)
    lathe('Acero',[(.034,.09),(.034,.256),(.023,.266),(.022,.422)],g,28)

def plastic_chair(x, y, a, z=0.0, tilt=False):
    """Silla monobloque de plástico (modelo escaneado). Tumbada sobre el respaldo si tilt."""
    ph('plastic_monobloc_chair_01', x, y, a, z=z, coll=False, tilt=tilt)

def shelf_levels(name):
    obs, lo, hi = ph_template(name); zs = []
    for o in obs:
        for pg in o.data.polygons:
            n = o.matrix_world.to_3x3() @ pg.normal
            if n.z > .95 and pg.area > .02: zs.append(round((o.matrix_world @ pg.center).z, 2))
    out = []
    for z in sorted(set(zs)):
        if not out or z - out[-1] > .2: out.append(z)
    return out


PROPS = []
POINTS = []   # (x, y, z, potencia, color)
def R2(x, y, a, lx, ly):
    return x + lx * math.cos(a) - ly * math.sin(a), y + lx * math.sin(a) + ly * math.cos(a)
def lbox(k, x, y, a, z, lx0, ly0, lz0, lx1, ly1, lz1, solid=False):
    box(k, x + lx0, y + ly0, z + lz0, x + lx1, y + ly1, z + lz1, rot=a, piv=(x, y, 0), solid=False)
def floor_lamp(x, y, on=True):
    """Lámpara de pie: base abombada, varilla de latón y pantalla de tela con grosor."""
    lathe('Negro', [(.16, 0), (.16, .015), (.14, .03), (.06, .045), (.018, .06)], Matrix.Translation((x, y, 0)), seg=24)
    cyl('Metal', x, y, .05, 1.47, .011, 10)
    lathe('Metal', [(.03, 0), (.03, .03), (.012, .05)], Matrix.Translation((x, y, 1.42)), seg=12)
    sh = [(.25, 1.44), (.17, 1.72), (.165, 1.72), (.245, 1.44)]
    lathe_loop('Tulipa' if on else 'Lana', sh, Matrix.Translation((x, y, 0)), seg=40)
    if on: POINTS.append((x, y, 1.55, 70, (1, .72, .45)))
def street_lamp(x, y, a, h):
    """Farola de calle escaneada, dentro de un almacén."""
    T, lo, hi = ph('street_lamp_01', x, y, a, s=h / 3.87)
    POINTS.append((x, y, h - .45, 90, (1, .7, .38)))
def pallet(x, y, a, z):
    for q in range(5): lbox('Madera', x, y, a, z, -.6, -.4 + q * .19, .122, .6, -.4 + q * .19 + .1, .144)
    for q in (-.55, -.05, .45):
        for r_ in (-.4, -.05, .3): lbox('Madera', x, y, a, z, q, r_, .022, q + .1, r_ + .1, .122)
    for r_ in (-.4, -.05, .3): lbox('Madera', x, y, a, z, -.6, r_, 0, .6, r_ + .1, .022)
def bank(x,y,w,steel=False):
    # Dos frentes de archivo con un fondo compartido y pasillo a ambos lados.
    mat='Gris' if steel else 'Madera'
    rim='Acero' if steel else 'Roble'
    g=frame(x,y);h=w/2
    part(mat,g,(0,0,1.015),(w-.014,.036,2.01),.003)
    part('Grafito',g,(0,0,.052),(w-.058,.71,.104),.004)
    for sign in (-1,1):
        m=g@frame(0,0,0,math.pi if sign==-1 else 0)
        for sx in (-1,1):
            part(mat,m,((h-.016)*sx,.206,1.03),(.032,.38,2.04),.003)
            part(rim,m,((h-.016)*sx,.402,1.03),(.032,.018,2.04),.003)
        for idx in range(5):
            z=.10+idx*.482
            part(mat,m,(0,.211,z),(w-.065,.386,.034),.003)
            part(rim,m,(0,.405,z),(w-.063,.016,.034),.003)
            if idx==4:continue
            # Cajas con tapa y fichas identificativas. Tamaños y alturas por balda.
            for j in range(3):
                if stock.random()<.30:continue
                xx=(j-1)*w*.301;size=w*stock.uniform(.224,.262);ht=stock.uniform(.195,.31)
                f=m @ frame(xx,stock.uniform(.203,.215),z+.017,stock.uniform(-.026,.026))
                paper=stock.choice(['Carton','Ficha','Fardo'])
                box0=lambda k,c,s:part(k,f,c,s)
                box0(paper,(0,0,ht*.5),(size,.31,ht))
                box0(paper,(0,0,ht+.014),(size+.014,.32,.028))
                box0('Negro',(0,.156,ht*.72),(.081,.003,.018))
                box0('Hoja',(.016,.156,ht*.379),(.135,.002,.058))
                box0('Gris',(.003,.1575,ht*.397),(.089,.001,.004))
                box0('Gris',(-.009,.1575,ht*.33),(.065,.001,.002))
    COLL.append([x,y,1.025,w,.826,2.05])
stock=random.Random(921)
M.update({'Ficha':mat_plain('Ficha',(.46,.416,.29),.8),'Fardo':mat_plain('Fardo',(.245,.263,.246),.88)})
FLAT.update(('Carton','Ficha','Fardo'))
def wood_shelf(x,y,a,w=1.6):
    bank(x,y,w)

def papers(x, y, n, spread):
    for q in range(n):
        px_, py_ = x + rng.gauss(0, spread), y + rng.gauss(0, spread)
        box('Hoja', px_ - .105, py_ - .148, .002 + q * .0004, px_ + .105, py_ + .148, .003 + q * .0004, rot=rng.uniform(0, 3.14))
def bed(x, y, a):
    """Somier de hierro antiguo escaneado con colchón de lana."""
    ph('old_bed_frame', x, y, a, hmax=1.0)
    mattress(x, y, a, BED_Z)
BED_Z = .40
def mannequin(x, y, a):
    # Maniquí de escaparate moldeado en resina, con contrapposto y juntas de montaje.
    f=frame(x,y,0,math.radians(143))
    def form(rows,k='Maniqui',F=f,n=32):
        def build(b):
            prev=None
            for z,cx,cy,rx,ry in rows:
                ring=[b.verts.new((cx+rx*math.cos(2*math.pi*i/n),cy+ry*math.sin(2*math.pi*i/n),z)) for i in range(n)]
                if prev:
                    for i in range(n):b.faces.new((prev[i-1],prev[i],ring[i],ring[i-1])).smooth=True
                else:b.faces.new(ring)
                prev=ring
            b.faces.new(prev)
        add_mesh(k,_closed(build),F)
    lathe('Acero',[(.226,.002),(.228,.004),(.228,.011),(.225,.014)],f,64)
    for s in (-1,1):
        a=.043*s
        form([(.014,.104*s,a+.052,.042,.118),(.023,.104*s,a+.052,.045,.12),(.05,.104*s,a+.048,.044,.114),(.069,.105*s,a+.012,.039,.078),(.096,.105*s,a-.014,.033,.047),(.14,.105*s,a-.018,.03,.039),(.20,.101*s,a-.019,.034,.044),(.29,.094*s,a-.025,.05,.058),(.36,.091*s,a-.029,.057,.068),(.41,.088*s,a-.023,.052,.059),(.475,.087*s,a+.002,.049,.056),(.50,.086*s,a+.007,.052,.059),(.526,.086*s,a+.003,.051,.056),(.62,.085*s,a*.87,.063,.071),(.74,.081*s,a*.55,.077,.092),(.84,.079*s,a*.22-.006,.081,.099),(.893,.078*s,-.012,.077,.089),(.924,.078*s,-.012,.055,.073)])
    form([(.825,0,-.013,.064,.053),(.857,0,-.016,.134,.093),(.905,0,-.014,.162,.109),(.949,0,-.01,.167,.113),(.985,-.005,-.009,.155,.106),(1.054,-.014,0,.135,.091),(1.088,-.015,0,.126,.089),(1.131,-.014,0,.13,.092),(1.195,-.007,0,.147,.10),(1.26,.002,.006,.165,.111),(1.31,.005,.009,.171,.112),(1.38,.009,0,.174,.098),(1.412,.009,-.008,.182,.087),(1.433,.01,-.011,.172,.078),(1.458,.012,-.013,.117,.064),(1.479,.012,-.018,.068,.052),(1.497,.012,-.015,.051,.05),(1.55,.01,-.003,.045,.049),(1.579,.01,.004,.047,.05)])
    head=f @ frame(.01,0,1.51,-.19) @ Matrix.Rotation(-.09,4,'Y')
    form([(.02,0,.05,.015,.025),(.032,0,.041,.045,.059),(.065,0,.026,.067,.078),(.10,0,.014,.078,.091),(.145,0,.006,.083,.101),(.18,0,0,.085,.101),(.212,0,-.005,.081,.094),(.24,0,-.007,.065,.078),(.258,0,-.01,.044,.055),(.266,0,-.01,.025,.032),(.27,0,-.01,.005,.005)],F=head,n=48)
    for s in (-1,1):
        def limb(rows): form([(z,.008+s*u,v+(1.34-z)*.08*s,r,t) for z,u,v,r,t in rows],n=24)
        limb([(.815,.24,.046,.023,.024),(.85,.244,.042,.026,.025),(.96,.248,.007,.034,.037),(1.032,.245,-.02,.043,.045),(1.092,.239,-.034,.041,.043),(1.122,.236,-.038,.037,.041),(1.19,.224,-.025,.044,.047),(1.29,.21,-.006,.052,.058),(1.345,.202,-.003,.063,.065),(1.39,.191,-.009,.062,.066),(1.42,.178,-.01,.043,.048),(1.434,.165,-.01,.016,.026)])
        limb([(.725,.233,.061,.013,.029),(.754,.24,.06,.02,.04),(.79,.241,.052,.021,.036),(.814,.24,.046,.023,.024)])
        for j in range(4):
            yy=.033+j*.018;zz=.637+(.022,.003,0,.011)[j]
            limb([(zz,.209,yy,.003,.004),(zz+.008,.213,yy,.007,.007),(.699,.231,yy,.008,.008),(.741,.237,yy,.009,.009)])
        limb([(.71,.203,.096,.005,.005),(.725,.209,.098,.01,.011),(.777,.233,.078,.013,.015)])
    COLL.append([x,y,.9,.51,.48,1.8])

# Sala de las sillas: densidad puntual de un único objeto
sx0, sy0, sx1, sy1 = [v * C for v in ZONES['sillas'][0]]
for n in range(70):
    x = rng.uniform(sx0 + .6, sx1 + C - .6); y = rng.uniform(sy0 + .6, sy1 + C - .6)
    a = rng.uniform(0, 2 * math.pi)
    if rng.random() < .25:
        for s in range(rng.randint(2, 6)): plastic_chair(x, y, a + rng.uniform(-.04, .04), z=s * .045)
    else:
        plastic_chair(x, y, a, tilt=rng.random() < .3)
COLL.append([(sx0 + sx1 + C) / 2, (sy0 + sy1 + C) / 2, .45, sx1 - sx0 + C - 1.4, sy1 - sy0 + C - 1.4, .9])

# Archivo: estanterías visibles desde la ventana
ax0, ay0, ax1, ay1 = [v * C for v in ZONES['archivo'][0]]
for yy in (ay0+2.6,ay0+5.4):
    for xx in (ax0+2.265,ax0+3.485,ax0+6.515,ax0+7.735):
        bank(xx,yy,1.22,True)

def lathe_loop(k, prof, M4, seg=32):
    """Revoluciona un perfil cerrado (r, z): sirve para piezas huecas como una garrafa."""
    def fn(b):
        rings = [[b.verts.new((r * math.cos(2 * math.pi * s / seg), r * math.sin(2 * math.pi * s / seg), z)) for s in range(seg)] for r, z in prof]
        n = len(rings)
        for i in range(n):
            a_, b_ = rings[i], rings[(i + 1) % n]
            for s in range(seg):
                f = b.faces.new((a_[s], a_[(s + 1) % seg], b_[(s + 1) % seg], b_[s])); f.smooth = True
    add_mesh(k, _closed(fn), M4)

def water_cooler(fx, fy):
    """Fuente de agua de oficina con garrafa de 19 l boca abajo. Frente hacia +X."""
    g=frame(fx,fy,0,-math.pi/2)
    part('Grafito',g,(0,0,.021),(.308,.318,.042),.012)
    part('Blanco',g,(0,0,.281),(.318,.32,.49),.022,6)
    part('Porcelana',g,(0,.16,.29),(.288,.013,.437),.006)
    part('Grafito',g,(0,.167,.471),(.094,.007,.013),.003)
    part('Blanco',g,(0,-.072,.728),(.317,.176,.47),.019,5)
    part('Grafito',g,(0,.015,.691),(.26,.018,.313),.008)
    for s in (-1,1):
        part('Blanco',g,(s*.141,.071,.694),(.036,.16,.37),.014,5)
        for k in range(11):
            part('Grafito',g,(s*.159,-.048,.135+.012*k),(.002,.145,.004),.0008)
    part('Blanco',g,(0,0,.907),(.326,.331,.156),.023,6)
    part('Acero',g,(0,.162,.908),(.246,.009,.052),.004)
    part('Grafito',g,(0,.17,.908),(.227,.008,.042),.003)
    for j in range(3):face(('GrifoAzul','Led','GrifoRojo')[j],g,(-.042+j*.042,.173,.908),.004,.003)
    for x,k in ((-.058,'GrifoAzul'),(.058,'GrifoRojo')):
        knob('Acero',g,(x,.023,.784),[(.027,0),(.027,.008),(.022,.011),(.014,.014),(.014,.08),(.017,.085),(.017,.097),(.013,.103)])
        lathe('Acero',[(.009,.733),(.011,.736),(.011,.744),(.009,.745),(.012,.765),(.017,.77),(.017,.8),(.014,.81)],g@frame(x,.111),32)
        lathe('Grafito',[(.007,.732),(.007,.734)],g@frame(x,.111),20)
        part(k,g,(x,.124,.809),(.039,.071,.016),.007,5)
        part(k,g,(x,.155,.818),(.039,.015,.026),.006,5)
        for z in range(3):part('Marfil',g,(x,.162,.814+z*.004),(.026,.002,.001))
    part('Grafito',g,(0,.095,.535),(.275,.18,.036),.013,5)
    for q in range(19):part('Acero',g,(-.117+q*.013,.095,.555),(.008,.139,.005),.002)
    part('Acero',g,(0,.184,.539),(.241,.004,.016),.001)
    for h in (.586,.805):
        part('Blanco',g,(-.178,.01,h),(.067,.043,.023),.008)
    cyl('PET', fx+.015,fy+.202,.563,.865,.037,48)
    cyl('Hoja', fx+.015,fy+.202,.545,.848,.032,40)
    for j in range(14):cyl('Marfil',fx+.015,fy+.202,.548+j*.008,.551+j*.008,.034,32)
    lathe('Acero',[(.038,.855),(.039,.862),(.038,.869),(.029,.871)],Matrix.Translation((fx+.015,fy+.202,0)),36)
    lathe('Grafito',[(.055,1.029),(.056,1.036),(.046,1.04),(.036,1.04)],g,48)
    lathe('GrifoAzul',[(.032,1.037),(.033,1.04),(.033,1.053),(.031,1.056)],g,48)

    lathe('Blanco', [(.152, 0), (.154, .012), (.13, .03), (.075, .05), (.05, .055)], Matrix.Translation((fx, fy, .98)), seg=32)
    out = [(.028, .99), (.03, 1.06), (.034, 1.075), (.07, 1.11), (.112, 1.145), (.134, 1.185)]
    z = 1.21
    while z < 1.45: out += [(.135, z), (.129, z + .02)]; z += .04
    out += [(.135, 1.47), (.131, 1.495), (.11, 1.51), (.06, 1.52), (.004, 1.522)]
    inn = [(max(r - .003, .002), z_ - (.003 if z_ > 1.5 else 0)) for r, z_ in reversed(out)]
    lathe_loop('PET', out + inn, Matrix.Translation((fx, fy, 0)),seg=64)
    wat = [(max(r - .0045, .002), z_) for r, z_ in out if z_ < 1.36]
    wat = [(.002, .995)] + [(r, max(z_, .995)) for r, z_ in wat] + [(wat[-1][0], 1.36), (.002, 1.36)]
    lathe('AguaReal', wat, Matrix.Translation((fx, fy, 0)), seg=64)
    COLL.append([fx + .02, fy, .76, .4, .42, 1.52])
# Nave: silla de oficina sola frente a un pilar, fuente de agua
office_chair(40.6, 31.3, .4); COLL.append([40.6, 31.3, .5, .6, .6, 1.0])
spots = wall_spots('nave', 'O')
if spots:
    fx, fy = spots[len(spots) // 2]; fx += .25
    water_cooler(fx, fy)
    PROPS.append(('fuente', fx, fy))
# Máquina expendedora encendida: indicio de vida en una sala de la matriz
cands = [r for r in rooms if r['kind'] == 'matriz' and r['cells'] and not r.get('dark') and 8 <= len(r['cells']) <= 16]
vm = cands[len(cands) // 3]
for side in 'NSEO':
    sp = wall_spots(vm, side)
    if sp:
        vx, vy = sp[0]; a = ROT[side]; break
VM = (vx, vy, a)
def vending(x,y,a):
    d=Vector((-math.sin(a),math.cos(a),0))
    c=Vector((x,y,0))+d*.42
    g=frame(c.x,c.y,0,a)
    part('Grafito',g,(0,0,.92),(.89,.68,1.82),.024)
    part('Maquina',g,(0,.32,.945),(.902,.079,1.805),.023)
    for u in (-.43,.43):part('Acero',g,(u,.367,.947),(.016,.022,1.751),.004)
    part('Grafito',g,(-.094,.36,1.131),(.612,.015,1.247),.007)
    for i in range(5):
        h=.55+i*.226
        part('Acero',g,(-.094,.404,h),(.594,.1,.028),.004)
        part('Panel',g,(-.094,.394,h+.19),(.581,.008,.008))
        for j in range(6):
            k=('Maquina','GrifoAzul','GrifoRojo','Marfil','Laton','GrifoAzul')[(i*3+j//2)%6]
            t=-.337+j*.097
            lathe(k,[(.029,0),(.033,.009),(.033,.117),(.029,.125)],g@frame(t,.406,h+.016),20)
            lathe('Acero',[(.029,0),(.031,.002),(.03,.004)],g@frame(t,.406,h+.14),20)
            part('Marfil',g,(t,.44,h+.086),(.023,.002,.012),.0008)
            part('Porcelana',g,(t,.456,h),(.043,.002,.014))
    part('Panel',g,(-.094,.391,1.69),(.586,.021,.081),.006)
    part('Vidrio',g,(-.094,.462,1.131),(.606,.004,1.248))
    for u in (-.401,.213):part('Acero',g,(u,.409,1.131),(.015,.125,1.26),.003)
    part('Grafito',g,(.317,.371,1.17),(.144,.046,.64),.015)
    part('Led',g,(.317,.396,1.405),(.094,.002,.026))
    for i in range(4):
        for j in range(3):part('Acero',g,(.28+j*.037,.396,1.31-i*.036),(.031,.013,.024),.004)
    face('Acero',g,(.317,.393,1.076),.041,.014)
    part('Grafito',g,(.317,.408,1.076),(.005,.003,.035))
    part('Grafito',g,(-.094,.369,.27),(.60,.043,.245),.02)
    part('Acero',g,(-.094,.39,.29),(.558,.012,.17),.005)
    for i in range(12):part('Grafito',g,(.305,.36,.175+.013*i),(.191,.004,.006))
    COLL.append([c.x,c.y,.92,.9,.9,1.85])
    return c+d*.46

VMF = vending(vx, vy, a)

# Televisor CRT encendido en la zona oscura
dk = [r for r in rooms if r.get('dark') and r['cells']]
tvr = max(dk, key=lambda r: len(r['cells']))
for side in 'NESO':
    sp = wall_spots(tvr, side)
    if sp: break
ta = ROT[side]; tdv = Vector((-math.sin(ta), math.cos(ta), 0))
tc = Vector((*sp[len(sp) // 2], 0)) + tdv * .45
tx, ty = tc.x, tc.y
# Televisor de tubo de 21 pulgadas, carcasa de ABS, máscara de vidrio y mueble de chapa.
M['Carcasa']=mat_plain('Carcasa',(.071,.064,.058),.32)
M['BiselTV']=mat_plain('BiselTV',(.145,.141,.129),.37,.28)
FLAT.update(('Carcasa','BiselTV'))
gcrt=frame(tx,ty,0,ta)
for a0 in (-1,1):
    for a1 in (-1,1):
        lathe('Grafito',[(.024,0),(.025,.013),(.037,.115)],gcrt@frame(.36*a0,.219*a1),20)
    part('Madera',gcrt,(a0*.392,0,.389),(.034,.49,.572),.005)
for z in (.115,.402,.686):part('Barniz',gcrt,(0,0,z),(.844,.535,.035),.006)
part('Madera',gcrt,(0,-.238,.392),(.778,.022,.546),.002)
for side in (-1,1):
    part('Roble',gcrt,(side*.187,.234,.265),(.368,.029,.254),.005)
    face('Laton',gcrt,(side*.047,.248,.273),.014,.016)
# magnetoscopio, pilotos y ranura
part('Carcasa',gcrt,(0,.07,.475),(.47,.31,.095),.008)
part('Grafito',gcrt,(0,.227,.478),(.446,.012,.074),.005)
part('Gris',gcrt,(.06,.234,.485),(.225,.004,.03),.001)
for i in range(6):part('Acero',gcrt,(-.196+i*.018,.235,.463),(.014,.004,.008),.001)
for x in (-.244,.244):part('Grafito',gcrt,(x,0,.719),(.062,.364,.036),.009)
part('Carcasa',gcrt,(0,-.099,.97),(.53,.307,.376),.065,8)
part('Carcasa',gcrt,(0,.104,.991),(.684,.246,.524),.035,8)
part('BiselTV',gcrt,(0,.198,.993),(.68,.114,.511),.024,7)
part('Grafito',gcrt,(.041,.253,1.015),(.529,.034,.419),.016,6)
def crt_mask(k,rings,glass=False):
    def mesh(b):
        last=None
        for scale,depth in rings:
            ring=[]
            for i in range(96):
                a=math.tau*i/96
                cx=math.cos(a);sy=math.sin(a)
                u=math.copysign(abs(cx)**.316,cx)*scale;v=math.copysign(abs(sy)**.316,sy)*scale
                ring.append(b.verts.new((.041+u*.247,depth-(u*u*.012+v*v*.008),1.015+v*.188)))
            if last:
                for j in range(len(ring)):
                    b.faces.new((ring[j-1],ring[j],last[j],last[j-1])).smooth=True
            last=ring
        if glass:
            center=b.verts.new((.041,.292,1.015))
            for j in range(len(last)):
                b.faces.new((last[j],last[j-1],center)).smooth=True
    add_mesh(k,mesh,gcrt)
crt_mask('Carcasa',[(1.073,.272),(1.05,.293),(1.026,.296),(1.007,.295),(.99,.288)])
crt_mask('Pantalla',[(1-i/23,.292) for i in range(23)],True)
for z in (1.078,1.166):
    knob('Grafito',gcrt,(-.27,.254,z),[(.038,0),(.038,.004),(.033,.008)],48)
    knob('Acero',gcrt,(-.27,.261,z),[(.026,0),(.03,.004),(.03,.019),(.027,.022)],48)
    face('Carcasa',gcrt,(-.27,.282,z),.024,.003)
    part('Marfil',gcrt,(-.27,.286,z+.016),(.002,.001,.012))
    for j in range(12):
        a=math.tau*j/12
        part('Marfil',gcrt,(-.27+.035*math.cos(a),.259,z+.035*math.sin(a)),(.002,.001,.002))
for j in range(27):part('Grafito',gcrt,(-.27,.255,.826+j*.0073),(.081,.005,.004),.001)
for j in range(6):part('Carcasa',gcrt,(-.155+j*.034,.261,.775),(.029,.016,.018),.003)
for sign in (-1,1):
    for j in range(11):part('Grafito',gcrt,(sign*.342,.041+j*.0095,1.037),(.003,.005,.222),.001)
face('Led',gcrt,(.249,.256,.777),.004,.003)
part('Laton',gcrt,(.141,.256,.777),(.09,.003,.012))
COLL.append([tx,ty,.633,.848 if abs(tdv.y)>.5 else .6,.6 if abs(tdv.y)>.5 else .848,1.266])

TV = (tx, ty, ta)

def room_center(r):
    return (sum(c[0] for c in r['cells']) / len(r['cells']) * C + 1, sum(c[1] for c in r['cells']) / len(r['cells']) * C + 1)

# Pasillo: señal de salida que no lleva a ninguna parte y reloj
px0, py0, px1, py1 = [v * C for v in ZONES['pasillo'][0]]
ex, ey = px1 + C - T / 2 - .01, py0 + 1
box('Salida', ex - .02, ey - .2, 2.0, ex, ey + .2, 2.16)
box('Negro', ex - .06, ey - .22, 1.98, ex - .02, ey + .22, 2.18)
clock=frame(41,py0+.10,1.95)
knob("Laton",clock,(0,0,0),[(.168,.003),(.172,.015),(.172,.045),(.169,.053),(.164,.055)],64)
for j in range(60):
    part("Grafito",clock@Matrix.Rotation(j*math.pi/30,4,'Y'),(0,.056,.138),(.006 if j%5==0 else .002,.002,.02 if j%5==0 else .008))
face('Laton',clock,(0,.059,0),.011,.004)
add_mesh('Reloj', lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=64, radius1=.16, radius2=.16, depth=.04),
         Matrix.Translation((20 * C + 1, py0 + T / 2 + .0355, 1.95)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
box('Negro', 20 * C + .995, py0 + T / 2 + .055, 1.95, 20 * C + 1.005, py0 + T / 2 + .06, 2.07)
box('Negro', 20 * C + 1, py0 + T / 2 + .055, 1.945, 20 * C + 1.09, py0 + T / 2 + .06, 1.955)

# Rejilla al final del azulejo: luz cian de algo que hay detrás
gx0, gy0, gx1, gy1 = [v * C for v in ZONES['rejilla'][0]]
gy = gy1 + C - T / 2 - .02
gx = (gx0 + gx1 + C) / 2
box('Cian', gx - .9, gy - .01, .25, gx + .9, gy + .005, 1.5)
for k in range(13):
    xx = gx - .9 + k * .15
    box('Metal', xx - .012, gy - .06, .25, xx + .012, gy - .03, 1.5)
box('Metal', gx - .95, gy - .07, .2, gx + .95, gy - .02, .25); box('Metal', gx - .95, gy - .07, 1.5, gx + .95, gy - .02, 1.55)
GRATE = (gx, gy)

# Enchufes y rejillas de ventilación en paredes
OUTLETS = []
for e, t in edges.items():
    if t != 'wall' or rng.random() > .12: continue
    o, i, j = e
    a, b = ends(e)
    for side, r in ((-1, a), (1, b)):
        if r < 0 or rooms[r]['wall'] == 'Azulejo' or rng.random() < .5: continue
        s = (j if o == 'v' else i) * C + rng.uniform(.5, 1.5)
        x = (i if o == 'v' else j) * C + side * (T / 2)
        OUTLETS.append((o, x, s, side, 'oscura' if rooms[r].get('dark') else rooms[r]['kind']))
        if not (o=='v' and i==36 or o=='h' and j==28):outlet(o,x,s,side)
# radio con piloto verde y vaso en el suelo: alguien estuvo aquí
rr = [r for r in rooms if r['kind'] == 'matriz' and r['cells'] and not r.get('dark')]
rad = rr[len(rr) * 2 // 3]; ci, cj = rad['cells'][0]
rx, ry = ci * C + .6, cj * C + .6
box('Negro', rx - .14, ry - .05, 0, rx + .14, ry + .05, .16)
box('Gris', rx - .12, ry - .051, .03, rx + .03, ry - .05, .13)
box('Led', rx + .07, ry - .052, .1, rx + .085, ry - .05, .115)
cyl('Plastico', rx + .35, ry + .1, 0, .1, .035, 12)
PROPS.append(('radio', rx, ry))

# Sala de sofás: espera sin nadie esperando; uno se hunde en el suelo
zx0, zy0, zx1, zy1 = [v * C for v in ZONES['sofas'][0]]; zx1 += C; zy1 += C
sofa(zx0 + 3.0, zy0 + 2.4, .15, k='Pana'); sofa(zx0 + 6.6, zy0 + 2.0, -.25, k='Terciopelo')
ph('Sofa_01', zx0 + 4.4, zy0 + 5.4, math.pi + .1, hmax=.9); ph('ArmChair_01', zx0 + 8.2, zy0 + 5.0, math.pi / 2 + .35, hmax=.9)
ph('sofa_02', zx0 + 6.9, zy0 + 6.9, 2.7, z=-.3, hmax=.6)
coffee_table(zx0 + 4.0, zy0 + 3.4, zx0 + 5.4, zy0 + 4.2)
floor_lamp(zx0 + .7, zy1 - .7); papers(zx0 + 5.2, zy0 + 4.2, 14, .9)
# Almacén: estanterías de madera, palés... y una farola de calle dentro
ax0_, ay0_, ax1_, ay1_ = [v * C for v in ZONES['almacen'][0]]; ax1_ += C; ay1_ += C
for yy in (ay0_ + 2.35, ay0_ + 5.3):
    for xx in (ax0_ + 2.5, ax0_ + 4.10, ax0_ + 7.5, ax0_ + 9.10): wood_shelf(xx, yy, 0)
for (px_, py_, n_) in ((ax1_ - 2.0, ay0_ + 1.6, 4), (ax1_ - 2.2, ay0_ + 3.1, 2), (ax1_ - 2.4, ay0_ + 4.6, 3), (ax0_ + 3.0, ay1_ - 1.6, 1)):
    a_ = rng.uniform(-.2, .2)
    for q in range(n_): pallet(px_, py_, a_ + rng.uniform(-.05, .05), q * .145)
    COLL.append([px_, py_, n_ * .07, 1.3, .9, n_ * .145])
street_lamp(ax0_ + 7.0, ay1_ - 2.2, math.pi * .8, 3.3)
papers(ax0_ + 6.0, ay1_ - 3.0, 18, 1.4)
# Rincón de casa: parqué, alfombra, sillón y una lámpara de pie encendida
cx0, cy0, cx1, cy1 = [v * C for v in ZONES['casa'][0]]; cx1 += C; cy1 += C
box('Alfombra', cx0 + 2.4, cy0 + 2.6, 0, cx0 + 5.6, cy0 + 5.4, .012)
ph('sofa_03', cx0 + 4.0, cy0 + 2.0, 0, s=.9, hmax=.9); ph('ArmChair_01', cx0 + 6.2, cy0 + 4.2, math.pi / 2 + .3, hmax=.9)
floor_lamp(cx0 + 6.6, cy0 + 2.0); floor_lamp(cx1 - .7, cy1 - .7, on=False)
coffee_table(cx0 + 3.3, cy0 + 3.6, cx0 + 4.7, cy0 + 4.4, .45)
# Dormitorio a oscuras con un maniquí en la esquina
dx0, dy0, dx1, dy1 = [v * C for v in ZONES['dormitorio'][0]]; dx1 += C; dy1 += C
bed(dx0 + 4.3, dy1 - 1.32, math.pi * 0)
mannequin(dx1 - .7, dy1 - .7, math.pi * 1.25)
mesita=frame(dx0+3.42,dy1-.63,0,math.pi)
for side in (-1,1):
    for front in (-1,1):
        lathe('Barniz',[(.014,0),(.016,.01),(.021,.116)],mesita@frame(.195*side,.233*front),24)
    part('Madera',mesita,(.221*side,0,.319),(.023,.55,.416),.003)
part('Madera',mesita,(0,-.262,.315),(.42,.019,.405),.002)
part('Barniz',mesita,(0,0,.534),(.50,.60,.032),.007,5)
for h in (.116,.348):
    part('Roble',mesita,(0,0,h),(.426,.55,.021),.003)
part('Madera',mesita,(0,.24,.438),(.411,.052,.149),.004)
part('Roble',mesita,(0,.274,.438),(.411,.018,.147),.004)
knob('Laton',mesita,(0,.282,.438),[(.017,0),(.017,.003),(.009,.005),(.007,.014),(.015,.021),(.016,.027),(.013,.031),(.005,.034)],32)
COLL.append([dx0+3.42,dy1-.63,.275,.50,.60,.55])
POINTS.append((dx0 + 4.0, dy0 + 4.0, 2.3, 24, (1, .85, .65)))   # algo de luz que entra
# La galería tiene un sofá que mira a la nave
sofa(40.0, 38.7, math.pi, z=GZ, k='TerciopeloOcre', seats=2)
papers(46, 37.6, 6, .5)

place_doors()
FRAMES=[]
# Estampado de lino con relieve, hilos y damasco desvaído y gres vidriado moteado
def acabados():
    n=1536;v,u=np.mgrid[0:n,0:n]/n
    noise=pnoise(n,230,112)-.5
    warp=np.sin(math.tau*u*324)*.034+np.cos(math.tau*v*448)*.021
    a=u*math.tau*4;b=v*math.tau*3
    band=np.exp(-((np.cos(a)+np.cos(b))/.091)**2)
    seed=np.exp(-((np.cos(a)-.94)**2+(np.cos(b)-.93)**2)*96)
    weave=noise*.17+warp+.074*(pnoise(n,14,611)-.5)
    fib=save('Lino',(.985+weave-.075*band-.115*seed)[...,None]*np.array([.718,.665,.474]))
    bump=save('LinoGrano',np.repeat((.52+weave*.93-.095*band-.16*seed)[...,None],3,2),False)
    M['Lino']=mat_tex('Lino',fib,bump,.94,.87,low_dirt=.29,bump_s=.19,variation=.092)
    f=np.minimum(np.abs((u*8+.5)%1-.5),np.abs((v*8+.5)%1-.5))
    bevel=np.clip((f-.012)*32,0,1);glaze=bevel*bevel*(3-2*bevel)
    t=np.random.default_rng(16).uniform(-.043,.035,(8,8))[(v*8).astype(int),(u*8).astype(int)]
    patina=.1*noise+.15*(pnoise(n,20,774)-.5)
    diff=save('Mosaico',np.array([.739,.729,.593])*(.45+.53*glaze+patina+t)[...,None])
    height=save('MosaicoJunta',np.repeat((.14+.7*glaze+.17*patina)[...,None],3,2),False)
    M['Mosaico']=mat_tex('Mosaico',diff,height,1.12,.285,bump_s=.36,variation=.08)
    FLAT.update(('Lino','Mosaico'))
acabados()

# Alas este y norte. Las zonas se trazan por tramos, en metros. Las uniones
# con el perímetro de la revisión anterior se resuelven desde una sola malla.
nucleo=len(rooms)
W,H=92,72
cell_room=[(cell_room[i]+[-1]*(H-28) if i<36 else [-1]*H) for i in range(W)]
def zona(k,x,y,X,Y,h=2.85,wall='Lino',floor='Moqueta',extra=()):
    cells=[]
    for a,b,c,d in ((x,y,X,Y),*extra):
        for i in range(a//2,c//2):
            for j in range(b//2,d//2):
                assert cell_room[i][j]==-1,(k,i,j)
                cells.append((i,j))
    rid[k]=new_room(cells,h,floor,wall,k)
    surfaces(rooms[-1])
# Nudo de entrada, dos trayectos cortos y una vuelta por el entresuelo.
zona('Vestibulo',72,0,92,12,2.95,'Papel',extra=((82,12,92,16),))
zona('Desvio',72,12,82,24,2.5,'Papel')
zona('Preambulo',82,16,92,30,3.1)
zona('Costura',72,24,82,44,2.65,'Rayas')
zona('Estrado',82,30,92,44,3.25)
zona('Porteria',72,44,92,56,2.85,'Papel')
# Área de consultas. La retícula de ventanillas pierde su función al repetirse.
zona('Oficina',92,0,104,10,2.75,'Rayas','Parquet')
zona('Expedientes',104,0,124,10,2.65,'Lino')
zona('Trasera',92,10,124,16,2.85,'Rayas')
zona('Arcada',92,16,124,26,3.25)
zona('Conducto',92,26,124,30,2.55,'Lino')
zona('Patio',92,30,130,56,6.1,'Rayas')
zona('Antesala',124,0,138,16,2.75,'Papel')
zona('Turnos',138,0,156,16,3.2)
zona('Ventanillas',124,16,156,26,3.25)
zona('GaleriaCiega',124,26,156,30,2.65,'Rayas')
zona('Papelera',130,30,144,42,2.85,'Papel',extra=((144,36,148,42),))
zona('Pliegue',144,30,156,36,2.55,'Rayas',extra=((148,36,156,42),))
zona('Registro',130,42,156,56,3.15,'Lino')
# Norte. Serie doméstica con tres grados de recuerdo y una espina transversal.
zona('Despacho',0,56,14,68,2.65,'Rayas','Parquet')
zona('Dintel',14,56,30,68,2.55,'Papel')
zona('Espera',30,56,46,68,2.9,'Papel')
zona('Lamparas',46,56,62,68,2.9,'Papel')
zona('Huellas',62,56,78,68,2.9,'Papel')
zona('Jardin',78,56,96,68,3.45,'Lino','Mosaico')
zona('Claustro',96,56,122,68,3.1)
zona('Bandas',122,56,140,68,2.75,'Rayas')
zona('Boveda',140,56,156,76,3.15,'Lino',extra=((132,68,140,76),))
zona('Retorno',0,68,20,84,3.15,'Lino',extra=((20,76,26,84),))
zona('Tendido',20,68,78,76,2.55,'Rayas')
zona('Lateral',26,76,56,84,2.6,'Papel')
zona('Remate',56,76,78,84,2.75,'Papel')
zona('ArchivoAlto',78,68,96,84,3.35)
zona('Patinillo',96,68,110,84,2.65,'Rayas',extra=((110,76,118,84),))
zona('Fondo',110,68,132,76,2.5,'Lino')
zona('Desfase',118,76,156,84,3,'Lino')
# Cuarta ala. Un centro de formación con acceso de servicio y salas de descanso.
zona('Descanso',156,0,174,14,2.95,'Rayas','Mosaico')
zona('Cocina',174,0,184,8,2.65,'Lino','Mosaico')
zona('Deposito',174,8,184,14,2.6,'Rayas','Mosaico')
zona('Recepcion',156,14,174,28,3.35,'Lino')
zona('Consigna',174,14,184,22,2.7,'Rayas')
zona('Secretaria',174,22,184,30,2.65,'Papel','Parquet')
zona('Conector',156,28,162,48,2.7,'Lino')
zona('Conferencias',162,28,174,42,3.15,'Rayas')
zona('Cabina',174,30,184,42,2.6,'Lino')
zona('Distribuidor',162,42,184,48,2.65,'Papel')
zona('Lectura',156,48,172,64,3.05,'Papel','Parquet')
zona('Hemeroteca',172,48,184,64,2.75,'Rayas')
zona('Socios',156,64,168,76,2.7,'Lino')
zona('CafeteriaVacia',168,64,184,76,2.85,'Rayas','Mosaico')
zona('SalidaFalsa',156,76,184,84,2.55,'Lino')
exec((HERE/'ala_norte.py').read_text(encoding='utf8'))
_zonas()
assert all(q>=0 for row in cell_room for q in row)
# Las posiciones son el inicio del vano en la pared (orientación, cota, desplazamiento).
nuevas={}
for o in 'vh':
    for i in range(W+(o=='v')):
        for j in range(H+(o=='h')):
            e=(o,i,j);a,b=ends(e)
            if a!=b and max(a,b)>=nucleo:nuevas[e]='wall'
def paso(o,d,*g):
    for entry in g:
        p,w,t=(*entry,'open') if len(entry)==2 else entry
        for s in range(p,p+w,2):
            key=(o,d//2,s//2) if o=='v' else (o,s//2,d//2)
            assert nuevas.get(key)=='wall' and min(ends(key))>=0,key
            nuevas[key]=t
def V(d,*g):paso('v',d,*g)
def Hh(d,*g):paso('h',d,*g)
V(72,(8,4),(30,4),(46,2))
Hh(56,(6,4),(18,4),(36,4),(56,4),(84,4),(106,4),(118,2,'arch'),(136,2,'door'),(148,4))
Hh(12,(74,4));V(82,(18,4),(26,2),(34,6))
Hh(16,(84,6),(94,2,'arch'),(102,2,'arch'),(110,2,'arch'),(118,2,'arch'),(128,4),(148,4))
Hh(24,(76,4));Hh(30,(84,4),(98,6),(112,4),(120,2,'arch'),(134,4),(150,4))
Hh(44,(74,4),(86,4));V(92,(4,2,'door'),(12,2),(18,6),(36,6),(32,2,'window'))
V(104,(6,2,'door'));Hh(10,(96,4),(108,2,'door'),(116,6))
V(124,(2,4),(12,2),(18,6),(26,2))
V(138,(4,2,'door'),(10,4));Hh(26,(94,2),(120,2),(126,2),(150,4))
V(130,(34,4),(50,4));Hh(42,(136,4),(150,4));V(148,(36,4))
V(14,(60,2,'door'));V(30,(62,4));V(46,(58,2,'arch'));V(62,(58,2,'arch'));V(78,(58,2,'arch'))
V(96,(60,4));V(122,(58,2),(64,2));V(140,(60,4))
Hh(68,(4,4),(22,4),(40,4),(52,2,'window'),(68,4),(84,6),(100,4),(116,4),(128,2,'door'))
V(20,(70,4));V(26,(78,4));V(56,(78,2,'door'));V(78,(72,2),(78,4));V(96,(72,2,'arch'));V(110,(70,4));V(118,(80,2,'door'));V(132,(70,4))
Hh(76,(30,4),(46,4),(70,4),(112,4),(124,4),(146,6))
V(156,(10,4),(18,6),(32,4),(50,4),(68,4),(78,4))
Hh(14,(158,4),(168,2,'arch'),(178,2,'door'))
V(174,(4,2,'door'),(10,2),(18,4),(24,2,'door'),(32,2,'window'),(38,2,'door'))
Hh(8,(178,2,'door'));Hh(22,(180,2,'door'))
Hh(28,(158,4),(170,2,'door'));Hh(30,(178,2,'door'))
V(162,(30,2,'door'),(38,2,'door'),(44,4))
Hh(42,(162,2,'door'),(178,4));Hh(48,(158,4),(166,4),(178,2,'arch'))
V(172,(50,4),(60,2,'door'));Hh(64,(160,4),(174,4));V(168,(68,2,'arch'))
Hh(76,(162,4),(178,4))
_pasos()
# Icono de arco reutilizado como nicho, paso o vano interior.
for xx in (96,100,104,108,112,116):
    nuevas['h',xx//2,13]='nicho'
for xx in (130,134,138,142,146):
    nuevas['h',xx//2,13]='taquilla'
for xx in (142,146,150,154):
    nuevas['h',xx//2,21]='ciega'
for xx in (100,104,108,112,116,120):
    nuevas['h',xx//2,34]='nicho' if xx!=116 else 'open'
# Jambas unidas y retornos de pared anclados al perímetro.
def tab(x,y,X,Y,h,k='Lino',skirt=True):
    SOLIDS.append((x,y,0,X,Y,h,k))
    COLL.append([(x+X)/2,(y+Y)/2,h/2,X-x,Y-y,h])
    if skirt:SKIRTS.append((x-.015,y-.015,0,X+.015,Y+.015,.10,'Zocalo'))
def remate(x,y,X,Y,z,h,k):
    SOLIDS.append((x,y,z,X,Y,h,k))
def carpinteria(f,w,z,h):
    part('Barniz',f,(0,0,z), (w+.12,.38,.064),.012,4)
    part('Laton',f,(0,-.191,z+.008),(w+.095,.005,.009),.002)
    for dx in (-w/2,w/2):
        part('Roble',f,(dx,0,z+h*.5),(.044,.226,h),.004)
def especial(e,kind):
    _,i,j=e;x=i*2+1;y=j*2
    hi=max(map(room_h,ends(e)))
    F=frame(x,y)
    if kind=='nicho':
        tab(x-1.10,y-.10,x-.81,y+.10,hi)
        tab(x+.81,y-.10,x+1.1,y+.10,hi)
        arch(F,.81,1.9,hi,'Lino')
        # La pared posterior lleva un aplacado continuo, sin puerta simulada.
        box('Mosaico',x-.812,y+.09,0,x+.812,y+.108,2.72,solid=True)
        box('Lino',x-.84,y+.108,0,x+.84,y+.115,hi)
        return
    z=.99 if kind=='taquilla' else 1.33
    tab(x-1.1,y-.10,x-.73,y+.10,hi)
    tab(x+.73,y-.10,x+1.1,y+.10,hi)
    tab(x-.73,y-.10,x+.73,y+.10,z)
    arch(F,.73,1.87 if kind=='taquilla' else 1.97,hi,'Lino')
    carpinteria(F,1.46,z,1.88-z)
    if kind=='taquilla':
        box('Vidrio',x-.71,y-.004,z+.225,x+.71,y+.004,1.85,solid=True)
        for h in (z+.225,1.85):part('Laton',F,(0,0,h),(1.43,.04,.019),.004)
        for a in (-.43,.43):part('Laton',F,(a,0,1.55),(.012,.024,.60),.002)
    else:
        box('Rayas',x-.751,y-.079,z,x+.751,y-.063,2.61,solid=True)
        box('Roble',x-.748,y+.09,z,x+.748,y+.109,2.71,solid=True)
        box('Rayas',x-.76,y+.109,z,x+.76,y+.116,hi)
for e in nuevas:edges[e]=nuevas[e]
for e,t in nuevas.items():
    if t in ('nicho','taquilla','ciega'):especial(e,t)
    else:edge_geom(e,t)

# Entrantes, salientes y vanos desplazados. Ningún tabique termina sin apoyo.
for a,b,c,d,h in [
    (78,0,78.38,6.35,2.95),(85.1,7.6,92,8.22,2.95),(72,16,76.8,16.45,2.5),
    (82,22,86,22.4,3.10),(88.8,25.9,92,26.35,3.10),
    (72,37,77.5,37.55,2.65),(78,45.9,78.55,51.25,2.85),(78,45.9,84,46.25,2.85),
    (98,3.8,104,4.14,2.75),(112,0,112.38,5.75,2.65),(118,5.8,124,6.18,2.65),
    (126.6,8,133,8.4,2.75),(132.6,8,133,16,2.75),
    (138,7.7,148,8.25,3.2),(148,3.3,148.38,8.25,3.2),
    (130,39,140,39.4,2.85),(152,36.5,156,37.1,2.55),
    (138,46,138.6,56,3.15),(138,46,146,46.34,3.15),
    (23,56,23.4,62.4,2.55),(0,74,10,74.55,3.15),(9.5,74,10,80,3.15),
    (40,76,40.5,80,2.6),(62,79,62.35,84,2.75),(89,73,96,73.75,3.35),
    (84,77.5,84.6,84,3.35),(96,78,104,78.4,2.65),(127,56,127.5,62,2.75),
    (140,66,149,66.8,3.15),(146,71,146.52,76,3.15),(132,76,132.45,80,3)]:
    tab(a,b,c,d,h)
# Apoyos rítmicos anclados al techo. Los tramos largos enmarcan zonas de sombra.
for x in [94,100,106,112,118,124]:
    tab(x-.21,24.95,x+.21,26,3.25)
for x in (28,36,44,52,60,68):
    tab(x-.23,68,x+.23,69.26,2.55)
    tab(x-.23,74.65,x+.23,76,2.55)
    remate(x-.24,69.25,x+.24,74.66,2.41,2.55,'Rayas')
for x in (82,88,94):
    for y in (58,66):
        tab(x-.32,y-.32,x+.32,y+.32,3.45)
        for z,r,h in ((.1,.36,.065),(3.25,.36,.15),(3.4,.42,.05)):
            part('Yeso',frame(x,y),(0,0,z+h*.5),(r*2,r*2,h),.009)
# Rodapié ancho, contramarco y tapiz sin cuadro. El negativo se repite al otro lado.
def pano(x,y,width,angle=0,z=.48,alto=1.69,mat='Yeso'):
    f=frame(x,y,z,angle)
    for k,w,th,dy in [(mat,width,.045,.02),('Vivo',width-.095,.009,.012)]:
        for i in (-1,1):
            part(k,f,(i*(w/2-th/2),dy,alto/2),(th,dy*2,alto-(width-w)),.003)
            part(k,f,(0,dy,(alto+i*(alto-(width-w)-th))/2),(w-2*th,dy*2,th),.003)
for x in (98,106,114,121):pano(x,16.102,3.32)
for x in (34,49.35,65.3):pano(x,67.898,4.7,math.pi,.67,1.51,'Barniz')
for x in (64,68,76):pano(x,75.899,3.15,math.pi,.41,1.69,'Yeso')
for i in range(3):pano(135.7+i*7,83.895,5.96,math.pi,.42+i*.18,1.88-i*.34)
# Estrado de lectura. Una sola altura de escalón, canto continuo.
box('Moqueta',82.108,41.31,0,85.81,43.89,.145,solid=True)
part('Barniz',frame(83.96,41.31,0,math.pi),(0,0,.074),(3.7,.036,.145),.005)
part('Laton',frame(83.96,41.31,0,math.pi),(0,.018,.128),(3.68,.006,.009),.002)
# Galería acristalada a doble altura, dos escaleras independientes de 2.4 m.
deck=2.94
remate(129.9,50,130.10,54,deck-.24,3.15,'Rayas')
remate(106,55.90,110,56.10,deck-.24,3.15,'Rayas')
box('Moqueta',92.10,50,deck-.24,129.90,55.90,deck,solid=True)
box('Techo',92.11,50,deck-.26,129.89,55.89,deck-.24)
part('Roble',frame(111,50),(0,-.013,deck-.127),(32.94,.04,.252),.006)
def barra(x,y,X,Y,z,Z):
    length=math.hypot(X-x,Y-y)
    for i in range(round(length/.145)+1):
        t=i/round(length/.145);h=z+t*(Z-z);px=x+t*(X-x);py=y+t*(Y-y)
        r=.023 if i%10==0 else .009
        part('Grafito',frame(px,py),(0,0,h+.495),(2*r,2*r,1.005),.003)
        if i%10==0:part('Laton',frame(px,py),(0,0,h+.935),(.054,.054,.03),.003)
    sweep('Barniz',HANDRAIL,(x,y,z+1.02),(X,Y,Z+1.02))
    sweep('Grafito',rounded_rect(.034,.031,.004,2),(x,y,z+.13),(X,Y,Z+.13),smooth=False)
barra(94.57,50.08,127.43,50.08,deck,deck)
COLL.append([111,50.08,deck+.54,32.96,.14,1.08])
for a,b,sg in [(92.10,94.55,1),(127.45,129.90,-1)]:
    x=b if sg==1 else a
    for i in range(20):
        y=44+i*.30;h=(i+1)*deck/20
        box('Lino',a,y,0,b,y+.3,h-.045)
        box('Moqueta',a,y-.014,h-.045,b,y+.30,h)
        part('Laton',frame((a+b)/2,y),(0,-.016,h-.013),(b-a,.011,.021),.003)
        COLL.append([(a+b)/2,y+.15,h/2,b-a,.30,h])
    # Zanca y pasamanos de subida
    prism_x('Roble',[(44,0),(50,0),(50,deck+.105),(44,.23)],x-.034,x+.034)
    barra(x,44.02,x,50.08,.14,deck)
    COLL.append([x,47,2,.105,6.16,4.02])
    sweep('Barniz',HANDRAIL,(a+.092*sg if sg==1 else b-.092,44,1.04),(a+.092*sg if sg==1 else b-.092,50,deck+1))
for x in (98,104,118,124):
    tab(x-.335,50.24,x+.335,50.94,6.10,'Rayas')
    part('Barniz',frame(x,50.59),(0,0,deck+.052),(.70,.74,.104),.006)
# Ventanas interiores altas. Mismo ritmo en ambos testeros, algunas cegadas.
for x in (96,101,106,111,116,121,126):
    f=frame(x,30.11,4.185)
    part('Grafito',f,(0,.012,0),(2.81,.02,1.37),.002)
    part('Vidrio',f,(0,.037,0),(2.78,.011,1.32),.004)
    for j in range(7):
        part('Marfil',f,((j-3)*.463,.051,0),(.025,.05,1.34),.003)
    for j in (-1,0,1):
        part('Marfil',f,(0,.052,j*.664),(2.85,.059,.034),.003)
    part('Roble',f,(0,.099,-.71),(3.02,.198,.064),.008)
# Encuentro doméstico, tres repeticiones cada vez menos completas
for i in range(3):
    left=30+16*i
    for x in (left+1.15,left+6.85):
        outlet('h',67.90,x,-1)
        if i<2:
            floor_lamp(x,66.78,True)
            COLL.append([x,66.78,.84,.35,.35,1.68])
    if i==0:
        sofa(left+4.0,66.58,math.pi,k='Pana')
        coffee_table(left+3.1,64.6,left+4.85,65.44)
    if i==1:
        for x in (left+8.8,left+11.1,left+13.4):
            floor_lamp(x,66.78,True)
            COLL.append([x,66.78,.84,.35,.35,1.68])
    if i==2:
        for x in (left+8.8,left+11.1,left+13.4):outlet('h',67.9,x,-1)
# Serie de nichos de registro, pasillos despejados delante de los cajones
for x in (106.6,110.2,116.6,120.4):
    wood_shelf(x,2.96,0)
for x in (82.,86.9,91.8):wood_shelf(x,81.5,math.pi)
for x in (143,148,153):
    for y in (1.3,4.45):
        if y>3 and x==148:continue
        office_chair(x,y,0)
        COLL.append([x,y,.5,.66,.65,1])
# Mesas abandonadas junto a la pared. Dirigir el paso por el lado libre.
for x,y in [(4,57.57),(11.62,57.57),(95.5,1.32),(100.45,1.32)]:
    desk=frame(x,y)
    part('Barniz',desk,(0,0,.749),(2.44,.92,.048),.011)
    part('Madera',desk,(0,-.34,.477),(2.2,.045,.468),.004)
    for i in (-1,1):
        part('Roble',desk,(i*1.09,0,.374),(.089,.765,.72),.007)
        part('Grafito',desk,(i*1.09,0,.016),(.081,.73,.032),.003)
    COLL.append([x,y,.383,2.44,.92,.766])
    office_chair(x+.21,y+.88,math.pi)
    COLL.append([x+.21,y+.88,.5,.66,.65,1])
    outlet('h',56.10 if x<12 else .10,x-.81,1)
# Huecos que salen a la galería. Marcos, vidrio y tapajuntas.
for x,y,a in ((92,33,math.pi/2),(53,68,0)):
    f=frame(x,y,0,a)
    for j in (-.5,0,.5):part('Roble',f,(j,0,1.52),(.028,.076,1.04),.003)
    for z in (1.52,2.027):part('Roble',f,(0,0,z),(1.97,.087,.031),.003)
    part('Barniz',f,(0,0,.995),(2.24,.39,.057),.006)
# Modelos propios del centro. Elementos que se repiten con otra función en el ala anterior.
def reloj(x,y,z,a=0):
    g=frame(x,y,z,a)
    knob('Grafito',g,(0,0,0),[(.248,0),(.256,.012),(.256,.046),(.252,.052),(.238,.056)],64)
    face('Marfil',g,(0,.055,0),.237,.005,64)
    for i in range(60):
        radial=g@Matrix.Rotation(math.tau*i/60,4,'Y')
        part('Grafito',radial,(0,.061,.208),(.011 if i%5==0 else .004,.002,.033 if i%5==0 else .013))
    for t,h,k in [(2.25,.134,'Grafito'),(8,.191,'Grafito'),(11,.21,'GrifoRojo')]:
        part(k,g@Matrix.Rotation(math.tau*t/12,4,'Y'),(0,.064+h*.06,h/2-.022),(.004 if t==11 else .014,.003,h+.034))
    face('Laton',g,(0,.08,0),.012,.006)
def cartelera(x,y,z,a=0):
    f=frame(x,y,z,a)
    part('Madera',f,(0,.023,0),(2.54,.046,1.15),.012)
    part('Carton',f,(0,.046,0),(2.443,.013,1.05),.004)
    for i in range(6):
        for j in range(2):
            if (i+j*3)%5==0:continue
            up=f@frame(-.983+i*.39,.054,.21-.433*j)@Matrix.Rotation(math.sin(i*2+j)*.06,4,'Y')
            part('Hoja' if i%3 else 'Ficha',up,(0,0,0),(.256,.002,.344))
            face('GrifoRojo' if i%2 else 'GrifoAzul',up,(0,.001,.153),.008,.005,12)
            for l in range(11):
                part('Grafito' if l==0 else 'Gris',up,(.014*math.cos(l),.0014,.106-.018*l),(.126+.05*math.sin(5*i+l),.00065,.004 if l else .012))
def taza(x,y,z=.76):
    f=frame(x,y,z)
    lathe('Porcelana',[(.031,0),(.033,.003),(.04,.081),(.04,.085),(.037,.086),(.035,.079),(.028,.009)],f,32)
    lathe('Madera',[(.033,.061),(.033,.063)],f,32)
    wire('Porcelana',f,[(.033+.029*math.sin(i*math.pi/12),0,.046+.025*math.cos(i*math.pi/12)) for i in range(13)],.005,8)
def libro(x,y,z,a=0,k='Fardo'):
    f=frame(x,y,z,a)
    part(k,f,(0,0,.017),(.255,.335,.034),.003)
    part('Hoja',f,(.006,0,.017),(.246,.328,.026),.002)
    part('Laton',f,(.015,.064,.0348),(.116,.05,.001))
    part('Grafito',f,(.014,.063,.0356),(.084,.005,.001))
def apoyo(x,y,z=0):
    f=frame(x,y,z)
    lathe('Grafito',[(.313,0),(.32,.008),(.319,.021),(.3,.028),(.105,.051),(.062,.064),(.057,.082)],f,40)
    lathe('Acero',[(.044,.074),(.044,.636),(.071,.662),(.179,.688),(.18,.708)],f,32)
def sillon(x,y,a):
    ph('ArmChair_01',x,y,a,s=.94,hmax=1)
def silla(x,y,a):
    ph('plastic_monobloc_chair_01',x,y,a,hmax=1)
def cafe(x,y,cuantos=2,restos=True):
    apoyo(x,y)
    lathe('Barniz',[(.53,.705),(.55,.713),(.554,.722),(.554,.75),(.549,.758),(.54,.76)],frame(x,y),56)
    lathe_loop('Laton',[(.554,.726),(.555,.727),(.555,.731),(.554,.732)],frame(x,y),48)
    COLL.append([x,y,.38,1.11,1.11,.76])
    for i,a in enumerate((0,math.pi,-math.pi/2,math.pi/2)[:cuantos]):
        silla(x+.895*math.sin(a),y-.895*math.cos(a),a+.087*math.sin(x+i))
    if restos:taza(x+.17,y+.194);libro(x-.09,y-.143,.76,.296)
def asiento(x,y,a):
    office_chair(x,y,a);COLL.append([x,y,.5,.69,.69,1.])
def lampara(x,y):
    floor_lamp(x,y);COLL.append([x,y,.84,.35,.35,1.68])
def fuente(x,y):
    water_cooler(x,y);PROPS.append(('fuente',x,y))
def mesa(x,y,w=3.0,d=.96):
    g=frame(x,y)
    part('Barniz',g,(0,0,.735),(w,d,.05),.015,5)
    part('Roble',g,(0,0,.675),(w-.095,d-.094,.078),.008)
    for i in (-1,1):
        for j in (-1,1):
            lathe('Roble',[(.027,0),(.032,.024),(.034,.12),(.05,.585),(.05,.66)],g@frame(i*(w/2-.128),j*(d/2-.097)),24)
    COLL.append([x,y,.38,w,d,.76])
def flexo(x,y):
    f=frame(x,y,.76)
    lathe('Laton',[(.106,0),(.106,.011),(.097,.024),(.04,.041),(.025,.051),(.01,.054),(.01,.396)],f,32)
    for d in (-1,1):wire('Laton',f,[(0,0,.25),(d*.167,0,.33),(d*.167,0,.395)],.005)
    part('Grafito',f,(0,0,.4),(.338,.16,.106),.049,7)
    part('Tulipa',f,(0,0,.354),(.305,.14,.026),.012)
    POINTS.append((x,y,1.051,8,(1,.79,.51)))
def mostrador(x,y,w=5):
    f=frame(x,y)
    part('Madera',f,(0,0,.535),(w,.735,1.07),.022)
    part('Barniz',f,(0,0,1.09),(w+.11,.849,.049),.015)
    part('Laton',f,(0,0,1.058),(w+.04,.761,.015),.004)
    part('Zocalo',f,(0,0,.071),(w+.06,.78,.142),.009)
    for i in range(int(w*10)-1):
        part('Roble',f,(-w/2+(i+1)*.1,-.38,.592),(.055,.032,.87),.009)
    part('Barniz',f,(0,.58,.735),(w-.16,.52,.049),.009)
    COLL.append([x,y+.2,.56,w+.11,1.26,1.12])
    libro(x+.43,y,1.115,-.143,'Fardo');taza(x+.81,y,1.115)
    # Timbre de sobremesa, tapa abombada y pulsador
    k=f@frame(-.45,-.12,1.115)
    lathe('Grafito',[(.063,0),(.064,.008),(.06,.018),(.055,.02)],k,40)
    lathe('Laton',[(.053,.022),(.051,.035),(.046,.048),(.036,.057),(.021,.062),(.006,.065),(.005,.078),(.014,.079),(.014,.086)],k,48)
def sala(x,y):
    sofa(x,y+1.62,math.pi,k='TerciopeloOcre')
    coffee_table(x-.84,y-.44,x+.84,y+.44)
    sillon(x-1.88,y-.12,-1.34);sillon(x+1.88,y-.12,1.37)
    libro(x+.27,y,.42,.142);taza(x-.34,y,.42)
    lampara(x-1.83,y+1.54)
# El mostrador da al cruce entre la cafetería, los despachos y el aula.
mostrador(165.45,23.69,5.6)
asiento(163.2,22.3,2.6)
reloj(168.7,27.893,1.12,math.pi)
cartelera(165.25,14.104,1.53)
fuente(156.4,16.56)
sala(171.47,16.25)
sofa(158.1,26.75,0,k='Pana',seats=2)
bank(178.9,17.3,1.84,True)
mesa(181.6,27.28,2.42);asiento(178.3,26.1,.7);flexo(182.25,27.39);flexo(181.9,27.1)
cartelera(181.5,29.89,1.62,math.pi)
# Cantina y paso de servicio
for x,y,n in ((159.38,3.35,1),(161.2,8.6,4),(162.7,7.0,0),(171.3,6.2,2)):
    cafe(x,y,n,x==159.38)
for x in (161.54,162.6):
    q=vending(x,.19,0)
    POINTS.append((q.x,q.y+.245,1.31,7,(1,.85,.67)))
cartelera(166.85,.102,1.55)
reloj(172,.11,2.04)
mostrador(166.23,11.86,3.45)
mesa(179,1.23,6,.83)
for i in range(17):taza(176.5+i*.29,1.26)
bank(180.7,10.9,1.65,True)
# Aula de proyección con pantalla enrollable y atril
f=frame(168,41.895)
part('Marfil',f,(0,-.077,1.73),(4.13,.036,2.12),.009)
part('Grafito',f,(0,-.046,1.73),(4.22,.04,2.22),.008)
part('Acero',f,(0,-.1,2.865),(4.42,.19,.15),.049,6)
part('Grafito',f,(0,-.098,.626),(4.29,.047,.058),.014)
for i in (-1,1):
    part('Madera',f,(i*3.47,-.152,2.28),(.44,.278,.697),.036)
    face('Grafito',f@frame(0,0,0,math.pi),(-i*3.47,.292,2.196),.159,.019)
    face('Negro',f@frame(0,0,0,math.pi),(-i*3.47,.293,2.514),.071,.015)
for j in range(3):
    for i in (-1,1):
        cx=168+i*2.39;cy=31.5+j*2.37
        if (j,i) in ((1,1),(2,-1)):continue
        cx+=(.35,-.6,.2)[j];mesa(cx,cy,3.18,.66)
        for k in (-1,0,1):
            if (j,i,k) in ((0,1,0),(1,-1,1),(2,1,-1),(2,1,0)):silla(cx+k*.962,cy-.732,.03*k+(math.pi if j==1 else 0))
        if i*j in (-1,2):libro(cx+.8,cy,.76,.079);taza(cx+.416,cy,.76)
mesa(171.62,39.6,1.6,.79);libro(171.61,39.59,.76,.071)
mesa(180.41,33.39,3.16,1.2);asiento(180.39,32.28,.059);flexo(179.36,33.46);libro(180.44,33.46,.76)
sala(180,38.67)
cartelera(168.87,42.102,1.49)
fuente(156.41,39.81)
# Lectura: islas iluminadas con recorridos perimetrales y archivo al otro lado.
for a,b in ((160.45,53.61),(166.9,59.4)):
    for _ in (0,):
        mesa(a,b,4.35,1.41)
        for i in (-1,1):
            flexo(a+i*1.12,b)
            silla(a+i*1.12,b+1.092,math.pi if i==1 else .2)
            libro(a+i*1.06,b-.414,.76,.066*i,'Ficha' if i>0 else 'Fardo')
            if i<0:taza(a+.64,b+.40)
for a,b in ((175,55.2),(181.64,58.67),(178.9,61.3)):bank(a,b,2.08)
reloj(164,48.105,2.18);sala(161.89,71.23)
for x,y,n in ((171,67.1,2),(180.65,67.1,1),(171,72.38,1),(180.65,72.38,0)):
    cafe(x,y,n,False)
for x in (169.4,170.46,171.52):
    q=vending(x,76.21,0);POINTS.append((q.x,q.y+.24,1.31,6,(1,.85,.67)))
cartelera(177.25,83.895,1.52,math.pi)
# Vuelta por el mapa 16. Rincones junto al tránsito, sin bloquear los trayectos largos.
sala(101.65,44.38);sala(120.54,44.38)
mostrador(111.04,43.56,6.52)
asiento(106.2,41.6,.4)
cartelera(108.55,30.104,1.47);reloj(116,30.104,2.17)
fuente(92.44,34.59)
for x in (98,106,114):
    sofa(x,16.896,0,k='Pana',seats=2)
lampara(99.61,16.89);lampara(115.53,16.89)
for x in (131,135,139,143,147):
    silla(x,24.88,0)
    if x in (131,139,147):libro(x+.28,25.976,1.022,0)
cartelera(141.12,16.107,1.56)
sala(135.31,17.09)
mesa(150,50.48,3.21,1.14);asiento(144.2,47.9,1.1);libro(149.66,50.43,.76,.26);flexo(150.83,50.55)
sala(115,61.59);sala(82.31,52.07)
for x in (38,54,65):
    sofa(x,75.041,math.pi,seats=2)
    if x!=65:lampara(x+1.54,75.03)
sala(13.71,70.37)
# Filas del fondo, un recuerdo del aula que ha perdido su pantalla.
for x,y,a in ((102,71,0),(102.8,71.1,0),(108.3,74.2,2.2)):silla(x,y,a)

_objetos()
print('Quinta ala amueblada')
envelope(SOLIDS)
envelope(SKIRTS)

# Iluminación por ejes. Detectar pilares y tabiques antes de alojar cada luminaria.
previas=len(LIGHTS)
def panel(x,y,h,rot=False,energy=40,on=True,square=False):
    w,d=(.5,1.0) if rot else (1.0,.5)
    if square:w=d=.5
    L=dict(x=x,y=y,z=h,state='on' if on else 'off',rot=rot,sq=square,cold=False,room='Ala',watts=energy)
    if any(abs(cx-x)<(sx+w)*.5+.08 and abs(cy-y)<(sy+d)*.5+.08 and cz+sz*.5>h-.13 and cz-sz*.5<h for cx,cy,cz,sx,sy,sz in COLL):return
    if any(abs(TL['x']-x)<1.8 and abs(TL['y']-y)<1.8 and abs(TL['z']-h)<.45 for TL in LIGHTS[previas:]):return
    LIGHTS.append(L)
    box('Marco',x-w/2-.022,y-d/2-.022,h-.04,x+w/2+.022,y+d/2+.022,h)
    box('Grafito',x-w/2-.005,y-d/2-.005,h-.045,x+w/2+.005,y+d/2+.005,h-.04)
    box('Difusor' if on else 'Apagado',x-w/2,y-d/2,h-.05,x+w/2,y+d/2,h-.045)
    if not square:
        for i in (-1,1):
            ux,uy=(0,.46*i) if rot else (.46*i,0)
            a,b=(.26,.005) if rot else (.005,.26)
            box('Marco',x+ux-a,y+uy-b,h-.052,x+ux+a,y+uy+b,h-.049)
for r in rooms[nucleo:]:
    cells=set(r['cells']);k=r['kind'];h=r['h']
    if k in NORTE:luces_norte(r,h);continue
    if k=='Patio':
        for x in range(95,130,5):
            for y in (33,38,43,48,53):
                panel(x,y+.25,6.1,False,108 if y<50 else 64,(x,y) not in [(100,38),(120,43),(125,38),(110,53)])
        for x in range(95,130,5):panel(x,53.25,deck-.26,False,26,x not in (100,125))
        continue
    if k in ('Espera','Lamparas','Huellas'):
        x=min(p[0] for p in cells)*2
        for a,b in [(4,3),(10,3),(12,8)]:panel(x+a,56.25+b,h,False,32,not(k=='Lamparas' and a==12))
        if k=='Huellas':panel(x+2,64.25,h,False,13,True,True)
        continue
    minx=min(p[0] for p in cells)*2;miny=min(p[1] for p in cells)*2
    X=max(p[0] for p in cells)*2+2;Y=max(p[1] for p in cells)*2+2
    dx=X-minx;dy=Y-miny
    nx=max(1,round(dx/5));ny=max(1,round(dy/5))
    if k=='Tendido':ny=1;nx=13
    for i in range(nx):
        for j in range(ny):
            x=minx+round(2*(i+.5)*dx/nx)/2
            y=miny+round(2*(j+.5)*dy/ny)/2
            if (int(x//2),int(y//2)) not in cells:continue
            rot=dy>dx
            if rot:x+=.25
            else:y+=.25
            on=(i+3*j+minx+miny)%8!=2 or nx*ny<=3
            if k in ('Arcada','Ventanillas','Jardin','Preambulo','Vestibulo'):on=True
            if k in ('Conducto','Despacho','Patinillo') and i==0:on=False
            pw=44 if h<3 else 61
            if h>5:pw=120
            if k=='Aparcamiento':pw=36
            if k in ('Oficina','Turnos','Estrado','Lateral'):pw*=.74
            if k=='Jardin':pw=53
            if k in ('Lectura','Conferencias','Socios'):pw*=.55
            if k=='CafeteriaVacia':pw*=.44
            if k=='Tendido':pw=40 if i<9 else 22
            panel(x,y,h,rot,pw,on,k in ('Registro','Patinillo','Pliegue'))
print('Ampliación:',len(rooms)-nucleo,'salas,',len(LIGHTS)-previas,'luminarias')

FRAMES=[(f,True) for f,p in FRAMES]
place_doors()
objs = finish()
for k in ('Difusor', 'DifusorFrio', 'Panel', 'Cian', 'Salida', 'Pantalla', 'Led'):
    for o in objs.get(k, []): o.visible_diffuse = False; o.visible_shadow = False

# ----------------------------------------------------------- iluminación real
def area(x, y, z, w, d, power, col, rot=None, name='Luz'):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = w; ld.size_y = d
    ld.energy = power; ld.color = col; ld.spread = math.radians(140)
    o = bpy.data.objects.new(name, ld); o.location = (x, y, z)
    if rot: o.rotation_euler = rot
    S.collection.objects.link(o); return o
for L in LIGHTS:
    if L['state'] == 'off': continue
    w, d = (1.2, .6) if not L['rot'] else (.6, 1.2)
    if L.get('sq'): w = d = .6
    pw = (33 if L['z']<3 else 74) * (.79+.21*math.cos(.36*L['x']-.58*L['y']))
    if 'watts' in L:
        pw=L['watts'];w,d=((.5,1) if L['rot'] else (1,.5)) if not L['sq'] else (.5,.5)
    if L['room']=='inicio':pw*=1.24
    col = (.86, .95, 1.0) if L['cold'] else (1.0, .933, .79)
    if L['cold']: pw *= .7
    if L['state'] == 'flicker': pw *= .45
    area(L['x'], L['y'], L['z'] - .07, w, d, pw, col)
# máquina, televisor y rejilla iluminan su entorno
vx, vy, va = VM; f = VMF
area(f.x + math.sin(va) * -.05, f.y + math.cos(va) * .05, 1.15, .6, 1.2, 18, (1, .92, .8), rot=(math.pi / 2, 0, va))
tvp = Vector((TV[0],TV[1],1.015))+tdv*.32
area(tvp.x, tvp.y, 1.015, .45, .34, 13, (.7, .8, 1), rot=(math.pi / 2, 0, TV[2]))
area(tx+tdv.x*.84,ty+tdv.y*.84,1.98,.61,.43,6,(.75,.84,.96))
for (x, y, z, pw, col) in POINTS:
    ld = bpy.data.lights.new('Punto', 'POINT'); ld.energy = pw; ld.color = col; ld.shadow_soft_size = .1
    o = bpy.data.objects.new('Punto', ld); o.location = (x, y, z); S.collection.objects.link(o)
for (x, y) in ((34, 38), (46, 38)):
    area(x, y, GZ - .22, .6, .6, 22, (1, .97, .72))
    box_ = None
area(GRATE[0], GRATE[1] - .1, .9, 1.8, 1.2, 12, (.3, .85, 1), rot=(-math.pi / 2, 0, 0))

world = bpy.data.worlds.new('W'); S.world = world; world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND').inputs['Color'].default_value = (0, 0, 0, 1)

# ------------------------------------------------------------------- render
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
cy.samples = 32 if QUICK else 96
cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02
cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except TypeError: pass
cy.max_bounces = 8; cy.diffuse_bounces = 5; cy.glossy_bounces = 3; cy.transmission_bounces = 6
cy.sample_clamp_indirect = 8
S.render.resolution_x, S.render.resolution_y = (960, 540) if QUICK else (1600, 900)
S.view_settings.view_transform = 'AgX'
try: S.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
S.view_settings.exposure = -.2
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
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 9
cam = bpy.data.objects.new('Ojo', cam_d); S.collection.objects.link(cam); S.camera = cam
EYE = 1.61
def look_at(p, t):
    d = Vector(t) - Vector(p)
    cam.location = p; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

zc = lambda k: [v * C for v in ZONES[k][0]]
ix0, iy0, ix1, iy1 = zc('inicio'); nx0, ny0, nx1, ny1 = zc('nave')
VIEWS = {
    'Inicio':   ((ix0 + 1.2, iy0 + 1.0, EYE), (ix1 + 2, iy1 + 6, 1.4)),
    'Nave':     ((nx0 + 1.5, ny0 + 1.5, EYE), (nx1 + 1, ny1 + 1, 1.8)),
    'Pilares':  ((nx1 + .8, ny1 + .6, EYE), (nx0 + 6, ny0 + 4, 1.2)),
    'Silla':    ((40.6 + 2.6, 31.3 - 2.2, EYE), (40.6, 31.3, .55)),
    'Pasillo':  ((px0 + .6, py0 + 1, EYE), (px1 + 2, py0 + 1, 1.5)),
    'Sillas':   ((sx0 + .5, sy0 + .5, EYE + .1), (sx1 + 1.5, sy1 + 1.5, .2)),
    'Ventana':  ((ax1 + C + 3.6, ay0 + 6.0, EYE), (ax1 + C, ay0 + 5.6, 1.4)),
    'Archivo':  ((ax0 + .8, ay0 + .6, EYE), (ax1 + 2, ay1 + 1.5, 1.2)),
    'Azulejo':  ((zc('azulejo')[0] + .7, zc('azulejo')[1] + 1, EYE), (zc('azulejo')[2] + 1.5, zc('azulejo')[3] + 1.5, 1.3)),
    'Rejilla':  ((GRATE[0] - 1.2, zc('rejilla')[1] + .6, EYE), (GRATE[0], GRATE[1], .9)),
    'Maquina':  (tuple(Vector((VMF.x, VMF.y, EYE)) + Vector((-math.sin(VM[2]), math.cos(VM[2]), 0)) * 2.4 - Vector((math.cos(VM[2]), math.sin(VM[2]), 0)) * .5), (VMF.x, VMF.y, 1.1)),
    'Oscuro':   ((*room_center(tvr), EYE), (TV[0], TV[1], .9)),
    'Detalle':  None,
    'Galeria':  ((43.0, 39.3, GZ + EYE), (40.6, 31.3, .4)),
    'Escalera': ((33.0, 28.5, EYE), (28.8, 36.2, 3.0)),
    'Sofas':    ((zx0 + .8, zy0 + .8, EYE), (zx0 + 6.5, zy0 + 5.5, .5)),
    'Almacen':  ((ax1_ - .8, ay0_ + .8, EYE), (ax0_ + 5.5, ay1_ - 2.5, 1.4)),
    'Casa':     ((cx1 - .8, cy1 - .8, EYE), (cx0 + 4, cy0 + 2.6, .6)),
    'Dormitorio': ((dx0 + .9, dy0 + .9, EYE), (dx1 - .7, dy1 - .7, 1.3)),
}
ARCH = [e for e, t in edges.items() if t == 'arch' and not any(rooms[q].get('dark') for q in ends(e) if q >= 0)]
ae = ARCH[len(ARCH) // 2]; o_, i_, j_ = ae
if o_ == 'v': VIEWS['Arco'] = ((i_ * C - 3.5, j_ * C + 1.3, EYE), (i_ * C + 2, j_ * C + 1, 1.6))
else: VIEWS['Arco'] = ((i_ * C + 1.3, j_ * C - 3.5, EYE), (i_ * C + 1, j_ * C + 2, 1.6))

# detalle: enchufe y zócalo en la moqueta, buscado en la nave
ok = [q for q in OUTLETS if q[4] == 'inicio'] or [q for q in OUTLETS if q[4] == 'matriz']
o_, x_, s_, side_, k_ = ok[0]
if o_ == 'v': P = Vector((x_, s_, .33)); N = Vector((side_, 0, 0)); Tg = Vector((0, 1, 0))
else: P = Vector((s_, x_, .33)); N = Vector((0, side_, 0)); Tg = Vector((1, 0, 0))
VIEWS['Detalle'] = (tuple(P + N * .75 + Tg * .35 + Vector((0, 0, .3))), tuple(P - Vector((0, 0, .08))))

VIEWS['Fuente']=((fx + 1.25, fy - .55, 1.45), (fx, fy, 1.0))
VIEWS['Grifos']=((fx+.59,fy-.13,.84),(fx+.1,fy,.77))
VIEWS['Maniqui']=((dx1-2.03,dy1-2.32,1.46),(dx1-.7,dy1-.7,.98))
VIEWS['Detalle']=(tuple(P+N*.245+Tg*.074+Vector((0,0,.044))),tuple(P))
for ii,(ff,h,r) in enumerate(ARCHES[:5]):
    VIEWS['Curva'+str(ii)]=(tuple(ff@Vector((.35,-2.36,1.54))),tuple(ff@Vector((0,.1,1.48))))
for ii,(xx,yy,zz,ang) in enumerate(LEAVES[:5]):
    ff=frame(xx,yy,0,math.radians(ang))
    VIEWS['Pomo'+str(ii)]=(tuple(ff@Vector((.688,.37,1.05))),tuple(ff@Vector((.548,0,.939))))
VIEWS['Tele']=(tuple(gcrt@Vector((-.38,1.47,1.23))),tuple(gcrt@Vector((0,.1,.79))))
VIEWS['Tubo']=(tuple(gcrt@Vector((-.264,.855,1.12))),tuple(gcrt@Vector((0,.214,.99))))
VIEWS['Archivo'] = ((13.,24.76,1.58),(12.3,30.,1.15))
VIEWS['Doble'] = ((5.64,35.04,1.42),(3.8,37.28,.997))
VIEWS['Estantes'] = ((6.1,37.94,1.48),(7.7,36.57,1.02))
for ii,(xx,yy,zz,ang) in enumerate(LEAVES[:8]):
    ff=frame(xx,yy,0,math.radians(ang))
    VIEWS['Paso'+str(ii)]=(tuple(ff@Vector((.12,1.65,1.46))),tuple(ff@Vector((0,.0,1.137))))
VIEWS.update({'Cruce':((20.57,13.18,1.61),(24.57,15.2,1.05)),
              'Pasos':((16.7,13.18,1.61),(21.5,14.53,1.23)),
              'PasilloEste':((20.03,13,1.61),(29,13,1.37)),
              'Cama':((dx0+1.3,dy1-2.7,1.5),(dx0+4.3,dy1-1.32,.45))})
VIEWS.update({
    'Umbral':((86,17.1,1.61),(99,22,1.39)),
    'Galeria':((92.8,19.1,1.61),(107,23.45,1.36)),
    'Arcos':((110,21,1.56),(106.4,26,1.36)),
    'Fibra':((102.6,23.55,1.48),(100.74,25.89,1.34)),
    'Mostrador':((126.1,21.45,1.61),(137.2,26.8,1.5)),
    'Rastro':((149,44.3,1.57),(145.45,42,1.48)),
    'Atrio':((96.6,37.9,1.61),(112,49.5,2.1)),
    'Balcon':((94.3,51.58,4.55),(111,40.5,2.19)),
    'Peldaños':((96,41.8,1.61),(93.6,47.6,1.83)),
    'Anden':((99,53,1.61),(125,50,1.51)),
    'Linea':((24.4,70.8,1.61),(55,72.4,1.4)),
    'Espera':((39.4,61.5,1.61),(34.55,66.94,1.28)),
    'Eco':((55.4,61.5,1.61),(50.55,66.94,1.28)),
    'Ausencia':((71.4,61.5,1.61),(66.55,66.94,1.28)),
    'Baldosas':((79.1,59,1.61),(91,63.4,1.33)),
    'Crujia':((121.3,58.4,1.61),(110,65,1.45)),
    'Retorno':((78,26.3,1.61),(79.8,37.3,1.425)),
    'Esquina':((154.6,81.89,1.61),(136,81,1.37))
})
VIEWS.update({
    'Recepcion':((159.2,19.1,1.61),(165.45,23.69,1.38)),
    'Timbre':((164.51,22.58,1.37),(165.27,23.71,1.15)),
    'Cantina':((157.51,10.36,1.61),(165,4.73,1.15)),
    'Cafe':((161.11,4.6,1.37),(159.38,3.35,.8)),
    'Aula':((168,29.27,1.61),(168,41.55,1.33)),
    'Lectura':((157.58,50.35,1.61),(165.27,56.28,1.06)),
    'Flexo':((166.22,57.14,1.38),(166.68,58.74,.99)),
    'Hemeroteca':((173.34,52.13,1.61),(180.45,57.34,1.31)),
    'Socios':((158.38,68.18,1.61),(161.96,71.57,.98)),
    'Reflejo':((169.68,65.35,1.61),(177.19,72.27,1.21)),
    'Tazas':((168.43,79.8,1.61),(170.41,76.37,1.22)),
    'Vestibulo':((114.47,38.52,1.61),(108.44,44.17,1.23))
})
def vista_sala(n):
    """Desde una esquina despejada hacia el lado más largo de la sala."""
    r=rooms[NORTE[n]];cs=set(r['cells']);best=None
    for i,j in cs:
        x,y=i*C+1,j*C+1
        if any(abs(q[0]-x)<q[3]/2+.35 and abs(q[1]-y)<q[4]/2+.35 and q[2]+q[5]/2>.3 for q in COLL):continue
        for u,v in cs:
            d=math.hypot(u-i,v-j)
            if d<=(best[0] if best else 0):continue
            if all(sala_en(x+(u-i)*C*t/12,y+(v-j)*C*t/12)==NORTE[n] for t in range(13)):best=(d,(x,y,1.61),(u*C+1,v*C+1,1.2))
    return best and best[1:]
for n in NORTE:
    v=vista_sala(n)
    if v:VIEWS[n]=v
VIEWS.update({'Llano2':((44,122,1.61),(42,108,1.2)),'Umbrales':((142.5,103.5,1.61),(151,97,1.2)),
              'PozoAlto':((98.9,110.9,1.5),(96.2,115,3.6))})
look_at(*VIEWS['Recepcion'])
layout = dict(cell=C, size=[W * C, H * C], spawn=[159.2,19.1,0],
              rooms=[dict(kind=r['kind'], h=r['h'], floor=r['floor'], wall=r['wall'], dark=r.get('dark', False),
                          cells=r['cells']) for r in rooms if r['cells']],
              lights=LIGHTS, colliders=COLL, views={k: v for k, v in VIEWS.items()})
(HERE / 'layout.json').write_text(json.dumps(layout, default=list))
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'Backrooms.blend'))

# ------------------------------------------------------------ exportar a Unity
UNITY = HERE / 'Intercambio'
def export_unity():
    UT = UNITY / 'Texturas'; UT.mkdir(parents=True, exist_ok=True)
    done = {}
    def px(im):
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
        return a.reshape(im.size[1], im.size[0], 4)
    def write_png(name, arr):
        h_, w_ = arr.shape[:2]; im = bpy.data.images.new(name, w_, h_, alpha=True, float_buffer=False)
        im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.ascontiguousarray(arr, np.float32).ravel())
        im.filepath_raw = str(UT / name); im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
        return name
    def copy(im):
        """Copia la imagen a Assets; las EXR se pasan a PNG de 8 bits."""
        if im.name in done: return done[im.name]
        src = Path(bpy.path.abspath(im.filepath)) if im.filepath else None
        if src and src.exists() and src.suffix.lower() in ('.png', '.jpg', '.jpeg'):
            dst = UT / src.name
            if not dst.exists() or dst.read_bytes()!=src.read_bytes(): dst.write_bytes(src.read_bytes())
            done[im.name] = src.name
        else:
            a = px(im); a[..., 3] = 1; done[im.name] = write_png(Path(im.name).stem + '.png', np.clip(a, 0, 1))
        return done[im.name]
    def upstream(sock):
        """Primera imagen conectada aguas arriba de una entrada."""
        if not sock.is_linked: return None
        stack = [sock.links[0].from_node]; seen = set()
        while stack:
            n = stack.pop()
            if n in seen: continue
            seen.add(n)
            if n.type == 'TEX_IMAGE' and n.image: return n
            for i in n.inputs:
                if i.is_linked and i.type != 'VECTOR': stack.append(i.links[0].from_node)
        return None
    mats = {}
    used = {ms.material for o in S.objects if o.type == 'MESH' for ms in o.material_slots if ms.material}
    for m in used:
        p = principled(m.node_tree); rec = dict(name=m.name)
        bc = p.inputs['Base Color']; rec['color'] = list(bc.default_value)[:3]
        rec['rough'] = p.inputs['Roughness'].default_value; rec['metal'] = p.inputs['Metallic'].default_value
        rec['tile'] = 1 / m.get('tile', 1.0)
        bi = upstream(bc)
        if bi: rec['base'] = copy(bi.image); rec['color'] = [1, 1, 1]
        ri = upstream(p.inputs['Roughness']); mi = upstream(p.inputs['Metallic'])
        if ri or mi:
            r = px(ri.image)[..., 0] * m.get('rough_mul', 1.0) if ri else np.full((8, 8), rec['rough'], np.float32)
            mt = px(mi.image)[..., 0] if mi else np.full(r.shape, rec['metal'], np.float32)
            if mt.shape != r.shape: mt = np.full(r.shape, float(mt.mean()), np.float32)
            out = np.zeros(r.shape + (4,), np.float32); out[..., 0] = mt; out[..., 3] = 1 - np.clip(r, 0, 1)
            rec['ms'] = write_png(m.name + '_MS.png', out)
        nsock = p.inputs['Normal']
        if nsock.is_linked:
            nn = nsock.links[0].from_node
            img = upstream(nn.inputs['Color']) if nn.type == 'NORMAL_MAP' else (upstream(nn.inputs['Height']) if nn.type == 'BUMP' else None)
            if img: rec['normal' if nn.type == 'NORMAL_MAP' else 'height'] = copy(img.image)
            if nn.type == 'BUMP': rec['bump'] = nn.inputs['Strength'].default_value
        if 'pbr' in m:
            fd = PHD / 'Texturas' / f"{m['pbr']}_diff.jpg"; (UT / fd.name).write_bytes(fd.read_bytes()); rec['base'] = fd.name
            f = PHD / 'Texturas' / f"{m['pbr']}_ao.jpg"
            if f.exists():
                (UT / f.name).write_bytes(f.read_bytes()); rec['ao'] = f.name
        if m.name=='Moqueta':rec['base']=copy(bpy.data.images['Bucle'])
        es = p.inputs['Emission Strength'].default_value
        if es > 0 and not p.inputs['Emission Strength'].is_linked or m.name in ('Difusor', 'DifusorFrio'):
            rec['emission'] = [c * (es if es else 4.3) for c in list(p.inputs['Emission Color'].default_value)[:3]]
            if max(rec['emission']) < .01: del rec['emission']
        if p.inputs['Transmission Weight'].default_value > .5: rec['transparent'] = .18 if m.name != 'AguaReal' else .3
        if m.name=='Pantalla':rec['emission']=[1.32,1.52,1.73]
        ai = upstream(p.inputs['Alpha'])
        if ai: rec['cutout'] = copy(ai.image)
        mats[m.name] = rec
    # geometría: un único FBX con todo el nivel y sus muebles
    for o in S.objects: o.select_set(o.type == 'MESH' and not o.hide_render)
    bpy.ops.export_scene.fbx(filepath=str(UNITY / 'Backrooms19.fbx'), use_selection=True, object_types={'MESH'},
                             use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False, path_mode='STRIP',
                             axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                             add_leaf_bones=False, use_custom_props=False, colors_type='NONE')
    lights = []
    for o in S.objects:
        if o.type != 'LIGHT': continue
        ld = o.data; R = o.matrix_world.to_3x3().normalized()
        lights.append(dict(type=ld.type, pos=list(o.matrix_world.translation), dir=list(R @ Vector((0, 0, -1))), up=list(R @ Vector((0, 1, 0))),
                           size=[getattr(ld, 'size', .1), getattr(ld, 'size_y', getattr(ld, 'size', .1))], energy=ld.energy, color=list(ld.color)))
    nivel = dict(leaves=LEAVES,spawn=[159.2,19.1,0], lights=lights, colliders=COLL, materials=list(mats.values()),
                 props=[list(p_) for p_ in PROPS] + [['maquina', VMF.x, VMF.y], ['tele', TV[0], TV[1]], ['rejilla', GRATE[0], GRATE[1]]], ceiling=LIGHTS, rooms=[dict(kind=r['kind'], h=r['h'], floor=r['floor'], dark=r.get('dark', False), cells=r['cells']) for r in rooms if r['cells']])
    (UNITY / 'Nivel19.json').write_text(json.dumps(nivel, default=list))
    (UNITY / 'Audio').mkdir(exist_ok=True)
    for w in (HERE / 'Audio').glob('*.wav'): (UNITY / 'Audio' / w.name).write_bytes(w.read_bytes())
    print('Exportado a Unity:', len(mats), 'materiales,', len(lights), 'luces,', len(COLL), 'colisiones')


# planta cenital (sin techos) para revisión
def planta():
    for k in ('Techo', 'Marco', 'Difusor', 'DifusorFrio', 'Apagado', 'Mancha', 'Negro'):
        for o in objs.get(k, []): o.hide_render = True
    cam_d.type = 'ORTHO'; cam_d.ortho_scale = W * C * 1.02; cam_d.sensor_fit = 'HORIZONTAL'
    cam.location = (W * C / 2, H * C / 2, 40); cam.rotation_euler = (0, 0, 0)
    sun = bpy.data.lights.new('Sol', 'SUN'); sun.energy = 2.5; so = bpy.data.objects.new('Sol', sun)
    so.rotation_euler = (math.radians(30), math.radians(15), 0); S.collection.objects.link(so)
    S.render.resolution_x, S.render.resolution_y = 1600, round(1600 * H / W)
    S.render.filepath = str(OUT / 'Planta.png'); bpy.ops.render.render(write_still=True)

VIEWS.update({
    'Fuente':     ((fx + 1.25, fy - .55, 1.45), (fx, fy, 1.0)),
    'Peldanos':   ((31.6, 31.9, 1.35), (29.3, 34.2, 1.1)),
    'Barandilla': ((36.5, 37.3, GZ + 1.45), (32.5, 36.05, GZ + .6)),
    'SofaPana':   ((zx0 + 2.7, zy0 + 4.3, 1.15), (zx0 + 3.0, zy0 + 2.4, .5)),
    'SofaVelvet': ((zx0 + 6.0, zy0 + 3.9, 1.2), (zx0 + 6.6, zy0 + 2.0, .5)),
    'Hundido':    ((zx0 + 5.0, zy0 + 4.6, 1.3), (zx0 + 6.9, zy0 + 6.9, .2)),
})
want = [a for a in ARGS if a in VIEWS or a == 'Planta']
for k in want:
    if k == 'Planta': continue
    look_at(*VIEWS[k]); cam_d.dof.focus_distance = (Vector(VIEWS[k][1]) - Vector(VIEWS[k][0])).length
    S.render.filepath = str(OUT / (k + '.png'))
    bpy.ops.render.render(write_still=True); print('Vista', k)
if 'Planta' in want: planta()
if 'unity' in ARGS: export_unity()
