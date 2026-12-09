<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/companion-lockup-dark.svg">
    <img src="assets/logo/companion-lockup-light.svg" alt="CompAnIon" width="340">
  </picture>
</p>

<p align="center">
  <b>One brain for every device in your home.</b><br>
  Hack the brain, and your home still holds.
</p>

<p align="center">
  <sub>CONRAD CHALLENGE 2026-27 &nbsp;&nbsp;|&nbsp;&nbsp; CYBER-TECHNOLOGY AND SECURITY &nbsp;&nbsp;|&nbsp;&nbsp; INNOVATION STAGE</sub>
</p>

<p align="center">
  <img src="assets/readme/hero.jpg" alt="CompAnIon concept render: the AI core with its hologram face, the sealed judge box with the approval button, and the camera it guards" width="760">
</p>

<br>

CompAnIon is a central brain that manages every IoT device in your home from one place. What makes it different is a **separation-of-powers security design**.
If the executive AI (the central brain) is hacked or tricked, a separate audit AI and a locked judge chip still keep camera footage from leaving the house.
Hack the brain, and your home still holds.

| | Power | Hardware | What it does |
| --- | --- | --- | --- |
| <img src="assets/logo/power-exec.svg" width="12" alt=""> | **Executive** | Central AI (Raspberry&nbsp;Pi&nbsp;5) | Turns lights and plugs on and off. It cannot open the camera itself and can only ask a person to approve. |
| <img src="assets/logo/power-audit.svg" width="12" alt=""> | **Audit** | Number auditor + two LLM auditors | Never reads message text, only traffic numbers. If something looks dangerous, it asks the judge chip to cut power. |
| <picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo/power-judge-dark.svg"><img src="assets/logo/power-judge-light.svg" width="12" alt=""></picture> | **Judiciary** | Judge chip (ESP32-S3) + approval&nbsp;button | Measures the radio traffic itself and cuts the camera's power. Approval and recovery happen only with the physical button. |

This repository collects everything built so far: code, 3D models, 3D print files, the website, reports, and planning documents.
It is a snapshot as of 2026-12-09 (KST), and it is **private** because the competition entry has not been submitted yet.

> All code has been checked only inside a container, without hardware. It has not yet been run on a real Raspberry Pi, judge chip (ESP32-S3), camera, or display.
> What was checked, and how, is recorded in [`build/companion-code-2026-12-09-en/docs/VERIFICATION.md`](build/companion-code-2026-12-09-en/docs/VERIFICATION.md).

## Folder map

| Folder | Contents |
| --- | --- |
| [`build/companion-code-2026-12-09-en/`](build/companion-code-2026-12-09-en/) | **All code (latest).** Pi central brain (hub, executive, audit, screen), judge chip firmware v0.3 (shared C core, Arduino build, locked ESP-IDF build), fake infected IoT device, Raspberry Pi install scripts, experiment tools, verification logs, screen captures. All program output (screen, command line, install scripts, experiment reports) and all documents are in English |
| [`build/companion-code-2026-12-08/`](build/companion-code-2026-12-08/) | The previous edition of the same code, whose program output is in Korean. Kept unchanged so it can be rolled back to |
| [`build/judge-chip/`](build/judge-chip/) | Old judge chip v0.2 (Arduino code for the week 1 radio measurement test). Kept unchanged because v0.3 started from it |
| [`build/3d/`](build/3d/) | Blender concept model of the finished product, **original (5-inch LCD)**, 8 explanatory renders, generation scripts |
| [`build/3d-amoled/`](build/3d-amoled/) | The same model, **5.5-inch AMOLED version** (only the screen changed) |
| [`build/3d/print/`](build/3d/print/) | **3D print files.** 14 STL, 14 STEP + 2 assembly STEP, 2 DXF for laser-cut acrylic, CadQuery generation scripts, printing guide |
| [`build/purchase/`](build/purchase/) | Parts purchase lists in Excel (LCD version, AMOLED version) |
| [`design-system/`](design-system/) | Design system screen images (device home screen, separation-of-powers status screen) |
| [`website/3d-site/`](website/3d-site/) | 3D scrolling website. `site/` is the deployed files as is, `src/main.js` is the source, `tools/` holds build and check tools |
| [`reports/`](reports/) | Status report PDF (2026-12-08, 11 A4 pages) with its source HTML, images, and fonts |
| [`assets/`](assets/) | README logo and images. The logo can be regenerated with `assets/logo/make_logo.py` |
| [`docs/`](docs/) | English translations of 6 planning documents (revised plan, technical reference, build plan, schedule tracker, Innovation Brief draft, novelty check), with the diagrams redrawn as Mermaid charts. See [`docs/README.md`](docs/README.md) |

