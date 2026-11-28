#!/usr/bin/env python3
"""Vẽ nền "trung tâm TP.HCM buổi sáng sớm" theo nét bút chì màu của The Actionary (design/build_lake.py bên đó)
và nhúng vào so-chung-cu-p2p.html (giữa các dấu BG:START / BG:END). Chạy lại được nhiều lần:
    python3 design/build_morning.py
Sinh thêm design/morning-preview.svg (tranh liền để xem nhanh, trang không dùng).

Bố cục 1600×900, nhìn từ bờ Thủ Thiêm sang Quận 1 lúc mặt trời vừa lên: trời xanh nhạt chuyển hồng cam, nắng xiên;
dãy nhà xa; Bitexco, Landmark 81, Vietcombank, Saigon Centre… mặt kính bắt nắng; hàng cây và hàng cờ đỏ sao vàng dọc công viên Bạch Đằng; cờ trên mái nhà, chóp Landmark 81, cột đèn, tàu thuyền và cột cờ lớn;
cầu Ba Son; sông Sài Gòn lấp lánh; máy bay và chim bay ngang trời; tiền cảnh bờ cỏ với cây tán tròn, dừa, hoa giấy.
(design/build_night.py là bản ban đêm trước đó; chạy script nào thì trang dùng tranh của script đó.)
"""
import json, math, os, random, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, 'so-chung-cu-p2p.html')
W, H = 1600, 900
WL = 640  # mép nước
SX, SY, SR = 330, 440, 44  # mặt trời
rnd = random.Random(81)
f1 = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')

DEFS = '''<filter id="wob" x="-4%" y="-4%" width="108%" height="108%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.016" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="14" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="1" seed="11" result="g"/><feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  3.2 0 0 0 -0.6" result="gm"/><feComposite in="d" in2="gm" operator="in"/></filter><filter id="wobS" x="-6%" y="-6%" width="112%" height="112%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="6" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="1" seed="21" result="g"/><feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  3.2 0 0 0 -0.64" result="gm"/><feComposite in="d" in2="gm" operator="in"/></filter><linearGradient id="skyG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a9c8ec"/><stop offset=".3" stop-color="#cddbf2"/><stop offset=".5" stop-color="#efdde9"/><stop offset=".64" stop-color="#fbd7c4"/><stop offset=".72" stop-color="#ffe3b6"/><stop offset="1" stop-color="#ffeccc"/></linearGradient><linearGradient id="waterG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f8dfcc"/><stop offset=".3" stop-color="#d8e4ec"/><stop offset="1" stop-color="#b3cfdf"/></linearGradient><radialGradient id="glowS"><stop offset="0" stop-color="#fff6d8" stop-opacity=".95"/><stop offset=".25" stop-color="#ffe2a0" stop-opacity=".55"/><stop offset="1" stop-color="#ffd59a" stop-opacity="0"/></radialGradient><linearGradient id="trailG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="#ffffff" stop-opacity=".9"/></linearGradient><radialGradient id="glowW"><stop offset="0" stop-color="#ffffff" stop-opacity=".85"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient><linearGradient id="rayG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff1c8" stop-opacity=".55"/><stop offset="1" stop-color="#fff1c8" stop-opacity="0"/></linearGradient>''' + ''.join(
    f'<pattern id="{i}" width="{s}" height="{s}" patternUnits="userSpaceOnUse" patternTransform="rotate({r})"><path d="M0 0V{s}" stroke="{c}" stroke-width="{w}" opacity="{o}"/></pattern>'
    for i, s, r, c, w, o in [
        ('hSky', 18, -28, '#a9bfe6', 2.6, .32),   # trời xanh nhạt
        ('hPink', 16, -28, '#efb3c6', 2.6, .3),   # trời hồng
        ('hCl', 10, -30, '#e7b9cd', 2, .35),      # mây
        ('hFar', 10, 38, '#9aa6c6', 2, .32),      # nhà xa
        ('hBld', 8, 38, '#8ea4cc', 1.8, .3),      # kính, tường nhà cao tầng
        ('hW', 14, -86, '#9ec0d8', 2.6, .45),     # mặt sông
        ('hG', 10, 38, '#2a7a52', 2.4, .4),       # cỏ, bờ
        ('hY', 9, 30, '#c9a227', 2.2, .3),        # vệt nắng
        ('hD', 8, -40, '#123b26', 2.2, .42),      # tán lá
        ('hB', 8, -40, '#6b4226', 2, .42),        # thân cây
    ])


RED, GOLD = '#da251d', '#ffcd00'


def star(cx, cy, R):
    pts = []
    for k in range(10):
        r = R if k % 2 == 0 else R * .382
        a = -math.pi / 2 + k * math.pi / 5
        pts.append(f'{f1(cx + r * math.cos(a))} {f1(cy + r * math.sin(a))}')
    return f'<path d="M{"L".join(pts)}Z" fill="{GOLD}"/>'


def vnflag(x, y, w, h, wave=None, sw=None):
    """Cờ đỏ sao vàng, cạnh trên/dưới gợn sóng. (x, y) = góc trên bên trái, sát cột cờ."""
    a = h * .12 if wave is None else wave
    d = (f'M{f1(x)} {f1(y)}Q{f1(x + w / 4)} {f1(y - a)} {f1(x + w / 2)} {f1(y)}T{f1(x + w)} {f1(y)}'
         f'V{f1(y + h)}Q{f1(x + w * .75)} {f1(y + h + a)} {f1(x + w / 2)} {f1(y + h)}T{f1(x)} {f1(y + h)}Z')
    return (f'<path d="{d}" fill="{RED}"/>' + star(x + w / 2, y + h / 2, h * .3)
            + f'<path d="{d}" fill="none" stroke="#9e1a14" stroke-width="{sw or max(1, h * .07):.1f}"/>')


