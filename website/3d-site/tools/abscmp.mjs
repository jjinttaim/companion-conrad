// Same absolute camera poses on two builds: frames should match if the builds behave the same.
import puppeteer from 'puppeteer-core';
import fs from 'fs';
const [page, out] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new',
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage();
await p.setViewport({ width: 1440, height: 900 });
await p.goto('http://localhost:8765/' + page, { waitUntil: 'load' });
await p.waitForFunction(() => window.__cm && window.__cm.ready && window.__dbg, { timeout: 90000 });
await p.addStyleTag({ content: '.stage>svg,.stage>.layer,.beats,header.top{visibility:hidden!important}' });
await p.evaluate(() => { document.documentElement.style.scrollSnapType = 'none'; });
const poses = [[-0.756, 0.505, 1.526, -0.05, 0.06, 0], [-0.177, 0.15, 0.512, -0.16, 0.06, 0], [0.883, 0.562, 0.537, 0.05, 0.05, 0], [-1.186, 0.874, 1.389, -0.02, 0.06, 0]];
for (const [k, q] of poses.entries()) {
  await p.evaluate((q) => { window.__camHook = (c) => { c.position.set(q[0], q[1], q[2]); c.lookAt(q[3], q[4], q[5]); }; }, q);
  await new Promise((r) => setTimeout(r, 700));
  await p.screenshot({ path: `${out}/p${k}.png`, captureBeyondViewport: false });
}
console.log(page, 'near/far', await p.evaluate(() => [window.__dbg.camera.near.toFixed(4), window.__dbg.camera.far.toFixed(4)]));
await b.close();