Some READMEs inside the folders mention the original working path (`/mnt/project-files/build/...`). In this repository the files sit in the same place, minus the leading `/mnt/project-files/`.

The folder READMEs and the planning documents in `docs/` are in English. The code comes in two editions: [`build/companion-code-2026-12-09-en/`](build/companion-code-2026-12-09-en/) is fully English (program output and all of its documents; only code comments stay in Korean); [`build/companion-code-2026-12-08/`](build/companion-code-2026-12-08/) is the previous Korean edition (Korean output and documents), kept as is for rollback. Code comments in the old judge chip v0.2 ([`build/judge-chip/`](build/judge-chip/)) are still in Korean.

## Two screens: original LCD and AMOLED version

The team has not yet decided whether to switch the screen from a 5-inch LCD to a 5.5-inch AMOLED, so both are included. To roll back, use the original files.

| | Original LCD | AMOLED version |
| --- | --- | --- |
| 3D model | `build/3d/` | `build/3d-amoled/` |
| Printed top panel | `build/3d/print/STL/core_top_panel_LCD5.stl` | `build/3d/print/STL/core_top_panel_AMOLED55.stl` + `amoled_clip_x2.stl` |
| Assembly STEP | `_assembly_lcd.step` | `_assembly_amoled.step` |
| Purchase list | `CompAnIon_구매리스트.xlsx` | `CompAnIon_구매리스트_AMOLED.xlsx` |

## Where to start

- **Run the code**: [`build/companion-code-2026-12-09-en/README.md`](build/companion-code-2026-12-09-en/README.md). Tests that run without hardware:
  `make -C firmware/host all test` and `cd pi && pytest -q`. Raspberry Pi setup is in [`deploy/README.md`](build/companion-code-2026-12-09-en/deploy/README.md), and the experiment method is in [`docs/EXPERIMENT.md`](build/companion-code-2026-12-09-en/docs/EXPERIMENT.md).
- **3D printing**: [`build/3d/print/README.md`](build/3d/print/README.md). The STLs are already oriented to print without supports. One full set takes about 36 hours and 600 g of filament (at 0.2 mm layers).
- **Open the 3D model**: `CompAnIon_prototype.blend` for Blender 5.3, `CompAnIon_prototype_blender5.1.blend` for 5.1 to 5.2. Each folder's README explains how to switch between the normal and blocked states.
- **Rebuild the website**: [`website/3d-site/README.md`](website/3d-site/README.md).

## Not included in this repository

- **4 original reference files shared in chat** (3 images, 1 PDF): left out because they are not our own work.
- **Cache files**: `__pycache__/` and 5 `*.pyc` files.
- **Secrets**: there were none to begin with. Every key- or token-like string was checked. The only ones are example files with empty values (`*.env.example`) and fake test values. `companion.env`, `exec.env`, and `audit.env`, which hold real keys once filled in, are blocked by `.gitignore`.
- **Online-only pages** (linked, not stored as files):
  - Live 3D website: https://claude.ai/artifact/HtENeRPDbJwGC1fL16HRs7
  - Design system: https://claude.ai/artifact/1tfMJ2geA3TjpLm2vmcteV
  - Website design canvas (flat mockups): https://claude.ai/artifact/CFLixt2Pf1XoZbuvsjNMiK
  - The 6 documents in `docs/` are English snapshots. The live originals, which are in Korean and keep changing, are linked in [`docs/README.md`](docs/README.md).

No file is over 100 MB, so Git LFS is not used. The largest files are the two assembly STEPs (about 8 MB each).

## Notes

- Do not commit files that contain real API keys or Home Assistant tokens.
- Agree with the team before making the repository public. The Innovation Brief draft notes that a provisional patent filing should be decided before the website and video go public.
- Team members can be invited under the repository's Settings → Collaborators.
