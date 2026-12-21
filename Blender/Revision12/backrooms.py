# Cartógrafo · Revisión 12 · Backrooms fotorrealistas (Blender 4.4)
# Uso: blender -b -P Blender/Revision12/backrooms.py -- [vista1 vista2 ...]
# Genera el nivel (72 × 56 m), texturas, materiales, luces y modelos, guarda
# Backrooms.blend y layout.json y renderiza las vistas pedidas (todas si no se indica).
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
    w = (v * 7 + tri * .8) % 1
    line = np.exp(-((w - .5) / .035) ** 2)
    fib = pnoise(n, 180, 1) * .5 + pnoise(n, 40, 2) * .5
    base = np.array([.74, .71, .40])
    c = base * (0.9 + .1 * fib[..., None]) - line[..., None] * np.array([.08, .075, .045])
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
    c = np.array([.76, .73, .50]) * (0.92 + .08 * fib[..., None]) - st[..., None] * np.array([.07, .07, .05])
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
    'Techo': mat_tex('Techo', TX['Techo'], TX['TechoBump'], .6, .9, bump_s=.35, variation=.2),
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
# texturas animadas de la pantalla: ruido
pn = M['Pantalla'].node_tree; pp = principled(pn)
nzs = node(pn, 'ShaderNodeTexNoise', (-500, 0), Scale=600.0, Detail=2.0)
mm = pn.nodes.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.location = (-250, 0)
mm.inputs['A'].default_value = (.25, .3, .45, 1); mm.inputs['B'].default_value = (.95, 1, 1, 1)
pn.links.new(nzs.outputs['Fac'], mm.inputs['Factor']); pn.links.new(mm.outputs['Result'], pp.inputs['Emission Color'])

# ---------------------------------------------------------------- geometría
GEO = {}   # material -> bmesh
COLL = []  # cajas de colisión [cx, cy, cz, w, d, h] en Blender (Z arriba)

def bm_for(k):
    if k not in GEO: GEO[k] = bmesh.new()
    return GEO[k]

def box(k, x0, y0, z0, x1, y1, z1, solid=False, rot=0.0, piv=None):
    bm = bm_for(k)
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
    bm_for(k).from_mesh(me); bpy.data.meshes.remove(me)

def cyl(k, x, y, z0, z1, r, seg=12):
    add_mesh(k, lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1 - z0),
             Matrix.Translation((x, y, (z0 + z1) / 2)))