def flagpole(x, ytop, ybot, w, h, sw=2):
    """Cột cờ + cờ; trả về (cột, cờ, khung của cờ, gốc xoay của cờ)."""
    pole = f'<path d="M{x} {ybot}V{ytop - 3}" stroke="#7f8aa8" stroke-width="{sw}"/><circle cx="{x}" cy="{ytop - 4}" r="{sw * .9:.1f}" fill="{GOLD}"/>'
    fl = vnflag(x + sw / 2, ytop, w, h)
    box = (x - 2, ytop - h * .2 - 2, w + sw + 6, h * 1.4 + 4)
    return pole, fl, box, (x, ytop + h / 2)


def doc(body, vb):
    return [[round(v, 1) for v in vb], body]


def g(body, f='wob'):
    return f'<g filter="url(#{f})" stroke-linecap="round" stroke-linejoin="round">{body}</g>'


def shape(d, fill, stroke, hatch=None, sw=4, hop=1):
    s = f'<path d="{d}" fill="{fill}"/>'
    if hatch: s += f'<path d="{d}" fill="url(#{hatch})" opacity="{hop}"/>'
    if stroke: s += f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}"/>'
    return s


def blob(ells, fill, stroke, hatch=None, sw=7, hi=None):
    """Nhiều elip chồng nhau, chỉ hiện viền ngoài (như blob của The Actionary)."""
    E = lambda e, a: f'<ellipse cx="{f1(e[0])}" cy="{f1(e[1])}" rx="{f1(e[2])}" ry="{f1(e[3])}" {a}/>'
    s = ''.join(E(e, f'fill="{stroke}" stroke="{stroke}" stroke-width="{sw}"') for e in ells)
    s += ''.join(E(e, f'fill="{fill}"') for e in ells)
    if hatch: s += ''.join(E(e, f'fill="url(#{hatch})"') for e in ells)
    if hi: s += ''.join(E((e[0] - e[2] * .25, e[1] - e[3] * .3, e[2] * .45, e[3] * .32), f'fill="{hi}" opacity=".55"') for e in ells[::2])
    return s


GLASS, GLASS2, SUN, PALE = '#9fb6d8', '#b9cbe4', '#ffe7a6', '#f4f7ff'
DASH = ['4 3 4 3 4 9 4 3', '4 9 4 3 4 3 4 3', '4 3 4 15 4 3 4 3', '4 3 4 3 4 3 4 9 4 9', '4 15 4 3 4 3', '4 3 4 3']


def windows(x0, x1, ytop, ybot, colors, step=10, clip=None, op=.75):
    """Cửa kính: mỗi tầng là một nét đứt (stroke-dasharray) để tranh nhẹ."""
    s = ''
    y = ytop
    while y < ybot:
        c = rnd.choice(colors)
        s += (f'<path d="M{f1(x0)} {f1(y)}H{f1(x1)}" stroke="{c}" stroke-width="4" stroke-dasharray="{rnd.choice(DASH)}" '
              f'stroke-dashoffset="{rnd.randint(0, 20)}" opacity="{f1(op * rnd.uniform(.6, 1))}"/>')
        y += step
    if clip: s = f'<g clip-path="url(#{clip})">{s}</g>'
    return s


def streak(x, color, y0=WL + 10, y1=WL + 200, w=16, op=.6, step=7):
    """Bóng phản chiếu trên mặt sông: vạch ngang ngắn, nhạt dần và loang ra."""
    d = ''
    y = y0
    while y < y1:
        t = (y - y0) / (y1 - y0)
        l = w * (1 - t * .5) * rnd.uniform(.5, 1.2)
        xx = x + rnd.uniform(-1, 1) * (3 + t * 14) - l / 2
        d += f'M{f1(xx)} {f1(y)}h{f1(l)}'
        y += step * rnd.uniform(.8, 1.3)
    return f'<path d="{d}" stroke="{color}" stroke-width="3" opacity="{op}"/>'


# ================= TRỜI =================
sky = f'<rect width="{W}" height="{H}" fill="url(#skyG)"/>'
sky += g(f'<rect width="{W}" height="400" fill="url(#hSky)"/><rect y="330" width="{W}" height="330" fill="url(#hPink)"/>')
sky += f'<circle cx="{SX}" cy="{SY}" r="420" fill="url(#glowS)" opacity=".75"/>'
sky += f'<circle cx="{SX}" cy="{SY}" r="130" fill="url(#glowS)"/>'
sky += g(f'<circle cx="{SX}" cy="{SY}" r="{SR}" fill="#fff4d2" stroke="#f3c56b" stroke-width="4"/>'
         f'<circle cx="{SX}" cy="{SY}" r="{SR}" fill="url(#hY)" opacity=".6"/>', 'wobS')

CLOUD = 'M0 60 C-10 40 20 28 44 36 C56 8 110 2 128 30 C150 12 196 18 204 44 C236 38 256 58 240 72 C238 82 226 84 210 82 L18 82 C2 84 -6 72 0 60Z'
clouds = [('cloud1', 420, 70, 1.1), ('cloud2', 900, 170, 1.4), ('cloud3', 1300, 40, .9), ('cloud4', 40, 230, .8)]


def cloud_svg(tx, ty, s):
    return g(f'<g transform="translate({tx} {ty}) scale({s * 1.5} {s})"><path d="{CLOUD}" fill="#fffafb" stroke="#e2b6c8" stroke-width="{3.5 / s:.2f}"/>'
             f'<path d="{CLOUD}" fill="url(#hCl)"/></g>', 'wobS')


def cloud_box(tx, ty, s, m=12):
    return (tx - 10 * s * 1.5 - m, ty + 2 * s - m, 266 * s * 1.5 + 2 * m, 84 * s + 2 * m)


