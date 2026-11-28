"""Собирает assets/polaroid.webp: фото вставляется в окошко пустого поляроида.
Работает в двойном разрешении: нужны assets/src/photo_2x.png и polaroid-blank_2x.png
(их делает tools/upscale.py из photo.png и polaroid-blank.webp).
Края окошка — мягкая (антиалиасная) маска по яркости, без порога, поэтому без «ступенек».
Чтобы поменять фото: положи новое в assets/src/photo.png (наклон ~10° против часовой),
запусти tools/upscale.py, затем  python3 tools/build_polaroid.py"""
from PIL import Image
import numpy as np

K = 2                                   # рабочий масштаб относительно исходников
PHOTO_CENTER = (204 * K, 212 * K)       # центр фото внутри photo_2x.png
WINDOW_CENTER = (328.3 * K, 305.9 * K)  # центр окошка в polaroid-blank_2x.png

base = Image.open('assets/src/polaroid-blank_2x.png').convert('RGBA')
sr = Image.open('assets/src/photo_2x.png').convert('RGBA')
plain = Image.open('assets/src/photo.png').convert('RGBA').resize(sr.size, Image.LANCZOS)
# 65% нейросеть + 35% обычный ресайз: чётко, но без «пластикового» лица
photo = Image.blend(sr, plain, .35)
photo.putalpha(sr.getchannel('A'))

ox = round(WINDOW_CENTER[0] - PHOTO_CENTER[0]); oy = round(WINDOW_CENTER[1] - PHOTO_CENTER[1])
layer = Image.new('RGBA', base.size, (0, 0, 0, 255))          # чёрное окошко как было
layer.alpha_composite(photo, (max(ox, 0), max(oy, 0)), (max(-ox, 0), max(-oy, 0)))

b = np.asarray(base).astype('float32'); l = np.asarray(layer).astype('float32')
lum = b[..., :3].mean(2)
a = np.clip((210 - lum) / 190, 0, 1)[..., None]               # 1 в окошке, 0 на белой рамке, плавно на краю
rgb = b[..., :3] * (1 - a) + l[..., :3] * a
out = Image.fromarray(np.dstack([rgb, b[..., 3]]).clip(0, 255).astype('uint8'), 'RGBA')

# холст с центром в центре рамки; тень по краям плавно гасим
cx, cy, hw, hh = 335.5 * K, 338.5 * K, 340 * K, 345 * K
canvas = Image.new('RGBA', (2 * hw, 2 * hh), (0, 0, 0, 0))
canvas.paste(out, (round(hw - cx), round(hh - cy)))
al = np.asarray(canvas.getchannel('A')).astype('float32')
yy, xx = np.mgrid[0:2 * hh, 0:2 * hw]
edge = np.minimum.reduce([xx, 2 * hw - 1 - xx, yy, 2 * hh - 1 - yy])
canvas.putalpha(Image.fromarray((al * np.clip(edge / (90 * K), 0, 1)).astype('uint8')))
canvas.save('assets/polaroid.webp', quality=93, method=6)
print(canvas.size)