def finish():
    objs = {}
    for k, bm in GEO.items():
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
                lp[uvl].uv = uv
        bm.to_mesh(me); bm.free()
        me.materials.append(M[k])
        o = bpy.data.objects.new(k, me); S.collection.objects.link(o); objs[k] = o
        if k not in FLAT:
            bv = o.modifiers.new('Bisel', 'BEVEL'); bv.width = .012 if k in ('Papel', 'Rayas', 'Lunares', 'Azulejo') else .006
            bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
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
        if o == 'v': box(k, x - T / 2, s0, z0, x + T / 2, s1, z1, solid=True)
        else: box(k, s0, x - T / 2, z0, s1, x + T / 2, z1, solid=True)
        if base and z0 == 0 and k != 'Azulejo':
            if o == 'v': box('Zocalo', x - T / 2 - .015, s0, 0, x + T / 2 + .015, s1, .1)
            else: box('Zocalo', s0, x - T / 2 - .015, 0, s1, x + T / 2 + .015, .1)
    s0, s1 = seg
    if t == 'wall':
        wbox(s0 - T / 2, s1 + T / 2, 0, hi)
    elif t == 'open':
        if hi > lo + .01: wbox(s0, s1, lo, hi, base=False)
        for s in (s0, s1):   # pilastras en las esquinas para leer el vano
            wbox(s - T / 2, s + T / 2, 0, hi)
    elif t == 'door':
        g0, g1 = s0 + .45, s1 - .45
        wbox(s0 - T / 2, g0, 0, hi); wbox(g1, s1 + T / 2, 0, hi)
        wbox(g0, g1, 2.1, hi, base=False)
        # jamba de madera
        for g in (g0, g1):
            if o == 'v': box('Roble', x - T / 2 - .02, g - .03, 0, x + T / 2 + .02, g + .03, 2.1)
            else: box('Roble', g - .03, x - T / 2 - .02, 0, g + .03, x + T / 2 + .02, 2.1)
        if rng.random() < .35:
            ang = rng.choice([-1, 1]) * math.radians(rng.uniform(65, 105))
            if o == 'v': box('Madera', x - .02, g0, 0, x + .02, g1, 2.06, rot=ang, piv=(x, g0, 0))
            else: box('Madera', g0, x - .02, 0, g1, x + .02, 2.06, rot=ang, piv=(g0, x, 0))
    elif t == 'half':
        wbox(s0 - T / 2, s1 + T / 2, 0, 1.1)
        if o == 'v': box('Roble', x - T / 2 - .03, s0 - T / 2 - .03, 1.1, x + T / 2 + .03, s1 + T / 2 + .03, 1.14)
        else: box('Roble', s0 - T / 2 - .03, x - T / 2 - .03, 1.1, s1 + T / 2 + .03, x + T / 2 + .03, 1.14)
    elif t == 'arch':
        g0, g1 = s0 + .3, s1 - .3; mid = (g0 + g1) / 2; rr = (g1 - g0) / 2; spring = 1.95
        top = spring + rr
        wbox(s0 - T / 2, g0, 0, hi); wbox(g1, s1 + T / 2, 0, hi)
        if hi > top: wbox(g0, g1, top, hi, base=False)
        N = 32
        for k in range(N):
            a0 = g0 + (g1 - g0) * k / N; a1 = g0 + (g1 - g0) * (k + 1) / N; xc = (a0 + a1) / 2
            zz = spring + math.sqrt(max(rr * rr - (xc - mid) ** 2, 0))
            wbox(a0, a1, zz, top + .001, base=False)
    elif t == 'window':
        wbox(s0 - T / 2, s1 + T / 2, 0, .95); wbox(s0 - T / 2, s1 + T / 2, 2.05, hi, base=False)
        if o == 'v':
            box('Roble', x - .16, s0 - T / 2, .95, x + .16, s1 + T / 2, 1.0)
            box('Vidrio', x - .004, s0, 1.0, x + .004, s1, 2.05, solid=True)
            for s in (s0, s1): box('Gris', x - .05, s - .03, 1.0, x + .05, s + .03, 2.05)
        else:
            box('Roble', s0 - T / 2, x - .16, .95, s1 + T / 2, x + .16, 1.0)
            box('Vidrio', s0, x - .004, 1.0, s1, x + .004, 2.05, solid=True)

for e, t in edges.items(): edge_geom(e, t)

LIGHTS = []
for n, r in enumerate(rooms):
    if not r['cells']: continue
    ox, oy = rng.randint(0, 1), rng.randint(0, 1)
    for i, j in r['cells']:
        x0, y0 = i * C, j * C
        box(r['floor'], x0, y0, -.1, x0 + C, y0 + C, 0, solid=True)
        box('Techo', x0, y0, r['h'], x0 + C, y0 + C, r['h'] + .08)
        for tt in range(2):
            q = rng.random()
            if q < .05 or (q < .07 and r['kind'] == 'matriz'):
                tx0 = x0 + rng.choice([0, .6, 1.2]) + .2; ty0 = y0 + rng.choice([0, .6, 1.2]) + .2
                k = 'Mancha' if q < .05 else 'Negro'
                box(k, tx0, ty0, r['h'] - .002, tx0 + .6, ty0 + .6, r['h'] - .001)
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
def rail(x0, y0, x1, y1, z0, h=.95):
    L_ = math.hypot(x1 - x0, y1 - y0); n_ = max(1, int(L_ / .14))
    for k in range(n_ + 1):
        xx = x0 + (x1 - x0) * k / n_; yy = y0 + (y1 - y0) * k / n_
        cyl('Roble', xx, yy, z0, z0 + h, .016, 6)
    if x0 == x1: box('Roble', x0 - .04, y0, z0 + h, x0 + .04, y1, z0 + h + .06)
    else: box('Roble', x0, y0 - .04, z0 + h, x1, y0 + .04, z0 + h + .06)
    box('Roble', min(x0, x1) - .03, min(y0, y1) - .03, z0, max(x0, x1) + .03, max(y0, y1) + .03, z0 + .05)
    COLL.append([(x0 + x1) / 2, (y0 + y1) / 2, z0 + .55, abs(x1 - x0) + .08, abs(y1 - y0) + .08, 1.1])
