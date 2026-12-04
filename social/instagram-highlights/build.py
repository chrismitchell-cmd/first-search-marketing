"""Instagram highlight covers that spell S C A L E + "To $1M+".
python3 build.py  ->  story/ (1080x1920, upload these), square/ (1080x1080), preview.png (how the row looks)
Instagram crops a highlight cover to a circle from the middle of the story, so each design is centered and fills the circle."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
F = os.path.join(REPO, 'gift-box/program-card/fonts/')
AQUA, SKY, ROYAL, NAVY, WHITE = (114, 204, 216), (50, 153, 213), (23, 79, 162), (37, 7, 98), (255, 255, 255)
ITEMS = [('S', 'Start Here'), ('C', 'The Framework'), ('A', 'Our Offer'), ('L', '$88 to Start'), ('E', 'Client Results'), ('$1M+', 'Book a Call')]

def grad(w, h, stops=((0, AQUA), (.5, SKY), (1, ROYAL))):
    g = Image.new('RGB', (w, h)); px = g.load()
    for y in range(h):
        for x in range(w):
            t = min(1, max(0, (x / w) * .55 + (y / h) * .45))
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if p0 <= t <= p1:
                    k = (t - p0) / (p1 - p0); px[x, y] = tuple(round(a + (b - a) * k) for a, b in zip(c0, c1)); break
    return g

def centered(d, text, font, cx, cy):
    bb = d.textbbox((0, 0), text, font=font)
    return cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2

def cover(i, w, h):
    """One cover; the important part sits in the centered 1080 circle."""
    cx, cy = w / 2, h / 2
    letter = ITEMS[i][0]
    if letter == '$1M+':
        geo = Image.open(os.path.join(REPO, 'assets/img/design/bg-geometric.jpg')).convert('RGB')   # the white box texture
        sc = max(w / geo.width, h / geo.height) * 1.15; geo = geo.resize((round(geo.width * sc), round(geo.height * sc)), Image.LANCZOS)
        im = geo.crop((geo.width - w, (geo.height - h) // 2, geo.width, (geo.height - h) // 2 + h))
        im = Image.blend(im, Image.new('RGB', (w, h), WHITE), .2); d = ImageDraw.Draw(im)
        # thin gradient ring inside the crop circle, like our gradient-border cards
        ring = Image.new('L', (w, h), 0); r = 470
        ImageDraw.Draw(ring).ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=26)
        im.paste(grad(w, h), (0, 0), ring)
        f_to, f_big = ImageFont.truetype(F + 'Poppins-ExtraBold.ttf', 120), ImageFont.truetype(F + 'Poppins-ExtraBold.ttf', 300)
        d.text(centered(d, 'TO', f_to, cx, cy - 175), 'TO', font=f_to, fill=SKY)
        # "$1M+" in the gradient
        m = Image.new('L', (w, h), 0); md = ImageDraw.Draw(m); md.text(centered(md, '$1M+', f_big, cx, cy + 55), '$1M+', font=f_big, fill=255)
        bb = m.getbbox(); txt = Image.new('RGB', (w, h), NAVY); txt.paste(grad(bb[2] - bb[0], bb[3] - bb[1], ((0, SKY), (1, NAVY))), bb[:2]); im.paste(txt, (0, 0), m)
        return im
    # brand purple with the soft blue glow from the website's dark sections, and the gradient ring
    im = grad(w, h, ((0, (43, 10, 128)), (.55, NAVY), (1, (32, 5, 86))))
    glow = Image.new('L', (w, h), 0); ImageDraw.Draw(glow).ellipse([cx + 120, cy - 760, cx + 900, cy + 20], fill=120)
    im.paste(Image.new('RGB', (w, h), SKY), (0, 0), glow.filter(ImageFilter.GaussianBlur(160)))
    ring = Image.new('L', (w, h), 0); r = 470
    ImageDraw.Draw(ring).ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=26)
    im.paste(grad(w, h), (0, 0), ring)
    # soft white glow behind the letter, then the letter with a gentle shadow (as in the reference)
    f = ImageFont.truetype(F + 'Poppins-ExtraBold.ttf', 600)
    pos = centered(ImageDraw.Draw(im), letter, f, cx, cy + 10)
    sh = Image.new('L', (w, h), 0); ImageDraw.Draw(sh).text((pos[0] + 10, pos[1] + 18), letter, font=f, fill=110)
    im.paste(Image.new('RGB', (w, h), (10, 2, 40)), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(im).text(pos, letter, font=f, fill=WHITE)
    return im

def main():
    for sub in ('story', 'square'): os.makedirs(os.path.join(HERE, sub), exist_ok=True)
    tiles = []
    for i, (letter, label) in enumerate(ITEMS):
        slug = f'{i + 1}-' + label.lower().replace('$', '').replace(' ', '-')
        cover(i, 1080, 1920).save(os.path.join(HERE, 'story', slug + '.png'))
        sq = cover(i, 1080, 1080); sq.save(os.path.join(HERE, 'square', slug + '.png')); tiles.append((sq, label))
    # preview: the row as it shows on a profile (circle crop, grey ring, label)
    S = 2; d0 = 150 * S; gap = 40 * S; W = len(tiles) * (d0 + gap) + gap; H = 260 * S
    pv = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(pv); fl = ImageFont.truetype(F + 'Poppins-SemiBold.ttf', 22 * S)
    for k, (sq, label) in enumerate(tiles):
        x = gap + k * (d0 + gap); y = 30 * S
        d.ellipse([x - 8 * S, y - 8 * S, x + d0 + 8 * S, y + d0 + 8 * S], fill=(219, 219, 224))
        d.ellipse([x - 4 * S, y - 4 * S, x + d0 + 4 * S, y + d0 + 4 * S], fill=WHITE)
        m = Image.new('L', (d0, d0), 0); ImageDraw.Draw(m).ellipse([0, 0, d0 - 1, d0 - 1], fill=255)
        pv.paste(sq.resize((d0, d0), Image.LANCZOS), (x, y), m)
        tx, _ = centered(d, label, fl, x + d0 / 2, 0); d.text((tx, y + d0 + 24 * S), label, font=fl, fill=(28, 27, 34))
    pv.resize((W // S, H // S), Image.LANCZOS).save(os.path.join(HERE, 'preview.png'))
    print('built', len(tiles), 'covers')
main()
