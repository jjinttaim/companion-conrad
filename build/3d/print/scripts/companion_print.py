"""
CompAnIon prototype - 3D print parts (CadQuery 2.8)

All numbers are millimetres. Parts are modelled in ASSEMBLY coordinates
(same frame as the Blender concept model: core centred at x=y=0 with its base
bottom at z=0, judge box centred at its own origin), then rotated into PRINT
orientation for export.

Run:  python3 companion_print.py <out_dir> [fonts_dir]
"""
import math
import os
import sys

import cadquery as cq

V = cq.Vector
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
FONTS = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
os.makedirs(OUT, exist_ok=True)

# ----------------------------------------------------------------------------
# fits and fasteners (FDM holes print ~0.2 mm undersize; these values allow for it)
# ----------------------------------------------------------------------------
M3_PILOT = 2.7     # M3 screw cuts its own thread in PLA
M3_CLEAR = 3.4
M25_PILOT = 2.2    # M2.5 screw cuts its own thread in PLA
M25_CLEAR = 2.9
FIT = 0.3          # clearance per side between printed parts

# ----------------------------------------------------------------------------
# CORE (AI core) main dimensions
# ----------------------------------------------------------------------------
BW, BD, BH = 170.0, 140.0, 56.0      # base box
WALL, FLOOR = 2.8, 2.4
IX, IY = BW / 2 - WALL, BD / 2 - WALL  # inner half sizes 82.2 / 67.2
TP_T = 3.0                            # top panel thickness (z 53..56)
TP_Z0 = BH - TP_T
HOOD_Y0, HOOD_Y1, HOOD_H = -30.0, 70.0, 92.0
HW = 3.0                              # hood wall
HOOD_TOP = BH + HOOD_H                # 148
BACK_Z = (76.0, 136.0)                # back-plate screw heights

# half mirror: glass lower surface plane y + z = GLASS_C (glass rests on lower rib)
GLASS_T, GLASS_W, GLASS_L = 3.0, 161.0, 120.0
GLASS_C = 116.0
GROOVE = 3.6
RIB_T = 2.4
GROOVE_C = GLASS_C + (GROOVE / 2) * math.sqrt(2)   # groove centre plane
SCREEN_Y = GLASS_C - 102.0                          # 14: image centred in hood window

# display options
LCD = dict(name="lcd", x=10.0, active=(108.0, 64.8), win=(111.0, 68.0),
           pcb=(121.0, 76.0), holes=(115.0, 84.0), post_h=3.5)
AMOLED = dict(name="amoled", x=0.0, active=(121.76, 68.70), win=(124.0, 70.4),
              outline=(140.4, 74.76), thick=4.8)

# Raspberry Pi 5: board u along +y (USB/LAN end at the rear wall), v along -x
PI_X0, PI_Y0 = -24.0, -18.5           # PCB rear edge at y = 66.5 (0.7 mm from the wall)
PI_STANDOFF = 4.0
PI_PCB_Z = FLOOR + PI_STANDOFF        # 6.4 (PCB bottom)


def pi_xy(u, v):
    return (PI_X0 - v, PI_Y0 + u)


# columns that take the top panel screws from below (M3 x 12)
COLS = [(-77.5, -62.5), (77.5, -62.5), (77.5, 62.5), (8.0, 62.5)]
COL_TOP = TP_Z0 - 6.0                 # 47; panel boss 47..53
# hood screw tabs (screws from under the top panel, M3 x 10)
HOOD_SCREWS = [(-76.5, -22.0), (76.5, -22.0), (-76.5, 46.0), (76.5, 46.0)]
LED_X = (22.0, 42.0, 62.0)             # EXECUTIVE / AUDIT / JUDICIARY
LED_Z = 38.0
SPK = dict(x0=-70.0, x1=14.0, y0=-66.0, y1=-23.0, h=32.0)

# ----------------------------------------------------------------------------
# JUDGE box
# ----------------------------------------------------------------------------
JW, JD, JH = 160.0, 100.0, 62.0
JWALL, JFLOOR, JCH = 2.6, 2.4, 6.0
JIX, JIY = JW / 2 - JWALL, JD / 2 - JWALL      # 77.4 / 47.4
LID_T = 3.0
J_BOSS = [(sx * 73.0, sy * 43.0) for sx in (-1, 1) for sy in (-1, 1)]
RELAY = dict(x0=-68.0, y0=-44.0, w=76.0, d=56.0, hx=69.6, hy=49.4, standoff=5.0)
BTN = dict(x=45.0, y=0.0, hole=25.5, pins=37.7, below=52.4)
WIN = dict(x=-38.0, y=3.0, w=62.0, h=50.0, acr=(80.0, 68.0), acr_t=2.0)
ESP = dict(x0=-75.4, yc=14.0, L=57.15, W=27.94, ant=6.24)
DECK_Z0, DECK_T = 47.6, 2.4                     # deck top at 50
DECK_POSTS = [(-73.0, -20.0, 8.0), (-73.0, 34.0, 8.0), (-17.0, 34.0, 6.4)]   # x, y, diameter
# (the third post sits in the gap between DC jacks 2 and 3 on the I/O plate)
IND_X, IND_Z = 20.0, (36.0, 24.0)               # CAMERA POWER (white), BLOCKED (red)
IO = dict(x=56.0, z0=8.0, t=2.4)


