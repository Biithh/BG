from pathlib import Path
from PIL import Image, ImageDraw
V = Path(__file__).resolve().parent / 'Vistas'
n = sorted(p for p in V.glob('[1-9]_*.png'))
im = Image.new('RGB', (1600, 450 * ((len(n) + 1) // 2)))
for k, f in enumerate(n):
    x, y = (k % 2) * 800, (k // 2) * 450
    im.paste(Image.open(f).convert('RGB').resize((800, 450)), (x, y))
    ImageDraw.Draw(im).text((x + 8, y + 8), f.stem, fill=(255, 255, 255))
im.save(V / '_hoja.jpg', quality=90)
