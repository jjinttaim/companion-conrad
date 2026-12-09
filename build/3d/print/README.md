# CompAnIon 3D print files (prototype v1, 2026-12-08)

The main unit (AI core + hologram hood) and the judge box, split into parts that print on an FDM printer.
Every STL is **already placed in its print orientation and designed to print without supports**. Drop them into the slicer as is.

- A build plate of 180 × 180 mm or larger is enough (largest parts: main unit base 170 × 140 × 56, hood 170 × 92 × 100).
- Part dimensions match the real part drawings from the purchase list: Raspberry Pi 5 (+ Active Cooler), 5-inch HDMI LCD (B) or 5.5-inch AMOLED, USB speaker 84 × 43 × 32, 4-channel relay, YD-ESP32-S3, 60 mm button (SZH-LC043, M24 thread).
- Images: `previews/exploded.png` (exploded view), `previews/print_layout.png` (build plate layout).

## Two things to decide first

1. **Screen**: choose either the 5-inch LCD or the 5.5-inch AMOLED, and print **only one** top panel, for that screen.
   `core_top_panel_LCD5.stl` or `core_top_panel_AMOLED55.stl`. (`amoled_clip_x2.stl` only for AMOLED)
2. **Judge box rear plate**: print only one of the two.
   - `judge_io_plate_jacks.stl`: 6 holes for DC panel jacks (DC-022B, 5.5 × 2.1) + labels (IN A, IN B, 1 to 4). The cleanest option.
   - `judge_io_plate_slot.stl`: one long slot + cable tie holes. For passing through the DC adapters with attached cables from the current purchase list as they are.

## Parts to print

| File | What | Time | Filament |
|---|---|---|---|
| `fit_test_coupon.stl` | Fit test piece (**print first**) | 39 min | 10 g |
| `core_port_test.stl` | Test piece of just the Pi area (optional, checks the Pi ports before the main unit base) | 1 h 29 min | 25 g |
| `core_base.stl` | Main unit base (holds the Pi, speaker, LEDs) | 10 h 56 min | 175 g |
| `core_top_panel_AMOLED55.stl` or `core_top_panel_LCD5.stl` | Top panel (screen window) | 2 h 11 min / 2 h 20 min | 37 / 40 g |
| `hood_shell.stl` | Hologram hood | 8 h 28 min | 143 g |
| `hood_back_plate.stl` | Hood back plate | 2 h 1 min | 38 g |
| `judge_shell.stl` | Judge box body | 8 h 47 min | 141 g |
| `judge_lid.stl` | Judge box lid | 2 h 2 min | 35 g |
| `judge_deck.stl` | ESP32-S3 + ATECC608 deck | 27 min | 7 g |
| `judge_io_plate_jacks.stl` or `judge_io_plate_slot.stl` | Judge box rear plate | about 1 h | 16 to 18 g |
| `light_pipes_x5.stl` | 5 LED light pipes (clear or translucent filament) | 7 min | 1 g |
| `amoled_clip_x2.stl` | 2 AMOLED retaining clips (AMOLED only) | 4 min | 1 g |

- **Total**: one set of main parts takes about 36 hours and about 600 g. With the 2 test pieces, about 38 hours and 630 g → one 1 kg roll of PLA is enough.
- Times and weights come from actually slicing in PrusaSlicer 2.7. Settings: 0.4 nozzle, 0.2 mm layers, 3 walls, 5 top layers, 4 bottom layers, 15% gyroid infill, no supports, normal speed (outer wall 40, inner wall 60, infill 100 mm/s). High-speed printers such as Bambu Lab take roughly half the time. Settings file: `scripts/pla_standard.ini`.
- Material: matte black PLA recommended (Noir in the design system). Only the light pipes should be clear or translucent PLA or PETG.

## Printing tips

- **Do not rotate the parts.** The orientation in the file is the support-free orientation.
  - The top panel and judge lid are flipped so their outer face touches the bed → the outer face comes out smooth.
  - The hood prints standing on its front face (the side with the window). It is 100 mm tall, so turn on a **5 mm brim**.
  - The judge rear plate lies with its label side up.
