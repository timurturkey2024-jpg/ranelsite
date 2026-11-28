"""Рисует реалистичный полупрозрачный скотч (рваные края, смятые блики, зерно)
в высоком разрешении -> assets/tape.png.  Запуск: python3 tools/make_tape.py"""
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np

rng = np.random.default_rng(11)
S = 4                              # суперсэмплинг для гладких краёв
W, H = 760, 250                    # итоговый размер
w, h = W * S, H * S
pad = 40 * S

def blur(img, r): return img.filter(ImageFilter.GaussianBlur(r))

# ---- форма: прямоугольник с зубчатыми торцами и чуть волнистыми кромками
def teeth(x, y0, y1, sign):
    pts, y = [], y0
    while y < y1:
        pts.append((x + sign * rng.uniform(6, 30) * S, y)); y += rng.uniform(14, 34) * S
    pts.append((x + sign * rng.uniform(6, 30) * S, y1)); return pts
L, R = pad, w - pad
top = [(x, pad + 4 * S * np.sin(x / (170 * S)) + rng.uniform(-1, 1) * S) for x in range(L, R, 20 * S)]
bot = [(x, h - pad + 4 * S * np.sin(x / (210 * S) + 1) + rng.uniform(-1, 1) * S) for x in range(R, L, -20 * S)]
poly = top + teeth(R, pad, h - pad, +1) + bot + teeth(L, h - pad, pad, -1)[::-1][::-1]
poly = top + [(R + (p[0] - R), p[1]) for p in teeth(R, pad, h - pad, +1)] + bot + \
       [p for p in reversed(teeth(L, pad, h - pad, -1))]
mask = Image.new('L', (w, h), 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
m = np.asarray(mask, dtype='float32') / 255

# ---- «клейкая» плёнка: шум, продольные разводы
def smooth_noise(cx, cy, amp=1.0):
    g = rng.random((h // cy + 3, w // cx + 3)).astype('float32')
    im = Image.fromarray((g * 255).astype('uint8')).resize(((w // cx + 3) * cx, (h // cy + 3) * cy), Image.BICUBIC)
    return np.asarray(im, dtype='float32')[:h, :w] / 255 * amp
streak = smooth_noise(260 * S // 4, 6 * S // 4)            # вытянутые вдоль ленты
film = .5 * streak + .5 * smooth_noise(60 * S // 4, 40 * S // 4)

# ---- блики и складки: короткие дугообразные «серпики», как на прозрачной плёнке
hi = Image.new('L', (w, h), 0); dk = Image.new('L', (w, h), 0)
dh, dd = ImageDraw.Draw(hi), ImageDraw.Draw(dk)
for _ in range(10):
    cx = rng.uniform(L + 40 * S, R - 40 * S); cy = rng.uniform(pad + 25 * S, h - pad - 25 * S)
    ln = rng.uniform(40, 130) * S; bend = rng.uniform(-.5, .5)
    ang = rng.uniform(-.6, .6) + rng.choice([0, 0, 1.2, -1.2])        # часть складок идёт поперёк
    t = np.linspace(-1, 1, 40)
    xs = cx + t * ln / 2 * np.cos(ang) - bend * (1 - t ** 2) * ln * .35 * np.sin(ang)
    ys = cy + t * ln / 2 * np.sin(ang) + bend * (1 - t ** 2) * ln * .35 * np.cos(ang)
    for i in range(len(t) - 1):                                         # сужающаяся к концам линия
        wd = max(1, int((1 - abs(t[i]) ** 1.5) * rng.uniform(2.2, 4.5) * S))
        dh.line([(xs[i], ys[i]), (xs[i + 1], ys[i + 1])], fill=int(rng.uniform(190, 255)), width=wd)
    dd.line(list(zip(xs + 3 * S, ys + 3 * S)), fill=int(rng.uniform(60, 120)), width=max(1, S))
hi = np.asarray(blur(hi, .9 * S / 2), dtype='float32') / 255
dk = np.asarray(blur(dk, 1.6 * S / 2), dtype='float32') / 255

# ---- кромка: тонкий светлый ободок по контуру + лёгкая тень снизу
inner = np.asarray(mask.filter(ImageFilter.MinFilter(2 * S + 1)), dtype='float32') / 255
rim_hi = np.asarray(blur(Image.fromarray(((m - inner).clip(0, 1) * 255).astype('uint8')), S * .6), dtype='float32') / 255
dn = np.clip(m - np.roll(m, -4 * S, axis=0), 0, 1)
dn[:, :L + 30 * S] = 0; dn[:, R - 30 * S:] = 0                          # без чёрточек на торцах
rim_dk = np.asarray(blur(Image.fromarray((dn * 255).astype('uint8')), S), dtype='float32') / 255

# ---- сборка слоёв: дымчатая плёнка -> блики -> тёмные складки (premultiplied «over»)
a0 = (0.13 + 0.10 * film) * m;               c0 = 200.0
ah = np.clip(0.95 * hi + 0.38 * rim_hi, 0, 1) * m; ch = 255.0
ad = np.clip(0.35 * dk + 0.30 * rim_dk, 0, 1) * m; cd = 24.0
a1 = a0 + ah * (1 - a0);   p1 = c0 * a0 * (1 - ah) + ch * ah
a2 = a1 + ad * (1 - a1);   p2 = p1 * (1 - ad) + cd * ad
col = p2 / np.maximum(a2, 1e-4)
grain = 0.9 + 0.2 * smooth_noise(max(1, S // 2), max(1, S // 2))
a_total = np.clip(a2 * grain, 0, 1) * m
out = np.dstack([col, col, col * .985, a_total * 255]).clip(0, 255).astype('uint8')
img = Image.fromarray(out, 'RGBA').crop((pad // 2, pad // 2, w - pad // 2, h - pad // 2))
img = img.resize((img.width // S * 1, img.height // S * 1), Image.LANCZOS)
img.save('assets/tape.png', optimize=True)
print(img.size)
