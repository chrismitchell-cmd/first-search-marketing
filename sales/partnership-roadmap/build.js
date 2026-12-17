// Builds the sales graphic for the 6-month Strategic Marketing Partnership.
//   node build.js
// Outputs (next to this file): partnership-4-steps.png (3840 x 2160) and partnership-4-steps.pdf (one 16:9 page).
const { chromium } = require('playwright');
const path = require('path');
const out = (f) => path.join(__dirname, f);
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 });
  await p.goto('file://' + out('index.html')); await p.evaluate(() => document.fonts.ready);
  await p.addStyleTag({ content: 'body{background:#fff}' });
  await p.screenshot({ path: out('partnership-4-steps.png'), clip: { x: 0, y: 0, width: 1920, height: 1080 } });
  await p.pdf({ path: out('partnership-4-steps.pdf'), width: '1920px', height: '1080px', printBackground: true, pageRanges: '1' });
  await b.close();
})();
