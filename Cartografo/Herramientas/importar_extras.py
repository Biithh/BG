"""Sonidos, texturas del personaje y los materiales que usa el código (piel y guantes). Dentro del editor."""
import math
import traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
UNITY = RAIZ.parent / 'BG' / 'Assets'
BASE = '/Game/BG'
exec((RAIZ / 'Herramientas' / 'montar_escena.py').read_text(encoding='utf-8').split('\ndef montar():')[0]
     .replace("RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))", ''))


def sonidos():
    carpetas = [UNITY / 'Resources', UNITY / 'Resources' / 'Audio', UNITY / 'PuertasNivel0' / 'Audio']
    ficheros = [f for c in carpetas for f in c.iterdir() if f.suffix in ('.wav', '.mp3', '.ogg')]
    ficheros += [f for f in (UNITY / 'Audio' / 'Nivel0').rglob('*') if f.suffix in ('.wav', '.mp3', '.ogg')]
    ficheros.append(UNITY / 'Mapa' / 'Original' / 'Audio' / 'Piscinas.wav')
    importar(ficheros, BASE + '/Audio')
    faltan = [f.name for f in ficheros if not EAL.does_asset_exist(f'{BASE}/Audio/{f.stem}')]
    EAL.save_directory(BASE + '/Audio', only_if_is_dirty=False, recursive=True)
    log('sonidos', len(ficheros) - len(faltan), 'sin importar', faltan)