# Tia nắng xiên từ mặt trời (hình chuyển động: sáng lên, mờ đi)
RAYS = ''
for a, spread, L in [(-38, 5, 900), (-22, 4, 1100), (-8, 5, 1250), (6, 3.5, 1200), (-55, 4, 700)]:
    r1, r2 = math.radians(a - spread / 2), math.radians(a + spread / 2)
    RAYS += (f'<path d="M{SX} {SY}L{f1(SX + L * math.cos(r1))} {f1(SY + L * math.sin(r1))}'
             f'L{f1(SX + L * math.cos(r2))} {f1(SY + L * math.sin(r2))}Z" fill="#fff1c8" opacity=".26"/>')
RAYS_BOX = (SX - 10, -100, 1300, 700)
RAYS = f'<g>{RAYS}</g>'

# Đàn chim buổi sáng
BIRDS = g('<path d="M700 236c6-9 16-9 20-1c4-8 14-8 20 1M752 222c5-7 13-7 16-1c3-6 11-6 16 1M734 258c4-6 11-6 14 0c3-6 10-6 14 0" fill="none" stroke="#6b7fa6" stroke-width="3.6"/>', 'wobS')
BIRDS_BOX = (686, 206, 116, 66)

# ================= THÀNH PHỐ (lớp tĩnh) =================
city = ''
far = ''; farwin = ''
x = -30
while x < W + 30:
    w = rnd.uniform(26, 70); h = rnd.uniform(60, 190)
    if 1180 < x < 1330: h *= .6
    top = WL - h
    far += f'M{f1(x)} {WL + 4}V{f1(top)}H{f1(x + w)}V{WL + 4}Z'
    for _ in range(int(h / 30)):
        farwin += f'<rect x="{f1(rnd.uniform(x + 3, x + w - 6))}" y="{f1(rnd.uniform(top + 6, WL - 6))}" width="3" height="4" fill="{rnd.choice([PALE, GLASS2])}" opacity=".6"/>'
    x += w + rnd.uniform(-6, 4)
city += g(shape(far, '#cfd3e8', '#a3abcb', 'hFar', 3)) + farwin
city += f'<rect y="{WL - 140}" width="{W}" height="150" fill="#fff0e6" opacity=".35"/>'   # sương sớm phủ dãy nhà xa

clips = ''
mid = ''
refl = []   # (x, màu, rộng)


def tower(x, w, top, fill='#dde4f2', stroke='#7d8fb0', cols=(GLASS, GLASS2), roof=None, crown=None, step=10):
    global mid, clips
    d = f'M{x} {WL + 4}V{top}H{x + w}V{WL + 4}Z' if roof is None else roof
    cid = f'c{len(clips)}'
    clips += f'<clipPath id="{cid}"><path d="{d}"/></clipPath>'
    mid += g(shape(d, fill, stroke, 'hBld', 3))
    mid += windows(x + 3, x + w - 2, top + 12, WL - 2, cols, step, clip=cid)
    # Cạnh bên trái bắt nắng (mặt trời bên trái)
    mid += f'<g clip-path="url(#{cid})"><rect x="{x}" y="{top - 30}" width="{f1(w * .22)}" height="{WL - top + 40}" fill="{SUN}" opacity=".4"/></g>'
    if crown: mid += crown
    refl.append((x + w / 2, rnd.choice(('#ffffff', '#c8d6ea', '#f6e7d6')), w * .5))


for (x, w, top, fill) in [(300, 58, 520, '#e8e1ea'), (360, 44, 470, '#d7e2ee'), (520, 46, 455, '#efe6dc'), (760, 38, 470, '#dfe7f1'),
                          (845, 40, 440, '#e6e0ec'), (1060, 52, 470, '#efe6dc'), (1120, 44, 430, '#d7e2ee'), (1370, 46, 360, '#dde6f2'),
                          (1424, 48, 395, '#ece4ea'), (1480, 54, 430, '#e3e9f2'), (1545, 66, 470, '#efe6dc')]:
    tower(x, w, top, fill=fill)

SC = 'M440 644V372L476 352L512 372V644Z'
tower(440, 72, 360, fill='#d3e0ef', roof=SC, crown='<path d="M440 372L476 352L512 372" stroke="#5f9fd0" stroke-width="4" fill="none"/>')
tower(800, 38, 388, fill='#e9e2ec', cols=(GLASS2,),
      crown='<path d="M800 398H838" stroke="#d98fae" stroke-width="5"/><path d="M819 388V360" stroke="#7d8fb0" stroke-width="3"/>')
VCB = 'M890 644V352L912 330H948L964 346V644Z'
tower(890, 74, 340, fill='#d5e3ee', roof=VCB, cols=(GLASS, GLASS),
      crown='<path d="M890 352L912 330H948L964 346" stroke="#5fae84" stroke-width="4" fill="none"/>')
tower(980, 60, 410, fill='#cfdcee',
      crown=''.join(f'<path d="M{x} 412V640" stroke="#ffffff" stroke-width="1.6" opacity=".5"/>' for x in (992, 1004, 1016, 1028)))

# Bitexco: búp sen thon, sân đỗ trực thăng
BX = 'M600 644C596 520 606 410 626 320C632 288 636 262 640 244C644 262 648 288 654 320C674 410 684 520 680 644Z'
clips += '<clipPath id="cbx"><path d="' + BX + '"/></clipPath>'
mid += g(shape(BX, '#c8d7ee', '#6f86b4', 'hBld', 3.5))
mid += windows(596, 686, 300, 640, (GLASS, GLASS2, GLASS), 9, clip='cbx', op=.8)
mid += f'<g clip-path="url(#cbx)"><path d="M590 250C612 360 618 500 616 650H590Z" fill="{SUN}" opacity=".55"/></g>'
mid += g('<path d="M640 252C636 360 630 480 628 640M640 252C644 360 650 480 652 640" stroke="#ffffff" stroke-width="2" fill="none" opacity=".6"/>', 'wobS')
mid += g(shape('M640 336C660 330 690 330 712 334C716 338 714 342 708 344C686 348 660 348 642 344Z', '#e9eef8', '#6f86b4', None, 3), 'wobS')
mid += '<path d="M640 246V214" stroke="#7d8fb0" stroke-width="3"/>'
mid += '<ellipse cx="618" cy="420" rx="16" ry="60" fill="url(#glowW)" opacity=".7"/>'
refl.append((640, '#ffffff', 40)); refl.append((620, '#ffe7a6', 26))

