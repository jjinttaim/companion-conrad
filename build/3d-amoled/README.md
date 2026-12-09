# CompAnIon finished product 3D model (concept), AMOLED version

A copy of the original model (`build/3d/`) with only the hologram screen changed from the 5-inch LCD to a **Waveshare 5.5-inch HDMI AMOLED**. The original is still there, so to roll back, use `build/3d/`.

## What changed from the original

- Screen: outline 140.4 x 74.76 mm (corner r4), active area 121.76 x 68.70 mm, AMOLED + PCB thickness 4.8 mm (from the Waveshare dimension drawing). The blue PCB on the back, full-size HDMI port, micro USB power, audio jack, and micro USB touch port are placed in their real positions. The long edge with the ports faces the front (-y) to leave room for the HDMI plug
- Top panel screen window: 110 x 66 mm → 124 x 70.4 mm
- Face image: 800 x 480 (5:3) → 854 x 480 (16:9, the ratio of the real 1920 x 1080)
- Material name: Screen_5inch → Screen_AMOLED_5.5inch (cm_states.py updated too)
- Hood, transparent sheet, and main unit sizes are unchanged. The reflection height of the screen is almost the same as the original, so the hood window was not changed
- All renders were made again (Cycles 64 samples + denoise). Angles where the screen is not visible (judge box, rear, top) look almost the same as the original

A Blender model of "what it will look like when it is built". The outer dimensions are proposed values because the team has not decided them yet. The parts inside follow the real sizes from the purchase list.

## Files

| File | Contents |
| --- | --- |
| `CompAnIon_prototype.blend` | Blender file (saved in Blender 5.3, textures and fonts packed) |
| `CompAnIon_prototype_blender5.1.blend` | The same model saved in Blender 5.1. Open this file in Blender 5.1 or 5.2 |
| `renders/01_hero.png` | Overall view |
| `renders/02_hologram_front.png` | The hologram face at eye level |
| `renders/02b_hologram_calm_vs_blocked.png` | Face expressions: normal and blocked |
| `renders/03_judge_box.png` | Judge box close-up (seal window, approval button, indicator lights) |
| `renders/04_rear_ports_cables.png` | Rear ports and cable connections |
| `renders/05_top_dimensions.png` | Layout and dimensions seen from above |
| `renders/06_exploded_annotated.png` | Exploded view (part labels) |
| `renders/07_normal_vs_blocked.png` | Normal state and blocked state compared |
| `renders/raw/` | Original renders without text |
| `scripts/` | Python scripts that rebuild the model |

## Assumed sizes (not final)

- Base plate 600 x 320 x 10 mm, dark gray (#2D2D2D), with device names and roles printed on it
- Main unit (AI core) 170 x 140 x 148 mm: 56 mm base box + 92 mm hologram hood. The hood's top corners are rounded to a 12 mm radius to match the "screen face" shape of the logo
- Judge box 160 x 100 x 55 mm (70 mm with the button), vertical edges chamfered 6 mm
- Camera: Tapo C200, 85.4 x 86.8 x 117.7 mm (manufacturer datasheet)

## Parts inside (real sizes)

- Main unit: Raspberry Pi 5 + Active Cooler, a 5.5-inch HDMI AMOLED (outline 140.4 x 74.76 mm, active area 121.76 x 68.70 mm) lying face up under the top panel window and stuck on with double-sided foam tape (VHB), a 45° half-mirror acrylic sheet, a USB speaker, 3 separation-of-powers LEDs (executive green, audit purple, judiciary white)
- Judge box: ESP32-S3 board (70 x 28 mm) + ATECC608 board on a perfboard right under the seal window, a 4-channel relay (77 x 54 mm, one channel per device, channel 1 is the camera's 9V) on the floor, a 60 mm white approval button on the lid, CAMERA POWER (white) and BLOCKED (red) indicator lights on the front, PI LINK (USB-C), 9V IN, and CAMERA OUT on the back
- Cables: camera 9V adapter > judge box (relay) > camera, judge box USB-C > Pi USB, Pi power USB-C

## When building the real hologram

- Lay the screen face up. Tilt the transparent sheet 45° with its bottom edge toward the back and its top edge toward the viewer. Tilted the other way, the reflection does not reach the viewer.
- Flip the image on the screen vertically only (left and right stay the same).
- Lining the inside of the hood with light-absorbing black flocking paper makes only the face appear to float.
- Looking down from above, the screen itself is visible. A privacy (louver) film on the screen hides the screen at low angles so only the reflection shows. The renders include this film effect.

## Changing state in Blender

1. Open the `.blend` file and go to the Scripting tab at the top.
2. In the Text Editor, choose `cm_states.py` (text list at the top).
3. Edit the last two lines and press Run Script (Alt+P).

```python
STATE = "blocked"   # "normal" or "blocked"
EXPLODED = 0.0      # 0.0 assembled, 1.0 exploded view
```

In the blocked state, the front CAMERA POWER light turns off, the red BLOCKED light and the approval button light turn on, and the hologram face changes to the blocked face, with both eyes turned into flat bars. In the exploded view, the cables are hidden in renders only.

There are 7 cameras: CAM_Hero, CAM_Front_Hologram, CAM_Judge_Closeup, CAM_Rear, CAM_Top_Ortho, CAM_Exploded, CAM_Front_Wide. Sizes are modeled in mm, and `COMPANION_ROOT` scales them by 0.001 to meters. Rendering uses Cycles, and color management is Standard (AgX was dropped because it washes neon colors out to pastels).

## Rebuilding

Order in `scripts/`: `make_textures.py` (screen faces, seal sticker, and so on) > `build_scene.py` (creates the .blend) > `render_views.py` (renders) > `annotate.py` (label text). To change dimensions, edit the values near the top of `build_scene.py`. The scripts were run headless with `bpy` (pip), Blender installed as a Python module.
