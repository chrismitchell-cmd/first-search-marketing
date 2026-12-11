"""Rebuilds the B-roll of "FSM Dec - Reel 6" (Progressive Dental Care story) in the First Search brand.

    python3 broll.py SOURCE.mov OUT.mp4          full reel
    python3 broll.py SOURCE.mov --stills DIR     key frames only, for review

Chris's on-camera parts, the audio and the script are untouched. From 8.77 s to 70.07 s (the B-roll) every frame is
replaced by new branded graphics, and the captions are redrawn word for word, with the same timing and style
(Poppins Bold caps, active word in blue) so they match the captions in the on-camera parts.
"""
import os, sys, math, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
F = os.path.join(REPO, 'gift-box/program-card/fonts/')
A = os.path.join(REPO, 'assets/img/')
W, H, FPS = 1080, 1920, 30
F0, F1 = 263, 2102            # first and last+1 source frame of the B-roll (8.767 s, 70.067 s)
FADE = 8                      # frames of cross-fade into and out of the on-camera parts

PURPLE, DEEP, SKY, AQUA, ROYAL = (37, 7, 98), (26, 4, 70), (50, 153, 213), (114, 204, 216), (23, 79, 162)
WHITE, INK, LILAC, CAPBLUE = (255, 255, 255), (47, 46, 54), (227, 224, 242), (72, 152, 212)

def font(name, size): return ImageFont.truetype(F + name, size)
PB, PX, PS, IM, IS = 'Poppins-Bold.ttf', 'Poppins-ExtraBold.ttf', 'Poppins-SemiBold.ttf', 'Inter-Medium.otf', 'Inter-SemiBold.otf'

# ---------------------------------------------------------------- helpers
def ease(t): t = max(0., min(1., t)); return 1 - (1 - t) ** 3
def ramp(t, a, d=.35): return ease((t - a) / d)
def lerp(a, b, k): return a + (b - a) * k

def hgrad(w, h, stops=((0, AQUA), (1, ROYAL)), diag=False):
    g = Image.new('RGB', (w, h)); px = g.load()
    for y in range(h):
        for x in range(w):
            t = (x / max(1, w - 1)) * .65 + (y / max(1, h - 1)) * .35 if diag else x / max(1, w - 1)
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if p0 <= t <= p1:
                    k = (t - p0) / (p1 - p0 or 1); px[x, y] = tuple(round(a + (b - a) * k) for a, b in zip(c0, c1)); break
    return g

def rmask(w, h, r):
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255); return m

def gcard(w, h, r=40, bw=8, fill=WHITE):
    """White card with our aqua-to-royal gradient border (the website's gradient-frame card)."""
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    im.paste(hgrad(w, h, diag=True), (0, 0), rmask(w, h, r))
    im.paste(Image.new('RGB', (w - 2 * bw, h - 2 * bw), fill), (bw, bw), rmask(w - 2 * bw, h - 2 * bw, r - bw))
    return im

