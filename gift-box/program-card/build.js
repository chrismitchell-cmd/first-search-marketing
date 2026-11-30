// Builds the print files for the 7 x 5 in referral / loyalty card.
//   node build.js        (needs Python 3 with Pillow and img2pdf: pip install img2pdf)
// Outputs (next to this file):
//   program-card-print.pdf             2 pages, exactly 7 x 5 in each (trimmed, no bleed), front then back:
//                                      the size Vistaprint asks for.
//   program-card-print-bleed.pdf       the same at 7.25 x 5.25 in (0.125 in bleed), for printers that want bleed.
//                                      Each page is one 600 dpi image, so gradients, shadows and see-through
//                                      boxes print exactly as designed in any viewer or print software.
//   proof-front.png, proof-back.png    trimmed to 7 x 5 in at 300 dpi, for review
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path');
const out = (f) => path.join(__dirname, f);
async function shoot(b, dpi, trim, names) {
  const p = await b.newPage({ viewport: { width: 800, height: 1300 }, deviceScaleFactor: dpi / 96 });
  await p.goto('file://' + out('index.html')); await p.evaluate(() => document.fonts.ready);
  await p.addStyleTag({ content: 'body{display:block!important;padding:0!important;background:#fff}' });
  const sides = await p.$$('.side'), bl = trim ? 12 : 0;   // 0.125 in = 12 css px
  for (let i = 0; i < names.length; i++) {
    const box = await sides[i].boundingBox();
    await p.screenshot({ path: out(names[i]), clip: { x: box.x + bl, y: box.y + bl, width: box.width - 2 * bl, height: box.height - 2 * bl } });
  }
  await p.close();
}
(async () => {
  const b = await chromium.launch();
  await shoot(b, 600, false, ['.print-front.png', '.print-back.png']);   // full bleed, 4350 x 3150 px
  await shoot(b, 300, true, ['proof-front.png', 'proof-back.png']);
  await b.close();
  execFileSync('python3', ['-c', `
import img2pdf, os
from PIL import Image
d = ${JSON.stringify(__dirname)}
bleed, trim = [], []
for n in ('front', 'back'):
    src = os.path.join(d, '.print-%s.png' % n); im = Image.open(src).convert('RGB'); os.remove(src)
    b = os.path.join(d, '.bleed-%s.jpg' % n); t = os.path.join(d, '.trim-%s.jpg' % n)
    im.save(b, quality=95, subsampling=0, dpi=(600, 600)); bleed.append(b)
    e = 75                                                   # 0.125 in at 600 dpi
    im.crop((e, e, im.width - e, im.height - e)).save(t, quality=95, subsampling=0, dpi=(600, 600)); trim.append(t)
lay = lambda w, h: img2pdf.get_layout_fun((img2pdf.in_to_pt(w), img2pdf.in_to_pt(h)))
open(os.path.join(d, 'program-card-print.pdf'), 'wb').write(img2pdf.convert(trim, layout_fun=lay(7, 5)))
open(os.path.join(d, 'program-card-print-bleed.pdf'), 'wb').write(img2pdf.convert(bleed, layout_fun=lay(7.25, 5.25)))
for f in bleed + trim: os.remove(f)
`]);
  console.log('built');
})();