def tonos():
    """Los dos pitidos de la tableta, sintetizados igual que en el juego original."""
    import math, struct, wave
    carpeta = RAIZ / 'Saved' / 'tonos'
    carpeta.mkdir(parents=True, exist_ok=True)
    formas = {'tic': (.035, lambda f: math.sin(2 * math.pi * 2300 * f) * math.exp(-f * 140)),
              'ok': (.24, lambda f: math.sin(2 * math.pi * (880 if f < .09 else 1320) * f) * math.exp(-(f % .09) * 22) * .8)}
    for nombre, (dur, fn) in formas.items():
        k = int(44100 * dur)
        with wave.open(str(carpeta / f'{nombre}.wav'), 'wb') as w:
            w.setparams((1, 2, 44100, k, 'NONE', ''))
            w.writeframes(b''.join(struct.pack('<h', int(32767 * fn(i / 44100) * min(1, (k - i) / 200))) for i in range(k)))
    # La caída: el aire que silba (cosido consigo mismo) y el golpe contra el fondo.
    import random
    hz = 44100
    def guardar(nombre, muestras):
        with wave.open(str(carpeta / f'{nombre}.wav'), 'wb') as w:
            w.setparams((1, 2, hz, len(muestras), 'NONE', ''))
            w.writeframes(b''.join(struct.pack('<h', int(32767 * max(-1, min(1, v)))) for v in muestras))
    azar = random.Random(7)
    n, cosido, a, b, crudo = hz * 3, hz // 2, 0.0, 0.0, []
    for i in range(n + cosido):
        a += .09 * (azar.random() * 2 - 1 - a)
        b += .2 * (a - b)
        crudo.append(b * 2.6 * (.8 + .2 * math.sin(i / hz * 2 * math.pi * 1.7)))
    guardar('VientoCaida', [crudo[i] * i / cosido + crudo[n + i] * (1 - i / cosido) if i < cosido else crudo[i] for i in range(n)])
    azar, grave, fase, golpe = random.Random(23), 0.0, 0.0, []
    for i in range(hz * 3 // 2):
        t, r = i / hz, azar.random() * 2 - 1
        grave += .04 * (r - grave)
        fase += 2 * math.pi * (32 + 53 * math.exp(-t * 12)) / hz
        golpe.append(math.sin(fase) * math.exp(-t * 6) * .9 + grave * 3.5 * math.exp(-t * 4.5)
                     + r * math.exp(-t * 55) * .7 + r * math.exp(-abs(t - .06) * 160) * .5)
    guardar('GolpeCaida', golpe)
    importar(list(carpeta.glob('*.wav')), BASE + '/Audio')
    EAL.save_directory(BASE + '/Audio', only_if_is_dirty=False, recursive=True)


def pantalla():
    """La pantalla de la tableta: brilla con lo que el juego dibuja en ella."""
    m = material('M_Pantalla')
    negro = unreal.load_asset('/Engine/EngineResources/Black')
    t = nodo(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0, parameter_name='Tex', texture=negro)
    final = custom(m, 'return C * B;', [('C', (t, 'RGB')), ('B', (escalar(m, 'Brillo', 5, -700, 300), ''))],
                   unreal.CustomMaterialOutputType.CMOT_FLOAT3, -300, 0)
    sacar(final, '', TIPO.MP_EMISSIVE_COLOR)
    sacar(nodo(m, unreal.MaterialExpressionConstant3Vector, -300, 250, constant=unreal.LinearColor(0, 0, 0, 1)), '', TIPO.MP_BASE_COLOR)
    sacar(nodo(m, unreal.MaterialExpressionConstant, -300, 350, r=.08), '', TIPO.MP_ROUGHNESS)
    MEL.recompile_material(m)


def texturas_piel():
    origen = UNITY / 'Resources' / 'Explorador'
    ficheros = [origen / f'{n}.jpg' for n in ('Color', 'Relieve', 'Superficie')]
    importar(ficheros, BASE + '/Piel')
    t = {n: EAL.load_asset(f'{BASE}/Piel/{n}') for n in ('Color', 'Relieve', 'Superficie')}
    t['Relieve'].set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
    t['Relieve'].set_editor_property('srgb', False)
    t['Relieve'].set_editor_property('flip_green_channel', True)
    t['Superficie'].set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
    t['Superficie'].set_editor_property('srgb', False)
    EAL.save_directory(BASE + '/Piel', only_if_is_dirty=False, recursive=True)
    return t


CORTE = '''
float h = B1.y, x = abs(B1.x), z = B2.x;
bool brazo = B2.y > .49;
bool guante = brazo && (Suelo > .5 || (B1.x > 0 && Agarre > .5));
if (Completo < .5)
{
    if ((brazo && h > 1.39) || (!brazo && Suelo > .5 && h > lerp(1.25, 1.445, Gira)) || guante) return 0;
    if (Trepa > .5 && h > (brazo ? 1.33 : 1.26)) return 0;
    if (Suelo < .5 && !brazo && h > 1.45 && length(float2(B1.x, z - .04)) > lerp(.11, .195, saturate((h - 1.50) / .05))) return 0;
}
if (brazo && (x - .497) * .613 - (h - .970) * .790 > .016) return 0;
if (Cara < 0 && Completo > .5) return 0;
return 1;
'''

TINTE = '''
float h = B1.y, x = abs(B1.x), z = B2.x;
bool brazo = B2.y > .49;
if (Cara < 0) return h > .95 ? float3(.055, .08, .055) : float3(.045, .045, .05);
float2 uv = float2(U0.x, 1 - U0.y);
if (uv.x > 1.8) return float3(uv.x - 2, uv.y, uv.y * 1.14);
float3 c = C;
float rojo = smoothstep(2.65, 4.4, c.r / (c.g + .005));
float chaqueta = rojo * max(1 - smoothstep(1.51, 1.56, h), (1 - smoothstep(1.57, 1.60, h)) * (1 - smoothstep(.14, .18, z)));
float pelo = smoothstep(1.49, 1.54, h) * smoothstep(1.42, 3.55, c.g / (c.b + .006));
c = lerp(c, c.r * float3(.183, .213, .185), chaqueta);
c *= lerp(float3(1, 1, 1), float3(.27, .33, .41), pelo);
c *= lerp(float3(1, 1, 1), float3(.048, .09, .13), smoothstep(.45, .47, x) * (1 - smoothstep(.99, 1.03, h)) * (brazo ? 0 : 1));
c.r *= .85;
float radio = length(float2(B1.x, z - .04));
float tapa = Completo < .5 && Suelo < .5 && !brazo ? saturate((h - 1.35) / .04) * (1 - smoothstep(0, .03, radio - lerp(.095, .17, saturate((h - 1.50) / .05)))) : 0;
float cremallera = (1 - smoothstep(.008, .013, x)) * step(.05, z);
return lerp(c, lerp(float3(.068, .095, .066), float3(.018, .016, .016), cremallera), tapa);
'''


def piel(tex):
    m = material('M_Piel', unreal.BlendMode.BLEND_MASKED, True)
    uv0 = nodo(m, unreal.MaterialExpressionTextureCoordinate, -1100, 0)
    b1 = nodo(m, unreal.MaterialExpressionTextureCoordinate, -1100, 100, coordinate_index=1)
    b2 = nodo(m, unreal.MaterialExpressionTextureCoordinate, -1100, 200, coordinate_index=2)
    cara = nodo(m, unreal.MaterialExpressionTwoSidedSign, -1100, 300)
    color = nodo(m, unreal.MaterialExpressionTextureSample, -800, -200, texture=tex['Color'])
    normal = nodo(m, unreal.MaterialExpressionTextureSample, -800, 500, texture=tex['Relieve'],
                  sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    sup = nodo(m, unreal.MaterialExpressionTextureSample, -800, 750, texture=tex['Superficie'],
               sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    par = {n: escalar(m, n, 0, -900, 400 + 80 * i) for i, n in enumerate(('Completo', 'Agarre', 'Suelo', 'Gira', 'Trepa'))}
    comunes = [('B1', (b1, '')), ('B2', (b2, '')), ('Cara', (cara, ''))]
    corte = custom(m, CORTE, comunes + [(n, (p, '')) for n, p in par.items()], unreal.CustomMaterialOutputType.CMOT_FLOAT1, -300, 300)
    sacar(corte, '', TIPO.MP_OPACITY_MASK)
    base = custom(m, TINTE, comunes + [('C', (color, 'RGB')), ('U0', (uv0, '')), ('Completo', (par['Completo'], '')), ('Suelo', (par['Suelo'], ''))],
                  unreal.CustomMaterialOutputType.CMOT_FLOAT3, -300, -100)
    sacar(base, '', TIPO.MP_BASE_COLOR)
    nrm = custom(m, 'return normalize(float3(N.xy * 0.6, N.z));', [('N', (normal, 'RGB'))], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -300, 550)
    sacar(nrm, '', TIPO.MP_NORMAL)
    sacar(sup, 'G', TIPO.MP_ROUGHNESS)
    MEL.recompile_material(m)


def guante():
    m = material('M_Guante', unreal.BlendMode.BLEND_MASKED, True)
    # Las mangas del guante se cortan por el puño cuando se ve el brazo del cuerpo (Corte: cm hacia el codo).
    donde = nodo(m, unreal.MaterialExpressionLocalPosition, -800, 450)
    corte = custom(m, 'return P.x < K ? 0 : 1;', [('P', (donde, '')), ('K', (escalar(m, 'Corte', -1000, -800, 560), ''))],
                   unreal.CustomMaterialOutputType.CMOT_FLOAT1, -500, 450)
    sacar(corte, '', TIPO.MP_OPACITY_MASK)
    color = vector(m, 'Color', (.068, .073, .072, 1), -800, -200)
    grano = escalar(m, 'Grano', 1, -800, 0)
    pos = nodo(m, unreal.MaterialExpressionLocalPosition, -800, 150)
    ruido = custom(m, '''float3 q = P * 2.2;
float3 b = floor(q);
float n = frac(sin(dot(b, float3(12.9898, 78.233, 37.719))) * 43758.5453) - .5;
float3 q2 = P * 0.45;
float m2 = sin(q2.x) * sin(q2.y * 1.3) * sin(q2.z * 0.9);
return 1 + G * (n * .35 + m2 * .18);''', [('P', (pos, '')), ('G', (grano, ''))], unreal.CustomMaterialOutputType.CMOT_FLOAT1, -500, 100)
    final = custom(m, 'return C * R;', [('C', (color, '')), ('R', (ruido, ''))], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -200, -100)
    sacar(final, '', TIPO.MP_BASE_COLOR)
    sacar(escalar(m, 'Rugoso', .62, -500, 300), '', TIPO.MP_ROUGHNESS)
    sacar(escalar(m, 'Metalico', 0, -500, 380), '', TIPO.MP_METALLIC)
    MEL.recompile_material(m)


def techo():
    """Las casillas sueltas o abiertas del techo (HuecosTecho): se recortan dejando el perfil y se moja alrededor."""
    import json
    juego = json.loads((RAIZ / 'Content' / 'Datos' / 'juego.json').read_text(encoding='utf-8'))
    c = juego['HuecosTecho'][0]['campos']
    ox, oz = c['origen']
    casillas = [(math.floor((x - ox) / .5), math.floor((z - oz) / .5), y) for x, y, z in c['huecos']]
    lista = ', '.join(f'float3({i}, {j}, {y:.3f})' for i, j, y in casillas)
    comun = f'''const float3 H[{len(casillas)}] = {{ {lista} }};
float2 plano = float2(W.y * 0.01 - ({ox}), W.x * 0.01 - ({oz}));
float2 celda = floor(plano / 0.5);
float alto = W.z * 0.01;
'''
    corte = comun + f'''for (int k = 0; k < {len(casillas)}; k++)
    if (all(celda == H[k].xy) && abs(alto - H[k].z) < 0.05)
        return any(abs(frac(plano / 0.5) - 0.5) > 0.481) ? 1 : 0;
return 1;'''
    mojado = comun + f'''float m = 0;
for (int k = 0; k < {len(casillas)}; k++)
{{
    float2 d = celda - H[k].xy;
    if (abs(alto - H[k].z) < 0.05 && all(abs(d) <= 2)) m = max(m, 1 - length(d) / 2.9);
}}
return C * lerp(1.0, 0.55, m);'''
    ruta = BASE + '/Materiales/M_Techo'
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    m = EAL.duplicate_asset(BASE + '/Materiales/M_Base', ruta)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    antes = MEL.get_material_property_input_node(m, TIPO.MP_BASE_COLOR)
    salida = MEL.get_material_property_input_node_output_name(m, TIPO.MP_BASE_COLOR)
    mundo = nodo(m, unreal.MaterialExpressionWorldPosition, -900, 1300)
    agujero = custom(m, corte, [('W', (mundo, ''))], unreal.CustomMaterialOutputType.CMOT_FLOAT1, -400, 1300)
    sacar(agujero, '', TIPO.MP_OPACITY_MASK)
    humedo = custom(m, mojado, [('W', (mundo, '')), ('C', (antes, salida))], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -200, 1100)
    sacar(humedo, '', TIPO.MP_BASE_COLOR)
    MEL.recompile_material(m)
    for n in (94, 95, 96, 97):
        mi = EAL.load_asset(f'{BASE}/Materiales/MI_{n:04d}')
        if mi:
            MEL.set_material_instance_parent(mi, m)
            EAL.save_loaded_asset(mi, False)
    log('techo con', len(casillas), 'huecos')


def tubo():
    """El cátodo se enciende en las puntas: hay que saber por qué eje va el tubo."""
    caja = EAL.load_asset(BASE + '/Luminaria/luminaria/StaticMeshes/SM_LumTubo').get_bounding_box()
    largo = 'P.x' if caja.max.x - caja.min.x > caja.max.y - caja.min.y else 'P.y'
    log('tubo de luminaria: eje largo', largo, caja.min, caja.max)
    m = material('M_Tubo')
    luz = nodo(m, unreal.MaterialExpressionPerInstanceCustomData, -600, 0, data_index=0, const_default_value=0.0)
    catodo = nodo(m, unreal.MaterialExpressionPerInstanceCustomData, -600, 100, data_index=1, const_default_value=0.0)
    pos = nodo(m, unreal.MaterialExpressionLocalPosition, -900, 250)
    emi = custom(m, f'''float punta = saturate((abs({largo}) - 30.0) / 24.0);
return L * float3(30, 29, 24) + C * punta * float3(14, 4.5, 1.2);''', [('L', (luz, '')), ('C', (catodo, '')), ('P', (pos, ''))],
                 unreal.CustomMaterialOutputType.CMOT_FLOAT3, -250, 80)
    sacar(emi, '', TIPO.MP_EMISSIVE_COLOR)
    sacar(nodo(m, unreal.MaterialExpressionConstant3Vector, -350, -150, constant=unreal.LinearColor(.35, .36, .33, 1)), '', TIPO.MP_BASE_COLOR)
    sacar(nodo(m, unreal.MaterialExpressionConstant, -350, 320, r=.18), '', TIPO.MP_ROUGHNESS)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    MEL.recompile_material(m)


try:
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    sonidos()
    tonos()
    pantalla()
    piel(texturas_piel())
    guante()
    techo()
    tubo()
    EAL.save_directory(BASE + '/Materiales', only_if_is_dirty=True, recursive=True)
    (RAIZ / 'Saved' / 'extras.ok').write_text('ok')
except Exception:
    unreal.log_error('MONTAR FALLO ' + traceback.format_exc())
    (RAIZ / 'Saved' / 'extras.ok').write_text(traceback.format_exc())
unreal.SystemLibrary.quit_editor()
