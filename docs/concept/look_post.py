# Turns look_scene.py's linear render (.npy) into the concept picture: exposure, bloom, tone map, grade, grain, HUD.
#   python -I -B look_post.py in.npy out.png --style B [--no-hud] [--label "B  ANIMATED FEATURE"]
# These are the passes the engine would run each frame (bloom, tone map, grade, vignette); the HUD is a placeholder layout.
import sys, math
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont, ImageFilter

args = sys.argv[1:]
src, dst = args[0], args[1]
def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default
STYLE = opt('--style', 'B')
HUD = '--no-hud' not in args
LABEL = opt('--label')

GRADE = {
    'A': dict(key=0.150, bloom=0.50, sat=0.96, contrast=1.12, shadow=(0.90, 1.00, 1.10), high=(1.08, 1.00, 0.90), grain=0.030, vig=0.42, ca=1.5),
    'B': dict(key=0.150, bloom=0.50, sat=1.16, contrast=1.08, shadow=(0.96, 1.00, 1.06), high=(1.03, 1.00, 0.97), grain=0.010, vig=0.26, ca=0.6),
    'C': dict(key=0.200, bloom=0.22, sat=1.22, contrast=1.06, shadow=(1.0, 1.0, 1.0), high=(1.0, 1.0, 1.0), grain=0.0, vig=0.14, ca=0.0),
}[STYLE]

lin = np.load(src)[..., :3].astype(np.float32)
lin = np.nan_to_num(lin, nan=0.0, posinf=100.0, neginf=0.0)
H, W, _ = lin.shape
k = W / 2400.0                                   # every size below is in 2400-wide pixels

lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
key = float(np.median(lum)) / 0.72        # the median is the ground, whatever is burning on it
lin *= min(GRADE['key'] / key, float(opt('--max-exposure', '1e9')))
print('POST key', round(key, 4), 'exposure x', round(GRADE['key'] / key, 3), 'pct', [round(float(v), 3) for v in np.percentile(lum, (5, 25, 50, 75, 95, 99))])

def blur(img, sigma):
    return ndimage.gaussian_filter(img, sigma=(sigma, sigma, 0), mode='nearest')

# bloom: what is brighter than white spills, at four radii
bright = np.clip(lin - 1.0, 0.0, 60.0)
small = bright[::2, ::2]
acc = np.zeros_like(small)
for sigma, wgt in ((2.5, 0.50), (7, 0.34), (20, 0.22), (56, 0.14)):
    acc += blur(small, sigma * k) * wgt
acc = np.repeat(np.repeat(acc, 2, axis=0), 2, axis=1)[:H, :W]
acc = blur(acc, 1.0)
streak = ndimage.gaussian_filter(np.clip(small - 6.0, 0, 60), sigma=(1.2 * k, 70 * k, 0), mode='nearest')
streak = np.repeat(np.repeat(streak, 2, axis=0), 2, axis=1)[:H, :W]
lin = lin + acc * GRADE['bloom'] + streak * (0.20 if STYLE != 'C' else 0.0) * np.array([0.7, 0.85, 1.0], np.float32)

def aces(x):
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0)

