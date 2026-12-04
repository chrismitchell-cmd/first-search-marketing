"""Instagram highlight covers that spell S C A L E + "To $1M+": round graphics with our gradient ring at the edge.
python3 build.py  ->  square/ (1080x1080 round PNGs, transparent corners), story/ (1080x1920 for story uploads), preview.png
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

RING = 46   # gradient ring width at 1080 px, right at the circle's edge (like the profile photo ring)
def circle_cover(i, D=1080):
    """One cover as a round graphic: transparent outside the circle, our gradient ring at the edge."""
    letter = ITEMS[i][0]; c = D / 2
    if letter == '$1M+':
        # white, easing into the white box texture across the circle (left half white, right half texture)
        geo = Image.open(os.path.join(REPO, 'assets/img/design/bg-geometric.jpg')).convert('RGB')
        sc = D * 1.25 / geo.height; geo = geo.resize((round(geo.width * sc), round(geo.height * sc)), Image.LANCZOS)
        inner = geo.crop((geo.width - D, (geo.height - D) // 2, geo.width, (geo.height - D) // 2 + D))
        ramp = Image.new('L', (D, 1)); sm = lambda t: t * t * (3 - 2 * t)
        ramp.putdata([int(255 * (1 - sm(min(1, max(0, (x / D - .3) / .4))))) for x in range(D)])
        inner.paste(Image.new('RGB', (D, D), (252, 252, 253)), (0, 0), ramp.resize((D, D)))
        d = ImageDraw.Draw(inner)
        f_to, f_big = ImageFont.truetype(F + 'Poppins-ExtraBold.ttf', 120), ImageFont.truetype(F + 'Poppins-ExtraBold.ttf', 300)
        d.text(centered(d, 'TO', f_to, c, c - 175), 'TO', font=f_to, fill=SKY)
        m = Image.new('L', (D, D), 0); md = ImageDraw.Draw(m); md.text(centered(md, '$1M+', f_big, c, c + 55), '$1M+', font=f_big, fill=255)
        bb = m.getbbox(); txt = Image.new('RGB', (D, D), NAVY); txt.paste(grad(bb[2] - bb[0], bb[3] - bb[1], ((0, SKY), (1, NAVY))), bb[:2]); inner.paste(txt, (0, 0), m)
    else:
        # brand purple with the soft blue glow, white letter with a gentle shadow
        inner = grad(D, D, ((0, (43, 10, 128)), (.55, NAVY), (1, (32, 5, 86))))
        glow = Image.new('L', (D, D), 0); ImageDraw.Draw(glow).ellipse([c + 80, -200, c + 760, c + 120], fill=120)
        inner.paste(Image.new('RGB', (D, D), SKY), (0, 0), glow.filter(ImageFilter.GaussianBlur(150)))
        f = ImageFont.truetype(F + 'Poppins-ExtraBold.ttf', 600)
        pos = centered(ImageDraw.Draw(inner), letter, f, c, c + 10)
        sh = Image.new('L', (D, D), 0); ImageDraw.Draw(sh).text((pos[0] + 10, pos[1] + 18), letter, font=f, fill=110)
        inner.paste(Image.new('RGB', (D, D), (10, 2, 40)), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
        ImageDraw.Draw(inner).text(pos, letter, font=f, fill=WHITE)
    # assemble at 2x for smooth edges: gradient disc, then the artwork inset by the ring width
    S = 2; DD = D * S
    out = Image.new('RGBA', (DD, DD), (0, 0, 0, 0))
    disc = Image.new('L', (DD, DD), 0); ImageDraw.Draw(disc).ellipse([0, 0, DD - 1, DD - 1], fill=255)
    out.paste(grad(DD, DD, ((0, AQUA), (1, ROYAL))), (0, 0), disc)
    r = RING * S; hole = Image.new('L', (DD, DD), 0); ImageDraw.Draw(hole).ellipse([r, r, DD - 1 - r, DD - 1 - r], fill=255)
    out.paste(inner.resize((DD, DD), Image.LANCZOS), (0, 0), hole)
    return out.resize((D, D), Image.LANCZOS)

def main():
    for sub in ('story', 'square'): os.makedirs(os.path.join(HERE, sub), exist_ok=True)
    tiles = []
    for i, (letter, label) in enumerate(ITEMS):
        slug = f'{i + 1}-' + label.lower().replace('$', '').replace(' ', '-')
        sq = circle_cover(i); sq.save(os.path.join(HERE, 'square', slug + '.png')); tiles.append((sq, label))
        # story upload: the round cover filling the width, centered where Instagram crops its circle
        st = Image.new('RGB', (1080, 1920), (37, 7, 98)); st.paste(sq, (0, 420), sq); st.save(os.path.join(HERE, 'story', slug + '.png'))
    # preview: the row as it shows on a profile (circle crop, grey ring, label)
    S = 2; d0 = 150 * S; gap = 40 * S; W = len(tiles) * (d0 + gap) + gap; H = 260 * S
    pv = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(pv); fl = ImageFont.truetype(F + 'Poppins-SemiBold.ttf', 22 * S)
    for k, (sq, label) in enumerate(tiles):
        x = gap + k * (d0 + gap); y = 30 * S
        d.ellipse([x - 8 * S, y - 8 * S, x + d0 + 8 * S, y + d0 + 8 * S], fill=(219, 219, 224))
        d.ellipse([x - 4 * S, y - 4 * S, x + d0 + 4 * S, y + d0 + 4 * S], fill=WHITE)
        m = Image.new('L', (d0, d0), 0); ImageDraw.Draw(m).ellipse([0, 0, d0 - 1, d0 - 1], fill=255)
        t = sq.resize((d0, d0), Image.LANCZOS); pv.paste(t, (x, y), t)
        tx, _ = centered(d, label, fl, x + d0 / 2, 0); d.text((tx, y + d0 + 24 * S), label, font=fl, fill=(28, 27, 34))
    pv.resize((W // S, H // S), Image.LANCZOS).save(os.path.join(HERE, 'preview.png'))
    print('built', len(tiles), 'covers')
main()
