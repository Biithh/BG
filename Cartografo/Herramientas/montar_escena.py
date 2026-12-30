"""Monta /Game/Nivel0/Nivel0 con la escena entera del juego (ver convertir_escena.py). Se ejecuta en el editor.

Las texturas y mallas solo se importan si faltan (o si existe Saved/rehacer_todo); los materiales y la
escena se rehacen siempre. Todo lo de /Game/BG y /Game/Nivel0 es generado.
"""
import json, traceback
from pathlib import Path
import unreal

RAIZ = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
FUENTE = RAIZ / 'Fuente' / 'ue'
BASE = '/Game/BG'
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ATOOLS = unreal.AssetToolsHelpers.get_asset_tools()
TIPO = unreal.MaterialProperty


def log(*a):
    unreal.log('MONTAR ' + ' '.join(str(x) for x in a))


def importar(ficheros, destino):
    tareas = []
    for f in ficheros:
        t = unreal.AssetImportTask()
        for k, v in (('filename', str(f)), ('destination_path', destino), ('automated', True), ('save', False), ('replace_existing', True)):
            t.set_editor_property(k, v)
        tareas.append(t)
    ATOOLS.import_asset_tasks(tareas)


# ------------------------------------------------------------------ texturas
def texturas():
    ficheros = sorted((FUENTE / 'texturas').iterdir())
    faltan = [f for f in ficheros if not EAL.does_asset_exist(f'{BASE}/Texturas/{f.stem}')]
    log('texturas', len(ficheros), 'por importar', len(faltan))
    if faltan:
        importar(faltan, BASE + '/Texturas')
    salida = {}
    for f in ficheros:
        t = EAL.load_asset(f'{BASE}/Texturas/{f.stem}')
        if not t:
            log('SIN TEXTURA', f.name)
            continue
        if f in faltan:
            if f.stem.endswith('_N'):
                t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
                t.set_editor_property('srgb', False)
                t.set_editor_property('flip_green_channel', True)      # vienen en convención OpenGL
            elif f.stem.endswith('_X'):
                t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
                t.set_editor_property('srgb', False)
        salida[f.stem] = t
    return salida


