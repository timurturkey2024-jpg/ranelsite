"""Водяные знаки на превью для заказчика.
  python3 tools/watermark.py <папка-с-png> <папка-выход> [текст]
1) едва заметная диагональная надпись повторяется по всей картинке (обрезкой не убрать);
2) подпись в метаданных PNG (Author / Copyright);
3) невидимая метка в младших битах синего канала + код превью — читается:  python3 tools/watermark.py --check файл.png
"""
import sys, os, hashlib, datetime
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
import numpy as np

FONT = 'assets/fonts/unbounded-700.ttf'
MAGIC = b'RNLWM1'

def visible(im, text, opacity=8):
    W, H = im.size
    size = max(14, W // 70)
    font = ImageFont.truetype(FONT, size)
    tile = Image.new('RGBA', (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    tw = d.textlength(text, font=font)
    stepx, stepy = int(tw + size * 6), int(size * 7)
    for row, y in enumerate(range(0, H * 2, stepy)):
        off = (row % 2) * stepx // 2
        for x in range(-stepx + off, W * 2, stepx):
            d.text((x, y), text, font=font, fill=(255, 255, 255, opacity))
    tile = tile.rotate(24, resample=Image.BICUBIC)
    tile = tile.crop((W // 2, H // 2, W // 2 + W, H // 2 + H))
    out = im.convert('RGBA'); out.alpha_composite(tile)
    # тот же текст тёмным — чтобы был виден и на светлых участках (обложки, рамка поляроида)
    dark = tile.copy(); a = np.array(dark); a[..., :3] = 0; a[..., 3] = (a[..., 3] * 0.8).astype('uint8')
    out.alpha_composite(Image.fromarray(a, 'RGBA'))
    return out.convert('RGB')

def hidden(im, payload: bytes):
    a = np.array(im).copy()
    data = MAGIC + len(payload).to_bytes(2, 'big') + payload
    bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8))
    b = a[..., 2].reshape(-1)
    reps = (b.size // bits.size)  # повторяем метку по всей картинке — переживёт обрезку
    full = np.tile(bits, reps)
    b[:full.size] = (b[:full.size] & 0xFE) | full
    a[..., 2] = b.reshape(a.shape[:2])
    return Image.fromarray(a)

def check(path):
    a = np.array(Image.open(path).convert('RGB'))[..., 2].reshape(-1) & 1
    by = np.packbits(a[: (a.size // 8) * 8]).tobytes()
    i = by.find(MAGIC)
    if i < 0: print('скрытая метка не найдена'); return
    n = int.from_bytes(by[i + 6:i + 8], 'big'); print('скрытая метка:', by[i + 8:i + 8 + n].decode('utf-8', 'replace'))
    print('метаданные:', Image.open(path).info.get('Copyright'))

if __name__ == '__main__':
    if sys.argv[1] == '--check': check(sys.argv[2]); sys.exit()
    src, dst = sys.argv[1], sys.argv[2]
    text = sys.argv[3] if len(sys.argv) > 3 else 'ПРЕВЬЮ · ДИЗАЙН ЗАЩИЩЁН · НЕ ДЛЯ ИСПОЛЬЗОВАНИЯ БЕЗ ОПЛАТЫ'
    os.makedirs(dst, exist_ok=True)
    date = datetime.date.today().isoformat()
    for f in sorted(os.listdir(src)):
        if not f.endswith('.png'): continue
        im = Image.open(os.path.join(src, f)).convert('RGB')
        code = hashlib.sha1(f'{f}{date}'.encode()).hexdigest()[:10].upper()
        im = visible(im, text)
        im = hidden(im, f'Ranel site design preview | {date} | {code} | unpaid preview, all rights reserved by the designer'.encode())
        meta = PngImagePlugin.PngInfo()
        meta.add_text('Author', 'Designer of the Ranel website')
        meta.add_text('Copyright', f'© {date[:4]} designer. Preview only, not for use without payment. ID {code}')
        meta.add_text('Comment', f'Preview ID {code}')
        im.save(os.path.join(dst, f), pnginfo=meta, optimize=True)
        print(f, code)