def shadowed(im, blur=30, dy=22, alpha=120):
    """Element with a soft dark shadow under it (on the purple background)."""
    pad = blur * 2; w, h = im.size
    out = Image.new('RGBA', (w + 2 * pad, h + 2 * pad + dy), (0, 0, 0, 0))
    sh = Image.new('L', out.size, 0); sh.paste(im.split()[3].point(lambda v: v * alpha // 255), (pad, pad + dy))
    out.paste(Image.new('RGBA', out.size, (8, 1, 30, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(im, (pad, pad)); return out, pad

def text_img(s, f, fill, spacing=0):
    b = f.getbbox(s); im = Image.new('RGBA', (b[2] - b[0] + 4 + spacing * len(s), b[3] - b[1] + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if spacing:
        x = 0
        for ch in s: d.text((x - b[0], -b[1] + 2), ch, font=f, fill=fill); x += d.textlength(ch, font=f) + spacing
    else: d.text((-b[0] + 2, -b[1] + 2), s, font=f, fill=fill)
    return im

def grad_text(s, f, stops=((0, AQUA), (.5, SKY), (1, ROYAL))):
    m = text_img(s, f, WHITE); g = hgrad(m.width, m.height, stops).convert('RGBA'); g.putalpha(m.split()[3]); return g

def chip(label, light=False):
    f = font(IS, 30); t = text_img(label.upper(), f, PURPLE if light else WHITE, spacing=5)
    w, h = t.width + 64, 66
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if light: im.paste(Image.new('RGB', (w, h), WHITE), (0, 0), rmask(w, h, 33))
    else: im.paste(hgrad(w, h), (0, 0), rmask(w, h, 33))
    im.alpha_composite(t, (32, (h - t.height) // 2)); return im

def plogo(stage, size=96, first=SKY, rest=WHITE):
    """first + stage name, the framework's logotype: Poppins ExtraBold, lower case."""
    f = font(PX, size); a = text_img('first', f, first); b = text_img(stage, f, rest)
    im = Image.new('RGBA', (a.width + b.width - 6, max(a.height, b.height)), (0, 0, 0, 0)); im.alpha_composite(a, (0, 0)); im.alpha_composite(b, (a.width - 6, 0)); return im

def contain(path, w, h):
    im = Image.open(path).convert('RGBA'); im.thumbnail((w, h), Image.LANCZOS); return im

def framed(path, w, h, r=44, bw=10):
    """Photo filling a w x h frame with the gradient border."""
    ph = Image.open(path).convert('RGB'); s = max((w - 2 * bw) / ph.width, (h - 2 * bw) / ph.height)
    ph = ph.resize((math.ceil(ph.width * s), math.ceil(ph.height * s)), Image.LANCZOS)
    ox, oy = (ph.width - (w - 2 * bw)) // 2, (ph.height - (h - 2 * bw)) // 2; ph = ph.crop((ox, oy, ox + w - 2 * bw, oy + h - 2 * bw))
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); im.paste(hgrad(w, h, diag=True), (0, 0), rmask(w, h, r))
    im.paste(ph, (bw, bw), rmask(w - 2 * bw, h - 2 * bw, r - bw)); return im

def icon_tile(name, label, size=200):
    """White tile with the sky ring and glow (website icon tiles), our icon inside, label under it."""
    t = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    t.paste(Image.new('RGB', (size, size), SKY), (0, 0), rmask(size, size, 44))
    t.paste(Image.new('RGB', (size - 12, size - 12), WHITE), (6, 6), rmask(size - 12, size - 12, 38))
    ic = contain(A + 'icons/' + name, int(size * .62), int(size * .62)); t.alpha_composite(ic, ((size - ic.width) // 2, (size - ic.height) // 2))
    glow = Image.new('RGBA', (size + 80, size + 80), (0, 0, 0, 0)); gm = Image.new('L', glow.size, 0)
    ImageDraw.Draw(gm).rounded_rectangle([40, 40, 40 + size, 40 + size], 44, fill=150)
    glow.paste(Image.new('RGBA', glow.size, SKY + (255,)), (0, 0), gm.filter(ImageFilter.GaussianBlur(22))); glow.alpha_composite(t, (40, 40))
    lab = text_img(label, font(PS, 34), WHITE)
    out = Image.new('RGBA', (max(glow.width, lab.width), glow.height + lab.height - 10), (0, 0, 0, 0))
    out.alpha_composite(glow, ((out.width - glow.width) // 2, 0)); out.alpha_composite(lab, ((out.width - lab.width) // 2, glow.height - 18)); return out

def stars(n_full, size=56, gap=10, on=(246, 183, 34), off=(205, 203, 214)):
    """Row of five stars; n_full can be fractional."""
    w = 5 * size + 4 * gap; im = Image.new('RGBA', (w, size), (0, 0, 0, 0))
    def star(cx, cy, r):
        return [(cx + (r if k % 2 == 0 else r * .45) * math.cos(math.pi / 2 * 3 + k * math.pi / 5), cy + (r if k % 2 == 0 else r * .45) * math.sin(math.pi / 2 * 3 + k * math.pi / 5)) for k in range(10)]
    base = Image.new('L', (w, size), 0); d = ImageDraw.Draw(base)
    for i in range(5): d.polygon(star(i * (size + gap) + size / 2, size / 2 + 2, size / 2), fill=255)
    im.paste(Image.new('RGBA', (w, size), off + (255,)), (0, 0), base)
    fx = int(n_full * size + int(n_full) * gap) if n_full < 5 else w
    m = Image.new('L', (w, size), 0); m.paste(base.crop((0, 0, fx, size)), (0, 0)); im.paste(Image.new('RGBA', (w, size), on + (255,)), (0, 0), m); return im

# ---------------------------------------------------------------- background
@lru_cache(None)
def background():
    bg = hgrad(W, H, ((0, (43, 10, 128)), (.55, PURPLE), (1, (30, 5, 82))), diag=True)
    glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse([380, -520, 1500, 600], fill=150)
    bg.paste(Image.new('RGB', (W, H), SKY), (0, 0), glow.filter(ImageFilter.GaussianBlur(220)))
    g2 = Image.new('L', (W, H), 0); ImageDraw.Draw(g2).ellipse([-500, 1300, 500, 2300], fill=70)
    bg.paste(Image.new('RGB', (W, H), AQUA), (0, 0), g2.filter(ImageFilter.GaussianBlur(220)))
    lines = Image.new('L', (W, H), 0); d = ImageDraw.Draw(lines)
    for x in range(-H, W, 260): d.line([(x, H), (x + H, 0)], fill=16, width=2); d.line([(x, 0), (x + H, H)], fill=10, width=2)
    bg.paste(Image.new('RGB', (W, H), WHITE), (0, 0), lines)
    bg.paste(hgrad(W, 14), (0, H - 14))
    return bg.convert('RGBA')

# ---------------------------------------------------------------- framework wheel with one stage lit
WHEEL = 660
SECTORS = {'thought': (-90, 27), 'choice': (27, 157), 'referral': (157, 270)}
@lru_cache(None)
def wheel(stage):
    w = Image.open(A + 'framework-wheel.webp').convert('RGBA').resize((WHEEL, WHEEL), Image.LANCZOS)
    c = WHEEL / 2; dim = Image.new('L', (WHEEL, WHEEL), 0); d = ImageDraw.Draw(dim)
    d.ellipse([2, 2, WHEEL - 3, WHEEL - 3], fill=165)
    if stage == 'brand':
        r = WHEEL * .19; d.ellipse([c - r, c - r, c + r, c + r], fill=0)
    else:
        a0, a1 = SECTORS[stage]; d.pieslice([2, 2, WHEEL - 3, WHEEL - 3], a0, a1, fill=0)
        r = WHEEL * .19; d.ellipse([c - r, c - r, c + r, c + r], fill=165)
    dim = Image.composite(dim, Image.new('L', dim.size, 0), w.split()[3])
    lit = w.copy(); lit.paste(Image.new('RGBA', w.size, PURPLE + (255,)), (0, 0), dim)
    halo = Image.new('RGBA', (WHEEL + 160, WHEEL + 160), (0, 0, 0, 0)); hm = Image.new('L', halo.size, 0)
    ImageDraw.Draw(hm).ellipse([80, 80, 80 + WHEEL, 80 + WHEEL], fill=140)
    halo.paste(Image.new('RGBA', halo.size, SKY + (255,)), (0, 0), hm.filter(ImageFilter.GaussianBlur(40)))
    return w, lit, halo

# ---------------------------------------------------------------- captions (same words and timing as the original)
CAPS = [  # (start s, words, times each word lights up)
    (8.767, 'STRATEGY WE USED', (8.5, 8.6, 8.767)),
    (8.9, 'PROGRESSIVE DENTAL CARE', (8.9, 9.6, 9.9)), (10.2, 'ALREADY HAD A', (10.2, 10.5, 10.7)),
    (10.9, 'GREAT TEAM', (10.9, 11.5)), (11.7, 'AND A LOYAL', (11.7, 11.85, 12.0)), (12.2, 'PATIENT BASE', (12.2, 12.65)),
    (13.1, 'BUT THEY HAD', (13.1, 13.25, 13.38)), (13.5, 'A HUGE OPPORTUNITY', (13.5, 13.6, 14.0)),
    (14.7, 'TO GROW THROUGH', (14.7, 14.95, 15.2)), (15.6, 'DIGITAL MARKETING', (15.6, 16.1)), (16.6, '', ()),
    (16.7, 'WE STARTED WITH', (16.7, 17.4, 17.5)), (17.7, 'FIRST BRAND', (17.7, 18.1)),
    (18.5, 'REBUILDING THEIR FOUNDATION', (18.5, 19.05, 19.4)), (20.0, 'WITH A NEW', (20.0, 20.15, 20.3)), (20.5, 'LOGO', (20.5,)),
    (21.1, 'A NEW WEBSITE', (21.1, 21.4, 21.6)), (22.3, 'AND THE SYSTEMS', (22.3, 22.55, 22.8)), (23.1, 'TO UNDERSTAND', (23.1, 23.35)),
    (23.7, 'WHERE THEIR LEADS', (23.7, 24.0, 24.35)), (24.7, 'WERE ACTUALLY COMING', (24.7, 25.0, 25.35)), (25.7, 'FROM', (25.7,)),
    (26.3, 'NEXT WE FOCUSED', (26.3, 26.75, 27.2)), (27.7, 'ON GETTING THEM', (27.7, 27.9, 28.15)), (28.4, 'IN FRONT OF', (28.4, 28.55, 28.72)),
    (28.9, 'MORE POTENTIAL PATIENTS', (28.9, 29.4, 29.9)), (30.4, '', ()), (30.5, 'THROUGH SEO ADVERTISING', (30.5, 31.0, 31.6)),
    (32.6, 'AND SOCIAL MEDIA', (32.6, 33.05, 33.5)), (34.0, 'THEIR AVERAGE GOOGLE', (34.0, 34.7, 34.8)),
    (35.5, 'MAPS RANKING WENT', (35.5, 35.8, 36.05)), (36.3, 'FROM 17TH TO SECOND', (36.3, 37.3, 37.6, 37.75)),
    (38.3, 'AND THEIR AVERAGE', (38.3, 38.5, 38.75)), (39.1, 'SOCIAL MEDIA VIEWS', (39.1, 39.55, 40.0)),
    (40.4, 'GREW FROM 110', (40.4, 40.9, 41.35)), (41.8, 'TO OVER 1,000', (41.8, 42.3, 42.8)), (43.3, 'BUT GETTING MORE', (43.3, 43.6, 43.9)),
    (44.2, 'EYES ON THEIR', (44.2, 44.5, 44.6)), (44.7, 'BUSINESS WAS ONLY', (44.7, 45.05, 45.35)), (45.6, 'PART OF IT', (45.6, 45.9, 46.2)),
    (46.5, 'THROUGH FIRST CHOICE', (46.5, 46.85, 47.2)), (47.6, 'WE TURNED THAT', (47.6, 47.8, 48.0)), (48.2, 'VISIBILITY', (48.2,)), (49.0, '', ()),
    (49.1, 'INTO MORE THAN', (49.1, 49.35, 49.6)), (49.8, 'EIGHT TIMES THEIR', (49.8, 50.1, 50.4)),
    (50.7, 'ORIGINAL MONTHLY DIGITAL', (50.7, 51.25, 51.8)), (52.3, 'LEADS', (52.3,)), (52.8, '', ()),
    (52.9, 'WE ALSO WANTED', (52.9, 53.2, 53.7)), (54.0, 'THEIR ONLINE REPUTATION', (54.0, 54.4, 54.8)),
    (55.2, 'TO REFLECT THE', (55.2, 55.55, 55.9)), (56.3, 'QUALITY OF CARE', (56.3, 56.7, 57.1)), (57.5, 'THEY PROVIDE', (57.5, 57.95)), (58.4, '', ()),
    (58.6, 'THROUGH FIRST REFERRAL', (58.6, 59.0, 59.4)), (59.9, 'THEIR GOOGLE REVIEWS', (59.9, 60.35, 60.8)),
    (61.2, 'GREW FROM 75', (61.2, 61.7, 62.2)), (62.8, 'TO OVER 235', (62.8, 63.1, 63.5)), (65.2, 'AND THEIR RATING', (65.2, 65.5, 65.85)),
    (66.2, 'INCREASED FROM 4.6', (66.2, 66.9, 67.5)), (68.1, 'TO 4.9 STARS', (68.1, 68.5, 68.9)), (69.6, '', ()),
]
CAP_TOP = 1201
@lru_cache(None)
def caption_img(words, hi):
    f = font(PB, 48); ws = words.split(); sp = f.getlength(' ')
    widths = [f.getlength(w) for w in ws]; total = sum(widths) + sp * (len(ws) - 1)
    im = Image.new('RGBA', (W, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = (W - total) / 2
    asc = f.getbbox('H')[1]; y = 40 - asc
    sh = Image.new('L', (W, 140), 0); ds = ImageDraw.Draw(sh); xx = x
    for w_, wd in zip(ws, widths): ds.text((xx + 3, y + 5), w_, font=f, fill=230); xx += wd + sp
    im.paste(Image.new('RGBA', (W, 140), (6, 2, 24, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(5)))
    for i, (w_, wd) in enumerate(zip(ws, widths)):
        d.text((x, y), w_, font=f, fill=CAPBLUE if i == hi else WHITE); x += wd + sp
    return im
def caption_at(t):
    cur = None
    for c in CAPS:
        if t + 1e-6 >= c[0]: cur = c
    if not cur or not cur[1]: return None
    hi = 0
    for i, tt in enumerate(cur[2]):
        if t + 1e-6 >= tt: hi = i
    return caption_img(cur[1], hi)

# ---------------------------------------------------------------- scenes
def put(canvas, im, cx, cy, t, start, mode='rise', d=.4):
    """Animate an element in at `start` (rise / pop / fade), centred on (cx, cy)."""
    k = ramp(t, start, d)
    if k <= 0: return
    if mode == 'pop':
        s = lerp(.82, 1, k) if k < 1 else 1
        if s != 1: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
        dy = 0
    else: dy = int(lerp(40, 0, k)) if mode == 'rise' else 0
    if k < 1: im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * k)))
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2 + dy)))

@lru_cache(None)
def S():
    """Every element the scenes use, built once."""
    e = {}
    # 1 client intro
    tile = gcard(820, 300, 44); lg = contain(A + 'case/progressive-dental-logo-new.webp', 680, 210)
    tile.alpha_composite(lg, ((820 - lg.width) // 2, (300 - lg.height) // 2)); e['client_tile'] = shadowed(tile)[0]
    e['chip_story'] = chip('Client story')
    e['place'] = text_img('South Portland, ME  ·  Dental practice', font(IM, 40), LILAC)
    # 2 practice photo + pills
    team = os.path.join(HERE, 'team.jpg')   # Progressive's team photo; until it is added, the practice photo shows
    e['clinic'] = shadowed(framed(team if os.path.exists(team) else os.path.join(HERE, 'clinic.jpg'), 900, 600))[0]
    e['pill_team'] = chip('Great team', light=True); e['pill_pat'] = chip('Loyal patients', light=True)
    before = gcard(640, 210, 34); d = ImageDraw.Draw(before)
    d.text((40, 30), 'BEFORE', font=font(IS, 26), fill=SKY)
    d.text((40, 70), '12', font=font(PX, 84), fill=PURPLE); d.text((170, 104), 'digital marketing leads/month', font=font(IM, 28), fill=INK)
    e['before12'] = shadowed(before)[0]
    # 3 digital marketing icons
    e['icons_dm'] = [icon_tile('seo.webp', 'SEO'), icon_tile('advertising.webp', 'Advertising'), icon_tile('social.webp', 'Social Media'), icon_tile('lead-gen.webp', 'Lead Gen')]
    # stage labels
    for k, job in (('brand', 'Build the foundation'), ('thought', 'Get found first'), ('choice', 'Get chosen'), ('referral', 'Get referred')):
        lab = plogo(k, 104); sub = text_img(job, font(PS, 42), AQUA)
        im = Image.new('RGBA', (max(lab.width, sub.width), lab.height + sub.height + 10), (0, 0, 0, 0))
        im.alpha_composite(lab, ((im.width - lab.width) // 2, 0)); im.alpha_composite(sub, ((im.width - sub.width) // 2, lab.height + 10)); e['label_' + k] = im
    # 4b logo before -> after
    old = gcard(620, 220, 36, fill=(236, 236, 240)); lo = contain(A + 'case/progressive-dental-logo-old.webp', 520, 170)
    lo2 = Image.new('RGBA', lo.size, (0, 0, 0, 0)); lo2.alpha_composite(lo); old.alpha_composite(lo2, ((620 - lo.width) // 2, (220 - lo.height) // 2))
    e['logo_old'] = shadowed(old)[0]
    new = gcard(840, 300, 44); ln = contain(A + 'case/progressive-dental-logo-new.webp', 700, 210); new.alpha_composite(ln, ((840 - ln.width) // 2, (300 - ln.height) // 2))
    e['logo_new'] = shadowed(new)[0]
    e['tag_old'] = chip('Before', light=True); e['tag_new'] = chip('New brand')
    # 4c website
    site = gcard(900, 720, 40); d = ImageDraw.Draw(site)
    d.rounded_rectangle([8, 8, 891, 80], 32, fill=(240, 240, 246)); d.rectangle([8, 50, 891, 80], fill=(240, 240, 246))
    for i, col in enumerate(((255, 95, 87), (255, 189, 46), (40, 201, 64))): d.ellipse([40 + i * 34, 33, 60 + i * 34, 53], fill=col)
    d.rounded_rectangle([150, 28, 760, 60], 16, fill=WHITE)
    hero = hgrad(884, 420, ((0, (31, 62, 118)), (1, (54, 102, 168))), diag=True); site.paste(hero, (8, 82))
    ln = contain(A + 'case/progressive-dental-logo-new.webp', 300, 96); wl = Image.new('RGBA', (ln.width + 40, ln.height + 24), (255, 255, 255, 235))
    wl.putalpha(rmask(wl.width, wl.height, 16)); wl.alpha_composite(ln, (20, 12)); site.alpha_composite(wl, (40, 110))
    hd = text_img('Comprehensive Dental Care', font(PB, 50), WHITE); site.alpha_composite(hd, ((900 - hd.width) // 2, 270))
    d.rounded_rectangle([250, 360, 440, 420], 30, fill=(246, 183, 34)); d.rounded_rectangle([470, 360, 660, 420], 30, outline=WHITE, width=3)
    b1 = text_img('Book a visit', font(IS, 26), PURPLE); site.alpha_composite(b1, (345 - b1.width // 2, 375))
    b2 = text_img('Our services', font(IS, 26), WHITE); site.alpha_composite(b2, (565 - b2.width // 2, 375))
    q = text_img('High Quality Service For You', font(PB, 40), PURPLE); site.alpha_composite(q, ((900 - q.width) // 2, 545))
    for i in range(3): d.rounded_rectangle([70 + i * 270, 615, 290 + i * 270, 680], 18, fill=(238, 240, 249))
    e['site'] = shadowed(site)[0]
    # 4d lead sources (the practice's real lead-source numbers from the original card)
    e['src_card'] = gcard(900, 600, 40)
    e['sources'] = [('Google Business Profile', 35), ('Website forms and booking', 33), ('Google Ads', 30), ('Social media', 2)]
    e['chip_sys'] = chip('CRM + analytics')
    # 5 thought channels
    e['icons_th'] = [icon_tile('seo.webp', 'SEO', 170), icon_tile('advertising.webp', 'Advertising', 170), icon_tile('social.webp', 'Social Media', 170)]
    # 6 maps
    e['map_before'] = framed(os.path.join(HERE, 'map-before.jpg'), 560, 564, 36, 8)
    e['map_after'] = framed(os.path.join(HERE, 'map-after.jpg'), 566, 566, 36, 8)   # the whole heatmap, rebuilt without the caption
    e['tag_before'] = chip('Before', light=True); e['tag_now'] = chip('Now')
    e['rank_card'] = gcard(760, 300, 40)
    # 7 social
    e['social_card'] = gcard(860, 640, 44)
    e['social_icon'] = icon_tile('social.webp', '', 150)
    # 8 choice icons + 8x
    e['icons_ch'] = [icon_tile('lead-gen.webp', 'Lead Gen', 170), icon_tile('automation.webp', 'Automation', 170), icon_tile('advertising.webp', 'Advertising', 170)]
    e['eight_card'] = gcard(860, 720, 48)
    # 9 referral stars
    e['star_card'] = gcard(760, 220, 40)
    # 10 reviews
    e['rev_before'] = gcard(860, 300, 40, fill=(241, 241, 245)); e['rev_now'] = gcard(860, 340, 40)
    return e

def scene_intro(c, t, e):
    put(c, e['chip_story'], W / 2, 330, t, 8.77)
    put(c, e['client_tile'], W / 2, 640, t, 8.78, 'pop', .45)
    put(c, e['place'], W / 2, 900, t, 9.2)

def scene_clinic(c, t, e):
    put(c, e['clinic'], W / 2, 640, t, 10.9, 'pop', .45)
    put(c, e['pill_team'], 330, 1010, t, 11.0, 'pop'); put(c, e['pill_pat'], 730, 1010, t, 11.8, 'pop')
    put(c, e['before12'], W / 2, 1420, t, 13.55, 'rise')

def scene_digital(c, t, e):
    ics = e['icons_dm']; pos = [(330, 470), (750, 470), (330, 860), (750, 860)]
    for i, (im, (x, y)) in enumerate(zip(ics, pos)): put(c, im, x, y, t, 14.75 + i * .18, 'pop', .35)

def wheel_scene(c, t, e, stage, t0, t_lit, extra=None):
    w, lit, halo = wheel(stage); k = ramp(t, t0, .6)
    if k <= 0: return
    ang = lerp(-25, 0, k); kl = ramp(t, t_lit, .45)
    base = Image.blend(w, lit, kl) if 0 < kl < 1 else (lit if kl >= 1 else w)
    im = base.rotate(ang, Image.BICUBIC) if ang else base
    if k < 1: im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * k)))
    hk = halo.copy(); hk.putalpha(hk.split()[3].point(lambda v: int(v * k * .9))); c.alpha_composite(hk, (int(W / 2 - hk.width / 2), int(560 - hk.height / 2)))
    c.alpha_composite(im, (int(W / 2 - im.width / 2), int(560 - im.height / 2)))
    put(c, e['label_' + stage], W / 2, 1015, t, t_lit, 'rise')

def scene_brand(c, t, e):
    wheel_scene(c, t, e, 'brand', 16.7, 17.7)

def scene_logo(c, t, e):
    put(c, e['tag_old'], W / 2, 260, t, 20.0); put(c, e['logo_old'], W / 2, 430, t, 20.0, 'pop')
    put(c, e['tag_new'], W / 2, 690, t, 20.45); put(c, e['logo_new'], W / 2, 900, t, 20.45, 'pop', .45)

def scene_site(c, t, e):
    put(c, e['site'], W / 2, 680, t, 21.15, 'rise', .5)

def scene_sources(c, t, e):
    put(c, e['chip_sys'], W / 2, 290, t, 22.35)
    k = ramp(t, 22.45, .45)
    if k <= 0: return
    card = e['src_card'].copy(); d = ImageDraw.Draw(card)
    d.text((54, 46), 'Where new-patient leads come from', font=font(PB, 40), fill=PURPLE)
    for i, (name, n) in enumerate(e['sources']):
        y = 150 + i * 106; kb = ramp(t, 23.0 + i * .25, .9)
        d.text((54, y), name, font=font(IM, 32), fill=INK)
        d.rounded_rectangle([54, y + 50, 780, y + 72], 11, fill=(236, 238, 246))
        bw = int(726 * n / 35 * kb)
        if bw > 22: card.paste(hgrad(bw, 22), (54, y + 50), rmask(bw, 22, 11))
        num = str(round(n * kb)); d.text((800, y + 30), num, font=font(PB, 40), fill=PURPLE)
    sc, _ = shadowed(card); put(c, sc, W / 2, 720, t, 22.45, 'rise')

def scene_thought(c, t, e):
    wheel_scene(c, t, e, 'thought', 26.3, 26.6)
    for i, (im, tt) in enumerate(zip(e['icons_th'], (31.0, 31.6, 32.6))): put(c, im, 250 + i * 290, 1430, t, tt, 'pop')

def scene_maps(c, t, e):
    k = ramp(t, 34.05, .45)
    card = e['rank_card'].copy(); d = ImageDraw.Draw(card)
    d.text((48, 40), 'AVERAGE GOOGLE MAPS RANK', font=font(IS, 28), fill=SKY)
    kr = ease((t - 36.3) / 1.4)
    rank = round(lerp(17, 2, kr))
    num = grad_text('#%d' % rank, font(PX, 150)) if rank == 2 else text_img('#%d' % rank, font(PX, 150), PURPLE)
    card.alpha_composite(num, (48, 92))
    if rank == 2:
        old = text_img('was #17', font(PS, 40), (150, 148, 160)); card.alpha_composite(old, (360, 180))
    sc, _ = shadowed(card); put(c, sc, W / 2, 400, t, 34.05, 'pop')
    show_after = t >= 37.3
    kb = 1 - ramp(t, 37.3, .3); ka = ramp(t, 37.3, .35)
    if kb > 0:
        im = e['map_before'].copy()
        if kb < 1: im.putalpha(im.split()[3].point(lambda v: int(v * kb)))
        put(c, im, W / 2, 880, t, 34.3, 'rise')
        if kb >= 1: put(c, e['tag_before'], 330, 625, t, 34.4)
    if ka > 0:
        put(c, e['map_after'], W / 2, 880, t, 37.3, 'pop'); put(c, e['tag_now'], 330, 625, t, 37.4)

def scene_social(c, t, e):
    k = ramp(t, 39.15, .45)
    if k <= 0: return
    card = e['social_card'].copy(); d = ImageDraw.Draw(card)
    card.alpha_composite(e['social_icon'], (40, 20))
    d.text((260, 70), 'SOCIAL MEDIA VIEWS', font=font(IS, 30), fill=SKY)
    d.text((260, 112), 'per post', font=font(IM, 30), fill=(120, 118, 130))
    kc = ease((t - 41.8) / 1.0); val = round(lerp(110, 1000, kc))
    big = (grad_text('1,000+', font(PX, 150)) if kc >= 1 else text_img(f'{val:,}', font(PX, 150), PURPLE))
    card.alpha_composite(big, ((860 - big.width) // 2, 215))
    # before / after bars
    kb = ramp(t, 40.4, .6); ka = ramp(t, 41.8, 1.0)
    d.text((60, 440), 'Before', font=font(IS, 30), fill=INK); d.text((60, 520), 'Now', font=font(IS, 30), fill=INK)
    d.rounded_rectangle([200, 446, 800, 476], 15, fill=(236, 238, 246)); d.rounded_rectangle([200, 526, 800, 556], 15, fill=(236, 238, 246))
    b1 = int(600 * .11 * kb); b2 = int(600 * ka)
    if b1 > 30: card.paste(Image.new('RGB', (b1, 30), (190, 188, 205)), (200, 446), rmask(b1, 30, 15))
    if b2 > 30: card.paste(hgrad(b2, 30), (200, 526), rmask(b2, 30, 15))
    sc, _ = shadowed(card); put(c, sc, W / 2, 720, t, 39.15, 'pop')

def scene_choice(c, t, e):
    wheel_scene(c, t, e, 'choice', 43.3, 46.5)
    for i, (im, tt) in enumerate(zip(e['icons_ch'], (47.6, 47.85, 48.1))): put(c, im, 250 + i * 290, 1430, t, tt, 'pop')

def scene_eight(c, t, e):
    k = ramp(t, 49.85, .45)
    if k <= 0: return
    card = e['eight_card'].copy(); d = ImageDraw.Draw(card)
    d.text((60, 52), 'MONTHLY DIGITAL LEADS', font=font(IS, 30), fill=SKY)
    ke = ramp(t, 49.85, .6); n = 1 + round(7 * ke)
    big = grad_text(f'{n}x', font(PX, 300)); card.alpha_composite(big, ((860 - big.width) // 2, 105))
    # 12 to 100+
    kn = ease((t - 50.7) / 1.4); v = round(lerp(12, 100, kn))
    d.text((150, 470), 'BEFORE', font=font(IS, 26), fill=(140, 138, 150)); d.text((520, 470), 'AFTER', font=font(IS, 26), fill=SKY)
    l = text_img('12', font(PX, 110), (160, 158, 172)); card.alpha_composite(l, (150, 505))
    to = text_img('to', font(PS, 50), SKY); card.alpha_composite(to, (370, 545))
    r = grad_text('100+' if kn >= 1 else str(v), font(PX, 110)); card.alpha_composite(r, (520, 505))
    f = text_img('digital marketing leads/month', font(IM, 32), (110, 108, 122)); card.alpha_composite(f, ((860 - f.width) // 2, 650))
    sc, _ = shadowed(card); put(c, sc, W / 2, 680, t, 49.85, 'pop')

def scene_referral(c, t, e):
    wheel_scene(c, t, e, 'referral', 52.9, 52.95)
    kn = max(0, min(5, (t - 54.0) / 0.5))
    if kn > 0:
        card = e['star_card'].copy(); s = stars(kn, 84, 16); card.alpha_composite(s, ((760 - s.width) // 2, (220 - s.height) // 2))
        put(c, shadowed(card)[0], W / 2, 1450, t, 54.0, 'pop')

def scene_reviews(c, t, e):
    def card(base, label, rating, n_reviews, n_stars, now=False):
        im = base.copy(); d = ImageDraw.Draw(im)
        d.text((56, 40), label, font=font(IS, 28), fill=SKY)
        d.text((56, 84), 'Progressive Dental Care', font=font(PB, 40), fill=PURPLE)
        rt = grad_text(rating, font(PX, 104)) if now else text_img(rating, font(PX, 104), (150, 148, 165))
        im.alpha_composite(rt, (56, 140)); s = stars(n_stars, 56, 10); im.alpha_composite(s, (56 + rt.width + 28, 172))
        d.text((56, 268 if now else 236), n_reviews, font=font(IM, 32), fill=INK); return im
    put(c, shadowed(card(e['rev_before'], 'BEFORE · LATE 2025', '4.6', '75 Google reviews', 4.6))[0], W / 2, 450, t, 59.95, 'pop')
    if t >= 61.2:
        kr = ease((t - 62.8) / 1.2); n = round(lerp(75, 239, kr))
        kq = ease((t - 66.2) / 1.8); rating = '%.1f' % lerp(4.6, 4.9, kq)
        ks = lerp(4.6, 5, ramp(t, 68.1, .6))
        put(c, shadowed(card(e['rev_now'], 'NOW', rating, f'{n} Google reviews', ks, True))[0], W / 2, 850, t, 61.25, 'pop')

SCENES = [(8.767, 10.9, scene_intro), (10.9, 14.7, scene_clinic), (14.7, 16.7, scene_digital), (16.7, 20.0, scene_brand),
          (20.0, 21.1, scene_logo), (21.1, 22.3, scene_site), (22.3, 26.3, scene_sources), (26.3, 34.0, scene_thought),
          (34.0, 39.1, scene_maps), (39.1, 43.3, scene_social), (43.3, 49.8, scene_choice), (49.8, 52.9, scene_eight),
          (52.9, 59.9, scene_referral), (59.9, 70.1, scene_reviews)]
XF = .2   # cross-fade between scenes

def render(t, captions=True):
    e = S(); out = background().copy()
    for a, b, fn in SCENES:
        if a - XF <= t < b + XF:
            layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fn(layer, t, e)
            k = min(1, (t - a + XF) / XF if t < a else 1, (b + XF - t) / XF if t > b else 1)
            if k < 1: layer.putalpha(layer.split()[3].point(lambda v: int(v * k)))
            out.alpha_composite(layer)
    if captions:
        cap = caption_at(t)
        if cap: out.alpha_composite(cap, (0, CAP_TOP - 40))
    return out

# ---------------------------------------------------------------- on-camera parts: new graphics over the old ones
def logo_tile():
    t = gcard(700, 210, 40); lg = contain(A + 'case/progressive-dental-logo-new.webp', 580, 150); t.alpha_composite(lg, ((700 - lg.width) // 2, (210 - lg.height) // 2)); return t

def stat_box(label, value, after):
    """One stat box: BEFORE 12 or AFTER 100+, digital marketing leads/month."""
    c = gcard(430, 270, 38) if not after else Image.new('RGBA', (430, 270), (0, 0, 0, 0))
    if after:
        c.paste(hgrad(430, 270, diag=True), (0, 0), rmask(430, 270, 38))
        c.paste(hgrad(414, 254, ((0, (43, 10, 128)), (1, PURPLE)), diag=True), (8, 8), rmask(414, 254, 30))
    d = ImageDraw.Draw(c)
    lab = text_img(label, font(IS, 28), AQUA if after else (130, 128, 142), spacing=4); c.alpha_composite(lab, ((430 - lab.width) // 2, 30))
    v = (text_img(value, font(PX, 120), WHITE) if after else text_img(value, font(PX, 120), (150, 148, 165)))
    c.alpha_composite(v, ((430 - v.width) // 2, 72))
    for k, line in enumerate(('digital marketing', 'leads/month')):
        f = text_img(line, font(IM, 28), LILAC if after else (110, 108, 122)); c.alpha_composite(f, ((430 - f.width) // 2, 196 + k * 0 if k == 0 else 196 + 32))
    return shadowed(c, 24, 14, 110)[0]

def to_badge():
    t = text_img('to', font(PB, 40), WHITE); im = Image.new('RGBA', (92, 92), (0, 0, 0, 0))
    m = Image.new('L', (92, 92), 0); ImageDraw.Draw(m).ellipse([0, 0, 91, 91], fill=255); im.paste(hgrad(92, 92, diag=True), (0, 0), m)
    im.alpha_composite(t, ((92 - t.width) // 2, (92 - t.height) // 2 - 4)); return shadowed(im, 14, 8, 100)[0]

def stats_card(t):
    """Replaces the 12 / 100+ pills: Before 12 to After 100+, digital marketing leads/month."""
    c = gcard(880, 270, 40); d = ImageDraw.Draw(c)
    d.text((70, 34), 'BEFORE', font=font(IS, 26), fill=(140, 138, 150)); d.text((520, 34), 'AFTER', font=font(IS, 26), fill=SKY)
    c.alpha_composite(text_img('12', font(PX, 104), (150, 148, 165)), (66, 66))
    k1 = ramp(t, 3.35, .25); k2 = ramp(t, 3.75, .3)
    if k1 > 0:
        to = text_img('to', font(PS, 52), SKY); to.putalpha(to.split()[3].point(lambda v: int(v * k1))); c.alpha_composite(to, (330, 100))
    if k2 > 0:
        r = grad_text('100+', font(PX, 104)); r.putalpha(r.split()[3].point(lambda v: int(v * k2))); c.alpha_composite(r, (516, 66))
    f = text_img('digital marketing leads/month', font(IM, 32), (110, 108, 122)); c.alpha_composite(f, ((880 - f.width) // 2, 206))
    return c

def leads_card():
    """Replaces the before / now leads card (75-78.5 s); captions sit above it."""
    c = gcard(880, 450, 40); d = ImageDraw.Draw(c)
    d.rounded_rectangle([34, 30, 404, 190], 26, fill=(240, 240, 245))
    c.paste(hgrad(370, 160, ((0, (43, 10, 128)), (1, PURPLE))), (476, 30), rmask(370, 160, 26))
    d.text((58, 44), 'BEFORE', font=font(IS, 24), fill=(140, 138, 150)); d.text((500, 44), 'AFTER', font=font(IS, 24), fill=AQUA)
    c.alpha_composite(text_img('12', font(PX, 80), (150, 148, 165)), (54, 72)); c.alpha_composite(text_img('100+', font(PX, 80), WHITE), (496, 72))
    d.text((58, 160), 'digital marketing leads/month', font=font(IM, 22), fill=(120, 118, 130)); d.text((500, 160), 'digital marketing leads/month', font=font(IM, 22), fill=LILAC)
    to = text_img('to', font(PS, 40), SKY); c.alpha_composite(to, (440 - to.width // 2, 86))
    d.text((40, 212), 'Where new-patient leads come from now', font=font(PB, 30), fill=PURPLE)
    for i, (name, n) in enumerate((('Google Business Profile', 35), ('Website forms and booking', 33), ('Google Ads', 30), ('Social media', 2))):
        y = 262 + i * 44
        d.text((40, y), name, font=font(IM, 24), fill=INK)
        d.rounded_rectangle([400, y + 8, 790, y + 24], 8, fill=(236, 238, 246))
        bw = max(16, int(390 * n / 35)); c.paste(hgrad(bw, 16), (400, y + 8), rmask(bw, 16, 8))
        d.text((806, y - 2), str(n), font=font(PB, 26), fill=PURPLE)
    return c

def follow_card():
    """Replaces the follow card at the end; captions sit above it."""
    c = gcard(940, 290, 130); d = ImageDraw.Draw(c)
    ph = Image.open(A + 'team/chris.webp').convert('RGB'); s = min(ph.width, ph.height); ph = ph.crop((0, 0, s, s)).resize((150, 150), Image.LANCZOS)
    ring = Image.new('RGBA', (170, 170), (0, 0, 0, 0)); m = Image.new('L', (170, 170), 0); ImageDraw.Draw(m).ellipse([0, 0, 169, 169], fill=255)
    ring.paste(hgrad(170, 170, diag=True), (0, 0), m); m2 = Image.new('L', (150, 150), 0); ImageDraw.Draw(m2).ellipse([0, 0, 149, 149], fill=255)
    ring.paste(ph, (10, 10), m2); c.alpha_composite(ring, (46, 60))
    d.text((250, 80), '@firstsearchmktg', font=font(IS, 28), fill=SKY)
    d.text((250, 120), 'Follow for digital', font=font(PB, 38), fill=PURPLE); d.text((250, 166), 'marketing tips', font=font(PB, 38), fill=PURPLE)
    bw, bh = 210, 80; c.paste(hgrad(bw, bh), (680, 105), rmask(bw, bh, 40))
    lab = text_img('Follow', font(PB, 34), WHITE); c.alpha_composite(lab, (680 + (bw - lab.width) // 2, 105 + (bh - lab.height) // 2)); return c

LEADS_CAPS = [(75.0, 'THEY\u2019RE GETTING MORE', (75.0, 75.3, 75.5)), (75.9, 'MARKETING LEADS THAN', (75.9, 76.4, 77.0)), (77.3, 'REFERRAL LEADS', (77.3, 77.7))]
FOLLOW_CAPS = [(88.4, 'SO FOLLOW ALONG', (88.4, 88.6, 89.1)), (89.4, 'IF YOU WANNA', (89.4, 89.7, 89.8)), (90.0, 'HEAR THE EXACT', (90.0, 90.3, 90.4)), (90.8, 'STRATEGIES', (90.8,)), (91.5, '', ())]
def caps_from(lst, t):
    cur = None
    for c_ in lst:
        if t + 1e-6 >= c_[0]: cur = c_
    if not cur or not cur[1]: return None
    hi = max(i for i, tt in enumerate(cur[2]) if t + 1e-6 >= tt); return caption_img(cur[1], hi)

SRC = [None]
@lru_cache(None)
def clean_top(t, h=532):
    import io
    png = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', SRC[0], '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
    fr = Image.open(io.BytesIO(png)).convert('RGBA'); out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.paste(fr.crop((0, 0, W, h)), (0, 0)); return out

@lru_cache(None)
def clean_box(t, box):
    import io
    png = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', SRC[0], '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
    fr = Image.open(io.BytesIO(png)).convert('RGBA'); out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.paste(fr.crop(box), box[:2]); return out

CARD_PURPLE, CARD_AQUA = (36, 5, 96), (156, 250, 250)
@lru_cache(None)
def end_card_base():
    """The original end card, rebuilt at its exact place: aqua glow frame, purple bar, photo, handle."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).rounded_rectangle([150, 1086, 931, 1269], 44, outline=255, width=14)
    im.paste(Image.new('RGBA', (W, H), (110, 220, 240, 255)), (0, 0), glow.filter(ImageFilter.GaussianBlur(14)))
    ring = Image.new('L', (W, H), 0); ImageDraw.Draw(ring).rounded_rectangle([150, 1086, 931, 1269], 44, outline=255, width=9)
    im.paste(Image.new('RGBA', (W, H), CARD_AQUA + (255,)), (0, 0), ring)
    ImageDraw.Draw(im).rounded_rectangle([158, 1094, 923, 1261], 38, fill=(26, 3, 70, 255))   # inside the frame: covers the original card while it animates in
    ImageDraw.Draw(im).rounded_rectangle([176, 1110, 906, 1245], 26, fill=CARD_PURPLE + (255,))
    return im
@lru_cache(None)
def end_avatar():
    src_ = Image.open(A + 'team/chris.webp').convert('RGBA'); bgc = Image.new('RGBA', src_.size, (226, 228, 234, 255)); bgc.alpha_composite(src_)
    ph = bgc.convert('RGB'); s_ = min(ph.width, ph.height); ph = ph.crop((0, 0, s_, s_)).resize((90, 90), Image.LANCZOS)
    out = Image.new('RGBA', (100, 100), (0, 0, 0, 0)); m = Image.new('L', (100, 100), 0); ImageDraw.Draw(m).ellipse([0, 0, 99, 99], fill=255)
    out.paste(Image.new('RGBA', (100, 100), (90, 170, 230, 255)), (0, 0), m)
    m2 = Image.new('L', (90, 90), 0); ImageDraw.Draw(m2).ellipse([0, 0, 89, 89], fill=255); out.paste(ph, (5, 5), m2); return out
@lru_cache(None)
def end_badge():
    D = 92; out = Image.new('RGBA', (D, D), (0, 0, 0, 0)); m = Image.new('L', (D, D), 0); ImageDraw.Draw(m).ellipse([0, 0, D - 1, D - 1], fill=255)
    out.paste(hgrad(D, D, ((0, SKY), (1, ROYAL)), diag=True), (0, 0), m); d = ImageDraw.Draw(out)
    d.ellipse([28, 22, 50, 44], outline=WHITE, width=5); d.arc([18, 46, 60, 84], 200, 340, fill=WHITE, width=5)
    d.line([(62, 30), (62, 50)], fill=WHITE, width=5); d.line([(52, 40), (72, 40)], fill=WHITE, width=5); return out
def end_card(t):
    im = end_card_base().copy()   # fully opaque from its first frame, so the baked card never shows through
    if t >= 88.95: put(im, end_avatar(), 245, 1178, t, 88.95, 'pop', .2)
    if t >= 89.35: put(im, text_img('@firstsearchmktg', font('Poppins-Medium.ttf', 26), (225, 222, 240)), 418, 1140, t, 89.35, 'fade', .2)
    full = 'Follow For Digital Marketing Tips'; n = int(len(full) * max(0., min(1., (t - 89.8) / .9)))
    if n:
        tx = text_img(full[:n], font(PS, 34), WHITE); im.alpha_composite(tx, (322, 1166))
    if t >= 90.75: put(im, end_badge(), 898, 1258, t, 90.75, 'pop', .2)
    return im

def pop_cover(canvas, im, cx, cy, k):
    """Cover an old graphic: starts slightly larger, so the old one never shows around it."""
    s = lerp(1.06, 1, k)
    if s != 1: im = im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

@lru_cache(None)
def _static(name): return {'logo': logo_tile, 'leads': leads_card, 'follow': follow_card, 'box12': lambda: stat_box('BEFORE', '12', False),
                           'box100': lambda: stat_box('AFTER', '100+', True), 'to': to_badge}[name]()

def aroll_overlay(t):
    if not (1.0 <= t < 8.9 or 75.0 <= t < 78.7 or 88.66 <= t): return None
    o = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if 1.0 <= t < 3.0:   # "help a local dental practice": Progressive's logo
        k = ramp(t, 1.05, .35); kout = 1 - ramp(t, 2.72, .13)
        if k > 0 and kout > 0:
            im = shadowed(_static('logo'), 26, 16, 110)[0]; put(o, im, W / 2, 658, t, 1.05, 'pop', .35)
            if kout < 1: o.putalpha(o.split()[3].point(lambda v: int(v * kout)))
    for a_, b_, ref in ((2.75, 3.12, 2.70), (3.88, 4.21, 3.80)):   # the old pills fly in over the title: show the clean top of the frame meanwhile
        if a_ <= t < b_: o.alpha_composite(clean_top(ref))
    if 2.75 <= t < 8.9:  # the old 12 / 100+ pills: hide them (clean wall), then two separate boxes with "to" between
        o.alpha_composite(clean_box(2.70, (150, 520, 930, 706)))   # just the old pills' area, clear of Chris's head
        b12, b100, to = _static('box12'), _static('box100'), _static('to')
        pop_cover(o, b12, 292, 650, ramp(t, 2.82, .14)) if t >= 2.82 else None
        if t >= 3.35: put(o, to, W / 2, 650, t, 3.35, 'pop', .2)
        if t >= 3.88: pop_cover(o, b100, 788, 650, ramp(t, 3.88, .14))
    if 75.10 <= t < 76.3: o.alpha_composite(clean_box(74.9, (975, 1080, 1080, 1630)))   # old card sliding in at the right edge
    if 75.0 <= t < 78.7:  # leads card, captions moved above it
        k = ramp(t, 75.02, .15); kout = 1 - ramp(t, 78.5, .15)
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pop_cover(layer, shadowed(_static('leads'), 26, 16, 110)[0], W / 2, 1300, k)
        cap = caps_from(LEADS_CAPS, t)
        if cap: layer.alpha_composite(cap, (0, 990 - 40))
        if kout < 1: layer.putalpha(layer.split()[3].point(lambda v: int(v * kout)))
        o.alpha_composite(layer)
    if 88.70 <= t < 89.17: o.alpha_composite(clean_box(88.62, (140, 1266, 990, 1306)))   # the old card's bar animating in below the frame
    if t >= 88.66:        # original-style follow card, drawn over the baked one; captions moved just above it
        o.alpha_composite(end_card(t))
        cap = caps_from(FOLLOW_CAPS, t)
        if cap: o.alpha_composite(cap, (0, 1000 - 40))
    return o

# ---------------------------------------------------------------- split-screen test (graphics on top, Chris below)
SPLIT = [False]
SEAM = 1200                       # graphics above, Chris below
@lru_cache(None)
def audio_levels():
    """Loudness of the voice for each video frame, 0..1 (drives the waveform)."""
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', SRC[0], '-ac', '1', '-ar', '44100', '-f', 's16le', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32); n = 44100 // FPS
    rms = np.sqrt(np.array([np.mean(a[i:i + n] ** 2) for i in range(0, len(a) - n, n)]) + 1)
    rms = rms / np.percentile(rms, 97); return np.clip(rms, 0, 1)
@lru_cache(None)
def chris_still():
    im = Image.open(A + 'design/chris-cutout.webp').convert('RGBA'); s = 650 / im.height
    return im.resize((round(im.width * s), 650), Image.LANCZOS)
@lru_cache(None)
def split_base():
    bg = background().copy()
    glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse([140, SEAM + 120, 940, SEAM + 920], fill=150)
    bg.paste(Image.new('RGBA', (W, H), SKY + (255,)), (0, 0), glow.filter(ImageFilter.GaussianBlur(120)))
    return bg
def waveform(level, t, side):
    """Rounded gradient bars beside Chris that move with his voice."""
    im = Image.new('RGBA', (260, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im); n = 9
    for i in range(n):
        k = abs(math.sin(t * 7.3 + i * 1.7 + side)) * .6 + .4
        h = max(14, int(180 * level * k * (1 - abs(i - n / 2) / n * .8)))
        x = 8 + i * 28; bar = hgrad(16, h, ((0, AQUA), (1, ROYAL)))
        im.paste(bar, (x, 100 - h // 2), rmask(16, h, 8))
    return im
def split_frame(t, captions=True):
    out = split_base().copy()
    g = render(t, captions=False)
    top = g.crop((0, 170, W, 1600)); s = (SEAM - 40) / top.height
    top = top.resize((round(W * s), SEAM - 40), Image.LANCZOS)
    mask = Image.new('L', top.size, 255)                        # soften the left / right edges into the background
    for x in range(40): ImageDraw.Draw(mask).line([(x, 0), (x, top.height)], fill=int(255 * x / 40)); ImageDraw.Draw(mask).line([(top.width - 1 - x, 0), (top.width - 1 - x, top.height)], fill=int(255 * x / 40))
    top.putalpha(Image.composite(top.split()[3], Image.new('L', top.size, 0), mask))
    out.alpha_composite(top, ((W - top.width) // 2, 20))
    out.paste(hgrad(W, 10), (0, SEAM))                          # gradient seam, like the website header stripe
    ch = chris_still(); z = 1 + .07 * max(0., min(1., (t - F0 / FPS) / ((F1 - F0) / FPS)))   # slow push-in
    ch = ch.resize((round(ch.width * z), round(ch.height * z)), Image.LANCZOS)
    out.alpha_composite(ch, ((W - ch.width) // 2, H - ch.height))
    lv = audio_levels(); f = min(int(t * FPS), len(lv) - 1); level = float(lv[f])
    out.alpha_composite(waveform(level, t, 0), (34, SEAM + 290)); out.alpha_composite(waveform(level, t, 2.1), (W - 294, SEAM + 290))
    out.paste(hgrad(W, 14), (0, H - 14))
    if captions:
        cap = caption_at(t)
        if cap:                                                  # caption in a purple pill on the seam
            bb = cap.getbbox(); pw, ph = bb[2] - bb[0] + 70, 84
            pill = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); pill.paste(hgrad(pw, ph, diag=True), (0, 0), rmask(pw, ph, 42))
            pill.paste(hgrad(pw - 8, ph - 8, ((0, (43, 10, 128)), (1, PURPLE)), diag=True), (4, 4), rmask(pw - 8, ph - 8, 38))
            out.alpha_composite(pill, ((W - pw) // 2, SEAM + 5 - ph // 2))
            out.alpha_composite(cap, (0, SEAM + 5 - (bb[1] + bb[3]) // 2))
    return out

def main():
    if '--split' in sys.argv: SPLIT[0] = True; sys.argv.remove('--split')
    src = sys.argv[1]; SRC[0] = src
    if sys.argv[2] == '--stills':
        os.makedirs(sys.argv[3], exist_ok=True)
        for t in [float(x) for x in sys.argv[4].split(',')]:
            fr = Image.open(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', src, '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout and __import__('io').BytesIO(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', src, '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout)).convert('RGBA')
            ov = aroll_overlay(t)
            if ov: fr.alpha_composite(ov)
            if F0 <= t * FPS < F1: fr = split_frame(t) if SPLIT[0] else render(t)
            fr.convert('RGB').save(os.path.join(sys.argv[3], '%05.2f.png' % t))
        return
    out = sys.argv[2]
    n = int(float(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip()))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src,
           '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-filter_complex', '[1:v]setpts=PTS-STARTPTS[ov];[0:v][ov]overlay=eof_action=pass:format=auto[v]',
           '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); blank = bytes(W * H * 4)
    for f in range(n):
        t = f / FPS; im = aroll_overlay(t)
        if F0 - FADE <= f < F1 + FADE:
            R_ = split_frame if SPLIT[0] else render
            if f < F0: b_, a = R_(F0 / FPS, captions=False), (f - (F0 - FADE) + 1) / (FADE + 1)
            elif f >= F1: b_, a = R_((F1 - 1) / FPS, captions=False), 1 - (f - F1 + 1) / (FADE + 1)
            else: b_, a = R_(t), 1
            if a < 1: b_.putalpha(b_.split()[3].point(lambda v: int(v * a)))
            im = b_ if im is None else Image.alpha_composite(im, b_)
        p.stdin.write(blank if im is None else im.tobytes())
        if f % 300 == 0: print('frame', f, '/', n, flush=True)
    p.stdin.close(); p.wait(); print('done', out)

if __name__ == '__main__':
    main()
