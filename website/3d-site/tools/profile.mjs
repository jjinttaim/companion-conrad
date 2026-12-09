// Speed profile: how fast the copy and the story clock move per pixel of scroll, sampled through two scenes.
import puppeteer from 'puppeteer-core';
const [W = '1440', H = '900'] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--hide-scrollbars'] });
const page = await browser.newPage();
const errs = [];
page.on('pageerror', (e) => errs.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
await page.setViewport({ width: +W, height: +H, deviceScaleFactor: 1 });
await page.goto('http://127.0.0.1:8765/index.html', { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__cm && window.__cm.ready, { timeout: 120000 });
await page.evaluate(() => { document.documentElement.style.scrollSnapType = 'none'; });
const an = await page.evaluate(() => window.__cm.anchors());
const docH = await page.evaluate(() => document.documentElement.scrollHeight);
console.log(`${W}x${H} centers ${an.map(Math.round).join(' ')}  doc ${(docH / +H).toFixed(1)} screens`);
const rows = [];
const y0 = an[2], y1 = an[4];
let prev = null;
for (let k = 0; k <= 16; k++) {
  const y = y0 + ((y1 - y0) * k) / 16;
  await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), y);
  await new Promise((r) => setTimeout(r, 450));
  const r = await page.evaluate(() => {
    const c = document.querySelectorAll('.beat')[3].querySelector('.copy').getBoundingClientRect();
    return { f: window.__cm.progress(), cy: c.top + c.height / 2 };
  });
  if (prev) rows.push(`y+${Math.round(y - y0)}: f=${r.f.toFixed(3)} copy speed ${(-(r.cy - prev.cy) / (y - prev.y)).toFixed(2)}x`);
  prev = { y, cy: r.cy };
}
console.log(rows.join('\n'));
console.log('errors:', errs.length ? errs.slice(0, 5).join(' | ') : 'none');
await browser.close();
