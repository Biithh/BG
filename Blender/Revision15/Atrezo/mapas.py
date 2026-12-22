# ARM de Poly Haven (R oclusión, G rugosidad, B metal) -> mapa URP _ms.png (R metal, G oclusión, A lisura).
from pathlib import Path
from PIL import Image, ImageOps, ImageStat
R = Path(__file__).resolve().parents[3]; D = R / 'Assets' / 'Backrooms15' / 'Atrezo'
# El nivel tiene pocas sondas de reflejo: el metal puro saldría negro, así que se rebaja.
METAL = {'metal_trash_can': .5, 'metal_trash_can_rust': .5, 'korean_public_payphone_01': .5, 'power_box_01': .4}
for f in D.glob('*_arm_2k.jpg'): f.unlink()
for d in D.glob('*_diff_2k.jpg'):
    b = d.name.replace('_diff_2k.jpg', ''); f = next((R / 'Blender' / 'Recursos' / 'PolyHaven').glob(f'*/textures/{b}_arm_2k.jpg'))
    r, g, m = Image.open(f).convert('RGB').resize((1024, 1024), Image.LANCZOS).split(); k = METAL.get(b, 1)
    if ImageStat.Stat(r).mean[0] < 8: r = Image.new('L', r.size, 255)   # modelo sin oclusión (canal vacío)
    Image.merge('RGBA', (m.point(lambda v: int(v * k)), r, Image.new('L', r.size), ImageOps.invert(g))).save(D / (b + '_ms.png'))