rail(GX0 + 1.45, GY0 + .05, GX1 - .1, GY0 + .05, GZ)
SX0, SX1, SY0, NST = 28.1, 29.4, 31.4, 16
tread = (GY0 - SY0) / NST
for k in range(NST):
    box('Moqueta', SX0, SY0 + k * tread, 0, SX1, SY0 + (k + 1) * tread, (k + 1) * GZ / NST, solid=True)
    box('Roble', SX0, SY0 + k * tread, (k + 1) * GZ / NST - .02, SX1, SY0 + k * tread + .03, (k + 1) * GZ / NST + .005)
    yy = SY0 + (k + .5) * tread; zz = (k + 1) * GZ / NST
    cyl('Roble', SX1 + .03, yy, zz, zz + .9, .016, 6)
    box('Roble', SX1 - .01, SY0 + k * tread, zz + .9, SX1 + .07, SY0 + (k + 1) * tread, zz + .95)
box('Papel', SX1 + .0, SY0, 0, SX1 + .02, GY0, .01)

# luminarias
for L in LIGHTS:
    w, d = (1.2, .6) if not L['rot'] else (.6, 1.2)
    if L.get('sq'): w = d = .6
    z = L['z']
    box('Marco', L['x'] - w / 2 - .03, L['y'] - d / 2 - .03, z - .06, L['x'] + w / 2 + .03, L['y'] + d / 2 + .03, z)
    k = 'Apagado' if L['state'] == 'off' else ('DifusorFrio' if L['cold'] else 'Difusor')
    box(k, L['x'] - w / 2, L['y'] - d / 2, z - .065, L['x'] + w / 2, L['y'] + d / 2, z - .06)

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
    box('Tela', x - .24, y - .24, .45, x + .24, y + .24, .53, rot=a)
    bx, by = R(0, -.25)
    box('Tela', bx - .22, by - .03, .58, bx + .22, by + .03, 1.0, rot=a)
    box('Negro', bx - .02, by - .02, .5, bx + .02, by + .02, .6, rot=a)

def plastic_chair(x, y, a, z=0.0, tilt=False):
    def part(px0, py0, pz0, px1, py1, pz1):
        if not tilt:
            box('Silla', x + px0, y + py0, z + pz0, x + px1, y + py1, z + pz1, rot=a, piv=(x, y, 0))
        else:   # tumbada sobre el respaldo
            box('Silla', x + px0, y + pz0 - .02, py0 + .22, x + px1, y + pz1 - .02, py1 + .22, rot=a, piv=(x, y, 0))
    part(-.21, -.2, .43, .21, .2, .46)
    part(-.2, .17, .46, .2, .2, .85)
    for sx in (-.19, .17):
        for sy in (-.18, .16):
            part(sx, sy, 0, sx + .02, sy + .02, .43)

def shelf(x, y, a):
    for sx in (-.45, .43):
        for sy in (-.2, .18):
            box('Metal', x + sx, y + sy, 0, x + sx + .02, y + sy + .02, 1.9, rot=a, piv=(x, y, 0))
    for z in (.1, .55, 1.0, 1.45, 1.88):
        box('Metal', x - .45, y - .2, z, x + .45, y + .2, z + .02, rot=a, piv=(x, y, 0))
        for b in range(rng.randint(0, 3)):
            bw = rng.uniform(.25, .38); bx = rng.uniform(-.4, .4 - bw)
            box('Carton', x + bx, y - .17, z + .02, x + bx + bw, y + .15, z + .02 + rng.uniform(.18, .3), rot=a, piv=(x, y, 0))

