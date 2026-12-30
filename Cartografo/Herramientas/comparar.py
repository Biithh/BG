"""Pone lado a lado las fotos del juego de Unity (Saved/Unity, panel F9) y las de Unreal. Sale Comparacion.png."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 800, 450
hoja = Image.new('RGB', (W * 2 + 8, H * 2 + 8), 'white')
letra = ImageFont.truetype('arialbd.ttf', 24)
for i, (sala, unity) in enumerate((('sillas', 'Saved/Unity/011.png'), ('sofas', 'Saved/Unity/012.png'))):
    for j, (rotulo, ruta) in enumerate((('UNITY (actual)', unity), ('UNREAL', f'Saved/Screenshots/WindowsEditor/{sala}.png'))):
        im = Image.open(ruta).convert('RGB')
        media = np.asarray(im).astype(float).mean(axis=(0, 1))
        print(sala, rotulo, 'brillo', round(float(media @ [.2126, .7152, .0722]), 1))
        t = im.resize((W, H), Image.LANCZOS)
        d = ImageDraw.Draw(t)
        d.rectangle((0, 0, d.textlength(rotulo, font=letra) + 20, 36), fill=(0, 0, 0))
        d.text((10, 5), rotulo, fill=(255, 255, 255), font=letra)
        hoja.paste(t, (j * (W + 8), i * (H + 8)))
hoja.save('Comparacion.png')