img = aces(lin * 0.9)
l = (img @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
img = l + (img - l) * GRADE['sat']
img = np.clip((img - 0.5) * GRADE['contrast'] + 0.5, 0.0, 1.0)
sh, hi = np.array(GRADE['shadow'], np.float32), np.array(GRADE['high'], np.float32)
img = img * (sh + (hi - sh) * l)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
img *= (1.0 - GRADE['vig'] * np.clip(r2 - 0.25, 0, 2) * 0.55)[..., None]
img = np.clip(img, 0.0, 1.0)
srgb = np.where(img <= 0.0031308, img * 12.92, 1.055 * np.power(img, 1 / 2.4) - 0.055)
if GRADE['ca'] > 0:                              # the red and blue images a hair larger and smaller
    def rescale(ch, f):
        im = Image.fromarray((ch * 255).astype(np.uint8))
        nw, nh = int(round(W * f)), int(round(H * f))
        im = im.resize((nw, nh), Image.BICUBIC)
        ox, oy = (nw - W) // 2, (nh - H) // 2
        if f >= 1:
            return np.asarray(im.crop((ox, oy, ox + W, oy + H)), np.float32) / 255
        out = Image.new('L', (W, H))
        out.paste(im.resize((W, H), Image.BICUBIC))
        return np.asarray(out, np.float32) / 255
    f = GRADE['ca'] * k / W * 2
    srgb[..., 0] = rescale(srgb[..., 0], 1 + f)
if GRADE['grain'] > 0:
    rng = np.random.default_rng(3)
    srgb = srgb + rng.normal(0, GRADE['grain'], (H, W, 1)).astype(np.float32) * (1.0 - 0.5 * srgb)
out = Image.fromarray((np.clip(srgb, 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGBA')

# ------------------------------------------------------------------ HUD (placeholder layout and font)
def font(size, bold=True):
    for name, var in (('bahnschrift.ttf', b'Bold Condensed' if bold else b'SemiBold Condensed'), ('impact.ttf', None), ('arialbd.ttf', None)):
        try:
            f = ImageFont.truetype('C:/Windows/Fonts/' + name, max(6, int(size * k)))
            if var:
                try:
                    f.set_variation_by_name(var)
                except Exception:
                    pass
            return f
        except Exception:
            continue
    return ImageFont.load_default()

def S(v):
    return int(round(v * k))

PC = {'orange': (255, 122, 26), 'blue': (40, 150, 255), 'yellow': (255, 208, 30), 'lime': (150, 255, 46)}

def glow_layer(draw_fn, radius, strength=1.0):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    g = layer.filter(ImageFilter.GaussianBlur(radius * k))
    if strength != 1.0:
        a = g.getchannel('A').point(lambda v: min(255, int(v * strength)))
        g.putalpha(a)
    return g, layer

def paste(fn, glow=0, strength=1.5):
    global out
    if glow:
        g, layer = glow_layer(fn, glow, strength)
        out = Image.alpha_composite(out, g)
        out = Image.alpha_composite(out, layer)
    else:
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        fn(ImageDraw.Draw(layer))
        out = Image.alpha_composite(out, layer)

def text_out(d, xy, s, f, fill, stroke=(8, 10, 16, 235), sw=3, anchor='la'):
    d.text((S(xy[0]), S(xy[1])), s, font=f, fill=fill, stroke_width=max(1, S(sw)), stroke_fill=stroke, anchor=anchor)

if HUD:
    # squad plates, top left
    squad = [('orange', 'P1', 'BRICK', 0.82, 0.6), ('blue', 'P2', 'VOLT', 0.64, 1.0), ('yellow', 'P3', 'EMBER', 0.93, 0.25), ('lime', 'P4', 'BOOMER', 0.38, 0.8)]
    def plates(d):
        for i, (c, tag, name, hp, sh) in enumerate(squad):
            x, y = 40 + i * 198, 34
            col = PC[c]
            d.rounded_rectangle((S(x), S(y), S(x + 186), S(y + 62)), S(12), fill=(10, 12, 20, 170), outline=(*col, 255), width=max(1, S(3)))
            d.rounded_rectangle((S(x + 8), S(y + 8), S(x + 54), S(y + 54)), S(8), fill=(*col, 255))
            d.text((S(x + 31), S(y + 31)), tag, font=font(26), fill=(10, 12, 20, 255), anchor='mm')
            d.text((S(x + 64), S(y + 5)), name, font=font(24), fill=(245, 248, 255, 255))
            d.rounded_rectangle((S(x + 64), S(y + 34), S(x + 176), S(y + 46)), S(5), fill=(40, 44, 58, 230))
            d.rounded_rectangle((S(x + 64), S(y + 34), S(x + 64 + 112 * hp), S(y + 46)), S(5), fill=(255, 70, 80, 255) if hp < 0.4 else (90, 240, 120, 255))
            d.rounded_rectangle((S(x + 64), S(y + 49), S(x + 64 + 112 * sh), S(y + 55)), S(3), fill=(120, 210, 255, 255))
    paste(plates)

    # wave and boss, top centre
    def wave(d):
        cx = 1200
        text_out(d, (cx, 30), 'WAVE 7 / 12', font(40), (255, 255, 255, 255), anchor='ma')
        d.rounded_rectangle((S(cx - 330), S(86), S(cx + 330), S(112)), S(10), fill=(10, 12, 20, 190), outline=(255, 60, 150, 255), width=max(1, S(3)))
        d.rounded_rectangle((S(cx - 324), S(92), S(cx - 324 + 648 * 0.71), S(106)), S(6), fill=(255, 50, 140, 255))
        for i in range(1, 6):
            xx_ = cx - 324 + 648 * i / 6
            d.line((S(xx_), S(90), S(xx_), S(108)), fill=(10, 12, 20, 255), width=max(1, S(3)))
        text_out(d, (cx, 116), 'GOREMAW  THE  UNPAID', font(24), (255, 190, 225, 255), anchor='ma', sw=2)
    paste(wave, glow=10, strength=1.2)

    # score, combo, pause, top right
    def score(d):
        text_out(d, (2258, 28), '48,250', font(46), (255, 214, 60, 255), anchor='ra')
        d.regular_polygon((S(2292), S(56), S(20)), 6, rotation=30, fill=(255, 200, 40, 255), outline=(120, 70, 0, 255))
        text_out(d, (2258, 84), 'x24', font(58), (255, 255, 255, 255), anchor='ra')
        text_out(d, (2140, 104), 'COMBO', font(24), (255, 130, 60, 255), anchor='ra', sw=2)
        d.rounded_rectangle((S(2040), S(152), S(2258), S(162)), S(5), fill=(40, 44, 58, 230))
        d.rounded_rectangle((S(2040), S(152), S(2040 + 218 * 0.62), S(162)), S(5), fill=(255, 130, 60, 255))
        d.rounded_rectangle((S(2322), S(30), S(2372), S(80)), S(10), fill=(10, 12, 20, 170), outline=(230, 235, 245, 255), width=max(1, S(3)))
        d.rectangle((S(2337), S(43), S(2344), S(67)), fill=(230, 235, 245, 255))
        d.rectangle((S(2350), S(43), S(2357), S(67)), fill=(230, 235, 245, 255))
    paste(score, glow=8, strength=1.0)

    # sticks and action buttons
    def sticks(d):
        for cx, cy, kx, ky, col in ((300, 800, 34, -22, (255, 255, 255)), (2060, 800, 52, -30, PC['orange'])):
            d.ellipse((S(cx - 150), S(cy - 150), S(cx + 150), S(cy + 150)), fill=(10, 12, 20, 70), outline=(*col, 150), width=max(1, S(4)))
            d.ellipse((S(cx + kx - 66), S(cy + ky - 66), S(cx + kx + 66), S(cy + ky + 66)), fill=(*col, 120), outline=(255, 255, 255, 230), width=max(1, S(4)))
        for (bx, by, r, col, lab, frac) in ((1820, 620, 62, (255, 122, 26), 'RAGE', 0.7), (1960, 540, 62, (255, 214, 60), 'NADE', 1.0), (2130, 520, 62, (120, 210, 255), 'DASH', 1.0), (2290, 600, 62, (230, 235, 245), 'SWAP', 1.0)):
            d.ellipse((S(bx - r), S(by - r), S(bx + r), S(by + r)), fill=(10, 12, 20, 150), outline=(*col, 110), width=max(1, S(5)))
            d.arc((S(bx - r), S(by - r), S(bx + r), S(by + r)), -90, -90 + 360 * frac, fill=(*col, 255), width=max(1, S(6)))
            d.text((S(bx), S(by)), lab, font=font(26), fill=(*col, 255), anchor='mm')
    paste(sticks, glow=6, strength=0.8)

    # weapon and ammo, bottom centre
    def weapon(d):
        x, y = 1010, 978
        d.rounded_rectangle((S(x), S(y), S(x + 380), S(y + 70)), S(12), fill=(10, 12, 20, 180), outline=(255, 122, 26, 255), width=max(1, S(3)))
        d.text((S(x + 18), S(y + 6)), 'THE ACCOUNTANT', font=font(26), fill=(255, 190, 120, 255))
        d.text((S(x + 18), S(y + 36)), 'MINIGUN  LV 6', font=font(20, False), fill=(200, 205, 215, 255))
        d.text((S(x + 362), S(y + 35)), '412', font=font(48), fill=(255, 255, 255, 255), anchor='rm')
    paste(weapon)

    # numbers in the world
    def hits(d):
        for (x, y, s, size, col) in ((1340, 492, '86', 34, (255, 255, 255, 255)), (1505, 418, '86', 34, (255, 255, 255, 255)), (1690, 250, 'CRIT 1,240', 58, (255, 220, 50, 255)),
                                     (1470, 690, '31', 30, (255, 150, 60, 255)), (1580, 722, '31', 30, (255, 150, 60, 255)), (1392, 262, '210', 40, (120, 215, 255, 255)),
                                     (880, 420, '+250', 34, (255, 214, 60, 255))):
            text_out(d, (x, y), s, font(size), col, anchor='mm', sw=3)
    paste(hits, glow=7, strength=0.9)

if LABEL:
    def lab(d):
        d.rounded_rectangle((S(40), S(H / k - 84), S(76 + 15.5 * len(LABEL)), S(H / k - 30)), S(10), fill=(8, 10, 16, 215))
        d.text((S(58), S(H / k - 57)), LABEL, font=font(34), fill=(255, 255, 255, 255), anchor='lm')
    paste(lab)

out.convert('RGB').save(dst)
print('POST wrote', dst, out.size)
