"""Собирает assets/polaroid.webp: фото (assets/src/photo.png) вставляется
в окошко пустого поляроида (assets/src/polaroid-blank.webp).
Чтобы поменять фото — положи новое на место assets/src/photo.png
(тот же наклон ~10° против часовой) и запусти:  python3 tools/build_polaroid.py
"""
from PIL import Image, ImageFilter
import numpy as np

# центр фото внутри photo.png и центр окошка в polaroid-blank.webp (в пикселях)
PHOTO_CENTER = (204, 212)
WINDOW_CENTER = (328.3, 305.9)
SCALE = 1.0

base = Image.open('assets/src/polaroid-blank.webp').convert('RGBA')
photo = Image.open('assets/src/photo.png').convert('RGBA')

# маска окошка = тёмная непрозрачная область, чуть расширенная
arr = np.array(base).astype(int)
lum = arr[..., :3].sum(2) / 3
mask = Image.fromarray((((lum < 60) & (arr[..., 3] > 250)) * 255).astype('uint8'))
mask = mask.filter(ImageFilter.MaxFilter(5))

if SCALE != 1.0:
    photo = photo.resize((round(photo.width * SCALE), round(photo.height * SCALE)), Image.LANCZOS)
ox = round(WINDOW_CENTER[0] - PHOTO_CENTER[0] * SCALE)
oy = round(WINDOW_CENTER[1] - PHOTO_CENTER[1] * SCALE)
layer = Image.new('RGBA', base.size, (0, 0, 0, 0))
layer.alpha_composite(photo, (max(ox, 0), max(oy, 0)), (max(-ox, 0), max(-oy, 0)))
layer.putalpha(Image.fromarray(np.minimum(np.array(layer.getchannel('A')), np.array(mask))))
base.alpha_composite(layer)

# холст с центром в центре рамки, тень на краях плавно гасим
cx, cy, hw, hh = 335.5, 338.5, 340, 345
out = Image.new('RGBA', (2 * hw, 2 * hh), (0, 0, 0, 0))
out.paste(base, (round(hw - cx), round(hh - cy)))
a = np.array(out.getchannel('A')).astype(float)
yy, xx = np.mgrid[0:2 * hh, 0:2 * hw]
edge = np.minimum.reduce([xx, 2 * hw - 1 - xx, yy, 2 * hh - 1 - yy])
a *= np.clip(edge / 90, 0, 1)
out.putalpha(Image.fromarray(a.astype('uint8')))
out.save('assets/polaroid.webp', quality=92)
print(out.size)