# Landmark 81: bó ống tre nhiều độ cao, chóp nhọn
L81 = [(1196, 18, 268), (1212, 26, 176), (1236, 32, 96), (1266, 26, 156), (1290, 18, 236)]
l81 = ''
for x, w, top in L81:
    d = f'M{x} {WL + 4}V{top}H{x + w}V{WL + 4}Z'
    cid = f'l{x}'
    clips += f'<clipPath id="{cid}"><path d="{d}"/></clipPath>'
    l81 += shape(d, '#d6dff0', '#6f80aa', 'hBld', 3)
    l81 += windows(x + 2, x + w - 1, top + 10, WL - 2, (GLASS, GLASS2), 9, clip=cid, op=.65)
    l81 += f'<path d="M{x + 2} {top + 4}V{WL}" stroke="{SUN}" stroke-width="4" opacity=".8"/><path d="M{x + w - 1.5} {top + 4}V{WL}" stroke="#ffffff" stroke-width="1.6" opacity=".6"/>'
mid += g(l81)
mid += g(shape('M1236 96L1252 34L1268 96Z', '#dde5f4', '#6f80aa', None, 3) + '<path d="M1244 96L1252 66L1260 96M1240 82H1264" stroke="#8fa4cc" stroke-width="1.6" fill="none"/>', 'wobS')
mid += '<path d="M1252 34V14" stroke="#7d8fb0" stroke-width="2.6"/>'
for x, w, top in L81: refl.append((x + w / 2, '#eef3ff', w * .7))

roof_flags = ''
for x, top in [(476, 352), (930, 330), (819, 360), (1007, 410), (1446, 395)]:
    pole, fl, box, o = flagpole(x, top - 26, top, 18, 12, 1.6)
    roof_flags += pole + fl
mid += g(roof_flags, 'wobS')
city += f'<defs>{clips}</defs>' + mid

# Bờ xa: kè đá và hàng cây công viên Bạch Đằng
city += g(shape(f'M-20 {WL - 4}H1620V{WL + 10}H-20Z', '#d9cfc0', '#a8977e', None, 2))
trees = []
x = -20
while x < W + 20:
    r = rnd.uniform(14, 26)
    trees += [(x, WL - r * .55, r * 1.25, r * .9), (x + r * .9, WL - r * .35, r, r * .75)]
    x += rnd.uniform(26, 44)
city += g(blob(trees, '#6fae68', '#3b7a46', 'hG', 6, '#a6d48a'))
city += ''.join(f'<path d="M{f1(x + 4)} {WL - 2}v8" stroke="#6b4226" stroke-width="3"/>' for x, y, rx, ry in trees[::4])
bank_flags = ''
for x in range(40, W, 110):
    pole, fl, box, o = flagpole(x, WL - 44, WL + 4, 14, 9, 1.4)
    bank_flags += pole + fl
city += g(bank_flags, 'wobS')

# Sông Sài Gòn
river = g(shape(f'M-20 {WL + 8}H1620V{H + 20}H-20Z', 'url(#waterG)', None, 'hW'))
rr = ''
for x, c, w in refl:
    rr += streak(x, c, w=max(10, w), op=.5, y1=WL + rnd.uniform(120, 200))
for k in range(3):   # vệt nắng vàng dưới mặt trời
    rr += streak(SX + (k - 1) * 18, '#ffe2a0', w=70 - k * 14, op=.75, y1=WL + 250, step=6)
rr += streak(900, '#a6d48a', w=60, op=.25, y1=WL + 60)   # bóng hàng cây
river += g(rr, 'wobS')
river += f'<ellipse cx="{SX}" cy="{WL + 60}" rx="140" ry="40" fill="url(#glowS)" opacity=".6"/>'

# Cầu Ba Son: trụ nghiêng màu trắng, dây văng
BRIDGE = ''
deck = 'M-30 714C80 690 220 664 430 636L432 646C220 674 82 702 -30 726Z'
PX, PY, TX, TY = 196, 676, 128, 300
cables = ''.join(f'M{f1(TX + (PX - TX) * t)} {f1(TY + (PY - TY) * t)}L{f1(xx)} {f1(714 - (xx + 30) * .178)}'
                 for t, xx in zip([.04, .1, .16, .22, .28, .34, .4], [420, 380, 340, 300, 262, 228, 210]))
back = ''.join(f'M{f1(TX + (PX - TX) * t)} {f1(TY + (PY - TY) * t)}L{xx} {f1(714 - (xx + 30) * .178 + 6)}'
               for t, xx in zip([.05, .12, .2, .28], [10, 40, 70, 100]))
BRIDGE += f'<path d="{cables}{back}" stroke="#8592b8" stroke-width="1.8" fill="none" opacity=".85"/>'
BRIDGE += shape(f'M{PX - 9} {PY}L{TX - 6} {TY}L{TX + 6} {TY - 2}L{PX + 9} {PY}Z', '#f6f7fc', '#8592b8', None, 3)
BRIDGE += shape(deck, '#cfd2de', '#7d86a8', None, 3)
BRIDGE += '<path d="M-30 712C80 688 220 662 430 634" stroke="#e05a4a" stroke-width="2" stroke-dasharray="1 22" fill="none" opacity=".7"/>'
BRIDGE += shape(f'M{PX - 6} 690V760H{PX + 6}V692Z', '#b9bfd2', '#7d86a8', None, 2)
river += g(BRIDGE, 'wobS')
river += g(streak(150, '#ffffff', y0=730, y1=860, w=22, op=.45), 'wobS')
city += river


