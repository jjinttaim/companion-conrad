// Does a resize leave a black frame? Sample the WebGL canvas right after the app's own resize handler runs.
import puppeteer from 'puppeteer-core';
const page = process.argv[2];
const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new',
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage();
await p.setViewport({ width: 1440, height: 900 });
await p.goto('http://localhost:8765/' + page, { waitUntil: 'load' });
await p.waitForFunction(() => window.__cm && window.__cm.ready && window.__dbg, { timeout: 90000 });
await new Promise((r) => setTimeout(r, 1500));
await p.evaluate(() => {
  const gl = document.getElementById('gl');
  const c = document.createElement('canvas'); c.width = 64; c.height = 40;
  const x = c.getContext('2d', { willReadFrequently: true });
  window.__samples = [];
  new ResizeObserver(() => {
    x.clearRect(0, 0, 64, 40);
    x.drawImage(gl, 0, 0, 64, 40);
    const d = x.getImageData(0, 0, 64, 40).data;
    let s = 0, lit = 0;
    for (let i = 0; i < d.length; i += 4) { s += d[i] + d[i + 1] + d[i + 2]; if (d[i] + d[i + 1] + d[i + 2] > 30) lit++; }
    window.__samples.push({ mean: +(s / (d.length / 4) / 3).toFixed(2), lit, w: gl.width, h: gl.height });
  }).observe(document.body);
});
await new Promise((r) => setTimeout(r, 300));
for (const w of [1400, 1360, 1440]) { await p.setViewport({ width: w, height: 900 }); await new Promise((r) => setTimeout(r, 500)); }
console.log(page, JSON.stringify(await p.evaluate(() => window.__samples)));
await b.close();
