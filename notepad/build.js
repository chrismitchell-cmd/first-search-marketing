// Builds the print files for the 5.5 x 8.5 in event notepad.
//   node build.js        (needs Python 3 with Pillow and img2pdf: pip install img2pdf)
// Outputs: notepad-print.pdf (exactly 5.5 x 8.5 in), notepad-print-bleed.pdf (5.75 x 8.75 in, 0.125 in bleed),
//          proof.png (trimmed, 300 dpi). Each PDF page is one 600 dpi image, so the glow and gradients print as designed.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path');
const out = (f) => path.join(__dirname, f);
async function shoot(b, dpi, trim, name) {
  const p = await b.newPage({ viewport: { width: 700, height: 1000 }, deviceScaleFactor: dpi / 96 });
  await p.goto('file://' + out('index.html')); await p.evaluate(() => document.fonts.ready);
  await p.addStyleTag({ content: 'body{display:block!important;padding:0!important;background:#fff}' });
  const r = await (await p.$('.sheet')).boundingBox(), t = trim ? 12 : 0;
  await p.screenshot({ path: out(name), clip: { x: r.x + t, y: r.y + t, width: r.width - 2 * t, height: r.height - 2 * t } });
  await p.close();
}
(async () => {
  const b = await chromium.launch();
  await shoot(b, 600, false, '.print.png'); await shoot(b, 300, true, 'proof.png');
  await b.close();
  execFileSync('python3', ['-c', `
import img2pdf, os
from PIL import Image
d = ${JSON.stringify(__dirname)}
im = Image.open(os.path.join(d, '.print.png')).convert('RGB'); os.remove(os.path.join(d, '.print.png'))
b, t = os.path.join(d, '.b.jpg'), os.path.join(d, '.t.jpg')
im.save(b, quality=95, subsampling=0, dpi=(600, 600)); im.crop((75, 75, im.width - 75, im.height - 75)).save(t, quality=95, subsampling=0, dpi=(600, 600))
lay = lambda w, h: img2pdf.get_layout_fun((img2pdf.in_to_pt(w), img2pdf.in_to_pt(h)))
open(os.path.join(d, 'notepad-print.pdf'), 'wb').write(img2pdf.convert([t], layout_fun=lay(5.5, 8.5)))
open(os.path.join(d, 'notepad-print-bleed.pdf'), 'wb').write(img2pdf.convert([b], layout_fun=lay(5.75, 8.75)))
os.remove(b); os.remove(t)
`]);
  console.log('built');
})();
