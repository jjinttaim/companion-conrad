"""CompAnIon README 로고 만들기.

디자인 시스템(Neon noir)의 로고를 SVG 로 뽑습니다. 워드마크는 IBM Plex Sans Bold 글리프를
경로(path)로 바꿔 넣어서, 폰트가 없는 곳(GitHub README)에서도 똑같이 보입니다.

    pip install fonttools
    python3 make_logo.py            # 이 폴더에 SVG 를 다시 씀

기호(64x64 격자): 화면(둥근 사각형 r12) 안에 왼눈 = 행정(네온 그린), 오른눈 = 감사(퍼플),
입 = 사법(흰 승인 버튼), 아래 받침. 워드마크는 Comp A n I on 에서 A 와 I 만 행정 색.
"""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "..", "build", "3d", "print", "scripts", "fonts", "IBMPlexSans-Bold.ttf")

EXEC, AUDIT = "#2cff05", "#bf00ff"
THEMES = {
    # Paper: 흰 바탕용. 강조 글자는 흰 바탕에서 읽히는 진한 그린(exec-ink).
    "light": dict(screen="#000000", mouth="#f2f2f2", ink="#000000", accent="#1a7a00"),
    # Noir: 검정 바탕용(GitHub 다크 모드 포함).
    "dark": dict(screen="#2d2d2d", mouth="#f2f2f2", ink="#f2f2f2", accent=EXEC),
}

WORD = "CompAnIon"
ACCENT_IDX = {4, 6}          # A, I
FONT_PX = 60                 # 워드마크 크기
ICON_PX = 104                # 기호 크기 (보고서 표지 52px : 30px 비율)
GAP_PX = 28
TRACK_PX = -1.0              # 자간 -0.5px @30px


def symbol(theme, x, y, size):
    s = size / 64.0
    t = THEMES[theme]
    def r(v):
        return f"{v * s:.3f}".rstrip("0").rstrip(".")
    return (
        f'<g transform="translate({x:.3f} {y:.3f})">'
        f'<rect x="{r(4)}" y="{r(6)}" width="{r(56)}" height="{r(44)}" rx="{r(12)}" fill="{t["screen"]}"/>'
        f'<circle cx="{r(23)}" cy="{r(26)}" r="{r(5)}" fill="{EXEC}"/>'
        f'<circle cx="{r(41)}" cy="{r(26)}" r="{r(5)}" fill="{AUDIT}"/>'
        f'<rect x="{r(24)}" y="{r(36)}" width="{r(16)}" height="{r(5)}" rx="{r(2.5)}" fill="{t["mouth"]}"/>'
        f'<rect x="{r(26)}" y="{r(53)}" width="{r(12)}" height="{r(5)}" rx="{r(2.5)}" fill="{t["screen"]}"/>'
        f"</g>"
    )


def wordmark_paths(font, x0, baseline, theme):
    t = THEMES[theme]
    upm = font["head"].unitsPerEm
    scale = FONT_PX / upm
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    hmtx = font["hmtx"]
    out, x = [], x0
    for i, ch in enumerate(WORD):
        name = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        fill = t["accent"] if i in ACCENT_IDX else t["ink"]
        out.append(f'<path d="{pen.getCommands()}" fill="{fill}"/>')
        x += hmtx[name][0] * scale + TRACK_PX
    return "".join(out), x - TRACK_PX


def lockup(theme):
    font = TTFont(FONT)
    upm = font["head"].unitsPerEm
    cap = font["OS/2"].sCapHeight * FONT_PX / upm
    pad = 4
    icon_y = pad
    # 글자 대문자 높이의 가운데를 기호 화면+받침의 가운데(64 격자 y=32)에 맞춤
    center = icon_y + 32 * ICON_PX / 64
    baseline = center + cap / 2
    tx = pad + ICON_PX + GAP_PX
    paths, end_x = wordmark_paths(font, tx, baseline, theme)
    w = end_x + pad
    h = ICON_PX + 2 * pad
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
        f'viewBox="0 0 {w:.2f} {h:.2f}" role="img" aria-label="CompAnIon">'
        f"<title>CompAnIon</title>{symbol(theme, pad, icon_y, ICON_PX)}{paths}</svg>\n"
    )


def symbol_only(theme, size=128):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}" '
        f'role="img" aria-label="CompAnIon"><title>CompAnIon</title>{symbol(theme, 0, 0, size)}</svg>\n'
    )


def square(fill, size=14):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        f'<rect width="{size}" height="{size}" rx="2" fill="{fill}"/></svg>\n'
    )


if __name__ == "__main__":
    files = {
        "companion-lockup-light.svg": lockup("light"),
        "companion-lockup-dark.svg": lockup("dark"),
        "companion-symbol-light.svg": symbol_only("light"),
        "companion-symbol-dark.svg": symbol_only("dark"),
        "power-exec.svg": square(EXEC),
        "power-audit.svg": square(AUDIT),
        "power-judge-light.svg": square("#000000"),
        "power-judge-dark.svg": square("#f2f2f2"),
    }
    for name, svg in files.items():
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(svg)
        print(name, len(svg))
