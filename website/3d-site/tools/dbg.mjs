import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage();
p.on('console', (m) => { if (!/GL Driver/.test(m.text())) console.log('console', m.text()); });
await p.setViewport({ width: 1440, height: 900 });
await p.goto('http://127.0.0.1:8765/index.html', { waitUntil: 'domcontentloaded' });
await p.waitForFunction(() => window.__cm && window.__cm.ready, { timeout: 120000 });
const info = await p.evaluate(() => {
  const f = window.__cm.M.face;
  f.updateWorldMatrix(true, false);
  const g = f.geometry;
  const pos = g.attributes.position, uv = g.attributes.uv;
  const e = f.matrixWorld.elements.map((v) => +v.toFixed(5));
  return { type: f.type, visible: f.visible, scale: f.scale.toArray(), pos: f.position.toArray(), world: e, count: pos.count, posNorm: pos.normalized, posArr: Array.from(pos.array).slice(0, 12), uvNorm: uv && uv.normalized, uvArr: uv && Array.from(uv.array).slice(0, 8), idx: g.index && Array.from(g.index.array), mat: f.material.type, op: f.material.opacity };
});
console.log(JSON.stringify(info, null, 1));
await b.close();