# ------------------------------------------------------------------ materiales
def nodo(m, clase, x, y, **props):
    n = MEL.create_material_expression(m, clase, x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def unir(a, sa, b, sb):
    if not MEL.connect_material_expressions(a, sa, b, sb):
        log('SIN UNIR', a.get_class().get_name(), sa, b.get_class().get_name(), sb)


def sacar(a, sa, propiedad):
    MEL.connect_material_property(a, sa, propiedad)


def material(nombre, mezcla=None, dos_caras=False, sin_luz=False):
    ruta = f'{BASE}/Materiales/{nombre}'
    if EAL.does_asset_exist(ruta):
        m = EAL.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = ATOOLS.create_asset(nombre, BASE + '/Materiales', unreal.Material, unreal.MaterialFactoryNew())
    if mezcla is not None:
        m.set_editor_property('blend_mode', mezcla)
    if sin_luz:
        m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('two_sided', dos_caras)
    m.set_editor_property('used_with_nanite', True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    return m


def blanco():
    return EAL.load_asset('/Engine/EngineResources/WhiteSquareTexture')


def muestra(m, nombre, x, y, normal=False, dato=False):
    textura = unreal.load_asset('/Engine/EngineMaterials/DefaultNormal.DefaultNormal') if normal else blanco()
    props = {'parameter_name': nombre, 'texture': textura}
    if normal:
        props['sampler_type'] = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    elif dato:
        props['sampler_type'] = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
        # la textura por defecto tiene que ser también de máscaras, o el material entero no compila
        props['texture'] = EAL.load_asset(f'{BASE}/Texturas/T_102_Hoja_Nogal_mascara_X')
    return nodo(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y, **props)


def escalar(m, nombre, valor, x, y):
    return nodo(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=nombre, default_value=valor)


def vector(m, nombre, valor, x, y):
    return nodo(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=nombre, default_value=unreal.LinearColor(*valor))


def custom(m, codigo, entradas, tipo, x, y):
    n = nodo(m, unreal.MaterialExpressionCustom, x, y)
    lista = []
    for nombre, _ in entradas:
        e = unreal.CustomInput()
        e.set_editor_property('input_name', nombre)
        lista.append(e)
    n.set_editor_property('inputs', lista)
    n.set_editor_property('output_type', tipo)
    n.set_editor_property('code', codigo)
    for nombre, (origen, salida) in entradas:
        unir(origen, salida, n, nombre)
    return n


def maestro(nombre, mezcla=None, dos_caras=False):
    m = material(nombre, mezcla, dos_caras)
    uv0 = nodo(m, unreal.MaterialExpressionTextureCoordinate, -1300, 0)
    uvp = vector(m, 'UVT', (1, 1, 0, 0), -1300, 120)
    uv = custom(m, 'return UV * T.rg + float2(T.b, A);',
                [('UV', (uv0, '')), ('T', (uvp, '')), ('A', (uvp, 'A'))], unreal.CustomMaterialOutputType.CMOT_FLOAT2, -1000, 40)
    base = muestra(m, 'BaseTex', -600, -200)
    normal = muestra(m, 'NormalTex', -600, 250, normal=True)
    ao = muestra(m, 'AOTex', -600, -620)
    for t in (base, normal, ao):
        unir(uv, '', t, 'UVs')
    tinte = vector(m, 'Tint', (1, 1, 1, 1), -600, -380)
    color = custom(m, 'return B * T * lerp(1.0, A, F);',
                   [('B', (base, 'RGB')), ('T', (tinte, '')), ('A', (ao, 'R')), ('F', (escalar(m, 'AOStrength', 0, -600, -460), ''))],
                   unreal.CustomMaterialOutputType.CMOT_FLOAT3, -200, -300)
    sacar(color, '', TIPO.MP_BASE_COLOR)
    nrm = custom(m, 'return normalize(float3(N.xy * S, N.z));',
                 [('N', (normal, 'RGB')), ('S', (escalar(m, 'NormalStrength', 1, -600, 420), ''))],
                 unreal.CustomMaterialOutputType.CMOT_FLOAT3, -200, 250)
    sacar(nrm, '', TIPO.MP_NORMAL)
    sacar(escalar(m, 'Roughness', .8, -600, 500), '', TIPO.MP_ROUGHNESS)
    sacar(escalar(m, 'Metallic', 0, -600, 580), '', TIPO.MP_METALLIC)
    tc1 = nodo(m, unreal.MaterialExpressionTextureCoordinate, -600, 800, coordinate_index=1)
    tc2 = nodo(m, unreal.MaterialExpressionTextureCoordinate, -600, 900, coordinate_index=2)
    emi = custom(m, 'return E + C * float3(A.x, A.y, B.x) * H;',
                 [('E', (vector(m, 'Emission', (0, 0, 0, 1), -600, 660), '')), ('C', (color, '')), ('A', (tc1, '')), ('B', (tc2, '')),
                  ('H', (escalar(m, 'Horneada', 0, -600, 1000), ''))], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -200, 700)
    sacar(emi, '', TIPO.MP_EMISSIVE_COLOR)
    if mezcla == unreal.BlendMode.BLEND_MASKED:
        sacar(base, 'A', TIPO.MP_OPACITY_MASK)
    if mezcla == unreal.BlendMode.BLEND_TRANSLUCENT:
        m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        sacar(escalar(m, 'Opacity', .3, -600, 1100), '', TIPO.MP_OPACITY)
    if nombre in ('M_Lucero','M_Aparcamiento'):
        # El nivel almacena la luz difusa en UV1/2. Simular el brillo del
        # techo sobre las superficies pulidas incluso fuera de luces moviles.
        rug = custom(m, 'return clamp(R + V*(0.45-sqrt(saturate(dot(C,float3(.299,.587,.114))))),.14,.98);',
                     [('C',(base,'RGB')), ('R',(escalar(m,'Acabado',.55,-1250,1300),'')),
                      ('V',(escalar(m,'Variacion',.16,-1250,1400),''))],
                     unreal.CustomMaterialOutputType.CMOT_FLOAT1,-850,1300)
        sacar(rug,'',TIPO.MP_ROUGHNESS)
        brillo = custom(m, '''
// Coordenadas en metros desde el origen de la tienda.
float3 room = (P - float3(660,-23800,0)) * .01;
float indoor = smoothstep(12.8,13.7,room.x);
float3 ray = reflect(-ViewDir, Surf);
float rim = 1-saturate(dot(ViewDir,Surf));
float up = saturate(.48+.52*Surf.z);
float key = saturate(dot(Surf,float3(.48,-.38,.79)));
float contact = .36+.64*saturate(room.z*3.2);
float3 bounce = lerp(float3(.64,.74,.91),float3(1,.87,.69),indoor);
float3 fill = bounce * Fill * contact * (.19+.54*up+.65*key);
float3 indirect = Albedo * fill + Lit * float3(.025,.061,.095);
// Proyectar el rayo reflejado sobre las filas de luminarias. Suavizar
// los bordes segun la rugosidad y limitar el efecto al recinto.
float2 hit = room.xy + ray.xy * (lerp(7.94,5.94,indoor)-room.z)/max(.08,ray.z);
float2 stepL = lerp(float2(5.5,12),float2(5.5,7),indoor);
float2 center = float2(lerp(3.5,16.5,indoor),18);
float2 cell = round((hit-center)/stepL);
float2 delta = abs(hit-center-cell*stepL);
float width = .08+R*R*4.5;
float2 box = saturate((float2(.18,.75)+width-delta)/(width*1.6));
float edge = min(min(hit.y,36-hit.y),min(hit.x,37-hit.x));
float lamp = box.x*box.y*saturate(edge)*smoothstep(.12,.42,ray.z);
float gloss = (1-R)*(1-R);
float3 env = float3(1,.88,.68)*(.11+.58*saturate(ray.z)+lamp*4.6*gloss);
float3 spec = env * Gain * gloss * (.48+1.6*rim*rim);
return Lit + indirect + spec;
''', [('Lit',(emi,'')), ('R',(rug,'')), ('Albedo',(color,'')),
      ('P',(nodo(m,unreal.MaterialExpressionWorldPosition,-950,1900),'')),
      ('Fill',(escalar(m,'Rebote',.65,-950,2000),'')),
      ('Surf',(nodo(m,unreal.MaterialExpressionPixelNormalWS,-900,1600),'')),
      ('ViewDir',(nodo(m,unreal.MaterialExpressionCameraVectorWS,-900,1700),'')),
      ('Gain',(escalar(m,'Reflejo',.35,-900,1800),''))],
      unreal.CustomMaterialOutputType.CMOT_FLOAT3,-100,1400)
        if nombre == 'M_Aparcamiento':
            # Farolas a 3.26 m, simetricas respecto al centro de la tienda.
            # Solo se evalua en los materiales del aparcamiento.
            brillo = custom(m, '''
float3 p = (WorldPos-float3(660,-23800,0))*.01;
float mask = 1-smoothstep(12.3,13.4,p.x);
float side = abs(p.y-18);
float dy = (side>12.3 ? 15.0 : 9.6)-side;
float3 L = float3(10.6-p.x, p.y<18 ? -dy : dy,3.26-p.z);
float d2 = dot(L,L);
float3 dir = L*rsqrt(max(.002,d2));
float3 warm = float3(1,.63,.29);
float fall = saturate(1-d2/52);
float pool = 26*fall*fall/(2+d2);
float ndl = saturate(dot(N,dir));
float3 reflection = reflect(-V,N);
float shine = saturate(dot(reflection,dir));
float glint = exp2((shine-1)*lerp(150,9,R));
float3 light = warm*pool*(C*(.075+.93*ndl)+glint*(1-R)*.64);
float shadow = 1;
if (Kind<1.5) {
    // Huella de la carroceria girada y contacto de las bases de las farolas.
    float2 q = p.xy-float2(7.42,9.37);
    float2 localCar = float2(dot(q,float2(.982,.189)),dot(q,float2(-.189,.982)));
    float2 dist = max(abs(localCar)-float2(.65,1.71),0);
    shadow = 1-.74*(1-smoothstep(.04,.65,length(dist)));
    shadow *= .32+.68*smoothstep(.08,.38,length(L.xy));
    light *= 1.38;
} else if (Kind<2.5) {
    // Lona mate con luz rasante en los pliegues y sombra en el bajo.
    float grazing = 1-saturate(dot(N,V));
    float cloth = (.06+.94*grazing*grazing)*(.18+.82*ndl);
    light += float3(.36,.43,.55)*cloth*saturate(p.z*2.7);
    light += C*float3(.65,.77,1.05)*saturate(dot(N,float3(-.6,.65,.46)));
} else if (Kind<3.5) {
    // Reflejo ancho del escaparate sobre los tubos cromados.
    float window = smoothstep(.16,.88,reflection.x)*saturate(1-abs(reflection.z-.2)*1.8);
    light += float3(1,.76,.43)*window*1.35 + warm*.11*saturate(N.z+.35);
} else {
    // Luz interior de la linterna sobre la chapa y los montantes.
    light += warm*exp2(-d2*10)*(.65+2.6*ndl);
}
return lerp(BaseLight,(BaseLight+light)*shadow,mask);
''', [('BaseLight',(brillo,'')),('C',(color,'')),('R',(rug,'')),
      ('WorldPos',(nodo(m,unreal.MaterialExpressionWorldPosition,120,2040),'')),
      ('N',(nodo(m,unreal.MaterialExpressionPixelNormalWS,120,2160),'')),
      ('V',(nodo(m,unreal.MaterialExpressionCameraVectorWS,120,2280),'')),
      ('Kind',(escalar(m,'TipoExterior',1,120,2420),''))],
      unreal.CustomMaterialOutputType.CMOT_FLOAT3,490,1660)
        sacar(brillo,'',TIPO.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    return m


def puerta():
    m = material('M_Puerta')
    base = muestra(m, 'BaseTex', -600, -200)
    normal = muestra(m, 'NormalTex', -600, 100, normal=True)
    mascara = muestra(m, 'MaskTex', -600, 400, dato=True)
    realce = escalar(m, 'Realce', 1, -600, -320)
    color = custom(m, 'return B * lerp(R, 1.0, Metal);', [('B', (base, 'RGB')), ('R', (realce, '')), ('Metal', (mascara, 'A'))],
                   unreal.CustomMaterialOutputType.CMOT_FLOAT3, -200, -200)
    sacar(color, '', TIPO.MP_BASE_COLOR)
    sacar(normal, 'RGB', TIPO.MP_NORMAL)
    rugoso = custom(m, 'return lerp(R, B, G);', [('R', (mascara, 'R')), ('G', (mascara, 'G')), ('B', (mascara, 'B'))],
                    unreal.CustomMaterialOutputType.CMOT_FLOAT1, -200, 400)
    sacar(rugoso, '', TIPO.MP_ROUGHNESS)
    sacar(mascara, 'A', TIPO.MP_METALLIC)
    MEL.recompile_material(m)
    return m


def agua():
    m = material('M_Agua', unreal.BlendMode.BLEND_TRANSLUCENT, True)
    m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m.set_editor_property('screen_space_reflections', True)
    pos = nodo(m, unreal.MaterialExpressionWorldPosition, -900, 0)
    t = nodo(m, unreal.MaterialExpressionTime, -900, 150)
    olas = custom(m, '''float2 p = P.xy * 0.01;
float2 g = 0;
g += float2(0.8, 0.6) * cos(dot(p, float2(0.8, 0.6)) * 3.1 + T * 1.3) * 0.020;
g += float2(-0.5, 0.86) * cos(dot(p, float2(-0.5, 0.86)) * 4.7 + T * 1.9) * 0.014;
g += float2(0.2, -0.98) * cos(dot(p, float2(0.2, -0.98)) * 9.0 + T * 2.6) * 0.008;
return normalize(float3(-g, 1));''', [('P', (pos, '')), ('T', (t, ''))], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -500, 0)
    sacar(olas, '', TIPO.MP_NORMAL)
    sacar(vector(m, 'Tint', (.006, .02, .022, 1), -500, -200), '', TIPO.MP_BASE_COLOR)
    sacar(escalar(m, 'Roughness', .03, -500, 250), '', TIPO.MP_ROUGHNESS)
    sacar(escalar(m, 'Opacity', .55, -500, 330), '', TIPO.MP_OPACITY)
    MEL.recompile_material(m)
    return m


def lampara():
    """Las lámparas antiguas del mapa: el brillo de cada vértice va en uv0.x y su color en el color de vértice."""
    m = material('M_Lampara', dos_caras=True)
    vc = nodo(m, unreal.MaterialExpressionVertexColor, -600, 0)
    uv = nodo(m, unreal.MaterialExpressionTextureCoordinate, -600, 150)
    emi = custom(m, 'return C * UV.x * float3(2.7, 2.35, 1.9) * F;',
                 [('C', (vc, '')), ('UV', (uv, '')), ('F', (escalar(m, 'Fuerza', 20, -600, 260), ''))],
                 unreal.CustomMaterialOutputType.CMOT_FLOAT3, -200, 50)
    sacar(emi, '', TIPO.MP_EMISSIVE_COLOR)
    sacar(vc, '', TIPO.MP_BASE_COLOR)
    MEL.recompile_material(m)
    return m


VENTANAL = r'''
// La sala fingida detrás de cada ventanal (puerto de Ventanal.shader). Todo en ejes de Unity, en metros.
float3 p = float3(PosL.y, PosL.z, PosL.x) * 0.01;
float3 ro = float3(CamL.y, CamL.z, CamL.x) * 0.01;
float3 d = normalize(p - ro);
if (d.z <= 0.001) return float3(0.0012, 0.0011, 0.0006);
d.x = abs(d.x) < 1e-4 ? 1e-4 : d.x; d.y = abs(d.y) < 1e-4 ? 1e-4 : d.y;
const float ANCHO = 2.1, ALTO = 2.7, FONDO = 9.0;
#define AZAR(n) frac(sin((Semilla + 1) * 12.9898 + (n) * 78.233) * 43758.5453)
float3 ca[8], cb[8];
for (int k = 0; k < 8; k++)
{
    float dx = (AZAR(k) - .5) * .7, dz = (AZAR(k + 9) - .5) * .9;
    float pu = (AZAR(21) - .5) * 1.6;
    if (k < 4)
    {
        float4 xs = float4(-1.25, 1.0, -.9, 1.35), zs = float4(2.6, 3.9, 6.0, 6.5);
        float2 c = float2(xs[k] + dx, zs[k] + dz);
        ca[k] = float3(c.x - .19, 0, c.y - .19); cb[k] = float3(c.x + .19, ALTO, c.y + .19);
    }
    else if (k == 4) { ca[k] = float3(-ANCHO, 0, 7.4); cb[k] = float3(pu - .55, ALTO, 7.55); }
    else if (k == 5) { ca[k] = float3(pu + .55, 0, 7.4); cb[k] = float3(ANCHO, ALTO, 7.55); }
    else if (k == 6) { ca[k] = float3(pu - .55, 2.1, 7.4); cb[k] = float3(pu + .55, ALTO, 7.55); }
    else { float2 c = float2((AZAR(31) - .5) * 1.8, 4.3 + AZAR(32) * 2); ca[k] = float3(c.x - .24, 0, c.y - .22); cb[k] = float3(c.x + .24, .52, c.y + .22); }
}
float tx = ((d.x > 0 ? ANCHO : -ANCHO) - p.x) / d.x;
float ty = ((d.y > 0 ? ALTO : 0) - p.y) / d.y;
float tz = (FONDO - p.z) / d.z;
float t = min(tx, min(ty, tz));
float3 n = t == tx ? float3(-sign(d.x), 0, 0) : t == ty ? float3(0, -sign(d.y), 0) : float3(0, 0, -1);
int cual = -1;
float3 inv = 1 / d;
for (int k = 0; k < 8; k++)
{
    float3 t0 = (ca[k] - p) * inv, t1 = (cb[k] - p) * inv;
    float3 lo = min(t0, t1), hi = max(t0, t1);
    float entra = max(lo.x, max(lo.y, lo.z)), sale = min(hi.x, min(hi.y, hi.z));
    if (entra <= .001 || entra > sale || entra >= t) continue;
    t = entra; cual = k;
    n = lo.x >= lo.y && lo.x >= lo.z ? float3(-sign(d.x), 0, 0) : lo.y >= lo.z ? float3(0, -sign(d.y), 0) : float3(0, 0, -sign(d.z));
}
float3 h = p + d * t;
float lod = clamp(log2((length(p - ro) + t) * 1.3), 0, 6);
bool suelo = cual < 0 && n.y > .5, techo = cual < 0 && n.y < -.5;
float3 albedo = suelo ? Texture2DSampleLevel(Moqueta, MoquetaSampler, h.xz * .926, lod).rgb * float3(.86, .78, .55)
    : techo ? Texture2DSampleLevel(Placas, PlacasSampler, h.xz * 2, lod).rgb
    : Texture2DSampleLevel(Papel, PapelSampler, float2(abs(n.x) > .5 ? h.z : h.x, h.y) * 2, lod).rgb;
if (cual == 7) albedo = float3(.5, .46, .28);
float luz = .016;
float3 emite = 0;
for (int k = 0; k < 3; k++)
{
    float on = k == 1 ? 1 : step(.4, AZAR(40 + k));
    float zt = k == 0 ? 1.6 : k == 1 ? 4.6 : 8.4;
    if (techo && abs(h.x) < .34 && abs(h.z - zt - .07) < .07) emite = float3(1, .93, .68) * (on > 0 ? 1.7 : .05);
    if (on <= 0) continue;
    float3 L = float3(clamp(h.x, -.3, .3), ALTO - .03, zt + .07) - h;
    float d2 = dot(L, L), largo = sqrt(d2);
    float3 ld = L / largo;
    float directa = saturate(dot(n, ld)) * saturate(ld.y + .2) / (1 + d2 * .45);
    if (directa > .004)
    {
        ld.x = abs(ld.x) < 1e-4 ? 1e-4 : ld.x; ld.z = abs(ld.z) < 1e-4 ? 1e-4 : ld.z;
        float3 o2 = h + n * .01, i2 = 1 / ld;
        for (int j = 0; j < 8; j++)
        {
            float3 t0 = (ca[j] - o2) * i2, t1 = (cb[j] - o2) * i2;
            float3 lo = min(t0, t1), hi = max(t0, t1);
            float entra = max(lo.x, max(lo.y, lo.z)), sale = min(hi.x, min(hi.y, hi.z));
            if (entra > .001 && entra <= sale && entra < largo) { directa *= .12; break; }
        }
    }
    luz += directa * Fuerza + .06 * Fuerza / (1 + d2 * .35);
}
float2 rincon = float2(ANCHO - abs(h.x), min(h.y, ALTO - h.y));
float ao = (abs(n.x) > .5 ? 1 : saturate(.45 + rincon.x * 1.4)) * (abs(n.y) > .5 ? 1 : saturate(.45 + rincon.y * 1.4));
float3 col = albedo * luz * ao * float3(1, .94, .76) + emite;
float fresnel = pow(1 - saturate(dot(float3(0, 0, -1), normalize(ro - p))), 4);
col = col * (1 - fresnel * .6) + float3(.035, .03, .016) * fresnel + float3(.0012, .0011, .0006);
return col * Brillo;
'''


def ventanal():
    m = material('M_Ventanal', sin_luz=True)
    pos = nodo(m, unreal.MaterialExpressionLocalPosition, -900, 0)
    cam = nodo(m, unreal.MaterialExpressionCameraPositionWS, -1100, 150)
    caml = nodo(m, unreal.MaterialExpressionTransformPosition, -900, 150,
                transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,
                transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    unir(cam, '', caml, '')
    texs = {n: nodo(m, unreal.MaterialExpressionTextureObjectParameter, -900, 300 + 150 * i, parameter_name=n, texture=blanco())
            for i, n in enumerate(('Papel', 'Moqueta', 'Placas'))}
    entradas = [('PosL', (pos, '')), ('CamL', (caml, ''))] + [(n, (t, '')) for n, t in texs.items()]
    entradas += [('Semilla', (escalar(m, 'Semilla', 0, -900, 800), '')), ('Fuerza', (escalar(m, 'Fuerza', 1.3, -900, 880), '')),
                 ('Brillo', (escalar(m, 'Brillo', 22, -900, 960), ''))]
    c = custom(m, VENTANAL, entradas, unreal.CustomMaterialOutputType.CMOT_FLOAT3, -300, 200)
    sacar(c, '', TIPO.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    return m


def portal():
    """El velo de los pasos imposibles. El juego le pone la vista del otro lado y mueve Remolino."""
    m = material('M_Portal', unreal.BlendMode.BLEND_TRANSLUCENT, True, sin_luz=True)
    uv = nodo(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    sp = nodo(m, unreal.MaterialExpressionScreenPosition, -900, 120)
    vista = nodo(m, unreal.MaterialExpressionTextureSampleParameter2D, -300, 100, parameter_name='Vista', texture=blanco())
    fuerza = escalar(m, 'Fuerza', 0, -900, 250)
    t = nodo(m, unreal.MaterialExpressionTime, -900, 350)
    giro = custom(m, '''float2 c = UV - 0.5;
float r = length(c);
float a = atan2(c.y, c.x) + F * (0.55 - r) * 9 + T * 0.35 * F;
float2 q = float2(cos(a), sin(a)) * r;
return S + (q - c) * F * 0.35;''', [('UV', (uv, '')), ('S', (sp, '')), ('F', (fuerza, '')), ('T', (t, ''))],
                  unreal.CustomMaterialOutputType.CMOT_FLOAT2, -600, 100)
    unir(giro, '', vista, 'UVs')
    color = custom(m, 'return V * B;', [('V', (vista, 'RGB')), ('B', (escalar(m, 'Brillo', 1, -600, 320), ''))],
                   unreal.CustomMaterialOutputType.CMOT_FLOAT3, 0, 100)
    sacar(color, '', TIPO.MP_EMISSIVE_COLOR)
    sacar(escalar(m, 'Opacity', 0, -300, 350), '', TIPO.MP_OPACITY)
    MEL.recompile_material(m)
    return m


def luminaria_materiales(padres):
    """Caja, reflector y tubo de las luminarias. El tubo brilla según su dato por instancia."""
    m = material('M_Tubo')
    luz = nodo(m, unreal.MaterialExpressionPerInstanceCustomData, -600, 0, data_index=0, const_default_value=0.0)
    catodo = nodo(m, unreal.MaterialExpressionPerInstanceCustomData, -600, 100, data_index=1, const_default_value=0.0)
    emi = custom(m, '''float punta = saturate((abs(Z) - 30.0) / 24.0);
return L * float3(30, 29, 24) + C * punta * float3(14, 4.5, 1.2);''',
                 [('L', (luz, '')), ('C', (catodo, '')),
                  ('Z', (custom(m, 'return P.y;', [('P', (nodo(m, unreal.MaterialExpressionLocalPosition, -900, 250), ''))],
                                unreal.CustomMaterialOutputType.CMOT_FLOAT1, -600, 250), ''))],
                 unreal.CustomMaterialOutputType.CMOT_FLOAT3, -250, 80)
    sacar(emi, '', TIPO.MP_EMISSIVE_COLOR)
    sacar(nodo(m, unreal.MaterialExpressionConstant3Vector, -350, -150, constant=unreal.LinearColor(.35, .36, .33, 1)), '', TIPO.MP_BASE_COLOR)
    sacar(nodo(m, unreal.MaterialExpressionConstant, -350, 320, r=.18), '', TIPO.MP_ROUGHNESS)
    MEL.recompile_material(m)
    instancia('MI_LumCaja', padres['base'], {'vec': {'Tint': (.55, .54, .48)}, 'esc': {'Roughness': .45}}, {})
    instancia('MI_LumReflector', padres['base'], {'vec': {'Tint': (.75, .75, .72)}, 'esc': {'Roughness': .32, 'Metallic': 1}}, {})


def instancia(nombre, padre, e, tex):
    ruta = f'{BASE}/Materiales/{nombre}'
    mi = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else ATOOLS.create_asset(
        nombre, BASE + '/Materiales', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, padre)
    for k, v in e.get('tex', {}).items():
        if v in tex:
            MEL.set_material_instance_texture_parameter_value(mi, k, tex[v])
    for k, v in e.get('vec', {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*(list(v) + [1])[:4]))
    if 'uv' in e:
        MEL.set_material_instance_vector_parameter_value(mi, 'UVT', unreal.LinearColor(*e['uv']))
    for k, v in e.get('esc', {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    return mi



def acabados_lucero(datos, tex):
    import re
    normales = {}
    for ruta in sorted((RAIZ/'Content/BG/Texturas').glob('*_N.uasset')):
        clave = re.sub(r'^T_[0-9]+_', '', ruta.stem).split('_nor')[0]
        normales[clave] = ruta.stem
    grupos = [
        (.89,0,.08,'438 439 442 465 469 474 485 489 500 501 507 512 514 525 527 537 538 539 543 554 572'),
        (.66,0,.21,'444 448 455 458 461 471 484 487 508 523 524 535 576 577 578 580 581'),
        (.43,0,.42,'451 452 459 460 463 466 478 479 497 504 505 511 513 519 528 530 536 542 552 553 556 579'),
        (.32,0,.46,'445 447 449 450 456 470 472 473 475 477 480 481 483 486 490 491 492 498 499 531 532 533 540 551 555 557'),
        (.24,0,.55,'446 493 494 495 496 509 517 520 529 534 550 564 565 566 567 568 569 570 573 574 575'),
        (.39,.45,.75,'464 482 502 510 515 518 521 522 526 544 545 546 547 548 558'),
        (.28,.82,1.1,'462 488'), (.21,.94,2.1,'454')]
    perfiles = {int(k):(r,m,g) for r,m,g,ids in grupos for k in ids.split()}
    for i in range(438,582):
        e = datos['materiales'][str(i)]
        if e['padre'] != 'base' or 'Emission' in e['vec']:
            continue
        r,m,g = perfiles.get(i,(.51,0,.3))
        e['padre']='lucero'
        # La luz de los objetos procede de UV1/2 y es casi nula en
        # el cromado, la lona del coche y el fondo de las estanterias.
        fill = .88
        if i in (438,439,443,444,458,465,470,471,473,474): fill=.13
        if i in (500,501): fill,r,g=3.1,.71,.46
        if i in (544,545,546,547,548,551): fill=1.45
        if i==454: fill,r,g=.72,.23,2.4
        if i==464: fill,r,g=1.4,.34,1.05
        if i==461: fill,r,g=.44,.86,.08
        if i==473: r,g=.35,1.05
        tipos = {443:1,465:1,500:2,501:2,454:3,548:4,549:4}
        if i in tipos:
            e['padre']='parking'
            e['esc']['TipoExterior']=tipos[i]
        if i==549: e['vec']['Emission']=[32,19,7]
        if i==548: fill,r,g=2.15,.42,1.18
        if i==501: fill,r,g=4.25,.78,.26
        if i==500: fill,r,g=3.45,.58,.55
        if i==465: r,g=.83,.14
        e['esc']['Rebote']=fill
        t=e['tex']
        e['esc'].update(Acabado=r, Metallic=m, Reflejo=g, Variacion=.23 if t else 0)
        if i in (454,464):
            e['vec']['Tint'] = [.56,.55,.51] if i==454 else [.026,.024,.021]
        clave = re.sub(r'^T_[0-9]+_', '', t.get('BaseTex','')).split('_diff')[0]
        if clave in normales:
            n=normales[clave]
            if n not in tex:
                tex[n]=EAL.load_asset(BASE+'/Texturas/'+n)
            t['NormalTex']=n
            e['esc']['NormalStrength']=1.04
        yield i,e


def materiales(datos, tex):
    padres = {'base': maestro('M_Base'), 'recortada': maestro('M_Recortada', unreal.BlendMode.BLEND_MASKED, True),
              'vidrio': maestro('M_Vidrio', unreal.BlendMode.BLEND_TRANSLUCENT, True), 'puerta': puerta(), 'agua': agua(),
              'lampara': lampara(), 'ventanal': ventanal(), 'portal': portal()}
    padres['lucero'] = maestro('M_Lucero')
    padres['parking'] = maestro('M_Aparcamiento')
    list(acabados_lucero(datos, tex))
    luminaria_materiales(padres)
    salida = {}
    with unreal.ScopedSlowTask(len(datos['materiales']), 'Materiales') as tarea:
        for n, e in datos['materiales'].items():
            tarea.enter_progress_frame(1)
            salida[int(n)] = instancia(f'MI_{int(n):04d}', padres[e['padre']], e, tex)
    papel_nivel0(datos, tex)
    log('materiales', len(salida))
    return salida


# ------------------------------------------------------------------ papel del Nivel 0
# Cuánto de cerca se está de las piscinas (0 lejos, 1 a menos de 6 m; empieza a notarse a 30 m).
# Rectángulos (X mín, Y mín, X máx, Y máx) en cm de Unreal de las cuatro zonas con agua.
HUMEDAD = """float4 R[4] = { float4(5260, 10400, 10260, 15400), float4(5760, -4600, 10060, -2400),
                float4(8060, 4360, 9460, 5300), float4(-340, 10000, 1000, 10900) };
float d = 1e9;
for (int i = 0; i < 4; i++) d = min(d, length(max(max(R[i].xy - P.xy, P.xy - R[i].zw), 0.0)));
return saturate((3000.0 - d) / 2400.0);"""


def papel_nivel0(datos, tex):
    """Las paredes amarillas clásicas, con la humedad que sube al acercarse a las piscinas, y su rodapié.
    El dibujo se coloca por la posición en el mundo, en metros, sin depender de las UV de cada malla."""
    f1, f2, f3 = (unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT2,
                  unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    m = material('M_PapelNivel0')
    pos = nodo(m, unreal.MaterialExpressionWorldPosition, -1500, 0)
    nrm = nodo(m, unreal.MaterialExpressionVertexNormalWS, -1500, 150)
    muestras = []
    for i, (nombre, textura, ancho, alto) in enumerate((('Papel', 'T_PapelNivel0_D', .77, .688), ('Manchas', 'T_PapelManchas_X', 6.0, 6.0))):
        uv = custom(m, f'float3 p = P * 0.01; float u = abs(N.x) > abs(N.y) ? p.y : p.x; return float2(u / {ancho}, -p.z / {alto});',
                    [('P', (pos, '')), ('N', (nrm, ''))], f2, -1100, i * 300)
        t = muestra(m, nombre, -800, i * 300, dato=nombre == 'Manchas')
        t.set_editor_property('texture', tex[textura])
        unir(uv, '', t, 'UVs')
        muestras.append(t)
    humedad = custom(m, HUMEDAD, [('P', (pos, ''))], f1, -800, 650)
    color = custom(m, """float3 c = pow(saturate(T), 1.0 / 2.2);
float z = P.z * 0.01;
c *= 1.0 + 0.09 * (M.r - 0.5) + 0.05 * (M.b - 0.5);
c *= lerp(float3(1, 1, 1), float3(0.96, 0.934, 1.0), H);
float cerco = saturate((M.g - 0.40) * 3.2);
float abajo = saturate(1.0 - z / (0.35 + 1.15 * H));
c = lerp(c, float3(118, 100, 44) / 255.0, min(abajo * (0.35 + cerco) * 1.1, 0.75) * H);
c = lerp(c, float3(150, 128, 58) / 255.0, cerco * saturate((M.r - 0.45) * 3.0) * 0.6 * H);
c = lerp(c, float3(96, 80, 34) / 255.0, saturate(1.0 - z / 0.22) * M.b * 0.9 * H);
return pow(saturate(c), 2.2) * Tono;""",
                   [('T', (muestras[0], 'RGB')), ('M', (muestras[1], 'RGB')), ('H', (humedad, '')), ('P', (pos, '')),
                    ('Tono', (escalar(m, 'Tono', 1.0, -800, 800), ''))], f3, -300, 200)
    sacar(color, '', TIPO.MP_BASE_COLOR)
    sacar(escalar(m, 'Roughness', .65, -300, 450), '', TIPO.MP_ROUGHNESS)
    MEL.recompile_material(m)

    z = material('M_ZocaloNivel0')
    pos = nodo(z, unreal.MaterialExpressionWorldPosition, -900, 0)
    color = custom(z, 'return pow(lerp(float3(168, 148, 84), float3(112, 95, 48), H) / 255.0, 2.2);',
                   [('H', (custom(z, HUMEDAD, [('P', (pos, ''))], f1, -600, 0), ''))], f3, -300, 0)
    sacar(color, '', TIPO.MP_BASE_COLOR)
    sacar(escalar(z, 'Roughness', .55, -300, 200), '', TIPO.MP_ROUGHNESS)
    MEL.recompile_material(z)

    rodapies = {i for a in datos['actores'] if 'Rodapie' in a['ruta'] for i in a.get('mats', ())}
    cambiados = []
    for n, e in datos['materiales'].items():
        padre = m if e.get('tex', {}).get('BaseTex') == 'T_126_Papel_D' else z if int(n) in rodapies else None
        if padre is None:
            continue
        mi = EAL.load_asset(f'{BASE}/Materiales/MI_{int(n):04d}')
        MEL.set_material_instance_parent(mi, padre)
        MEL.update_material_instance(mi)
        cambiados.append(int(n))
    log('papel del Nivel 0 en', cambiados)


# ------------------------------------------------------------------ mallas
def mallas_importadas():
    salida = {}
    for ruta in EAL.list_assets(BASE + '/Mallas', recursive=True, include_folder=False):
        nombre = ruta.rsplit('.', 1)[-1]
        a = EAL.load_asset(ruta)
        if isinstance(a, unreal.StaticMesh):
            clave = nombre.split('_')[-1]
            if clave.startswith('G'):
                salida[int(clave[1:])] = a
    return salida


def importar_mallas(datos):
    log('importando mallas', len(datos['mallas']))
    importar([FUENTE / 'escena.glb'], BASE + '/Mallas')
    mallas = mallas_importadas()
    log('mallas importadas', len(mallas), 'de', len(datos['mallas']))
    mats = datos['materiales']
    translucidas, con_colision = set(), set()
    for a in datos['actores']:
        for c in a.get('colisiones', []):
            if 'malla' in c:
                con_colision.add(c['malla'])
        if 'malla' in a and any(m >= 0 and mats[str(m)]['padre'] in ('vidrio', 'agua', 'portal') for m in a['mats']):
            translucidas.add(a['malla'])
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    with unreal.ScopedSlowTask(len(mallas), 'Preparando mallas') as tarea:
        for n, sm in mallas.items():
            tarea.enter_progress_frame(1)
            bs = smes.get_lod_build_settings(sm, 0)
            bs.set_editor_property('generate_lightmap_u_vs', False)    # el segundo canal es la luz horneada
            bs.set_editor_property('use_full_precision_u_vs', True)
            bs.set_editor_property('max_lumen_mesh_cards', 24)
            smes.set_lod_build_settings(sm, 0, bs)
            ns = sm.get_editor_property('nanite_settings')
            ns.set_editor_property('enabled', n not in translucidas)
            if n in con_colision:
                # La colisión de una malla Nanite sale de su versión de reserva: que sea la original.
                ns.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
                ns.set_editor_property('fallback_percent_triangles', 1.0)
                sm.get_editor_property('body_setup').set_editor_property(
                    'collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            smes.set_nanite_settings(sm, ns, True)
    EAL.save_directory(BASE + '/Mallas', only_if_is_dirty=False, recursive=True)


# ------------------------------------------------------------------ escena
def vec(v):
    return unreal.Vector(*v)


def colocar(eas, t):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, vec(t['p']), unreal.Rotator())
    q = unreal.Quat(*t['q'])
    a.set_actor_transform(unreal.Transform(vec(t['p']), q.rotator(), vec(t['s'])), False, False)
    return a


def bloquear(comp, movil, nombre):
    comp.set_collision_profile_name('BlockAllDynamic' if movil else 'BlockAll')
    comp.set_editor_property('component_tags', [unreal.Name(nombre)])


def montar_actores(datos, mallas, mats):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cubo = EAL.load_asset('/Engine/BasicShapes/Cube')
    por_id = {a['id']: a for a in datos['actores']}
    moviles = set()
    for a in datos['actores']:                  # la lista va de padres a hijos
        if a.get('guiones') or a['padre'] in moviles:
            moviles.add(a['id'])
    hechos, cajas, colisiones_malla = {}, 0, 0
    with unreal.ScopedSlowTask(len(datos['actores']), 'Montando la escena') as tarea:
        for a in datos['actores']:
            tarea.enter_progress_frame(1)
            movil = a['id'] in moviles
            actor = colocar(eas, a['t'])
            actor.set_actor_label(a['nombre'])
            partes = a['ruta'].split('/')
            actor.set_folder_path('/'.join(partes[:2]))
            etiquetas = [unreal.Name(f"u{a['id']}")]
            if not a['activo']:
                etiquetas.append(unreal.Name('inactivo'))
            actor.set_editor_property('tags', etiquetas)
            comp = actor.static_mesh_component
            comp.set_mobility(unreal.ComponentMobility.MOVABLE if movil else unreal.ComponentMobility.STATIC)
            comp.set_collision_profile_name('NoCollision')
            propia = False
            if 'malla' in a and a['malla'] in mallas:
                sm = mallas[a['malla']]
                comp.set_static_mesh(sm)
                for i, s in enumerate(sm.get_editor_property('static_materials')):
                    hueco = str(s.get_editor_property('material_slot_name'))
                    sub = int(hueco[1:]) if hueco[1:].isdigit() else i
                    if sub < len(a['mats']) and a['mats'][sub] in mats:
                        comp.set_material(i, mats[a['mats'][sub]])
                if not a.get('visible'):
                    comp.set_visibility(False)
                for c in a.get('colisiones', []):
                    if c.get('malla') == a['malla'] and not propia:
                        bloquear(comp, movil, a['nombre'])
                        propia = True
                        colisiones_malla += 1
            hechos[a['id']] = actor
            if a['padre'] in hechos:
                actor.attach_to_actor(hechos[a['padre']], '', unreal.AttachmentRule.KEEP_WORLD,
                                      unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
            for c in a.get('colisiones', []):
                if 'caja' in c:
                    t, sm = c['caja'], cubo
                    cajas += 1
                elif c['malla'] != a.get('malla') and c['malla'] in mallas:
                    t, sm = a['t'], mallas[c['malla']]
                    colisiones_malla += 1
                else:
                    continue
                t = dict(t, s=[t['s'][0], t['s'][1], t['s'][2]])
                k = colocar(eas, t)
                k.set_actor_label('Col_' + a['nombre'])
                k.set_folder_path('Colision/' + partes[0])
                k.set_editor_property('tags', [unreal.Name(f"c{a['id']}")])
                kc = k.static_mesh_component
                kc.set_mobility(unreal.ComponentMobility.MOVABLE if movil else unreal.ComponentMobility.STATIC)
                kc.set_static_mesh(sm)
                kc.set_visibility(False)
                kc.set_cast_shadow(False)
                bloquear(kc, movil, a['nombre'])
                k.attach_to_actor(actor, '', unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                                  unreal.AttachmentRule.KEEP_WORLD, False)
    log('actores', len(hechos), 'cajas', cajas, 'colisiones de malla', colisiones_malla)


def luces(datos):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for l in datos['luces']:
        foco = l['tipo'] == 'Spot'
        q = unreal.Quat(*l['t']['q']).rotator()
        a = eas.spawn_actor_from_class(unreal.SpotLight if foco else unreal.PointLight, vec(l['t']['p']), q)
        a.set_actor_label(l['nombre'])
        a.set_folder_path('Luces')
        c = a.get_component_by_class(unreal.LightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', unreal.LightUnits.LUMENS)
        c.set_editor_property('intensity', l['intensidad'] * 65.0)
        c.set_editor_property('attenuation_radius', l['alcance'] * 100.0)
        col = l['color']
        c.set_light_color(unreal.LinearColor(col[0], col[1], col[2], 1))
        if foco:
            c.set_editor_property('outer_cone_angle', l['angulo'] / 2)
            c.set_editor_property('inner_cone_angle', l['anguloInterior'] / 2)
    log('luces', len(datos['luces']))


def ambiente():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_editor_property('unbound', True)
    s = ppv.get_editor_property('settings')
    for k, v in (('auto_exposure_min_brightness', 3.4), ('auto_exposure_max_brightness', 6.1),
                 ('auto_exposure_bias', -.1), ('auto_exposure_speed_up', 1.5), ('auto_exposure_speed_down', .8),
                 ('bloom_intensity', .45), ('vignette_intensity', .45), ('film_grain_intensity', .08),
                 ('color_saturation', unreal.Vector4(1, 1, 1, 1.02)), ('scene_fringe_intensity', .1), ('motion_blur_amount', 0.0),
                 ('lumen_final_gather_quality', 2.0), ('lumen_scene_lighting_quality', 1.0), ('lumen_scene_detail', 1.0),
                 ('lumen_reflection_quality', 1.0)):
        s.set_editor_property('override_' + k, True)
        s.set_editor_property(k, v)
    ppv.set_editor_property('settings', s)


def montar():
    datos = json.loads((FUENTE / 'montaje.json').read_text(encoding='utf-8'))
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    pedido = RAIZ / 'Saved' / 'rehacer_todo'
    if pedido.exists() and EAL.does_directory_exist(BASE):
        EAL.delete_directory(BASE)
        pedido.unlink()
    tex = texturas()
    EAL.save_directory(BASE + '/Texturas', only_if_is_dirty=True, recursive=True)
    if not mallas_importadas() if EAL.does_directory_exist(BASE + '/Mallas') else True:
        importar_mallas(datos)
    mats = materiales(datos, tex)
    EAL.save_directory(BASE + '/Materiales', only_if_is_dirty=False, recursive=True)
    if not EAL.does_directory_exist(BASE + '/Luminaria'):
        importar([RAIZ / 'Fuente' / 'luminaria.glb'], BASE + '/Luminaria')
        EAL.save_directory(BASE + '/Luminaria', only_if_is_dirty=False, recursive=True)

    niveles = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if EAL.does_asset_exist('/Game/Nivel0/Nivel0'):
        EAL.delete_asset('/Game/Nivel0/Nivel0')
    if not niveles.new_level('/Game/Nivel0/Nivel0'):
        raise RuntimeError('No se pudo crear el nivel')
    montar_actores(datos, mallas_importadas(), mats)
    luces(datos)
    ambiente()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    juego = json.loads((RAIZ / 'Content' / 'Datos' / 'juego.json').read_text(encoding='utf-8'))
    x, y, z = juego['_inicio']['p']
    eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(z * 100, x * 100, y * 100 + 100), unreal.Rotator())
    niveles.save_current_level()
    log('LISTO')


try:
    montar()
    (RAIZ / 'Saved' / 'montar.ok').write_text('ok')
except Exception:
    unreal.log_error('MONTAR FALLO ' + traceback.format_exc())
    (RAIZ / 'Saved' / 'montar.ok').write_text(traceback.format_exc())
unreal.SystemLibrary.quit_editor()
