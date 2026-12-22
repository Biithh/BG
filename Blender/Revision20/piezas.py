# Cartógrafo · Revisión 20 · Texturas, materiales y muebles (biblioteca, sin mapa). Blender 4.4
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
    base = np.array([.700, .655, .365])
    c = base * (0.9 + .1 * fib[..., None]) - line[..., None] * np.array([.035, .033, .022])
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
    c = np.array([.70, .665, .47]) * (0.88 + .12 * tex[..., None]) * (1 - groove[..., None] * .55) * (1 - pits[..., None] * .25)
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
    c = np.array([.66, .60, .44]) * (0.92 + .08 * fib[..., None]) - st[..., None] * np.array([.07, .07, .05])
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
SITIO=[0,0]   # desplazamiento del sitio que se está amueblando
def bm_for(k, x=0.0, y=0.0):
    key = (k, 2000+int((x+SITIO[0]) // CH), int((y+SITIO[1]) // CH))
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
                if k in ('Papel','Rayas','Lunares','Azulejo','Zocalo','Lino','Mosaico','Revoco','Rodapie','Yeso') and ax!=2: uv=(co.x+co.y,co.z)
                if k=='Columna':
                    x,y,_,_,r=mapa.COLUMNAS[cj]; cc=f.calc_center_median(); a0=math.atan2(cc.y-y,cc.x-x); d=math.atan2(co.y-y,co.x-x)-a0
                    uv=(r*(a0+(d+math.pi)%(2*math.pi)-math.pi),co.z)
                if k=='Boveda':
                    _,eje,c,_,_,r,arr,_=mapa.ARCOS[cj]; q=co.x-c if eje=='y' else co.y-c
                    uv=(r*math.atan2(co.z-arr,q),co.y if eje=='y' else co.x)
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
T = .2   # espesor de tabique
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
mat=M['Moqueta']; mat['tint']=[.47,.42,.215]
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
    pass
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
FLAT.update(('Papel','Lunares','Rayas','Azulejo','Zocalo'))
NEWEL_TOP=False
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
BED_Z = .40; BASE_Z = 0
def mannequin(x, y, a, z=0):
    # Maniquí de escaparate moldeado en resina, con contrapposto y juntas de montaje.
    f=frame(x,y,z,a)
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
    COLL.append([x,y,z+.9,.51,.48,1.8])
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
def pano(x,y,width,angle=0,z=.48,alto=1.69,mat='Yeso'):
    f=frame(x,y,z,angle)
    for k,w,th,dy in [(mat,width,.045,.02),('Vivo',width-.095,.009,.012)]:
        for i in (-1,1):
            part(k,f,(i*(w/2-th/2),dy,alto/2),(th,dy*2,alto-(width-w)),.003)
            part(k,f,(0,dy,(alto+i*(alto-(width-w)-th))/2),(w-2*th,dy*2,th),.003)
def barra(x,y,X,Y,z,Z):
    length=math.hypot(X-x,Y-y)
    for i in range(round(length/.145)+1):
        t=i/round(length/.145);h=z+t*(Z-z);px=x+t*(X-x);py=y+t*(Y-y)
        r=.023 if i%10==0 else .009
        part('Grafito',frame(px,py),(0,0,h+.495),(2*r,2*r,1.005),.003)
        if i%10==0:part('Laton',frame(px,py),(0,0,h+.935),(.054,.054,.03),.003)
    sweep('Barniz',HANDRAIL,(x,y,z+1.02),(X,Y,Z+1.02))
    sweep('Grafito',rounded_rect(.034,.031,.004,2),(x,y,z+.13),(X,Y,Z+.13),smooth=False)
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