def glint(seed, box, color):
    r2 = random.Random(seed); x0, y0, w, h = box; d = ''
    for _ in range(16):
        x, y, l = r2.uniform(x0, x0 + w - 60), r2.uniform(y0, y0 + h), r2.uniform(18, 60)
        d += f'M{f1(x)} {f1(y)}h{f1(l)}'
    return f'<path d="{d}" stroke="{color}" stroke-width="2.6" stroke-linecap="round" opacity=".9"/>'


GLINTS = [('glint1', (180, 660, 360, 170), '#fff6d8', 3), ('glint2', (620, 670, 460, 160), '#ffffff', 5), ('glint3', (1100, 680, 380, 150), '#ffffff', 8)]

# Tàu du lịch buổi sáng: thân trắng, sọc xanh, cờ Việt Nam trên cột
BOAT = shape('M18 22H126V40H18Z', '#fbf8f2', '#7c86a8', None, 2.5)
BOAT += shape('M34 10H104V22H34Z', '#f4efe6', '#7c86a8', None, 2.5)
BOAT += ''.join(f'<rect x="{x}" y="27" width="8" height="7" fill="{GLASS}"/>' for x in range(24, 120, 12))
BOAT += ''.join(f'<rect x="{x}" y="13" width="7" height="6" fill="{GLASS2}"/>' for x in range(40, 100, 11))
BOAT += shape('M0 40H150L138 58H14Z', '#f6f3ee', '#7c86a8', None, 2.5)
BOAT += '<path d="M4 46H146" stroke="#3f7fc0" stroke-width="4"/>'
BOAT += '<path d="M70 10V-24" stroke="#7c86a8" stroke-width="2"/>' + vnflag(71, -24, 24, 16)
BOAT += '<path d="M140 40V24" stroke="#7c86a8" stroke-width="1.6"/>' + vnflag(141, 24, 11, 7)
BOAT += ''.join(f'<path d="M{f1(10 + i * 14 + rnd.uniform(-2, 2))} {62 + j * 7}h{f1(rnd.uniform(6, 12))}" stroke="#ffffff" stroke-width="2.6" opacity="{f1(.7 - j * .14)}"/>'
                for i in range(10) for j in range(4))
BOAT = g(f'<g transform="translate(700 690) scale(1.15)">{BOAT}</g>', 'wobS')
BOAT_BOX = (690, 656, 190, 132)

# Thuyền gỗ nhỏ chạy ngược chiều, cũng cắm cờ
BOAT2 = shape('M0 16H56L50 26H6Z', '#e8d6b8', '#8a6a4a', 'hB', 2) + shape('M14 4H40V16H14Z', '#5f9fd0', '#3d6f99', None, 2)
BOAT2 += '<path d="M8 16V-8" stroke="#8a6a4a" stroke-width="1.8"/>' + vnflag(9, -8, 15, 10)
BOAT2 += ''.join(f'<path d="M{8 + i * 10} {30 + j * 6}h7" stroke="#ffffff" stroke-width="2.2" opacity="{f1(.6 - j * .16)}"/>' for i in range(5) for j in range(3))
BOAT2 = g(f'<g transform="translate(1100 772) scale(1.2)">{BOAT2}</g>', 'wobS')
BOAT2_BOX = (1094, 756, 82, 76)

# Máy bay chở khách bay ngang trời (nhìn ngang, mũi bên phải), kèm vệt khói trắng nhạt dần phía sau
PLANE = ('<rect x="-260" y="27" width="270" height="4" fill="url(#trailG)"/>'
         '<rect x="-200" y="33" width="210" height="2.6" fill="url(#trailG)" opacity=".7"/>'
         + shape('M22 22L10 0H24L46 22Z', '#3f7fc0', '#2c5f94', None, 2.5)
         + shape('M10 30C10 22 20 20 30 20H128C142 20 152 26 154 30C152 34 142 38 128 38H30C18 38 10 36 10 30Z', '#fbfcff', '#6f7fa8', None, 2.5)
         + '<path d="M30 33H140" stroke="#3f7fc0" stroke-width="2.2"/>'
         + ''.join(f'<circle cx="{x}" cy="27" r="1.6" fill="#6f86b4"/>' for x in range(40, 128, 6))
         + '<path d="M138 25L146 27L144 29L136 28Z" fill="#4d6690"/>'
         + shape('M18 30L4 36H18L34 32Z', '#dfe5f2', '#6f7fa8', None, 2)
         + shape('M70 32L50 52H64L96 33Z', '#e3e8f4', '#6f7fa8', None, 2.5)
         + '<ellipse cx="74" cy="44" rx="10" ry="4.5" fill="#c9d1e4" stroke="#6f7fa8" stroke-width="2"/>'
         + '<circle cx="12" cy="4" r="2.4" fill="#e0453a"/>')


def plane(tx, ty, s, flip=False):
    body = g(f'<g transform="translate({tx} {ty}) scale({-s if flip else s} {s})">{PLANE}</g>', 'wobS')
    x0, x1 = (tx - 156 * s, tx + 260 * s) if flip else (tx - 260 * s, tx + 156 * s)
    return body, (x0 - 6, ty - 6, x1 - x0 + 12, 56 * s + 12)


PLANES = [('plane1', *plane(900, 110, 1), 55, False), ('plane2', *plane(420, 60, .6, True), 80, True),
          ('plane3', *plane(1150, 250, .45), 95, False)]

# ================= TIỀN CẢNH (lớp tĩnh) =================
front = ''
BANK = 'M-20 832C200 818 420 812 640 816C900 820 1200 812 1620 824V920H-20Z'
front += g(shape(BANK, '#a9d08a', '#5e9a54', 'hG'))
front += g('<path d="M-20 870C200 852 420 860 640 878C800 890 980 880 1200 862C1380 850 1500 860 1620 870V920H-20Z" fill="url(#hY)"/>')
front += g(shape('M-20 846C300 834 700 832 1000 836C1250 838 1450 834 1620 840V858C1300 852 900 852 600 852C300 854 100 858 -20 862Z', '#efe5d4', '#b8a68e', None, 2.5), 'wobS')
rail = 'M-20 826C200 812 420 806 640 810C900 814 1200 806 1620 818'
front += g(f'<path d="{rail}" stroke="#7f8aa8" stroke-width="3" fill="none"/>'
           + ''.join(f'<path d="M{x} {f1(818 - 6 * math.sin(x / 260))}v14" stroke="#7f8aa8" stroke-width="2.4"/>' for x in range(0, 1620, 40)), 'wobS')
