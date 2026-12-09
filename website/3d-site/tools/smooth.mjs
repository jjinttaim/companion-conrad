import puppeteer from 'puppeteer-core';
const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--hide-scrollbars'] });
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
await page.goto('http://127.0.0.1:8765/index.html', { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__cm && window.__cm.ready, { timeout: 120000 });
const an = await page.evaluate(() => window.__cm.anchors());
await page.evaluate((y) => { document.documentElement.style.scrollSnapType = 'none'; window.scrollTo({ top: y, behavior: 'instant' }); }, (an[2] + an[3]) / 2 - 60);
await new Promise((r) => setTimeout(r, 1000));
await page.mouse.move(720, 450);
const f0 = await page.evaluate(() => window.__cm.progress());
const t0 = Date.now();
await page.mouse.wheel({ deltaY: 120 });
const tr = [];
for (let k = 0; k < 10; k++) { await new Promise((r) => setTimeout(r, 50)); tr.push(`${Date.now() - t0}ms:${(await page.evaluate(() => window.__cm.progress())).toFixed(3)}`); }
console.log(`one 120px wheel step: f ${f0.toFixed(3)} -> target ${(await page.evaluate(() => window.__cm.target())).toFixed(3)}\n` + tr.join('  '));
await browser.close();
