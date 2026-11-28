"""Мел: чёткая форма из апскейла + возвращённое меловое зерно и шершавый край.
assets/src/chalk.png + chalk_4x.png -> assets/chalk.png.  Запуск: python3 tools/texture_chalk.py"""
from PIL import Image, ImageFilter
import numpy as np
rng = np.random.default_rng(5)
def noise(h, w, cell):
    g = rng.random((h // cell + 3, w // cell + 3)).astype('float32')
    im = Image.fromarray((g * 255).astype('uint8')).resize(((w // cell + 3) * cell, (h // cell + 3) * cell), Image.BICUBIC)
    return np.asarray(im, dtype='float32')[:h, :w] / 255

sr = Image.open('assets/src/chalk_4x.png').convert('RGBA')
lo = Image.open('assets/src/chalk.png').convert('RGBA')
W, H = sr.size
a_sr = np.asarray(sr.getchannel('A'), dtype='float32') / 255
a_lz = np.asarray(lo.getchannel('A').resize((W, H), Image.LANCZOS), dtype='float32') / 255
a = .62 * a_sr + .38 * a_lz                                   # форма + естественные пробелы оригинала

# шершавый край: небольшое смещение
dx = (noise(H, W, 6) - .5) * 3.2; dy = (noise(H, W, 6) - .5) * 3.2
yy, xx = np.mgrid[0:H, 0:W]
a = a[np.clip((yy + dy).round().astype(int), 0, H - 1), np.clip((xx + dx).round().astype(int), 0, W - 1)]

# зерно мела: мелкие непрокрашенные точки
grain = .55 * noise(H, W, 2) + .45 * noise(H, W, 4)
a = a * (.62 + .38 * np.clip((grain - .3) * 3.2, 0, 1))
a = np.clip((a - .06) * 1.12, 0, 1)

tone = (236 + 16 * (noise(H, W, 3) - .5)).clip(0, 255)
out = np.dstack([tone, tone, tone * .99, a * 255]).astype('uint8')
Image.fromarray(out, 'RGBA').save('assets/chalk.png', optimize=True)
print(out.shape)