# ----------------------------------------------------------------------------
# solid helpers
# ----------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cbox(cx, cy, cz, sx, sy, sz):
    return box(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2)


def cyl(r, p, d, h):
    return cq.Solid.makeCylinder(r, h, V(*p), V(*d))


def zcyl(x, y, z0, z1, d):
    return cyl(d / 2, (x, y, z0), (0, 0, 1), z1 - z0)


def cone_z(x, y, z0, z1, d0, d1):
    return cq.Solid.makeCone(d0 / 2, d1 / 2, z1 - z0, V(x, y, z0), V(0, 0, 1))


def prism(pts, axis, a0, a1):
    """polygon pts in the plane normal to `axis`, extruded from a0 to a1."""
    def p3(p, a):
        if axis == "x":
            return V(a, p[0], p[1])
        if axis == "y":
            return V(p[0], a, p[1])
        return V(p[0], p[1], a)
    w = cq.Wire.makePolygon([p3(p, a0) for p in pts], close=True)
    f = cq.Face.makeFromWires(w)
    d = {"x": V(a1 - a0, 0, 0), "y": V(0, a1 - a0, 0), "z": V(0, 0, a1 - a0)}[axis]
    return cq.Solid.extrudeLinear(f, d)


def rrect_prism(cx, cy, w, h, r, z0, z1):
    """rounded rectangle (in xy) from z0 to z1"""
    wp = cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(w, h).extrude(z1 - z0)
    if r > 0:
        wp = wp.edges("|Z").fillet(r)
    return wp.val()


def rrect_prism_y(cx, cz, w, h, r, y0, y1):
    """rounded rectangle in the xz plane (x width w, z height h) from y0 to y1"""
    s = rrect_prism(0, 0, w, h, r, 0, y1 - y0)
    s = s.rotate(V(0, 0, 0), V(1, 0, 0), -90)          # +z -> +y
    return s.translate(V(cx, y0, cz))


def rrect_prism_x(cy, cz, w, h, r, x0, x1):
    """rounded rectangle in the yz plane (y width w, z height h) from x0 to x1"""
    s = rrect_prism(0, 0, h, w, r, 0, x1 - x0)          # local x->z, y->y
    s = s.rotate(V(0, 0, 0), V(0, 1, 0), 90)            # +z -> +x, +x -> -z
    return s.translate(V(x0, cy, cz))


def stadium(axis, c, along, across, thick_axis_range):
    """slot through a wall. axis = wall normal ('x','y','z'); c = centre (2 coords in wall
    plane); along = long size (the second in-plane axis: z for walls, y for floors);
    across = width; rounded ends."""
    a0, a1 = thick_axis_range
    r = across / 2
    L = max(along - across, 0.01)
    if axis == "y":      # wall in xz plane, slot long along z
        x, z = c
        return box(x - r, x + r, a0, a1, z - L / 2, z + L / 2).fuse(
            cyl(r, (x, a0, z - L / 2), (0, 1, 0), a1 - a0), cyl(r, (x, a0, z + L / 2), (0, 1, 0), a1 - a0))
    if axis == "x":      # wall in yz plane, slot long along z
        y, z = c
        return box(a0, a1, y - r, y + r, z - L / 2, z + L / 2).fuse(
            cyl(r, (a0, y, z - L / 2), (1, 0, 0), a1 - a0), cyl(r, (a0, y, z + L / 2), (1, 0, 0), a1 - a0))
    x, y = c             # floor, slot long along y
    return box(x - r, x + r, y - L / 2, y + L / 2, a0, a1).fuse(
        zcyl(x, y - L / 2, a0, a1, across), zcyl(x, y + L / 2, a0, a1, across))


def fuse_all(shapes):
    s = shapes[0]
    if len(shapes) > 1:
        s = s.fuse(*shapes[1:])
    return s.clean()


def cut_all(base, cutters):
    if not cutters:
        return base
    return base.cut(*cutters).clean()


def text_solid(txt, size, depth, font, x, y, z, halign="center", valign="center", mirror=False):
    path = os.path.join(FONTS, font)
    if not os.path.exists(path):
        return None
    wp = cq.Workplane("XY").workplane(offset=z).center(x, y)
    t = wp.text(txt, size, depth, fontPath=path, halign=halign, valign=valign, kind="regular")
    s = t.val()
    if mirror:
        s = s.mirror("YZ", V(x, y, z))
    return s


def text_front(txt, size, font, x, z, y_face, depth=0.6, halign="center"):
    """text cut into a wall face that looks toward -y (front faces). Reads left-to-right
    for a viewer standing in front."""
    t = text_solid(txt, size, 2.0, font, 0, 0, 0, halign=halign)
    if t is None:
        return None
    t = t.rotate(V(0, 0, 0), V(1, 0, 0), 90)          # up -> +z, extrusion -> -y (spans y -2..0)
    return t.translate(V(x, y_face + depth, z))