PROPS = []
POINTS = []   # (x, y, z, potencia, color)
def R2(x, y, a, lx, ly):
    return x + lx * math.cos(a) - ly * math.sin(a), y + lx * math.sin(a) + ly * math.cos(a)
def lbox(k, x, y, a, z, lx0, ly0, lz0, lx1, ly1, lz1, solid=False):
    box(k, x + lx0, y + ly0, z + lz0, x + lx1, y + ly1, z + lz1, rot=a, piv=(x, y, 0), solid=False)
def sofa(x, y, a, z=0.0, k='Sofa', seats=3):
    L_ = .72 * seats + .36; h = L_ / 2
    lbox(k, x, y, a, z, -h, -.45, .12, h, .45, .42)
    lbox(k, x, y, a, z, -h, -.45, .12, h, -.22, .88)
    for sx in (-h, h - .18): lbox(k, x, y, a, z, sx, -.45, .12, sx + .18, .45, .64)
    for q in range(seats):
        c0 = -h + .18 + q * .72
        lbox(k, x, y, a, z, c0 + .01, -.22, .42, c0 + .71, .44, .56)
    for sx in (-h + .05, h - .1):
        for sy in (-.4, .35): lbox('Roble', x, y, a, z, sx, sy, 0, sx + .05, sy + .05, .12)
    COLL.append([x, y, z + .45, (L_ if abs(math.sin(a)) < .7 else .9) + .1, (.9 if abs(math.sin(a)) < .7 else L_) + .1, .9])
def floor_lamp(x, y, on=True):
    cyl('Negro', x, y, 0, .03, .16, 16); cyl('Metal', x, y, .03, 1.5, .013, 8)
    add_mesh('Tulipa' if on else 'Colchon', lambda b: bmesh.ops.create_cone(b, cap_ends=False, segments=24, radius1=.24, radius2=.16, depth=.28),
             Matrix.Translation((x, y, 1.58)))
    if on: POINTS.append((x, y, 1.55, 70, (1, .72, .45)))
def street_lamp(x, y, a, h):
    cyl('Gris', x, y, 0, .25, .12, 12); cyl('Gris', x, y, .25, h, .06, 12)
    ex, ey = R2(x, y, a, 0, .9)
    lbox('Gris', x, y, a, 0, -.04, 0, h - .06, .04, .95, h)
    lbox('Gris', ex, ey, a, 0, -.16, -.25, h - .16, .16, .1, h - .02)
    lbox('Farola', ex, ey, a, 0, -.13, -.22, h - .17, .13, .07, h - .16)
    POINTS.append((ex, ey, h - .3, 90, (1, .7, .38)))
    COLL.append([x, y, h / 2, .2, .2, h])
def pallet(x, y, a, z):
    for q in range(5): lbox('Madera', x, y, a, z, -.6, -.4 + q * .19, .122, .6, -.4 + q * .19 + .1, .144)
    for q in (-.55, -.05, .45):
        for r_ in (-.4, -.05, .3): lbox('Madera', x, y, a, z, q, r_, .022, q + .1, r_ + .1, .122)
    for r_ in (-.4, -.05, .3): lbox('Madera', x, y, a, z, -.6, r_, 0, .6, r_ + .1, .022)
def wood_shelf(x, y, a, w=1.6):
    h = w / 2
    for sx in (-h, h - .03): lbox('Madera', x, y, a, 0, sx, -.22, 0, sx + .03, .22, 2.0)
    lbox('Madera', x, y, a, 0, -h, .2, 0, h, .22, 2.0)
    for z in (.08, .55, 1.0, 1.45, 1.95):
        lbox('Madera', x, y, a, z, -h, -.22, 0, h, .22, .03)
        for b in range(rng.randint(0, 3)):
            bw = rng.uniform(.25, .45); bx = rng.uniform(-h + .05, h - .05 - bw)
            lbox('Carton', x, y, a, z + .03, bx, -.18, 0, bx + bw, .16, rng.uniform(.15, .32))
    COLL.append([x, y, 1.0, (w if abs(math.sin(a)) < .7 else .45), (.45 if abs(math.sin(a)) < .7 else w), 2.0])