- Turn on **elephant foot compensation** of 0.1 to 0.15 mm. The top panel fits inside the main unit walls with a 0.3 mm gap, so a spread first layer may keep it from fitting.
- The top of the Pi port window in the main unit's back wall and of the USB hole (28 mm) on the left of the judge box print as bridges. The slicer's default bridge settings are fine.

## Step 1: test piece first (39 min)

Hold `fit_test_coupon.stl` against the real parts to check the following.

- 25.5 mm hole: whether the 60 mm button's M24 thread goes in. The two 3.5 mm holes beside it (37.7 mm apart) are the locating holes from the button drawing.
- 8.2 mm hole: the DC-022B panel jack.
- 6 × 6 mm square hole: whether a light pipe fits.
- 4 posts: whether an M3 bolt cuts its own thread into the 2.7 mm hole, and passes freely through 3.4 mm. For M2.5: 2.2 mm (tight) / 2.9 mm (clearance).

If the fit is too tight or too loose, edit the numbers at the top of `scripts/companion_print.py` (`M3_PILOT`, `M25_PILOT`, `FIT`, `hole` in `BTN`) and regenerate (see "Changing the numbers" below).

The Pi 5 port positions come from the official drawing, and the window clearance is 0.6 mm per side, so before printing the 11-hour main unit base it is recommended to test-fit the Pi on `core_port_test.stl` (1 h 30 min).

## Step 2: laser cutting (DXF, units in mm)

| File | Material | Notes |
|---|---|---|
| `half_mirror_161x120_3mm.dxf` | 3 mm half-mirror (semi-transparent mirror) acrylic | Includes 6 mm corner cuts on all four corners. **Without the corner cuts it catches on the rounded inner corners of the hood and will not go in.** |
| `judge_window_80x68_2mm.dxf` | 2 mm clear acrylic | Judge box seal window. 4 M2.5 holes (2.9 mm) |

Send the DXF files to an acrylic laser cutting service as they are (every line is a cut line). The 600 × 320 base plate has no drawing yet because its layout is not decided. Cut it from MDF or foam PVC board.

## Small parts to buy separately (not in the purchase list)

| Part | Qty | Where |
|---|---|---|
| M3 × 12 bolt | 4 | Top panel → main unit base posts (tightened from under the base) |
| M3 × 8 bolt | 11 | Hood → top panel 4, hood back plate 4, judge deck 3 |
| M3 × 10 bolt | 4 | Judge lid |
| M2.5 × 6 bolt | 12 | Pi 4, relay 4, LCD 4 (8 total with AMOLED) |
| M2.5 × 8 bolt | 2 | AMOLED clips (AMOLED only) |
| M2.5 × 10 bolt | 4 | Seal window acrylic |
| 12 mm round rubber feet | 8 | Main unit 4, judge box 4 (0.6 mm recesses on the bottom) |
| 5 mm LED | 5 | Main unit 3 (green executive, purple audit, white judiciary), judge box 2 (white CAMERA POWER, red BLOCKED). Skip if already in the purchase list |
| FPC HDMI cable set (micro HDMI ↔ 90° HDMI A, 10 to 20 cm) | 1 | Pi → screen. Space beside the screen's HDMI port is tight, and a regular HDMI plug hits the main unit wall |
| Double-sided foam tape (VHB), cable ties, 2 mm foam pads | a little | Speaker, ATECC608, under the AMOLED clips |
| Black flocking sheet | one A5 sheet | Inside the hood (makes the hologram sharper) |
| (Optional) DC-022B panel jack | 6 | When using `judge_io_plate_jacks` |

The bolts cut their own threads into the PLA holes (self-tapping). Tightening too hard strips the holes, so tighten gently by hand.

## Step 3: assembly order

**Main unit**

