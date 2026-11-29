// Renders SVG files to PNG with headless Chromium (Playwright). Usage: node svg2png.js a.svg [b.svg ...]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 2 });
  for (const f of process.argv.slice(2)) {
    const svg = fs.readFileSync(f, 'utf8');
    const m = svg.match(/<svg[^>]*width="([\d.]+)(?:pt|px)?"[^>]*height="([\d.]+)(?:pt|px)?"/);
    let w = 1200, h = 800;
    if (m) { w = Math.ceil(parseFloat(m[1]) * (svg.includes('pt"') ? 4 / 3 : 1)); h = Math.ceil(parseFloat(m[2]) * (svg.includes('pt"') ? 4 / 3 : 1)); }
    await page.setViewportSize({ width: w, height: h });
    await page.setContent(`<html><body style="margin:0;background:#fff">${svg}</body></html>`);
    const el = await page.$('svg');
    await el.screenshot({ path: f.replace(/\.svg$/, '.png') });
  }
  await browser.close();
})();