# Bụi cây xanh có hoa giấy, hoa vàng
bushes = []; flowers = ''
x = -20
while x < W + 20:
    if not (420 < x < 1160) or rnd.random() < .35:
        r = rnd.uniform(16, 30)
        bushes += [(x, 866 - r * .3, r * 1.3, r), (x + r, 872, r, r * .8)]
        col = rnd.choice(['#e86fa0', '#f2c94c', '#ffffff', '#e86fa0'])
        for _ in range(6):
            flowers += f'<circle cx="{f1(x + rnd.uniform(-r, r * 1.8))}" cy="{f1(866 - r * .3 + rnd.uniform(-r * .7, r * .5))}" r="{f1(rnd.uniform(2.5, 4))}" fill="{col}"/>'
    x += rnd.uniform(36, 64)
front += g(blob(bushes, '#5f9b5c', '#336b3f', 'hD', 6, '#8cc47a')) + g(flowers, 'wobS')
# Đèn đường (ban ngày tắt)
lamps = ''
for x in [560, 1040]:
    lamps += f'<path d="M{x} 870V712M{x} 716C{x} 700 {x + 6} 696 {x + 14} 696" stroke="#5a6080" stroke-width="5" fill="none"/>'
    lamps += shape(f'M{x - 12} 700H{x + 12}L{x + 8} 692H{x - 8}Z', '#e9eef8', '#5a6080', None, 2)
front += g(lamps, 'wobS')


def palm(bx, by, h, lean, seed, scale=1):
    r2 = random.Random(seed)
    tx, ty = bx + lean, by - h
    trunk = f'M{bx - 9 * scale} {by}C{bx - 6} {by - h * .4} {tx - 10} {ty + h * .3} {tx - 4} {ty}L{tx + 4} {ty}C{tx + 4} {ty + h * .3} {bx + 4} {by - h * .4} {bx + 9 * scale} {by}Z'
    s = shape(trunk, '#a07a58', '#6b4a32', 'hB', 3)
    s += ''.join(f'<path d="M{f1(bx + lean * (1 - (by - y) / h) ** .5 - 6)} {y}h12" stroke="#6b4a32" stroke-width="2" opacity=".55"/>'
                 for y in range(int(ty + 12), int(by), 14))
    leaves = ''
    for k in range(9):
        a = -math.pi * (.08 + .84 * k / 8) + r2.uniform(-.08, .08)
        L = h * r2.uniform(.42, .58) * scale ** .2
        ex, ey = tx + math.cos(a) * L, ty + math.sin(a) * L * .55 + L * .45
        mx, my = tx + math.cos(a) * L * .5, ty + math.sin(a) * L * .7 - 6
        nx, ny = -(ey - ty) / L * 9, (ex - tx) / L * 9
        leaves += (f'M{f1(tx)} {f1(ty)}Q{f1(mx + nx)} {f1(my + ny - 4)} {f1(ex)} {f1(ey)}'
                   f'Q{f1(mx - nx * .3)} {f1(my - ny * .3 + 4)} {f1(tx)} {f1(ty)}Z')
    s += shape(leaves, '#4f9a5e', '#255c38', 'hD', 3)
    s += f'<circle cx="{tx}" cy="{ty + 6}" r="7" fill="#7a8a3a" stroke="#4a5a20" stroke-width="2"/>'
    xs = [bx - 30, tx - h * .6, tx + h * .6, bx + 30]
    box = (min(xs), ty - h * .35, max(xs) - min(xs), by + 4 - (ty - h * .35))
    return g(s), box, (bx, by)


def leafy(bx, by, h, seed, w=1.0):
    """Cây tán tròn (kiểu cây me, cây dầu ven sông): thân nâu, tán nhiều cụm elip."""
    r2 = random.Random(seed)
    trunk = f'M{bx - 10} {by}C{bx - 6} {by - h * .3} {bx - 8} {by - h * .5} {bx - 3} {by - h * .62}L{bx + 5} {by - h * .62}C{bx + 6} {by - h * .5} {bx + 8} {by - h * .3} {bx + 12} {by}Z'
    s = shape(trunk, '#8a6a4a', '#5a4030', 'hB', 3)
    s += f'<path d="M{bx} {by - h * .5}L{bx - 34 * w} {by - h * .74}M{bx + 2} {by - h * .55}L{bx + 38 * w} {by - h * .78}" stroke="#5a4030" stroke-width="5"/>'
    cy = by - h * .78; R = h * .32 * w
    ells = [(bx, cy - R * .3, R * 1.05, R * .7)]
    for _ in range(9):
        a = r2.uniform(0, 2 * math.pi)
        ells.append((bx + math.cos(a) * R * .85, cy + math.sin(a) * R * .45, R * r2.uniform(.45, .6), R * r2.uniform(.35, .5)))
    s += blob(ells, '#5a9e58', '#2d643f', 'hD', 7, '#9fd284')
    xs = [e[0] - e[2] for e in ells] + [e[0] + e[2] for e in ells]; ys = [e[1] - e[3] for e in ells]
    box = (min(xs) - 10, min(ys) - 10, max(xs) - min(xs) + 20, by + 6 - min(ys) + 10)
    return g(s), box, (bx, by)


PALMS = [('palm-l', *palm(70, 880, 340, 40, 3)), ('tree-l', *leafy(290, 884, 300, 4)),
         ('palm-r', *palm(1540, 884, 360, -46, 9)), ('tree-r', *leafy(1330, 880, 270, 6, .95)),
         ('tree-c', *leafy(470, 878, 170, 7, .8))]