def chamfer_window(solid, face_sel, size):
    """chamfer the edges of the largest inner loop (the window) on the face picked by
    face_sel ('<Y', '>Z', ...). Returns the input unchanged if OCC refuses."""
    try:
        f = cq.Workplane().add(solid).faces(face_sel).val()
        loops = sorted(f.innerWires(), key=lambda w: w.BoundingBox().DiagonalLength, reverse=True)
        if not loops:
            return solid
        r = solid.chamfer(size, None, loops[0].Edges())
        if not r.isValid():
            print("  chamfer result invalid - skipped")
            return solid
        return r
    except Exception as e:  # pragma: no cover
        print("  chamfer skipped:", e)
        return solid


def tri_gusset_x(x0, x1, y_wall, z_top, depth, sign):
    """45 deg support under a block that sticks out of a wall facing +-y.
    triangle in yz: wall face at y_wall, protrudes `depth` toward sign*y, top at z_top."""
    yw, yo = y_wall, y_wall + sign * depth
    return prism([(yw, z_top), (yo, z_top), (yw, z_top - depth)], "x", x0, x1)


# ----------------------------------------------------------------------------
# CORE BASE
# ----------------------------------------------------------------------------
def core_base():
    outer = cq.Workplane("XY").box(BW, BD, BH, centered=(True, True, False)).edges("|Z").chamfer(1.0).val()
    s = outer.cut(box(-IX, IX, -IY, IY, FLOOR, BH + 1))
    add = []
    # Pi standoffs
    for (u, v) in ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)):
        x, y = pi_xy(u, v)
        add.append(zcyl(x, y, FLOOR - 0.5, PI_PCB_Z, 6.0))
    # top-panel columns
    for (x, y) in COLS:
        add.append(zcyl(x, y, FLOOR - 0.5, COL_TOP, 10.0))
    # LED holder bar behind the front wall (+45 deg underside)
    yb0, yb1 = -IY, -IY + 10.0
    add.append(box(LED_X[0] - 6, LED_X[-1] + 6, yb0 - 0.5, yb1, LED_Z - 5, LED_Z + 5))
    add.append(tri_gusset_x(LED_X[0] - 6, LED_X[-1] + 6, yb0 - 0.5, LED_Z - 5 + 0.01, 10.5, +1))
    # front ledge carrying the top panel (45 deg underside)
    add.append(tri_gusset_x(-72, 72, -IY - 0.5, TP_Z0, 4.5, +1))
    # rear ledge (two pieces, leaving room for the panel boss at the rear column)
    for xa, xb in ((-72.0, 2.0), (14.0, 72.0)):
        add.append(tri_gusset_x(xa, xb, IY + 0.5, TP_Z0, 4.5, -1))
    s = s.fuse(*add).clean()

    cut = []
    # rear: Pi port window (USB x4 + LAN) and cable slot
    # rear port panel: a 1.5 mm deep pocket on the outside (room for plug overmoulds) and one
    # window per port group through the remaining 1.3 mm (Pi 5 drawing: LAN centre 10.2,
    # USB 29.1 / 47 from the power-side edge). The port housings poke 1.8 mm into the
    # windows, so plugs seat fully; no bridge is longer than 18 mm.
    PORT_POCKET = 1.5
    cut.append(rrect_prism_y(-52.75, 16.0, 56.5, 21.0, 2.0, BD / 2 - PORT_POCKET, BD / 2 + 1))
    for v, w, ztop in ((10.2, 17.2, 22.6), (29.1, 15.8, 25.0), (47.0, 15.8, 25.0)):
        x, _ = pi_xy(0, v)
        cut.append(rrect_prism_y(x, (7.4 + ztop) / 2, w, ztop - 7.4, 0.8, IY - 1, BD / 2 + 1))
    cut.append(rrect_prism_y(-12.5, 12.5, 19.0, 12.0, 3.0, IY - 1, BD / 2 + 1))
    # rear vents (right part)
    for i in range(9):
        cut.append(stadium("y", (22.0 + i * 5.5, 36.0), 22.0, 2.4, (IY - 1, BD / 2 + 1)))
    # left wall vents above the Pi (hot air exit)
    for i in range(12):
        cut.append(stadium("x", (-12.0 + i * 5.0, 38.0), 16.0, 2.4, (-BW / 2 - 1, -IX + 1)))
    # right wall vents
    for i in range(10):
        cut.append(stadium("x", (-20.0 + i * 5.0, 38.0), 16.0, 2.4, (IX - 1, BW / 2 + 1)))
    # floor vents under the Pi
    for i in range(8):
        cut.append(stadium("z", (-68.0 + i * 4.8, 12.0), 40.0, 2.4, (-1, FLOOR + 1)))
    # speaker grille (front wall, in front of the speaker)
    sx = (SPK["x0"] + SPK["x1"]) / 2
    for i in range(13):
        cut.append(stadium("y", (sx - 26.4 + i * 4.4, 20.0), 22.0, 2.2, (-BD / 2 - 1, -IY + 1)))
    # LED windows + light-pipe pockets + LED holes (5 mm LED from the inside)
    for x in LED_X:
        cut.append(box(x - 3.0, x + 3.0, -BD / 2 - 1, -IY + 2.2, LED_Z - 3.0, LED_Z + 3.0))
        cut.append(cyl(2.6, (x, -IY + 2.2, LED_Z), (0, 1, 0), 10))
    # column screw holes: M3 clearance through the top 6 mm, counterbore from below
    for (x, y) in COLS:
        cut.append(zcyl(x, y, COL_TOP - 6.5, COL_TOP + 1, M3_CLEAR))
        cut.append(zcyl(x, y, -1, COL_TOP - 6.0, 6.6))
    # Pi standoff pilot holes
    for (u, v) in ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)):
        x, y = pi_xy(u, v)
        cut.append(zcyl(x, y, PI_PCB_Z - 5.0, PI_PCB_Z + 1, M25_PILOT))
    # rubber feet recesses (12 mm bumpers)
    for x in (-62.0, 62.0):
        for y in (-52.0, 52.0):
            cut.append(zcyl(x, y, -1, 0.6, 12.6))
    # front printing (debossed 0.6 mm): branch names under the LEDs + wordmark
    for lab, x in zip(("EXECUTIVE", "AUDIT", "JUDICIARY"), LED_X):
        t = text_front(lab, 3.0, "IBMPlexMono-SemiBold.ttf", x, 30.0, -BD / 2)
        if t is not None:
            cut.append(t)
    t = text_front("CompAnIon", 10.0, "IBMPlexSans-Bold.ttf", 32.0, 14.0, -BD / 2)
    if t is not None:
        cut.append(t)
    return cut_all(s, cut)


