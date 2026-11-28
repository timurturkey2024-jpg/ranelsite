"""Повышение разрешения исходников нейросетью Real-ESRGAN (x2plus), CPU.
Нужны: pip install torch pillow numpy  и веса RealESRGAN_x2plus.pth
(https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.1).
Использование: python3 tools/upscale.py <веса.pth> <вход> <выход> [alpha|rgb] [проходов=1]
  rgb   — обычная картинка (альфа, если есть, растягивается бикубически)
  alpha — картинка = одноцветный рисунок с прозрачностью; апскейлим только альфа-канал"""
import sys, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image

class RDB(nn.Module):
    def __init__(s, nf=64, g=32):
        super().__init__()
        s.conv1 = nn.Conv2d(nf, g, 3, 1, 1); s.conv2 = nn.Conv2d(nf + g, g, 3, 1, 1)
        s.conv3 = nn.Conv2d(nf + 2 * g, g, 3, 1, 1); s.conv4 = nn.Conv2d(nf + 3 * g, g, 3, 1, 1)
        s.conv5 = nn.Conv2d(nf + 4 * g, nf, 3, 1, 1); s.act = nn.LeakyReLU(.2, True)
    def forward(s, x):
        x1 = s.act(s.conv1(x)); x2 = s.act(s.conv2(torch.cat((x, x1), 1)))
        x3 = s.act(s.conv3(torch.cat((x, x1, x2), 1))); x4 = s.act(s.conv4(torch.cat((x, x1, x2, x3), 1)))
        return s.conv5(torch.cat((x, x1, x2, x3, x4), 1)) * .2 + x
class RRDB(nn.Module):
    def __init__(s, nf=64, g=32):
        super().__init__(); s.rdb1, s.rdb2, s.rdb3 = RDB(nf, g), RDB(nf, g), RDB(nf, g)
    def forward(s, x): return s.rdb3(s.rdb2(s.rdb1(x))) * .2 + x
class Net(nn.Module):             # RealESRGAN_x2plus
    def __init__(s, nf=64, nb=23, g=32):
        super().__init__()
        s.conv_first = nn.Conv2d(12, nf, 3, 1, 1); s.body = nn.Sequential(*[RRDB(nf, g) for _ in range(nb)])
        s.conv_body = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_up1 = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_up2 = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_hr = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_last = nn.Conv2d(nf, 3, 3, 1, 1); s.act = nn.LeakyReLU(.2, True)
    def forward(s, x):
        f = s.conv_first(F.pixel_unshuffle(x, 2)); f = f + s.conv_body(s.body(f))
        f = s.act(s.conv_up1(F.interpolate(f, scale_factor=2, mode='nearest')))
        f = s.act(s.conv_up2(F.interpolate(f, scale_factor=2, mode='nearest')))
        return s.conv_last(s.act(s.conv_hr(f)))

def load(path):
    n = Net(); sd = torch.load(path, map_location='cpu'); n.load_state_dict(sd.get('params_ema', sd), strict=True)
    return n.eval()

@torch.no_grad()
def sr_rgb(net, img, tile=160, pad=12):
    """img: PIL RGB -> PIL RGB x2 (по тайлам, чтобы не съесть память)"""
    a = np.asarray(img, dtype='float32') / 255; h, w = a.shape[:2]
    H, W = h + (h % 2), w + (w % 2)
    a = np.pad(a, ((0, H - h), (0, W - w), (0, 0)), mode='edge')
    t = torch.from_numpy(a).permute(2, 0, 1)[None]
    out = torch.zeros(1, 3, H * 2, W * 2)
    for y in range(0, H, tile):
        for x in range(0, W, tile):
            y0, x0 = max(y - pad, 0), max(x - pad, 0); y1, x1 = min(y + tile + pad, H), min(x + tile + pad, W)
            ph, pw = (y1 - y0) % 2, (x1 - x0) % 2
            patch = t[:, :, y0:y1 + ph, x0:x1 + pw] if (y1 + ph <= H and x1 + pw <= W) else F.pad(t[:, :, y0:y1, x0:x1], (0, pw, 0, ph), mode='replicate')
            o = net(patch)[:, :, :(y1 - y0) * 2, :(x1 - x0) * 2]
            ty0, tx0 = (y - y0) * 2, (x - x0) * 2; th, tw = min(tile, H - y) * 2, min(tile, W - x) * 2
            out[:, :, y * 2:y * 2 + th, x * 2:x * 2 + tw] = o[:, :, ty0:ty0 + th, tx0:tx0 + tw]
    o = (out[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255).round().astype('uint8')[:h * 2, :w * 2]
    return Image.fromarray(o)

if __name__ == '__main__':
    wpath, src, dst = sys.argv[1:4]; mode = sys.argv[4] if len(sys.argv) > 4 else 'rgb'; passes = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    torch.set_num_threads(4); net = load(wpath)
    im = Image.open(src).convert('RGBA'); rgb, alpha = im.convert('RGB'), im.getchannel('A')
    if mode == 'alpha':
        a = alpha
        for _ in range(passes): a = sr_rgb(net, Image.merge('RGB', [a] * 3)).convert('L')
        col = np.asarray(im)[..., :3][np.asarray(alpha) > 128].mean(0)
        out = Image.new('RGBA', a.size, tuple(int(c) for c in col) + (0,)); out.putalpha(a)
    else:
        o = rgb
        for _ in range(passes): o = sr_rgb(net, o)
        out = o.convert('RGBA'); out.putalpha(alpha.resize(o.size, Image.BICUBIC))
    out.save(dst, optimize=True) if dst.endswith('.png') else out.save(dst, quality=95)
    print(dst, out.size)