def papers(x, y, n, spread):
    for q in range(n):
        px_, py_ = x + rng.gauss(0, spread), y + rng.gauss(0, spread)
        box('Hoja', px_ - .105, py_ - .148, .002 + q * .0004, px_ + .105, py_ + .148, .003 + q * .0004, rot=rng.uniform(0, 3.14))
def bed(x, y, a):
    lbox('Roble', x, y, a, 0, -.75, -1.0, 0, .75, 1.0, .32)
    lbox('Colchon', x, y, a, 0, -.72, -.97, .32, .72, .97, .52)
    lbox('Roble', x, y, a, 0, -.78, .98, 0, .78, 1.06, 1.05)
    lbox('Colchon', x, y, a, 0, -.6, .55, .52, .6, .9, .64)
    COLL.append([x, y, .5, 1.6, 2.1, 1.0])
def mannequin(x, y, a):
    for sx in (-.1, .1):
        lx, ly = R2(x, y, a, sx, 0); cyl('Maniqui', lx, ly, 0, .86, .055, 10)
    lbox('Maniqui', x, y, a, .86, -.17, -.1, 0, .17, .1, .55)
    lbox('Maniqui', x, y, a, 1.41, -.21, -.11, 0, .21, .11, .16)
    for sx in (-.26, .26):
        lx, ly = R2(x, y, a, sx, 0); cyl('Maniqui', lx, ly, .82, 1.55, .04, 8)
    cyl('Maniqui', x, y, 1.57, 1.66, .045, 8)
    add_mesh('Maniqui', lambda b: bmesh.ops.create_uvsphere(b, u_segments=16, v_segments=10, radius=.11), Matrix.Translation((x, y, 1.77)) @ Matrix.Scale(1.15, 4, Vector((0, 0, 1))))
    COLL.append([x, y, .9, .5, .5, 1.8])
# Sala de las sillas: densidad puntual de un único objeto
sx0, sy0, sx1, sy1 = [v * C for v in ZONES['sillas'][0]]
for n in range(70):
    x = rng.uniform(sx0 + .6, sx1 + C - .6); y = rng.uniform(sy0 + .6, sy1 + C - .6)
    a = rng.uniform(0, 2 * math.pi)
    if rng.random() < .25:
        for s in range(rng.randint(2, 6)): plastic_chair(x, y, a, z=s * .07)
    else:
        plastic_chair(x, y, a, tilt=rng.random() < .3)
COLL.append([(sx0 + sx1 + C) / 2, (sy0 + sy1 + C) / 2, .45, sx1 - sx0 + C - 1.4, sy1 - sy0 + C - 1.4, .9])

# Archivo: estanterías visibles desde la ventana
ax0, ay0, ax1, ay1 = [v * C for v in ZONES['archivo'][0]]
for k, yy in enumerate([ay0 + 1.6, ay0 + 3.6, ay0 + 5.6, ay0 + 7.4]):
    for xx in (ax0 + 2.0, ax0 + 3.2, ax0 + 5.6, ax0 + 6.8):
        if rng.random() < .8: shelf(xx, yy, 0); COLL.append([xx, yy, .95, .92, .42, 1.9])