# ----------------------------------------------------------------------------
# CORE TOP PANEL (two display variants)
# ----------------------------------------------------------------------------
def core_top_panel(disp):
    hx, hy = IX - FIT, IY - FIT
    s = box(-hx, hx, -hy, hy, TP_Z0, BH)
    add = []
    for (x, y) in COLS:
        add.append(zcyl(x, y, COL_TOP + 0.2, TP_Z0 + 0.5, 8.0))
    if disp["name"] == "lcd":
        hx2, hy2 = disp["holes"][0] / 2, disp["holes"][1] / 2
        for sx in (-1, 1):
            for sy in (-1, 1):
                add.append(zcyl(disp["x"] + sx * hx2, SCREEN_Y + sy * hy2, TP_Z0 - disp["post_h"], TP_Z0 + 0.5, 6.0))
    else:
        ox, oy = disp["outline"][0] / 2 + 0.3, disp["outline"][1] / 2 + 0.3
        for sx in (-1, 1):
            for sy in (-1, 1):   # L-shaped corner guides, 1.5 mm tall
                cx, cy = disp["x"] + sx * ox, SCREEN_Y + sy * oy
                add.append(box(min(cx, cx + sx * 1.2), max(cx, cx + sx * 1.2),
                               min(cy - sy * 10, cy + sy * 1.2), max(cy - sy * 10, cy + sy * 1.2), TP_Z0 - 1.5, TP_Z0 + 0.5))
                add.append(box(min(cx - sx * 10, cx + sx * 1.2), max(cx - sx * 10, cx + sx * 1.2),
                               min(cy, cy + sy * 1.2), max(cy, cy + sy * 1.2), TP_Z0 - 1.5, TP_Z0 + 0.5))
        for sx in (-1, 1):   # clip bosses (AMOLED back is 4.8 mm below the panel)
            add.append(zcyl(sx * 75.5, SCREEN_Y, TP_Z0 - disp["thick"] - 0.4, TP_Z0 + 0.5, 6.5))
    s = s.fuse(*add).clean()
    cut = []
    ww, wh = disp["win"]
    cut.append(rrect_prism(disp["x"], SCREEN_Y, ww, wh, 1.5, TP_Z0 - 10, BH + 1))
    for (x, y) in COLS:
        cut.append(zcyl(x, y, COL_TOP - 1, TP_Z0 + 2.0, M3_PILOT))
    for (x, y) in HOOD_SCREWS:
        cut.append(zcyl(x, y, TP_Z0 - 1, BH + 1, M3_CLEAR))
    if disp["name"] == "lcd":
        hx2, hy2 = disp["holes"][0] / 2, disp["holes"][1] / 2
        for sx in (-1, 1):
            for sy in (-1, 1):
                cut.append(zcyl(disp["x"] + sx * hx2, SCREEN_Y + sy * hy2, TP_Z0 - disp["post_h"] - 1, TP_Z0 + 1.6, M25_PILOT))
    else:
        for sx in (-1, 1):
            cut.append(zcyl(sx * 75.5, SCREEN_Y, TP_Z0 - 10, TP_Z0 + 1.2, M25_PILOT))
    # wordmark on the exposed front strip (0.6 mm deep)
    s = cut_all(s, cut)
    return chamfer_window(s, ">Z", 0.8)          # 0.8 mm chamfer on the visible window edge


def amoled_clip():
    """flat clip that presses the AMOLED's short edge (with a foam pad) - print 2"""
    s = rrect_prism(0, 0, 13.0, 12.0, 2.0, 0, 2.0)
    return s.cut(zcyl(-3.0, 0, -1, 3, M25_CLEAR)).clean()