FLAGS = []   # (tên, lớp, cột (vẽ tĩnh), cờ, khung, gốc)
for name, layer, x, top, bot, w, h, sw in [('flag-l81', 'city', 1252, 4, 34, 30, 20, 2),
                                           ('flag-lamp1', 'front', 560, 724, 760, 26, 17, 0),
                                           ('flag-lamp2', 'front', 1040, 724, 760, 26, 17, 0),
                                           ('flag-big', 'front', 1470, 560, 862, 92, 60, 4)]:
    pole, fl, box, o = flagpole(x, top, bot, w, h, sw or 2)
    FLAGS.append((name, layer, pole if sw else '', g(fl, 'wobS'), box, o))
ART_POLES = {'city': ''.join(p for n, l, p, *_ in FLAGS if l == 'city'),
             'front': ''.join(p for n, l, p, *_ in FLAGS if l == 'front')}
city += g(ART_POLES['city'], 'wobS')
front += g(ART_POLES['front'] + '<ellipse cx="1470" cy="864" rx="22" ry="5" fill="#7f8aa8" opacity=".5"/>', 'wobS')

# ================= GHÉP =================
ART = {'sky': doc(sky, (0, 0, W, H)), 'city': doc(city, (0, 0, W, H)), 'front': doc(front, (0, 0, W, H))}
sprites = []  # (tên, lớp, box, body)
sprites.append(('rays', 'sky', RAYS_BOX, RAYS))
for name, tx, ty, s in clouds: sprites.append((name, 'sky', cloud_box(tx, ty, s), cloud_svg(tx, ty, s)))
sprites.append(('birds', 'sky', BIRDS_BOX, BIRDS))
sprites.append(('boat', 'city', BOAT_BOX, BOAT))
sprites.append(('boat2', 'city', BOAT2_BOX, BOAT2))
for name, body, box, dur, rev in PLANES: sprites.append((name, 'sky', box, body))
for name, box, c, seed in GLINTS: sprites.append((name, 'city', box, glint(seed, box, c)))
for name, body, box, base in PALMS: sprites.append((name, 'front', box, body))
for name, layer, pole, fl, box, o in FLAGS: sprites.append((name, layer, box, fl))
for name, layer, box, body in sprites: ART[name] = doc(body, box)
MOVERS = ('birds', 'plane1', 'plane2', 'plane3', 'boat', 'boat2')   # có khung .path để vừa chạy ngang vừa chuyển động riêng

# ---------- CSS ----------
pct = lambda v, t: f'{v / t * 100:.3f}%'
pos = lambda b: f'left:{pct(b[0], W)};top:{pct(b[1], H)};width:{pct(b[2], W)};height:{pct(b[3], H)}'
css = ['''  /* BG:START — Nền: trung tâm TP.HCM buổi sáng sớm, nét bút chì màu như The Actionary. Sinh bằng design/build_morning.py, đừng sửa tay.
     Tranh 1600×900 chia lớp (trời, thành phố, sương, tiền cảnh) và các hình chuyển động; mỗi lớp có .stage phủ kín màn hình kiểu cover,
     neo đáy giữa. SVG nằm trong script "Nền" ở đầu <body>, gắn bằng URL blob: (CSP chỉ cho ảnh blob:). */
  .bg{position:fixed;inset:0;z-index:-1;pointer-events:none;overflow:hidden;
    background:linear-gradient(180deg,#a9c8ec 0,#cddbf2 30%,#efdde9 50%,#fbd7c4 64%,#ffe3b6 71%,#f3e2d6 71.5%,#b3cfdf 100%)}
  .fl{position:absolute;inset:-48px;container-type:size;animation:fl-drift 34s ease-in-out infinite}
  .fl-sky{--d:.08} .fl-city{--d:.3} .fl-mist{--d:.45;background:linear-gradient(to bottom,transparent 50%,rgba(255,244,240,.45) 62%,rgba(240,246,248,.25) 70%,transparent 80%)} .fl-front{--d:1}
  .stage{position:absolute;left:50%;bottom:0;width:max(100cqw,177.7778cqh);aspect-ratio:16/9;transform:translateX(-50%);background:center/100% 100% no-repeat}
  .sp,.path{position:absolute;will-change:transform}
  .sp{background:center/100% 100% no-repeat}
  .path>.sp{inset:0}''']
for name, layer, box, _ in sprites:
    css.append(f'  {".p-" if name in MOVERS else ".s-"}{name}{{{pos(box)}}}')


def cross(sel, box, dur, rev=False):
    frm, to = -(box[0] + box[2]) / box[2] * 100, (W - box[0]) / box[2] * 100
    delay = dur * abs(frm) / abs(to - frm)
    if rev: frm, to, delay = to, frm, dur * .4
    return f'  {sel}{{--from:{frm:.1f}%;--to:{to:.1f}%;animation:cross {dur}s linear -{delay:.1f}s infinite}}'


css.append('''  @keyframes fl-drift{0%,100%{transform:translate(0,0)}25%{transform:translate(calc(var(--d)*9px),calc(var(--d)*-4px))}50%{transform:translate(calc(var(--d)*-3px),calc(var(--d)*5px))}75%{transform:translate(calc(var(--d)*-8px),calc(var(--d)*-2px))}}
  @supports (animation-timeline:scroll()){
    .fl{animation:fl-drift 34s ease-in-out infinite,fl-par linear both;animation-timeline:auto,scroll(root block)}
    @keyframes fl-par{from{translate:0 0}to{translate:0 calc(var(--d)*-32px)}}
  }
  @keyframes cross{from{transform:translateX(var(--from))}to{transform:translateX(var(--to))}}''')
for i, (name, tx, ty, s) in enumerate(clouds):
    css.append(cross(f'.s-{name}', cloud_box(tx, ty, s), 170 + i * 30))