1. 4 rubber feet on the main unit base.
2. Hold the Pi 5 (with cooler attached) slightly above its standoffs, slide it back so the ports enter the back wall window, set it down, and fasten with four M2.5 × 6.
3. Stick the speaker behind the front grille with foam tape.
4. Insert the 3 LEDs from behind into the holder holes on the inside of the front wall, and push the 3 light pipes in from the front (a drop of super glue).
5. Screen under the top panel:
   - AMOLED: set the screen inside the four corner guides facing the window, stick it with VHB tape, then fasten the 2 clips (holes over the posts, long side over the screen, foam pad in between) with M2.5 × 8.
   - LCD: M2.5 × 6 through the 4 ear holes.
6. Set the hood on the top panel and fix it to the hood tabs from under the top panel with four M3 × 8.
7. Slide the half mirror into the side grooves through the open back of the hood. It stops when it touches the top panel. **The mirror coating must face down and forward (toward the screen and the viewer)**, or the image appears doubled.
8. Black flocking on the inner walls and ceiling of the hood (avoiding the window and grooves).
9. Hood back plate from behind with four M3 × 8.
10. Plug in the cables (HDMI, screen power, speaker, LEDs), lower the top panel + hood assembly onto the main unit base, and fasten with M3 × 12 through **the 4 holes in the bottom of the base**. The screws are not visible from outside.

**Judge box**

1. 4 rubber feet.
2. Relay on the 4 floor standoffs with M2.5 × 6.
3. 2 LEDs (white CAMERA POWER on top, red BLOCKED below) and 2 light pipes.
4. Set the ESP32-S3 on the deck with its pins facing down (on the ledges at both ends, USB-C on the left). The ATECC608 goes in the 0.6 mm recess with foam tape + a cable tie.
5. Fasten the deck to the 3 posts with M3 × 8. There is only 3 mm of clearance above the relay, so lay the jumper wires that run down flat to the side.
6. Mount the jacks or cables on the rear plate first, then slide it down into the side grooves from above.
7. Insert the button into the lid's 25.5 mm hole from above and fasten the nut from below.
8. Set the seal window acrylic on the lid and fasten with four M2.5 × 10.
9. Lid with four M3 × 10. The ESP32's USB-C plugs in through the hole in the left wall (PI LINK).

## Adjusting the screen software

- The picture is seen as a reflection in the half mirror, so show the screen image **flipped vertically only**.
- With the AMOLED top panel, the screen sits in the middle of the hood window.
- With the LCD top panel, the space for the HDMI plug shifts the screen center **10 mm to the viewer's right** of the hood window. Draw the face 10 mm (about 74 px) to the left in software and it will look centered. Check the direction with the screen turned on.

## Differences from the concept 3D model

- Judge box height 55 → 62 mm (+ 3 mm lid). The button reaches 52 mm below the lid, and the relay and deck have to fit under it.
- The layout inside the main unit was redone with real part dimensions. The Pi ports are at the back wall, and the screen position was set by the half-mirror calculation.
- Front LED spacing 20 mm (to clear the speaker). The front labels CompAnIon, EXECUTIVE, AUDIT, JUDICIARY are engraved 0.6 mm deep, so as in the concept, only A and I can be painted neon green (#2CFF05).
- The judge box indicator lights moved to the right of the front (opposite the relay), and the seal window now sits on top of the lid (a groove would need supports).

## Not verified (assumptions)

- LCD module thickness: 3.5 mm standoffs under the top panel are assumed. If the screen does not reach the window or is too tight, change `post_h` in `LCD`.
- The active areas of the LCD and AMOLED are assumed to be centered in their outlines (window clearance 1 to 1.5 mm).
- The ATECC608 board's hole positions are unknown, so it is held with foam tape + a cable tie.
- The button's microswitch reaches 52.4 mm below the top of the lid (10 mm clearance to the floor).

## Changing the numbers

`scripts/companion_print.py` (CadQuery) is the source. Edit the named numbers at the top (wall thickness, hole sizes, part positions) and run it again to get new STL and STEP files.

```
pip install cadquery==2.8.0
python3 companion_print.py <output folder> fonts
python3 make_dxf.py <DXF folder>
```

The IBM Plex fonts in `fonts/` are needed for the engraved labels. `STEP/_assembly_lcd.step` and `_assembly_amoled.step` are assembled, which makes them good for viewing in Fusion, Onshape, or FreeCAD.
