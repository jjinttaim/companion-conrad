# CompAnIon 3D scrolling website

- Published page (artifact): https://claude.ai/artifact/HtENeRPDbJwGC1fL16HRs7 (slug 88b96471-3991-4a41-a6ad-eba842500a4a)
- Design canvas (flat mockups): https://claude.ai/artifact/CFLixt2Pf1XoZbuvsjNMiK
- Original 3D model: `build/3d/CompAnIon_prototype.blend` in this repository (`/mnt/project-files/build/3d/` in the original working folder)

## Folders
- `site/` the deployed files as is: index.html, specs.html, poster.jpg (image shown when WebGL is not available), app.js (build output), companion.glb.txt (the model glb as base64)
- `site/poster.jpg` was rewritten when the shared folder saved it, so its bytes differ from the deployed file (the image is the same). Compare hashes with index.html and app.js instead.
- `src/main.js` the source of app.js (three.js 0.187, 8 scenes, hologram face, judge chip cut, button restore, exploded view)
- `tools/` export_web.py (.blend → glb), slim.mjs (removes 3 power cables and quantizes), gen_specs.py (generates specs.html), shot.mjs, shotpage.mjs, poster.mjs, dbg.mjs, behave.mjs, profile.mjs, smooth.mjs, keytest2.mjs, press.mjs (headless Chrome checks)

## Rebuilding
1. `pip install bpy`, then `python tools/export_web.py -- CompAnIon_prototype.blend companion.glb` (in bpy module mode, run `python` instead of `blender -b -P`, with 2 arguments after `--`)
2. `npm ci`, then `node tools/slim.mjs companion.glb companion_q.glb` → `base64 -w0 companion_q.glb > site/companion.glb.txt`
3. Put the character count (`wc -c site/companion.glb.txt`) into MODEL_CHARS and build:
   `npx esbuild src/main.js --bundle --minify --format=esm --target=es2020 --define:MODEL_CHARS=<count> --outfile=site/app.js`
4. Check: `cd site && python3 -m http.server 8765`, then `node tools/shot.mjs out 1440 900 all` (phone: 390 844)
5. Publish: the 5 files in site/ with publish_files, using the slug above

## Why it is built this way
- The artifact server does not serve .glb files, so the model is uploaded as a base64 text file and decoded in the page with GLTFLoader.parse.
- Because of the page's CSP, a plugin makes textures load with TextureLoader (blob img) instead of ImageBitmapLoader (fetch).
- Materials must be excluded from gltf-transform dedup (otherwise LED materials of the same color merge and cannot be turned on and off separately).
- prune deletes the UVs of Holo_Face, so the face plane is rebuilt in code as a PlaneGeometry (108×64.8 mm).
- The other devices in the house (plug, bulb, speaker, sensor, router) are flat icons on screen, not 3D. The model has only 1 camera.

## Scroll rhythm (12/8 second pass, soft brake)
- The first pass (a full stop at every scene, text fixed with sticky) was changed after Jaemin's feedback that "the big speed difference feels choppy". In that version the 3D sped up to 3 times the average between scenes and then dropped to 0.
- Now the page scrolls normally, and the text and the 3D follow one story clock, tau. tau = i + x - KB*sin(2πx), where x is the progress between scenes (0 to 1) and KB = (1 - BRAKE)/(2π).
- BRAKE = 0.4 (main.js). Speed is 0.4x at a scene and 1.6x at the fastest point between scenes (measured headless: 0.39x and 1.28x). Lower values slow down more at scenes (0 is an instant stop), and 1 is constant speed.
- Text: one .beats layer is stuck with sticky, and JS moves each text block with translate3d(0, LINE + (i - tau)*GAP). On desktop, the scene spacing SEG is 1.2 screens, the text spacing GAP is 1.0 screen, and the reading line is the middle of the screen. On phones, SEG is 0.95, GAP is 0.62, and the reading line is 16px below the stage.
- tau follows its target with a 0.12 s time constant to smooth out mouse wheel steps (dt at most 0.1 s). With the reduced motion setting, it follows instantly and snapping is turned off.
- Camera: the scene shots are joined with a Hermite curve (tension 0.6) so the direction does not kink when passing a scene. Distance (r) is interpolated on a log scale.
- Snap: a 1px point (.snap, created by JS, proximity) at the middle of each scene. Letting go within about a third of a screen of a scene slides to its middle, and the space between scenes is free.
- Judge chip cut: 0.45 s after tau comes within -0.1 of the judge scene, or right away once it passes judge +0.12. It resets when scrolling back below audit +0.5. The flying letters in the audit scene repeat on a timer only while tau is near 3.
- Keyboard: PageDown and Space go to the middle of the next scene, PageUp to the previous scene (main.js keydown). Nothing happens when focus is on a button or input, or when a modifier key is held. #links, Back, and Tab focus moves also go to the matching scene.
- Without scripts (no .js-story), the text simply stacks over the stage. Without WebGL, only the text moves over poster.jpg.
- .stage and .beats use overflow: clip (hidden would turn them into scroll boxes).
- The approval button label is changed through lastChild.nodeValue. Changing textContent would delete the white circle inside the button (span.cap). This was fixed on the artifact page on 12/8 and carried over to the source.
- Check scripts (tools/): behave.mjs (snap, wheel, links, Tab, deep links, no WebGL, reduced motion), profile.mjs (speed curve), smooth.mjs (wheel), keytest2.mjs (keyboard), press.mjs (approval button), shot.mjs (scene shots, fractional scenes through __cm.scrollFor).

## 3D flicker (12/8 night)
- Cause 1: the printed text, labels, and the screen lying inside the hood floated only 0.01 to 0.06 mm above the surface below them (web quantization raised the top of the base plate by 0.017 mm, leaving 0.013 mm to the text). The camera depth range was fixed at 5 mm to 20 m, so at the model's distance (about 1.7 m) one depth step was about 0.03 mm. The two surfaces could not be told apart, so they took turns showing whenever the camera moved (z-fighting).
- Fix: on load, compute the model's bounding box (including the exploded state, with a 0.06 m margin), and every frame set near = max(0.01, distance to the box × 0.7) and far = distance to the center + radius × 1.1. Per scene, near is 0.2 to 1.04 m, 50 to 300 times more precise.
- Cause 2: every ResizeObserver call ran setPixelRatio and setSize unconditionally. Resizing a canvas clears the drawing even when the size is the same, and that frame shows black. Fix: call setSize only when the size or DPR changes, and when it does, update + render right there.
- Intended flicker: the LEDs in the brain hack scene (square wave from sin(T*23), about 3.7 times per second), face static (every 0.07 s), and normal eye blinks (every 2.6 to 6 s).
- Check tools (tools/): flick.mjs (consecutive frames per scene), micro.mjs and abscmp.mjs (compare two builds at the same camera pose, needs a debug build with __dbg and __camHook), resizetest.mjs (whether the canvas goes blank right after a resize).

## Publishing notes (12/8)
- The artifact server rejects with 409 a publish_files that changes lines changed recently. app.js has one very long line, and a new build renames every minified name, so this almost always happens.
- Forced overwrite (! after base_version) is blocked by auto mode. Instead, edit_version (path: app.js) puts only the changed parts into the live file. The 12/8 flicker fix went in this way: four edits from tools/make_patch.py applied to the live app.js. So site/app.js has different names from a fresh build of src/main.js, but renders pixel for pixel the same at the same pose (checked with abscmp.mjs).
- Next time src/main.js changes a lot: the new build must be uploaded whole, so first get Jaemin's OK to overwrite, or discuss uploading under a new file name.