# Nave: silla de oficina sola frente a un pilar, fuente de agua
office_chair(40.6, 31.3, .4); COLL.append([40.6, 31.3, .5, .6, .6, 1.0])
spots = wall_spots('nave', 'O')
if spots:
    fx, fy = spots[len(spots) // 2]; fx += .25
    box('Plastico', fx - .16, fy - .16, 0, fx + .16, fy + .16, .95, solid=True)
    cyl('Agua', fx, fy, .97, 1.4, .135, 20); cyl('Plastico', fx, fy, .95, .97, .1, 12)
    PROPS.append(('fuente', fx, fy))
# Máquina expendedora encendida: indicio de vida en una sala de la matriz
cands = [r for r in rooms if r['kind'] == 'matriz' and r['cells'] and not r.get('dark') and 8 <= len(r['cells']) <= 16]
vm = cands[len(cands) // 3]
for side in 'NSEO':
    sp = wall_spots(vm, side)
    if sp:
        vx, vy = sp[0]; a = ROT[side]; break
VM = (vx, vy, a)
def vending(x, y, a):
    d = Vector((-math.sin(a), math.cos(a), 0))     # hacia el interior
    c = Vector((x, y, 0)) + d * .42
    box('Maquina', c.x - .45, c.y - .4, 0, c.x + .45, c.y + .4, 1.85, rot=a, piv=(c.x, c.y, 0))
    f = c + d * .41
    box('Panel', f.x - .38, f.y - .01, .55, f.x + .2, f.y + .01, 1.75, rot=a, piv=(f.x, f.y, 0))
    box('Vidrio', f.x - .4, f.y + .005, .5, f.x + .22, f.y + .02, 1.78, rot=a, piv=(f.x, f.y, 0))
    box('Negro', f.x - .38, f.y - .01, .12, f.x + .2, f.y + .03, .4, rot=a, piv=(f.x, f.y, 0))
    COLL.append([c.x, c.y, .92, .9, .9, 1.85])
    return f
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
box('Gris', tx - .4, ty - .25, 0, tx + .4, ty + .25, .7, rot=ta, piv=(tx, ty, 0))
box('Plastico', tx - .3, ty - .22, .7, tx + .3, ty + .23, 1.18, rot=ta, piv=(tx, ty, 0))
box('Pantalla', tx - .23, ty + .23, .78, tx + .23, ty + .24, 1.12, rot=ta, piv=(tx, ty, 0))
COLL.append([tx, ty, .6, .8, .8, 1.2])
TV = (tx, ty, ta)

def room_center(r):
    return (sum(c[0] for c in r['cells']) / len(r['cells']) * C + 1, sum(c[1] for c in r['cells']) / len(r['cells']) * C + 1)

# Pasillo: señal de salida que no lleva a ninguna parte y reloj
px0, py0, px1, py1 = [v * C for v in ZONES['pasillo'][0]]
ex, ey = px1 + C - T / 2 - .01, py0 + 1
box('Salida', ex - .02, ey - .2, 2.0, ex, ey + .2, 2.16)
box('Negro', ex - .06, ey - .22, 1.98, ex - .02, ey + .22, 2.18)
add_mesh('Reloj', lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=24, radius1=.16, radius2=.16, depth=.04),
         Matrix.Translation((20 * C + 1, py0 + T / 2 + .03, 1.95)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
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
        if o == 'v':
            box('Plastico', x, s - .04, .27, x + side * .008, s + .04, .385)
            for dz in (.305, .35): box('Negro', x + side * .008, s - .012, dz - .006, x + side * .010, s + .012, dz + .006)
        else:
            box('Plastico', s - .04, x, .27, s + .04, x + side * .008, .385)
            for dz in (.305, .35): box('Negro', s - .012, x + side * .008, dz - .006, s + .012, x + side * .010, dz + .006)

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
sofa(zx0 + 3.0, zy0 + 2.4, .15); sofa(zx0 + 6.6, zy0 + 2.0, -.25)
sofa(zx0 + 4.4, zy0 + 5.4, math.pi + .1, k='SofaMarron'); sofa(zx0 + 8.2, zy0 + 5.0, math.pi / 2 + .35, seats=1)
sofa(zx0 + 6.9, zy0 + 6.9, 2.7, z=-.3, k='SofaMarron')
box('Roble', zx0 + 4.0, zy0 + 3.4, 0, zx0 + 5.4, zy0 + 4.2, .42)
floor_lamp(zx0 + .7, zy1 - .7); papers(zx0 + 5.2, zy0 + 4.2, 14, .9)
# Almacén: estanterías de madera, palés... y una farola de calle dentro
ax0_, ay0_, ax1_, ay1_ = [v * C for v in ZONES['almacen'][0]]; ax1_ += C; ay1_ += C
for yy in (ay0_ + 2.0, ay0_ + 4.6):
    for xx in (ax0_ + 1.8, ax0_ + 3.6, ax0_ + 5.4, ax0_ + 7.2): wood_shelf(xx, yy, 0)
for (px_, py_, n_) in ((ax1_ - 2.0, ay0_ + 1.6, 4), (ax1_ - 3.6, ay0_ + 2.2, 2), (ax1_ - 2.4, ay0_ + 4.6, 3), (ax0_ + 3.0, ay1_ - 1.6, 1)):
    a_ = rng.uniform(-.2, .2)
    for q in range(n_): pallet(px_, py_, a_ + rng.uniform(-.05, .05), q * .145)
    COLL.append([px_, py_, n_ * .07, 1.3, .9, n_ * .145])
street_lamp(ax0_ + 7.0, ay1_ - 2.2, math.pi * .8, 3.3)
papers(ax0_ + 6.0, ay1_ - 3.0, 18, 1.4)
# Rincón de casa: parqué, alfombra, sillón y una lámpara de pie encendida
cx0, cy0, cx1, cy1 = [v * C for v in ZONES['casa'][0]]; cx1 += C; cy1 += C
box('Alfombra', cx0 + 2.4, cy0 + 2.6, 0, cx0 + 5.6, cy0 + 5.4, .012)
sofa(cx0 + 4.0, cy0 + 2.3, 0, k='SofaMarron', seats=2); sofa(cx0 + 6.2, cy0 + 4.2, math.pi / 2 + .3, k='SofaMarron', seats=1)
floor_lamp(cx0 + 6.6, cy0 + 2.0); floor_lamp(cx1 - .7, cy1 - .7, on=False)
box('Roble', cx0 + 3.3, cy0 + 3.6, 0, cx0 + 4.7, cy0 + 4.4, .45)
# Dormitorio a oscuras con un maniquí en la esquina
dx0, dy0, dx1, dy1 = [v * C for v in ZONES['dormitorio'][0]]; dx1 += C; dy1 += C
bed(dx0 + 2.2, dy1 - 1.4, math.pi * 0)
mannequin(dx1 - .7, dy1 - .7, math.pi * 1.25)
box('Roble', dx0 + .3, dy1 - 3.2, 0, dx0 + .8, dy1 - 2.6, .55)
POINTS.append((dx0 + 4.0, dy0 + 4.0, 2.3, 14, (1, .85, .65)))   # algo de luz que entra
# La galería tiene un sofá que mira a la nave
sofa(40.0, 38.7, math.pi, z=GZ)
papers(46, 37.6, 6, .5)

objs = finish()
for k in ('Difusor', 'DifusorFrio', 'Panel', 'Cian', 'Salida', 'Pantalla', 'Led'):
    if k in objs:
        o = objs[k]; o.visible_diffuse = False; o.visible_shadow = False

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
    pw = 40 if L['z'] < 3 else 95
    col = (.86, .95, 1.0) if L['cold'] else (1.0, .97, .72)
    if L['cold']: pw *= .7
    if L['state'] == 'flicker': pw *= .45
    area(L['x'], L['y'], L['z'] - .07, w, d, pw, col)
# máquina, televisor y rejilla iluminan su entorno
vx, vy, va = VM; f = VMF
area(f.x + math.sin(va) * -.05, f.y + math.cos(va) * .05, 1.15, .6, 1.2, 18, (1, .92, .8), rot=(math.pi / 2, 0, va))
tvp = Vector((TV[0], TV[1], .95)) + tdv * .3
area(tvp.x, tvp.y, .95, .45, .34, 7, (.7, .8, 1), rot=(math.pi / 2, 0, TV[2]))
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
cy.samples = 64 if QUICK else 512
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
ld = ct.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = .006; ld.inputs['Distortion'].default_value = -.01
ct.links.new(rl.outputs['Image'], gl.inputs['Image']); ct.links.new(gl.outputs['Image'], ld.inputs['Image'])
em = ct.nodes.new('CompositorNodeEllipseMask'); em.width = .95; em.height = .95
bl = ct.nodes.new('CompositorNodeBlur'); bl.use_relative = True; bl.factor_x = bl.factor_y = .25; bl.filter_type = 'GAUSS'
ct.links.new(em.outputs['Mask'], bl.inputs['Image'])
vg = ct.nodes.new('CompositorNodeMixRGB'); vg.blend_type = 'MULTIPLY'; vg.inputs[0].default_value = .45
ct.links.new(bl.outputs['Image'], vg.inputs[2])
ct.links.new(ld.outputs['Image'], comp.inputs['Image'])  # la viñeta se hace en Unity

cam_d = bpy.data.cameras.new('Ojo'); cam_d.sensor_fit = 'VERTICAL'; cam_d.angle_y = math.radians(62)
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.8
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
HALF = [e for e, t in edges.items() if t == 'half' and not rooms[ends(e)[0]].get('dark')]
he = HALF[0]; o_, i_, j_ = he
if o_ == 'v': VIEWS['Tabique'] = ((i_ * C - 3.0, j_ * C - 1.5, EYE), (i_ * C, j_ * C + 1, .8))
else: VIEWS['Tabique'] = ((i_ * C - 1.5, j_ * C - 3.0, EYE), (i_ * C + 1, j_ * C, .8))
# detalle: enchufe y zócalo en la moqueta, buscado en la nave
ok = [q for q in OUTLETS if q[4] == 'inicio'] or [q for q in OUTLETS if q[4] == 'matriz']
o_, x_, s_, side_, k_ = ok[0]
if o_ == 'v': P = Vector((x_, s_, .33)); N = Vector((side_, 0, 0)); Tg = Vector((0, 1, 0))
else: P = Vector((s_, x_, .33)); N = Vector((0, side_, 0)); Tg = Vector((1, 0, 0))
VIEWS['Detalle'] = (tuple(P + N * .75 + Tg * .35 + Vector((0, 0, .3))), tuple(P - Vector((0, 0, .08))))

layout = dict(cell=C, size=[W * C, H * C], spawn=[ix0 + 1.2, iy0 + 1.0, 0],
              rooms=[dict(kind=r['kind'], h=r['h'], floor=r['floor'], wall=r['wall'], dark=r.get('dark', False),
                          cells=r['cells']) for r in rooms if r['cells']],
              lights=LIGHTS, colliders=COLL, views={k: v for k, v in VIEWS.items()})
(HERE / 'layout.json').write_text(json.dumps(layout, default=list))
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'Backrooms.blend'))

# planta cenital (sin techos) para revisión
def planta():
    for k in ('Techo', 'Marco', 'Difusor', 'DifusorFrio', 'Apagado', 'Mancha', 'Negro'):
        if k in objs: objs[k].hide_render = True
    cam_d.type = 'ORTHO'; cam_d.ortho_scale = W * C * 1.02; cam_d.sensor_fit = 'HORIZONTAL'
    cam.location = (W * C / 2, H * C / 2, 40); cam.rotation_euler = (0, 0, 0)
    sun = bpy.data.lights.new('Sol', 'SUN'); sun.energy = 2.5; so = bpy.data.objects.new('Sol', sun)
    so.rotation_euler = (math.radians(30), math.radians(15), 0); S.collection.objects.link(so)
    S.render.resolution_x, S.render.resolution_y = 1600, round(1600 * H / W)
    S.render.filepath = str(OUT / 'Planta.png'); bpy.ops.render.render(write_still=True)

want = ARGS or list(VIEWS) + ['Planta']
for k in want:
    if k == 'Planta': continue
    look_at(*VIEWS[k]); cam_d.dof.focus_distance = (Vector(VIEWS[k][1]) - Vector(VIEWS[k][0])).length
    S.render.filepath = str(OUT / (k + '.png'))
    bpy.ops.render.render(write_still=True); print('Vista', k)
if 'Planta' in want: planta()
