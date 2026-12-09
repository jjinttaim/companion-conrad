// Z-fighting check: hold time still, turn the camera by tiny steps around the model, and count pixels that jump.
import puppeteer from 'puppeteer-core';
import fs from 'fs';
const [page, out, scene = '0', steps = '10', stepDeg = '0.02'] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new',
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage();
await p.setViewport({ width: 1440, height: 900 });
await p.goto('http://localhost:8765/' + page, { waitUntil: 'load' });
await p.waitForFunction(() => window.__cm && window.__cm.ready && window.__dbg, { timeout: 90000 });
await p.addStyleTag({ content: '.stage>svg,.stage>.layer,.beats,header.top{visibility:hidden!important}' });
await p.evaluate(() => { document.documentElement.style.scrollSnapType = 'none'; });
await p.evaluate((i) => scrollTo(0, window.__cm.anchors()[i]), +scene);
await new Promise((r) => setTimeout(r, 2500));
// freeze the camera where it is, then step it around the vertical axis through the model centre
await p.evaluate(() => {
  const { THREE, camera } = window.__dbg;
  const base = camera.position.clone(), pivot = new THREE.Vector3(-0.05, 0.05, 0), up = new THREE.Vector3(0, 1, 0);
  const look = new THREE.Vector3(); camera.getWorldDirection(look); const aim = camera.position.clone().add(look.multiplyScalar(base.distanceTo(pivot)));
  window.__ang = 0;
  window.__camHook = (c) => { c.position.copy(base).sub(pivot).applyAxisAngle(up, window.__ang).add(pivot); const a = aim.clone().sub(pivot).applyAxisAngle(up, window.__ang).add(pivot); c.lookAt(a); };
});
for (let k = 0; k < +steps; k++) {
  await p.evaluate((a) => { window.__ang = a; }, (k * +stepDeg * Math.PI) / 180);
  await new Promise((r) => setTimeout(r, 250));
  await p.screenshot({ path: `${out}/m${String(k).padStart(2, '0')}.png`, captureBeyondViewport: false });
}
console.log('near/far', await p.evaluate(() => [window.__dbg.camera.near, window.__dbg.camera.far]));
await b.close();
