"""Делает «рукописную» фактуру для сердечка: assets/src/heart_4x.png -> assets/heart-textured.png
(шершавые края, зерно, неравномерная плотность чернил). Запуск: python3 tools/texture_heart.py"""
from PIL import Image, ImageFilter
import numpy as np

K = 1                       # исходник уже увеличен нейросетью (4x), доп. ресайз не нужен
rng = np.random.default_rng(7)

def noise(h, w, cell):
    """гладкий шум: случайная сетка, растянутая бикубически"""
    g = rng.random((h // cell + 3, w // cell + 3)).astype('float32')
    im = Image.fromarray((g * 255).astype('uint8')).resize(
        ((w // cell + 3) * cell, (h // cell + 3) * cell), Image.BICUBIC)
    return np.asarray(im, dtype='float32')[:h, :w] / 255

src = Image.open('assets/src/heart_4x.png').convert('RGBA')
W, H = src.width * K, src.height * K
A = src.getchannel('A').resize((W, H), Image.LANCZOS).filter(ImageFilter.MaxFilter(3))  # чуть утолщаем штрих
a = np.asarray(A, dtype='float32') / 255

# 1) шершавые края: смещаем пиксели низкочастотным + мелким шумом
dx = (noise(H, W, 14) - .5) * 7 + (noise(H, W, 4) - .5) * 4
dy = (noise(H, W, 14) - .5) * 7 + (noise(H, W, 4) - .5) * 4
yy, xx = np.mgrid[0:H, 0:W]
a = a[np.clip((yy + dy).round().astype(int), 0, H - 1), np.clip((xx + dx).round().astype(int), 0, W - 1)]

# 2) чуть утолщаем и огрубляем границу порогом по шуму
a = np.asarray(Image.fromarray((a * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.6)), dtype='float32') / 255
edge_noise = noise(H, W, 3) * .5 + noise(H, W, 7) * .5
a = np.clip((a - 0.28 - (edge_noise - .5) * .55) * 3.2, 0, 1)

# 3) зерно бумаги / сухой маркер: мелкие «непрокрашенные» крапинки, сильнее в тонких местах
grain = noise(H, W, 2) * .6 + noise(H, W, 5) * .4
blotch = noise(H, W, 40)                         # крупные пятна плотности
density = .92 + .08 * blotch                     # где-то чернила бледнее
holes = np.clip((grain - (.34 + .12 * (1 - blotch))) * 7, 0, 1)
a = a * density * (.8 + .2 * holes)
# отдельные брызги рядом с линией
spl = (noise(H, W, 3) > .93) & (np.asarray(Image.fromarray((a * 255).astype('uint8')).filter(ImageFilter.MaxFilter(21))) > 40)
a = np.maximum(a, spl * .55 * noise(H, W, 2))

# 4) цвет: тёплый тёмно-серый, в «сухих» местах светлее
tone = (14 + (1 - a) * 22 + noise(H, W, 9) * 8).clip(0, 255)
out = np.dstack([tone, tone, tone * 0.98, a * 255]).astype('uint8')
Image.fromarray(out, 'RGBA').save('assets/heart-textured.png', optimize=True)
print(out.shape)