css.append(cross('.p-birds', BIRDS_BOX, 60))
for name, body, box, dur, rev in PLANES: css.append(cross(f'.p-{name}', box, dur, rev))
css.append(cross('.p-boat', BOAT_BOX, 150))
css.append(cross('.p-boat2', BOAT2_BOX, 110, rev=True))
css.append('''  .s-birds{animation:flap .75s ease-in-out infinite alternate}
  @keyframes flap{from{transform:translateY(0) scaleY(1)}to{transform:translateY(-12%) scaleY(.6)}}
  .s-plane1,.s-plane2,.s-plane3{animation:bob 4.6s ease-in-out infinite alternate}
  .s-boat,.s-boat2{animation:bob 3.2s ease-in-out infinite alternate}
  .s-plane2{animation-delay:-2s}
  @keyframes bob{from{transform:translateY(-3%)}to{transform:translateY(3%)}}
  .s-rays{transform-origin:0.77% 77.14%;animation:rays 9s ease-in-out infinite alternate}
  @keyframes rays{from{opacity:.45;transform:rotate(-1.2deg)}to{opacity:1;transform:rotate(1.2deg)}}
  .s-glint1{animation:glint 4.2s ease-in-out infinite alternate}
  .s-glint2{animation:glint 5.1s ease-in-out -2.4s infinite alternate}
  .s-glint3{animation:glint 4.7s ease-in-out -1.1s infinite alternate}
  @keyframes glint{from{opacity:.15;transform:translateX(-8px)}to{opacity:.95;transform:translateX(8px)}}''')
for i, (name, _, box, base) in enumerate(PALMS):
    ox, oy = (base[0] - box[0]) / box[2] * 100, (base[1] - box[1]) / box[3] * 100
    css.append(f'  .s-{name}{{transform-origin:{ox:.2f}% {oy:.2f}%;animation:sway {7 + i * 1.3:.1f}s ease-in-out -{i * 2}s infinite alternate}}')
css.append('''  /* Cờ bay: gợn theo chiều ngang, gốc ở cột cờ */
  .s-flag-l81,.s-flag-lamp1,.s-flag-lamp2,.s-flag-big{transform-origin:0 50%;animation:flutter 1.6s ease-in-out infinite alternate}
  .s-flag-lamp2{animation-delay:-.7s} .s-flag-big{animation-duration:2.2s;animation-delay:-1.1s}
  @keyframes flutter{0%{transform:skewY(-3deg) scaleX(.94)}50%{transform:skewY(2deg) scaleX(1)}100%{transform:skewY(-1deg) scaleX(.97)}}
  @keyframes sway{from{transform:rotate(-.8deg)}to{transform:rotate(.8deg)}}
  @media (prefers-reduced-motion:reduce){.bg,.bg *{animation:none!important}}
  /* BG:END */''')
CSS = '\n'.join(css) + '\n'
# Gốc xoay của tia nắng = tâm mặt trời trong khung RAYS_BOX
CSS = CSS.replace('transform-origin:0.77% 77.14%', f'transform-origin:{(SX - RAYS_BOX[0]) / RAYS_BOX[2] * 100:.2f}% {(SY - RAYS_BOX[1]) / RAYS_BOX[3] * 100:.2f}%')

# ---------- HTML ----------
layers = {'sky': [], 'city': [], 'mist': [], 'front': []}
for name, layer, box, _ in sprites:
    el = f'<i class="sp s-{name}" data-art="{name}"></i>'
    layers[layer].append(f'<i class="path p-{name}">{el}</i>' if name in MOVERS else el)
HTMLB = ('<!-- BG:START — nền TP.HCM buổi sáng, sinh bằng design/build_morning.py -->\n<div class="bg" id="bg" aria-hidden="true">\n'
         + ''.join(f'  <div class="fl fl-{l}">' + ('' if l == 'mist' else f'<div class="stage" data-art="{l}">{"".join(v)}</div>') + '</div>\n' for l, v in layers.items())
         + '</div>\n<script>\n/* ===== Nền: trung tâm TP.HCM buổi sáng (tách khỏi script chính, lỗi ở đây không ảnh hưởng sổ) ===== */\n'
         + 'const BG_DEFS = ' + json.dumps(DEFS, ensure_ascii=False) + ';\n'
         + 'const BG_ART = ' + json.dumps(ART, ensure_ascii=False, separators=(',', ':')) + ';\n'
         + '''(function paintBackdrop(){
  for (const el of document.querySelectorAll("#bg [data-art]")) {
    const a = BG_ART[el.dataset.art]; if (!a) continue;
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${a[0].join(" ")}" width="${a[0][2]}" height="${a[0][3]}"><defs>${BG_DEFS}</defs>${a[1]}</svg>`;
    el.style.backgroundImage = `url("${URL.createObjectURL(new Blob([svg], {type:"image/svg+xml"}))}")`;
  }
})();
</script>
<!-- BG:END -->\n''')
assert '</script' not in json.dumps(ART)

s = open(HTML, encoding='utf-8').read()
s = re.sub(r'  /\* BG:START.*?/\* BG:END \*/\n', '', s, flags=re.S)
s = re.sub(r'<!-- BG:START.*?<!-- BG:END -->\n', '', s, flags=re.S)
assert s.count('</style>') == 1 and s.count('<body>\n') == 1
s = s.replace('</style>', CSS + '</style>', 1)
s = s.replace('<body>\n', '<body>\n' + HTMLB, 1)
open(HTML, 'w', encoding='utf-8').write(s)

whole = (ART['sky'][1] + ''.join(b for n, l, bx, b in sprites if l == 'sky') + ART['city'][1]
         + ''.join(b for n, l, bx, b in sprites if l == 'city' and not n.startswith('glint')) + ART['front'][1]
         + ''.join(b for n, l, bx, b in sprites if l == 'front'))
open(os.path.join(ROOT, 'design', 'morning-preview.svg'), 'w', encoding='utf-8').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs>{DEFS}</defs>{whole}</svg>')
print('art bytes', len(json.dumps(ART, ensure_ascii=False)), 'css', len(CSS))