# ----------------------------------------------------------------------------
# HOOD (Pepper's ghost box) + back plate
# ----------------------------------------------------------------------------
def hood_shell():
    yc = (HOOD_Y0 + HOOD_Y1) / 2
    outer = (cq.Workplane("XY").box(BW, HOOD_Y1 - HOOD_Y0, HOOD_H, centered=(True, True, False))
             .edges("|Y and >Z").fillet(12.0).edges("|Z").chamfer(1.0)
             .translate((0, yc, BH)).val())
    inner_back = HOOD_Y1 + 1
    cav = (cq.Workplane("XY").box(BW - 2 * HW, inner_back - (HOOD_Y0 + HW), HOOD_H - HW + 1, centered=(True, False, False))
           .edges("|Y and >Z").fillet(12.0 - HW).translate((0, HOOD_Y0 + HW, BH - 1)).val())
    s = outer.cut(cav)
    add = []
    # glass groove ribs on both side walls
    gw = BW / 2 - HW          # 82 inner face
    rib_in = gw - 4.5
    r2 = math.sqrt(2)
    lo0, lo1 = GROOVE_C - (GROOVE / 2 + RIB_T) * r2, GROOVE_C - (GROOVE / 2) * r2   # y+z bands
    hi0, hi1 = GROOVE_C + (GROOVE / 2) * r2, GROOVE_C + (GROOVE / 2 + RIB_T) * r2
    clip_box = box(-gw - 0.5, gw + 0.5, HOOD_Y0 + HW - 0.5, HOOD_Y1 - 4.0, BH + 0.6, HOOD_TOP - HW + 0.5)
    for c0, c1 in ((lo0, lo1), (hi0, hi1)):
        # band c0 <= y+z <= c1 in the yz plane: parallelogram, long enough, then clipped
        pts = [(c0 - 40, 40), (c1 - 40, 40), (c1 - 160, 160), (c0 - 160, 160)]
        for sx in (-1, 1):
            x0, x1 = (rib_in, gw + 0.5) if sx > 0 else (-gw - 0.5, -rib_in)
            add.append(prism(pts, "x", x0, x1).intersect(clip_box))
    # screw tabs to the top panel (pilot from below)
    for (x, y) in HOOD_SCREWS:
        sx = 1 if x > 0 else -1
        xa, xb = (x - 4.5, gw + 0.5) if sx > 0 else (-gw - 0.5, x + 4.5)
        if y < 0:   # front tabs sit on the front wall (no overhang when printed front-down)
            add.append(box(xa, xb, HOOD_Y0 + HW - 0.5, y + 4.5, BH, BH + 8.0))
        else:       # rear tabs: 45 deg lead-in on their front face
            xi, xo = (xa, xb) if sx > 0 else (xb, xa)
            pts = [(xo, y + 4.5), (xi, y + 4.5), (xi, y - 4.5), (xo, y - 4.5 - abs(xo - xi))]   # 45 deg
            add.append(prism(pts, "z", BH, BH + 8.0))
    # back-plate screw blocks on the side walls; 45 deg underside when printed front-down.
    # the lower pair sits at z = 76 so it stays clear of the half mirror
    for z in BACK_Z:
        for sx in (-1, 1):
            xw, xi = sx * (gw + 0.5), sx * 74.0
            yb = HOOD_Y1 - 3.0
            pts = [(xw, yb), (xi, yb), (xi, yb - 10.0), (xw, yb - 10.0 - (gw + 0.5 - 74.0))]
            add.append(prism(pts, "z", z - 4.0, z + 4.0))
    s = s.fuse(*add).clean()
    cut = []
    # front window 144 x 72, r6 (1 mm chamfer added on the outside edge below)
    cut.append(rrect_prism_y(0, 102.0, 144.0, 72.0, 6.0, HOOD_Y0 - 1, HOOD_Y0 + HW + 1))
    for (x, y) in HOOD_SCREWS:
        cut.append(zcyl(x, y, BH - 1, BH + 8.0 - 1.0, M3_PILOT))
    for z in BACK_Z:
        for sx in (-1, 1):
            cut.append(cyl(M3_PILOT / 2, (sx * 78.0, HOOD_Y1 - 3.0 - 9.0, z), (0, 1, 0), 9.5))
    s = cut_all(s, cut)
    return chamfer_window(s, "<Y", 1.0)


def hood_back():
    gw = BW / 2 - HW - 0.2
    prof = (cq.Workplane("XY").box(2 * gw, 3.0, (HOOD_TOP - HW - 0.2) - BH, centered=(True, False, False))
            .edges("|Y and >Z").fillet(12.0 - HW - 0.2).translate((0, HOOD_Y1 - 3.0, BH)).val())
    cut = []
    for z in BACK_Z:
        for sx in (-1, 1):
            cut.append(cyl(M3_CLEAR / 2, (sx * 78.0, HOOD_Y1 - 4, z), (0, 1, 0), 6))
    return cut_all(prof, cut)


# ----------------------------------------------------------------------------
# JUDGE BOX
# ----------------------------------------------------------------------------
def judge_outline(z0, z1, inset=0.0, ch=JCH):
    w, d = JW - 2 * inset, JD - 2 * inset
    c = max(ch - inset * math.tan(math.radians(22.5)), 0.2)
    return cq.Workplane("XY").box(w, d, z1 - z0, centered=(True, True, False)).edges("|Z").chamfer(c).translate((0, 0, z0)).val()


