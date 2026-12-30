"""Obrázok na zdieľanie z fotky článku (1200 x 630) s malým kreditom.
Použitie: python3 scripts/nahlad_foto.py            (všetky články)
          python3 scripts/nahlad_foto.py <slug>     (jeden článok)
Fotka a pole „kredit“ sa berú zo src/data/fotky.json. Výstup: public/og/<slug>.jpg"""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
F = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
data = json.load(open('src/data/fotky.json'))
for slug in (sys.argv[1:] or data):
    d = data[slug]
    im = ImageOps.fit(Image.open(f"public/foto/{d['src']}.jpg").convert('RGB'), (1200, 630), Image.LANCZOS, centering=(.5, d.get('stred', .5)))
    font = ImageFont.truetype(F, 18)
    t = 'Foto: ' + d['kredit']
    w = font.getlength(t)
    vrstva = Image.new('RGBA', im.size, (0, 0, 0, 0))
    k = ImageDraw.Draw(vrstva)
    k.rectangle((1200 - w - 32, 590, 1200, 630), fill=(10, 20, 30, 165))
    k.text((1200 - w - 16, 610), t, font=font, fill=(255, 255, 255, 235), anchor='lm')
    Image.alpha_composite(im.convert('RGBA'), vrstva).convert('RGB').save(f'public/og/{slug}.jpg', quality=88, optimize=True)
