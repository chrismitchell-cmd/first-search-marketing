// Builds the print files for the landscape thank-you card (5.5 x 4.25 in folded, top fold).
//   node build.js        (needs Python 3 with Pillow and img2pdf: pip install img2pdf)
// Outputs (next to this file):
//   thank-you-card-print.pdf          2 pages, exactly 5.5 x 8.5 in each, flat (no bleed): outside sheet, then inside sheet.
//                                     Outside: back on top (upside down, as printers expect for a top fold), front below.
//   thank-you-card-print-bleed.pdf    the same with 0.125 in bleed on every edge: 5.75 x 8.75 in
//   thank-you-card-panels.pdf         4 pages, 5.5 x 4.25 in each, every panel the right way up:
//                                     front, inside top (message), inside bottom (note), back. For printers that ask per panel.
//   proof-outside.png, proof-inside.png, proof-front.png   300 dpi proofs for review
// Every page is one 600 dpi image, so gradients, shadows and glows print exactly as designed.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path');
const out = (f) => path.join(__dirname, f);
const BL = 12;   // 0.125 in bleed = 12 css px
async function page(b, dpi, css = '') {
  const p = await b.newPage({ viewport: { width: 700, height: 1900 }, deviceScaleFactor: dpi / 96 });
  await p.goto('file://' + out('index.html')); await p.evaluate(() => document.fonts.ready);
  await p.addStyleTag({ content: 'body{display:block!important;padding:0!important;background:#fff}' + css });
  return p;
}
async function sheets(b, dpi, trim, names) {
  const p = await page(b, dpi), s = await p.$$('.spread'), t = trim ? BL : 0;
  for (let i = 0; i < names.length; i++) {
    const r = await s[i].boundingBox();
    await p.screenshot({ path: out(names[i]), clip: { x: r.x + t, y: r.y + t, width: r.width - 2 * t, height: r.height - 2 * t } });
  }
  await p.close();
}
async function panels(b, dpi, list) {
  // each panel trimmed (inside the sheet's bleed), the back un-rotated so it reads the right way up
  const p = await page(b, dpi, '.back{transform:none!important}');
  for (const [sel, name] of list) {
    const pan = await p.$(sel), sp = await pan.evaluateHandle(e => e.closest('.spread'));
    const r = await pan.boundingBox(), q = await sp.asElement().boundingBox();
    const x0 = Math.max(r.x, q.x + BL), y0 = Math.max(r.y, q.y + BL), x1 = Math.min(r.x + r.width, q.x + q.width - BL), y1 = Math.min(r.y + r.height, q.y + q.height - BL);
    await p.screenshot({ path: out(name), clip: { x: x0, y: y0, width: x1 - x0, height: y1 - y0 } });
  }
  await p.close();
}
(async () => {
  const b = await chromium.launch();
  await sheets(b, 600, false, ['.print-outside.png', '.print-inside.png']);   // full bleed, 3450 x 5250 px
  await panels(b, 600, [['.front', '.panel-1.png'], ['.msg', '.panel-2.png'], ['.note', '.panel-3.png'], ['.back', '.panel-4.png']]);
  await sheets(b, 300, true, ['proof-outside.png', 'proof-inside.png']);
  await panels(b, 300, [['.front', 'proof-front.png']]);
  await b.close();
  execFileSync('python3', ['-c', `
import img2pdf, os
from PIL import Image
d = ${JSON.stringify(__dirname)}
def jpg(src, crop=0):
    im = Image.open(os.path.join(d, src)).convert('RGB'); os.remove(os.path.join(d, src))
    if crop: im = im.crop((crop, crop, im.width - crop, im.height - crop))
    f = os.path.join(d, src.replace('.png', '.%d.jpg' % crop)); im.save(f, quality=95, subsampling=0, dpi=(600, 600)); return f
def keep(src):
    im = Image.open(os.path.join(d, src)).convert('RGB')
    f = os.path.join(d, src.replace('.png', '.k.jpg')); im.save(f, quality=95, subsampling=0, dpi=(600, 600)); return f
lay = lambda w, h: img2pdf.get_layout_fun((img2pdf.in_to_pt(w), img2pdf.in_to_pt(h)))
bleed = [keep('.print-outside.png'), keep('.print-inside.png')]
trim = [jpg('.print-outside.png', 75), jpg('.print-inside.png', 75)]   # 0.125 in at 600 dpi
pan = [jpg('.panel-%d.png' % i) for i in (1, 2, 3, 4)]
open(os.path.join(d, 'thank-you-card-print.pdf'), 'wb').write(img2pdf.convert(trim, layout_fun=lay(5.5, 8.5)))
open(os.path.join(d, 'thank-you-card-print-bleed.pdf'), 'wb').write(img2pdf.convert(bleed, layout_fun=lay(5.75, 8.75)))
open(os.path.join(d, 'thank-you-card-panels.pdf'), 'wb').write(img2pdf.convert(pan, layout_fun=lay(5.5, 4.25)))
for f in bleed + trim + pan: os.remove(f)
`]);
  console.log('built');
})();