def judge_shell():
    s = judge_outline(0, JH).cut(judge_outline(JFLOOR, JH + 1, inset=JWALL))
    add = []
    for (x, y) in J_BOSS:
        add.append(zcyl(x, y, JFLOOR - 0.5, JH, 8.0))
    r = RELAY
    rx = [r["x0"] + (r["w"] - r["hx"]) / 2, r["x0"] + (r["w"] + r["hx"]) / 2]
    ry = [r["y0"] + (r["d"] - r["hy"]) / 2, r["y0"] + (r["d"] + r["hy"]) / 2]
    for x in rx:
        for y in ry:
            add.append(zcyl(x, y, JFLOOR - 0.5, JFLOOR + r["standoff"], 6.0))
    for (x, y, d) in DECK_POSTS:
        add.append(zcyl(x, y, JFLOOR - 0.5, DECK_Z0, d))
    # indicator LED holder (front wall), 45 deg underside
    yb0 = -JIY
    add.append(box(IND_X - 6, IND_X + 6, yb0 - 0.5, yb0 + 10, IND_Z[1] - 5, IND_Z[0] + 5))
    add.append(tri_gusset_x(IND_X - 6, IND_X + 6, yb0 - 0.5, IND_Z[1] - 5 + 0.01, 10.5, +1))
    # I/O plate keepers (rear wall, inside)
    for sx in (-1, 1):
        xa, xb = sorted((sx * (IO["x"] + 2.0), sx * (IO["x"] + 8.0)))
        add.append(box(xa, xb, JIY - 5.6, JIY + 0.5, JFLOOR - 0.5, JH))          # stem + lip block
    s = s.fuse(*add).clean()
    cut = []
    for (x, y) in J_BOSS:
        cut.append(zcyl(x, y, JH - 10, JH + 1, M3_PILOT))
    for x in rx:
        for y in ry:
            cut.append(zcyl(x, y, JFLOOR + r["standoff"] - 6, JFLOOR + r["standoff"] + 1, M25_PILOT))
    for (x, y, d) in DECK_POSTS:
        cut.append(zcyl(x, y, DECK_Z0 - 8, DECK_Z0 + 1, M3_PILOT))
    # I/O plate channel: plate slides down between wall and keeper lip
    for sx in (-1, 1):
        xa, xb = sorted((sx * (IO["x"] - 1.0), sx * (IO["x"] + 6.0)))
        cut.append(box(xa, xb, JIY - IO["t"] - 0.6, JIY + 0.01, JFLOOR, JH + 1))
    cut.append(box(-IO["x"], IO["x"], JIY - 1, JD / 2 + 1, IO["z0"], JH + 1))          # rear opening
    # indicator windows + LED holes
    for z in IND_Z:
        cut.append(box(IND_X - 3.0, IND_X + 3.0, -JD / 2 - 1, -JIY + 2.2, z - 3.0, z + 3.0))
        cut.append(cyl(2.6, (IND_X, -JIY + 2.2, z), (0, 1, 0), 10))
    # ESP32 USB-C (Pi link) through the left wall
    zc = DECK_Z0 + DECK_T + 1.6 + 1.6
    cut.append(rrect_prism_x(ESP["yc"], zc, 28.0, 10.0, 2.0, -JW / 2 - 1, -JIX + 1))
    for x in (-60.0, 60.0):
        for y in (-35.0, 35.0):
            cut.append(zcyl(x, y, -1, 0.6, 12.6))
    for lab, z in zip(("CAMERA POWER", "BLOCKED"), IND_Z):
        t = text_front(lab, 2.8, "IBMPlexSans-SemiBold.ttf", IND_X + 5.5, z, -JD / 2, halign="left")
        if t is not None:
            cut.append(t)
    return cut_all(s, cut)


