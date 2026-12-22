# Junta los fotogramas de trepar.py (vista del jugador y vista exterior) en un MP4.
#   py Blender/Trepar/montar_video.py <carpeta de fotogramas> <salida.mp4>
import glob, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

BLENDER = r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
TITULOS = [('escalon', 'Caja de 0,45 m: subir de una zancada'),
           ('mesa', 'Mesa de 0,80 m: apoyar las manos e impulsarse'),
           ('alto', 'Mueble de 1,20 m: saltar, agarrarse y trepar'),
           ('salto', 'Sin nada delante: salto corto')]

CODIFICAR = '''
import bpy, glob, os, sys
entrada, salida = sys.argv[sys.argv.index('--') + 1:]
fotos = sorted(glob.glob(os.path.join(entrada, '*.png')))
sc = bpy.context.scene
se = sc.sequence_editor_create()
tira = se.strips.new_image('video', fotos[0], 1, 1)
for f in fotos[1:]:
    tira.elements.append(os.path.basename(f))
sc.frame_start, sc.frame_end = 1, len(fotos)
sc.render.fps = 30
sc.render.resolution_x, sc.render.resolution_y = 1500, 580
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'
ajustes = sc.render.image_settings
if hasattr(ajustes, 'media_type'):
    ajustes.media_type = 'VIDEO'
ajustes.file_format = 'FFMPEG'
sc.render.ffmpeg.format = 'MPEG4'
sc.render.ffmpeg.codec = 'H264'
sc.render.ffmpeg.constant_rate_factor = 'HIGH'
sc.render.filepath = salida
bpy.ops.render.render(animation=True)
'''


def main(carpeta, salida):
    negrita = ImageFont.truetype(r'C:\Windows\Fonts\segoeuib.ttf', 22)
    normal = ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf', 17)
    with tempfile.TemporaryDirectory() as tmp:
        n = 0
        for clip, titulo in TITULOS:
            ojos = sorted(glob.glob(os.path.join(carpeta, clip + '_*_ojos.png')))
            for ruta in ojos:
                lienzo = Image.new('RGB', (1500, 580), (18, 17, 14))
                lienzo.paste(Image.open(ruta).convert('RGB'), (0, 40))
                lienzo.paste(Image.open(ruta.replace('_ojos.png', '_fuera.png')).convert('RGB'), (960, 40))
                d = ImageDraw.Draw(lienzo)
                d.text((12, 5), titulo, font=negrita, fill=(240, 232, 205))
                for x, texto in ((12, 'Lo que ve el jugador'), (972, 'Vista desde fuera')):
                    d.text((x, 550), texto, font=normal, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
                lienzo.save(os.path.join(tmp, f'{n:05d}.png'))
                n += 1
        guion = os.path.join(tmp, 'codificar.py')
        with open(guion, 'w', encoding='utf-8') as f:
            f.write(CODIFICAR)
        subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', guion, '--',
                        tmp, os.path.abspath(salida)], check=True, stdout=subprocess.DEVNULL)
    print('VIDEO', salida, n, 'fotogramas')


if __name__ == '__main__':
    main(*sys.argv[1:3])
