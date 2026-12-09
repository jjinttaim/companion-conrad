# CompAnIon status report, 2026-12-08 (source)

- `report.html` is the whole report: 11 pages, each a 960 x 1357 px box, printed to A4 with `html { zoom: 0.8268 }`.
- Cover uses the Noir theme; inside pages use the Paper theme from the CompAnIon design system (IBM Plex Sans and Mono in `fonts/`).
- Images in `img/` are compressed copies of `build/3d/renders/raw/`, `design-system/` PNGs and the website poster.
- Rebuild: `google-chrome --headless=new --no-pdf-header-footer --print-to-pdf=out.pdf file:///<path>/report.html`