def judge_lid():
    z0 = JH
    s = judge_outline(z0, z0 + LID_T)
    add = []
    # locating lips (front, left, right; rear is held by the I/O plate)
    li = 0.3
    add.append(box(-50, 50, -JIY + li, -JIY + li + 1.6, z0 - 3.0, z0 + 0.5))
    for sx in (-1, 1):
        xa, xb = sorted((sx * (JIX - li), sx * (JIX - li - 1.6)))
        add.append(box(xa, xb, -30, 30, z0 - 3.0, z0 + 0.5))
    # acrylic window screw bosses
    ax, ay = WIN["acr"][0] / 2 - 4.5, WIN["acr"][1] / 2 - 4.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            add.append(zcyl(WIN["x"] + sx * ax, WIN["y"] + sy * ay, z0 - 6.0, z0 + 0.5, 6.0))
    s = s.fuse(*add).clean()
    cut = []
    for (x, y) in J_BOSS:
        cut.append(zcyl(x, y, z0 - 1, z0 + LID_T + 1, M3_CLEAR))
    cut.append(zcyl(BTN["x"], BTN["y"], z0 - 1, z0 + LID_T + 1, BTN["hole"]))
    for sx in (-1, 1):
        cut.append(zcyl(BTN["x"] + sx * BTN["pins"] / 2, BTN["y"], z0 - 1, z0 + LID_T + 1, 3.5))
    cut.append(rrect_prism(WIN["x"], WIN["y"], WIN["w"], WIN["h"], 2.0, z0 - 1, z0 + LID_T + 1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cut.append(zcyl(WIN["x"] + sx * ax, WIN["y"] + sy * ay, z0 - 7.0, z0 + LID_T, M25_PILOT))
    return cut_all(s, cut)


def judge_deck():
    z0, z1 = DECK_Z0, DECK_Z0 + DECK_T
    s = box(-77.0, -6.0, -26.0, 38.0, z0, z1)
    e = ESP
    xl, xr = e["x0"], e["x0"] + e["L"]
    y0, y1 = e["yc"] - e["W"] / 2, e["yc"] + e["W"] / 2
    cut = [box(xl + 2.5, xr - 2.5, y0 - 1.5, y1 + 1.5, z0 - 1, z1 + 1)]
    for xa, xb in ((xl - 0.6, xl + 2.6), (xr - 2.6, xr + 0.6)):     # header notches
        cut.append(box(xa, xb, y0 - 1.5, y0 + 3.5, z0 - 1, z1 + 1))
        cut.append(box(xa, xb, y1 - 3.5, y1 + 1.5, z0 - 1, z1 + 1))
    # ATECC608 board seat (foam tape) + zip-tie slots + cable pass-through
    cut.append(box(-60.0, -34.0, -22.5, -4.0, z1 - 0.6, z1 + 1))
    for x in (-63.5, -30.5):
        cut.append(box(x - 0.9, x + 0.9, -17.5, -9.0, z0 - 1, z1 + 1))
    cut.append(rrect_prism(-20.0, -13.0, 10.0, 18.0, 2.0, z0 - 1, z1 + 1))
    for (x, y, d) in DECK_POSTS:
        cut.append(zcyl(x, y, z0 - 1, z1 + 1, M3_CLEAR))
    return cut_all(s, cut)


def judge_io_plate(kind="jacks"):
    """kind = 'jacks': 6 x 8.2 mm holes for DC-022B panel jacks (labelled)
       kind = 'slot' : one cable slot + zip-tie holes for the inline DC adapters"""
    t = IO["t"]
    y1 = JIY - 0.3
    y0 = y1 - t
    xw = IO["x"] + 5.5
    s = box(-xw, xw, y0, y1, JFLOOR + 0.3, JH - 0.2)
    cut = []
    if kind == "slot":
        r = 4.75
        cut.append(box(-48.0 + r, 48.0 - r, y0 - 1, y1 + 1, 30.0 - r, 30.0 + r))
        for x in (-48.0 + r, 48.0 - r):
            cut.append(cyl(r, (x, y0 - 1, 30.0), (0, 1, 0), t + 2))
        for x in (-36.0, -12.0, 12.0, 36.0):          # zip-tie pairs under the slot
            for dx in (-3.5, 3.5):
                cut.append(box(x + dx - 0.9, x + dx + 0.9, y0 - 1, y1 + 1, 16.5, 21.5))
    if kind == "jacks":
        labels = ["IN A", "IN B", "1", "2", "3", "4"]
        for i, lab in enumerate(labels):
            x = -42.5 + i * 17.0
            cut.append(cyl(4.1, (x, y0 - 1, 30.0), (0, 1, 0), t + 2))
            tx = text_solid(lab, 4.2, 2.0, "IBMPlexMono-SemiBold.ttf", 0, 0, 0)
            if tx is not None:
                # text lies in xy; stand it up on the outer face (y = y1), readable from outside
                tx = tx.rotate(V(0, 0, 0), V(1, 0, 0), 90).rotate(V(0, 0, 0), V(0, 0, 1), 180)
                tx = tx.translate(V(x, y1 - 0.6, 19.0))   # text spans y1-0.6 .. y1+1.4
                cut.append(tx)
    return cut_all(s, cut)


def light_pipes(n):
    parts = []
    for i in range(n):
        x = (i - (n - 1) / 2) * 10.0
        parts.append(box(x - 2.85, x + 2.85, -2.85, 2.85, 0, 5.0))
    return fuse_all(parts)


def fit_coupon():
    """button hole + its 2 pin holes, DC jack hole, light-pipe window, M3 / M2.5 pilot and
    clearance holes. Print this first and test the real parts."""
    bx = 22.0
    s = box(0, 84, 0, 44, 0, 3.0)
    add = [zcyl(62, 33, 0, 8, 8.0), zcyl(74, 33, 0, 8, 8.0), zcyl(62, 11, 0, 8, 7.0), zcyl(74, 11, 0, 8, 7.0)]
    s = s.fuse(*add).clean()
    cut = [zcyl(bx, 22, -1, 4, BTN["hole"]),
           zcyl(bx - BTN["pins"] / 2, 22, -1, 4, 3.5), zcyl(bx + BTN["pins"] / 2, 22, -1, 4, 3.5),
           zcyl(48, 33, -1, 4, 8.2),
           box(45, 51, 8, 14, -1, 4),
           zcyl(62, 33, 1, 9, M3_PILOT), zcyl(74, 33, -1, 9, M3_CLEAR),
           zcyl(62, 11, 1, 9, M25_PILOT), zcyl(74, 11, -1, 9, M25_CLEAR)]
    return cut_all(s, cut)


# ----------------------------------------------------------------------------
# print orientation
# ----------------------------------------------------------------------------
def to_bed(shape, rot=None):
    s = shape
    if rot == "flip":                      # upside down about x
        s = s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    elif rot == "front_down":              # -y face to the bed
        s = s.rotate(V(0, 0, 0), V(1, 0, 0), 90)
    elif rot == "back_down":               # +y face to the bed
        s = s.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    bb = s.BoundingBox()
    return s.translate(V(-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


PARTS = {}


def build_all():
    print("core_base ...", flush=True)
    PARTS["core_base"] = (core_base(), None)
    # quick test print (~1.5 h): Pi corner of the base - standoffs + rear port windows
    PARTS["core_port_test"] = (PARTS["core_base"][0].intersect(box(-BW / 2 - 1, -18.0, -24.0, BD / 2 + 1, -1, 28.0)).clean(), None)
    print("top panels ...", flush=True)
    PARTS["core_top_panel_LCD5"] = (core_top_panel(LCD), "flip")
    PARTS["core_top_panel_AMOLED55"] = (core_top_panel(AMOLED), "flip")
    print("hood ...", flush=True)
    PARTS["hood_shell"] = (hood_shell(), "front_down")
    PARTS["hood_back_plate"] = (hood_back(), "back_down")
    print("judge ...", flush=True)
    PARTS["judge_shell"] = (judge_shell(), None)
    PARTS["judge_lid"] = (judge_lid(), "flip")
    PARTS["judge_deck"] = (judge_deck(), None)
    PARTS["judge_io_plate_jacks"] = (judge_io_plate("jacks"), "front_down")
    PARTS["judge_io_plate_slot"] = (judge_io_plate("slot"), "front_down")
    print("small parts ...", flush=True)
    PARTS["light_pipes_x5"] = (light_pipes(5), None)
    PARTS["amoled_clip_x2"] = (fuse_all([amoled_clip().translate(V(-8, 0, 0)), amoled_clip().translate(V(8, 0, 0))]), None)
    PARTS["fit_test_coupon"] = (fit_coupon(), None)


def half_mirror(chamfer=6.0):
    """the 45 deg half-mirror acrylic in its resting place (lower surface on the rib plane
    y + z = GLASS_C, bottom edge on the top panel). Corners chamfered to clear the hood's
    inner roof fillet. Not printed - laser cut (see DXF)."""
    c = chamfer
    w2, L = GLASS_W / 2, GLASS_L
    pts = [(-w2 + c, 0), (w2 - c, 0), (w2, c), (w2, L - c), (w2 - c, L), (-w2 + c, L), (-w2, L - c), (-w2, c)]
    f = cq.Face.makeFromWires(cq.Wire.makePolygon([V(x, -u, 0) for (x, u) in pts], close=True))
    s = cq.Solid.extrudeLinear(f, V(0, 0, GLASS_T))
    s = s.rotate(V(0, 0, 0), V(1, 0, 0), -45)
    y_low = GLASS_C - BH                     # lower-surface bottom edge sits on the panel
    return s.translate(V(0, y_low, BH))


JUDGE_AT = V(200.0, 0.0, 0.0)               # judge box position in the assembly file


def assembly(display="lcd"):
    a = cq.Assembly(name="CompAnIon_print_assembly")
    col = {"black": cq.Color(0.08, 0.08, 0.09), "glass": cq.Color(0.6, 0.7, 0.75, 0.35),
           "white": cq.Color(0.9, 0.9, 0.88), "clear": cq.Color(0.9, 0.95, 1.0, 0.5)}
    panel = "core_top_panel_LCD5" if display == "lcd" else "core_top_panel_AMOLED55"
    for n in ("core_base", panel, "hood_shell", "hood_back_plate"):
        a.add(PARTS[n][0], name=n, color=col["black"])
    a.add(half_mirror(), name="half_mirror_3mm_acrylic", color=col["glass"])
    for n in ("judge_shell", "judge_lid", "judge_deck", "judge_io_plate_jacks"):
        a.add(PARTS[n][0].translate(JUDGE_AT), name=n, color=col["white"] if n != "judge_deck" else col["black"])
    acr = rrect_prism(WIN["x"], WIN["y"], WIN["acr"][0], WIN["acr"][1], 3.0, JH + LID_T, JH + LID_T + WIN["acr_t"])
    a.add(acr.translate(JUDGE_AT), name="judge_window_2mm_acrylic", color=col["clear"])
    return a


if __name__ == "__main__":
    build_all()
    for disp in ("lcd", "amoled"):
        assembly(disp).save(os.path.join(OUT, f"_assembly_{disp}.step"))
    for name, (shape, rot) in PARTS.items():
        assert shape.isValid(), name
        bed = to_bed(shape, rot)
        cq.exporters.export(cq.Workplane().add(bed), os.path.join(OUT, name + ".stl"), tolerance=0.03, angularTolerance=0.15)
        cq.exporters.export(cq.Workplane().add(bed), os.path.join(OUT, name + ".step"))
        bb = bed.BoundingBox()
        print(f"{name:28s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f}  vol {shape.Volume()/1000:7.1f} cm3", flush=True)
