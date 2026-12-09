"""Add callouts, dimensions and captions to the CompAnIon renders (PIL).

python3 annotate.py <render_dir> <font_dir> <out_dir>
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SRC, FONTS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
INK = (242, 242, 242)
MUTED = (166, 166, 166)
LINE = (166, 166, 166)
EXEC = (44, 255, 5)
AUDIT = (191, 0, 255)
BLOCK = (255, 77, 77)
BG = (0, 0, 0)


def F(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), px)


def load(v):
    im = Image.open(os.path.join(SRC, v + ".png")).convert("RGB")
    meta = {}
    p = os.path.join(SRC, v + ".json")
    if os.path.exists(p):
        meta = json.load(open(p))
    return im, meta


def header(d, w, title, sub, y=34):
    d.text((44, y), title, font=F("IBMPlexSans-SemiBold.ttf", 40), fill=INK)
    for i, line in enumerate([sub] if isinstance(sub, str) else sub):
        d.text((46, y + 54 + i * 32), line, font=F("IBMPlexMono-Medium.ttf", 22), fill=MUTED)


def footer(d, w, h, text):
    d.text((44, h - 46), text, font=F("IBMPlexMono-Medium.ttf", 20), fill=MUTED)


# ------------------------------------------------------------------ exploded callouts
# Numbered markers on the render + a parts list beside it (long labels never cover the model).
# anchor: pixel position at the 1600 x 1400 render (None = use the projected empty from the .blend)
# ball: marker centre at the same scale
PARTS = [
    # key, group, title, detail, anchor, ball
    ("hood", "core", "Hood", "Black PLA. Top corners r12, the logo's screen shape", None, None),
    ("glass", "core", "Half-mirror acrylic, 45 degrees", "Reflects the screen: the face floats inside the hood", None, None),
    ("display", "core", "5.5-inch HDMI AMOLED, face up", "True black: no grey box. Image flipped, privacy film", None, None),
    ("toppanel", "core", "Top panel", "Screen window 124 x 70 mm, display taped underneath", None, None),
    ("pi5", "core", "Raspberry Pi 5 8GB + Active Cooler", "Runs the executive AI and the audit AI", None, None),
    ("leds", "core", "Branch LEDs", "Executive green, Audit purple, Judiciary white", None, None),
    ("base", "core", "Base", "USB-C power on the side, LAN and USB at the rear", None, None),
    ("speaker", "core", "USB speaker", "The assistant's voice", None, None),
    ("lid", "judge", "Lid", "Sealed acrylic window, 60 mm approve button", None, None),
    ("carrier", "judge", "Judge chip board", "ESP32-S3 + ATECC608 key chip on perfboard", None, None),
    ("relay", "judge", "4-channel relay", "One channel per device. CH1 cuts the camera's 9V", None, None),
    ("jshell", "judge", "Judge box base", "Rear: USB-C to Pi, 9V in, camera 9V out", None, None),
]
# key -> (anchor_xy or None for the projected empty, marker_xy), in pixels of the 1600 x 1400 render
EXPLODED_LAYOUT = {
    "hood": (None, (880, 200)),
    "glass": (None, (840, 640)),
    "display": ((415, 845), (250, 845)),
    "toppanel": (None, (250, 740)),
    "pi5": ((430, 945), (250, 965)),
    "leds": (None, (800, 1250)),
    "base": ((820, 1100), (900, 1180)),
    "speaker": (None, (430, 1300)),
    "lid": (None, (1330, 470)),
    "carrier": ((1065, 745), (1180, 700)),
    "relay": ((1060, 900), (1290, 830)),
    "jshell": ((1200, 1000), (1300, 960)),
}


def cell(d, cx, cy, num, size, f):
    hs = size / 2
    d.rectangle([cx - hs, cy - hs, cx + hs, cy + hs], fill=BG, outline=INK, width=2)
    d.text((cx, cy + 1), str(num), font=f, fill=INK, anchor="mm")


def wordmark(d, x, y, px):
    """CompAnIon in IBM Plex Sans Bold, A and I in executive green (design system wordmark)."""
    f = F("IBMPlexSans-Bold.ttf", px)
    for ch in "CompAnIon":
        d.text((x, y), ch, font=f, fill=EXEC if ch in "AI" else INK, anchor="ls")
        x += d.textlength(ch, font=f)
    return x


def exploded():
    im, meta = load("exploded")
    w, h = im.size
    k = w / 1600.0
    anchors = meta.get("anchors", {})
    PW = int(780 * k)
    out = Image.new("RGB", (w + PW, h), BG)
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    fnum = F("IBMPlexMono-SemiBold.ttf", int(19 * k))
    # markers on the render
    for i, (key, grp, title, detail, a_xy, b_xy) in enumerate(PARTS, 1):
        a_xy, b_xy = EXPLODED_LAYOUT.get(key, (a_xy, b_xy))
        if a_xy is None:
            if key not in anchors:
                continue
            ax, ay = anchors[key]["x"], anchors[key]["y"]
        else:
            ax, ay = a_xy[0] * k, a_xy[1] * k
        bx, by = b_xy[0] * k, b_xy[1] * k
        d.line([(ax, ay), (bx, by)], fill=LINE, width=max(2, int(2 * k)))
        r = 4 * k
        d.rectangle([ax - r, ay - r, ax + r, ay + r], fill=INK)
        cell(d, bx, by, i, 34 * k, fnum)
    # parts list panel
    x0 = w + 52 * k
    y = 92 * k
    xe = wordmark(d, x0, y, int(40 * k))
    d.text((xe + 12 * k, y), "exploded view", font=F("IBMPlexSans-SemiBold.ttf", int(40 * k)), fill=INK, anchor="ls")
    y += 44 * k
    d.text((x0, y), "Enclosure sizes are a proposal. Parts at real size.", font=F("IBMPlexMono-Medium.ttf", int(19 * k)), fill=MUTED, anchor="lt")
    y += 66 * k
    ftitle = F("IBMPlexSans-SemiBold.ttf", int(24 * k))
    fdet = F("IBMPlexMono-Medium.ttf", int(17 * k))
    fhead = F("IBMPlexSans-SemiBold.ttf", int(24 * k))
    fsub = F("IBMPlexMono-Medium.ttf", int(16 * k))
    groups = (("core", "01  AI CORE", "EXECUTIVE AI + AUDIT AI", (EXEC, AUDIT)),
              ("judge", "02  JUDGE BOX", "JUDGE CHIP + APPROVE BUTTON", (INK,)))
    for gkey, gtitle, gsub, colors in groups:
        cx = x0
        for c in colors:
            d.rectangle([cx, y - 9 * k, cx + 18 * k, y + 9 * k], fill=c)
            cx += 22 * k
        d.text((cx + 10 * k, y), gtitle, font=fhead, fill=INK, anchor="lm")
        tw = d.textlength(gtitle, font=fhead)
        d.text((cx + 10 * k + tw + 16 * k, y + 1 * k), gsub, font=fsub, fill=MUTED, anchor="lm")
        y += 26 * k
        d.line([(x0, y), (w + PW - 52 * k, y)], fill=(74, 74, 74), width=max(1, int(1 * k)))
        y += 34 * k
        for i, (key, grp, title, detail, _, _) in enumerate(PARTS, 1):
            if grp != gkey:
                continue
            cell(d, x0 + 17 * k, y + 4 * k, i, 34 * k, fnum)
            d.text((x0 + 52 * k, y - 8 * k), title, font=ftitle, fill=INK, anchor="lm")
            d.text((x0 + 52 * k, y + 20 * k), detail, font=fdet, fill=MUTED, anchor="lm")
            y += 76 * k
        y += 34 * k
    d.text((x0, h - 52 * k), "Concept model in Blender. The target camera is", font=fdet, fill=MUTED, anchor="lm")
    d.text((x0, h - 28 * k), "left out of this view; see the other renders.", font=fdet, fill=MUTED, anchor="lm")
    out.save(os.path.join(OUT, "06_exploded_annotated.png"))


# ------------------------------------------------------------------ top view dimensions
def dim_line(d, p0, p1, text, offset=(0, 0), f=None, color=INK):
    x0, y0 = p0[0] + offset[0], p0[1] + offset[1]
    x1, y1 = p1[0] + offset[0], p1[1] + offset[1]
    d.line([(x0, y0), (x1, y1)], fill=color, width=2)
    # end ticks
    if abs(y1 - y0) < abs(x1 - x0):
        for x in (x0, x1):
            d.line([(x, y0 - 9), (x, y0 + 9)], fill=color, width=2)
        d.text(((x0 + x1) / 2, y0 - 8), text, font=f, fill=color, anchor="mb")
    else:
        for y in (y0, y1):
            d.line([(x0 - 9, y), (x0 + 9, y)], fill=color, width=2)
        d.text((x0 - 14, (y0 + y1) / 2), text, font=f, fill=color, anchor="rm")


def top():
    im, meta = load("top")
    w, h = im.size
    k = w / 1920.0
    band = int(150 * k)  # title band above the render, so the title never sits on the plate
    out = Image.new("RGB", (w, h + band), BG)
    out.paste(im, (0, band))
    d = ImageDraw.Draw(out)
    P = {n: (x, y + band) for n, (x, y) in meta["points"].items()}
    f = F("IBMPlexMono-SemiBold.ttf", int(24 * k))
    dim_line(d, P["plate_tl"], P["plate_tr"], "600 mm", offset=(0, -26 * k), f=f)
    dim_line(d, P["plate_tl"], P["plate_bl"], "320 mm", offset=(-26 * k, 0), f=f)
    fs = F("IBMPlexMono-Medium.ttf", int(21 * k))
    dim_line(d, P["core_bl"], P["core_br"], "170", offset=(0, 30 * k), f=fs, color=MUTED)
    dim_line(d, P["judge_bl"], P["judge_br"], "160", offset=(0, 30 * k), f=fs, color=MUTED)
    # depths on the right-hand sides (the left of the core is busy with the power cable)
    core_tr = (P["core_tl"][0] + P["core_br"][0] - P["core_bl"][0], P["core_tl"][1] + P["core_br"][1] - P["core_bl"][1])
    dim_line(d, core_tr, P["core_br"], "", offset=(16 * k, 0), f=fs, color=MUTED)
    d.text((core_tr[0] + 30 * k, (core_tr[1] + P["core_br"][1]) / 2), "140", font=fs, fill=MUTED, anchor="lm")
    dim_line(d, P["judge_tr"], P["judge_br"], "", offset=(16 * k, 0), f=fs, color=MUTED)
    d.text((P["judge_br"][0] + 30 * k, (P["judge_tr"][1] + P["judge_br"][1]) / 2), "100", font=fs, fill=MUTED, anchor="lm")
    c, r = P["cam_c"], P["cam_r"]
    rad = abs(r[0] - c[0])
    d.text((c[0], c[1] + rad + 34 * k), "86 x 87 mm", font=fs, fill=MUTED, anchor="mt")
    header(d, w, "Top view with sizes",
           "Demo plate 600 x 320 mm. Heights: AI core 148 mm, judge box 55 mm (+15 mm button), camera 118 mm.")
    out.save(os.path.join(OUT, "05_top_dimensions.png"))


# ------------------------------------------------------------------ normal vs blocked
def badge(d, x, y, label, tone):
    f = F("IBMPlexSans-SemiBold.ttf", 28)
    tw = d.textlength(label, font=f)
    bw, bh = tw + 32, 46
    if tone == "block":
        d.rectangle([x, y, x + bw, y + bh], fill=BLOCK)
        d.text((x + 16, y + bh / 2), label, font=f, fill=(0, 0, 0), anchor="lm")
    else:
        d.rectangle([x, y, x + bw, y + bh], fill=(45, 45, 45), outline=(74, 74, 74), width=2)
        d.text((x + 16, y + bh / 2), label, font=f, fill=MUTED, anchor="lm")
    return bw


def compare():
    a, _ = load("wide_normal")
    b, _ = load("wide_blocked")
    w, h = a.size
    crop = (int(w * 0.03), int(h * 0.18), int(w * 0.97), int(h * 0.86))
    a, b = a.crop(crop), b.crop(crop)
    cw, ch = a.size
    pad = 96
    out = Image.new("RGB", (cw, ch * 2 + pad * 2 + 70), BG)
    out.paste(a, (0, pad + 70))
    out.paste(b, (0, pad * 2 + 70 + ch))
    d = ImageDraw.Draw(out)
    d.text((44, 26), "Normal and blocked, same scene", font=F("IBMPlexSans-SemiBold.ttf", 40), fill=INK)
    y1 = 70 + 26
    bw = badge(d, 44, y1, "Normal", "safe")
    d.text((44 + bw + 18, y1 + 23), "Camera powered, CAMERA POWER light on, calm face.", font=F("IBMPlexSans-SemiBold.ttf", 26), fill=INK, anchor="lm")
    y2 = pad + 70 + ch + 26
    bw = badge(d, 44, y2, "Blocked", "block")
    d.text((44 + bw + 18, y2 + 23), "Judge chip cut the camera power. BLOCKED light on, approve button lit, flat eyes.",
           font=F("IBMPlexSans-SemiBold.ttf", 26), fill=INK, anchor="lm")
    out.save(os.path.join(OUT, "07_normal_vs_blocked.png"))


def simple(v, name, title, sub):
    im, _ = load(v)
    d = ImageDraw.Draw(im)
    header(d, im.size[0], title, sub)
    im.save(os.path.join(OUT, name))


def holo_pair():
    a, _ = load("front_holo")
    b, _ = load("front_holo_blocked")
    w, h = a.size
    gap = 24
    out = Image.new("RGB", (w * 2 + gap, h), BG)
    out.paste(a, (0, 0))
    out.paste(b, (w + gap, 0))
    d = ImageDraw.Draw(out)
    d.text((44, 34), "Hologram face (Pepper's ghost)", font=F("IBMPlexSans-SemiBold.ttf", 40), fill=INK)
    d.text((46, 88), "Calm", font=F("IBMPlexMono-Medium.ttf", 24), fill=MUTED)
    d.text((w + gap + 44, 88), "Blocked", font=F("IBMPlexMono-Medium.ttf", 24), fill=MUTED)
    out.save(os.path.join(OUT, "02b_hologram_calm_vs_blocked.png"))


steps = sys.argv[4].split(",") if len(sys.argv) > 4 else ["all"]
if "all" in steps or "exploded" in steps:
    exploded()
if "all" in steps or "top" in steps:
    top()
if "all" in steps or "compare" in steps:
    compare()
if "all" in steps or "simple" in steps:
    simple("hero", "01_hero.png", "CompAnIon finished prototype (concept)",
           "AI core with hologram face, judge box with sealed chip and approve button, target camera.")
    simple("front_holo", "02_hologram_front.png", "Hologram face at eye level",
           "5.5-inch AMOLED lies face up under a 45 degree half mirror. Black pixels are off, so only the face floats.")
    simple("judge", "03_judge_box.png", "Judge box",
           ("Sealed window shows the locked ESP32-S3 judge chip.", "The white approve button is the face's mouth (judiciary)."))
    simple("rear", "04_rear_ports_cables.png", "Rear: ports and cables",
           "Camera 9V runs adapter > judge box (relay) > camera. USB-C links judge box and Pi.")
if "all" in steps or "holo" in steps:
    holo_pair()
print("annotated ->", OUT)
