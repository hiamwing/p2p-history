#!/usr/bin/env python3
"""Vẽ nền "trung tâm TP.HCM về đêm" theo nét bút chì màu của The Actionary (design/build_lake.py) và nhúng vào
so-chung-cu-p2p.html (giữa các dấu BG:START / BG:END). Chạy lại được nhiều lần:
    python3 design/build_night.py
Sinh thêm design/night-preview.svg (tranh liền để xem nhanh, trang không dùng).

Bố cục 1600×900, nhìn từ bờ Thủ Thiêm sang Quận 1: trời tím đêm có trăng, sao; dãy nhà xa; Bitexco (búp sen,
sân đỗ trực thăng), Landmark 81 (bó ống tre), Vietcombank, Saigon Centre…; cầu Ba Son (trụ nghiêng, dây văng);
sông Sài Gòn phản chiếu đèn, tàu du lịch chạy qua; tiền cảnh bờ công viên với dừa và đèn đường.
"""
import json, math, os, random, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, 'so-chung-cu-p2p.html')
W, H = 1600, 900
WL = 640  # mép nước
rnd = random.Random(81)
f1 = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')

DEFS = '''<filter id="wob" x="-4%" y="-4%" width="108%" height="108%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.016" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="14" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="1" seed="11" result="g"/><feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  3.2 0 0 0 -0.6" result="gm"/><feComposite in="d" in2="gm" operator="in"/></filter><filter id="wobS" x="-6%" y="-6%" width="112%" height="112%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="6" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="1" seed="21" result="g"/><feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  3.2 0 0 0 -0.64" result="gm"/><feComposite in="d" in2="gm" operator="in"/></filter><linearGradient id="skyG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#161a42"/><stop offset=".3" stop-color="#25285f"/><stop offset=".52" stop-color="#46397c"/><stop offset=".66" stop-color="#8d5390"/><stop offset=".74" stop-color="#d9808a"/><stop offset="1" stop-color="#e99a84"/></linearGradient><linearGradient id="waterG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b2f6b"/><stop offset=".25" stop-color="#232657"/><stop offset="1" stop-color="#121634"/></linearGradient><radialGradient id="glowY"><stop offset="0" stop-color="#ffe2a0" stop-opacity=".75"/><stop offset=".35" stop-color="#ffcf80" stop-opacity=".28"/><stop offset="1" stop-color="#ffcf80" stop-opacity="0"/></radialGradient><radialGradient id="glowM"><stop offset="0" stop-color="#fff3cf" stop-opacity=".5"/><stop offset="1" stop-color="#fff3cf" stop-opacity="0"/></radialGradient><radialGradient id="glowC"><stop offset="0" stop-color="#ffb08a" stop-opacity=".55"/><stop offset=".6" stop-color="#d9708f" stop-opacity=".2"/><stop offset="1" stop-color="#d9708f" stop-opacity="0"/></radialGradient><radialGradient id="glowB"><stop offset="0" stop-color="#bfe6ff" stop-opacity=".8"/><stop offset="1" stop-color="#bfe6ff" stop-opacity="0"/></radialGradient>''' + ''.join(
    f'<pattern id="{i}" width="{s}" height="{s}" patternUnits="userSpaceOnUse" patternTransform="rotate({r})"><path d="M0 0V{s}" stroke="{c}" stroke-width="{w}" opacity="{o}"/></pattern>'
    for i, s, r, c, w, o in [
        ('hSky', 18, -28, '#8d9ae0', 2.2, .11),   # trời đêm
        ('hPink', 16, -28, '#f2a6bb', 2.2, .16),   # ánh đèn hắt lên trời
        ('hCl', 10, -30, '#c9a0d8', 2, .35),      # mây
        ('hFar', 10, 38, '#8b88cc', 2, .32),      # nhà xa
        ('hBld', 8, 38, '#a2b2ec', 1.8, .3),      # kính nhà cao tầng
        ('hW', 14, -86, '#8e9de2', 2.4, .34),     # mặt sông
        ('hG', 9, 38, '#4e8270', 2.2, .42),       # cỏ bờ
        ('hD', 8, -40, '#3f6f62', 2, .45),        # lá dừa
        ('hB', 8, -40, '#7a5a44', 2, .4),         # thân dừa
    ])


def doc(body, vb):
    return [[round(v, 1) for v in vb], body]


def g(body, f='wob'):
    return f'<g filter="url(#{f})" stroke-linecap="round" stroke-linejoin="round">{body}</g>'


def shape(d, fill, stroke, hatch=None, sw=4, hop=1):
    s = f'<path d="{d}" fill="{fill}"/>'
    if hatch: s += f'<path d="{d}" fill="url(#{hatch})" opacity="{hop}"/>'
    if stroke: s += f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}"/>'
    return s


def blob(ells, fill, stroke, hatch=None, sw=7):
    E = lambda e, a: f'<ellipse cx="{f1(e[0])}" cy="{f1(e[1])}" rx="{f1(e[2])}" ry="{f1(e[3])}" {a}/>'
    s = ''.join(E(e, f'fill="{stroke}" stroke="{stroke}" stroke-width="{sw}"') for e in ells)
    s += ''.join(E(e, f'fill="{fill}"') for e in ells)
    if hatch: s += ''.join(E(e, f'fill="url(#{hatch})"') for e in ells)
    return s


WARM, COOL, AMBER, PINK, CYAN = '#ffd98a', '#e3ecff', '#ffb877', '#ff8fc8', '#9fe3ff'
DASH = ['4 3 4 3 4 9 4 3', '4 9 4 3 4 3 4 3', '4 3 4 15 4 3 4 3', '4 3 4 3 4 3 4 9 4 9', '4 15 4 3 4 3', '4 3 4 3']


def windows(x0, x1, ytop, ybot, colors, step=10, clip=None, op=.85):
    """Cửa sổ sáng đèn: mỗi tầng là một nét đứt (stroke-dasharray) để tranh nhẹ."""
    s = ''
    y = ytop
    while y < ybot:
        c = rnd.choice(colors)
        off = rnd.randint(0, 20)
        s += (f'<path d="M{f1(x0)} {f1(y)}H{f1(x1)}" stroke="{c}" stroke-width="4" stroke-dasharray="{rnd.choice(DASH)}" '
              f'stroke-dashoffset="{off}" opacity="{f1(op * rnd.uniform(.55, 1))}"/>')
        y += step
    if clip: s = f'<g clip-path="url(#{clip})">{s}</g>'
    return s


def streak(x, color, y0=WL + 6, y1=WL + 200, w=16, op=.75, step=7):
    """Bóng đèn trên mặt sông: các vạch ngang ngắn, nhạt dần và loang ra."""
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
sky += g(f'<rect width="{W}" height="440" fill="url(#hSky)"/><rect y="380" width="{W}" height="300" fill="url(#hPink)"/>')
sky += f'<ellipse cx="800" cy="{WL}" rx="980" ry="230" fill="url(#glowC)"/>'
# Trăng lưỡi liềm và quầng sáng
MX, MY, MR = 1030, 120, 36
sky += f'<circle cx="{MX}" cy="{MY}" r="130" fill="url(#glowM)"/>'
sky += g(shape(f'M{MX} {MY - MR}A{MR} {MR} 0 1 1 {MX} {MY + MR}A{MR * 1.25} {MR * 1.25} 0 0 0 {MX} {MY - MR}Z', '#fff2c6', '#e9c97a', None, 3), 'wobS')
# Sao
stars = ''
for _ in range(110):
    x, y = rnd.uniform(0, W), rnd.uniform(0, 400) ** 1.0
    if math.hypot(x - MX, y - MY) < 120: continue
    r = rnd.choice([1, 1.2, 1.5, 2])
    stars += f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{r}" fill="#fff6dc" opacity="{f1(rnd.uniform(.35, .9))}"/>'
sky += stars

# Mây đêm (hắt ánh đèn thành phố) — hình chuyển động
CLOUD = 'M0 60 C-10 40 20 28 44 36 C56 8 110 2 128 30 C150 12 196 18 204 44 C236 38 256 58 240 72 C238 82 226 84 210 82 L18 82 C2 84 -6 72 0 60Z'
clouds = [('cloud1', 420, 70, 1.1), ('cloud2', 900, 150, 1.5), ('cloud3', 1300, 40, .9), ('cloud4', 40, 260, .8)]


def cloud_svg(tx, ty, s):
    return g(f'<g transform="translate({tx} {ty}) scale({s * 1.6} {s})" opacity=".62"><path d="{CLOUD}" fill="#4f4588" stroke="#9c7cbc" stroke-width="{3 / s:.2f}"/>'
             f'<path d="{CLOUD}" fill="url(#hCl)"/></g>', 'wobS')


def cloud_box(tx, ty, s, m=12):
    return (tx - 10 * s * 1.6 - m, ty + 2 * s - m, 266 * s * 1.6 + 2 * m, 84 * s + 2 * m)


# Máy bay đêm: đèn trắng và chấm đỏ
PLANE = ('<path d="M10 14h26M30 14l-8-7M30 14l-8 5" stroke="#cfd6f5" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
         '<circle cx="36" cy="14" r="2.6" fill="#ff5a5a"/><circle cx="10" cy="14" r="2" fill="#fff"/>')
PLANE_BOX = (0, 0, 46, 28)

# Sao lấp lánh (vài ngôi sao to hơn, nhấp nháy)
def twinkle(n, seed):
    r2 = random.Random(seed); s = ''
    for _ in range(n):
        x, y = r2.uniform(0, W), r2.uniform(10, 360)
        if math.hypot(x - MX, y - MY) < 130: continue
        k = r2.uniform(3, 5)
        s += f'<path d="M{f1(x)} {f1(y - k)}V{f1(y + k)}M{f1(x - k)} {f1(y)}H{f1(x + k)}" stroke="#fff8e6" stroke-width="1.6" stroke-linecap="round"/><circle cx="{f1(x)}" cy="{f1(y)}" r="1.8" fill="#fff"/>'
    return s

# ================= THÀNH PHỐ (lớp tĩnh) =================
city = ''
# Dãy nhà xa
far = ''; farwin = ''
x = -30
while x < W + 30:
    w = rnd.uniform(26, 70); h = rnd.uniform(60, 190)
    if 1180 < x < 1330: h *= .6
    top = WL - h
    far += f'M{f1(x)} {WL + 4}V{f1(top)}H{f1(x + w)}V{WL + 4}Z'
    for _ in range(int(h / 26)):
        farwin += f'<rect x="{f1(rnd.uniform(x + 3, x + w - 6))}" y="{f1(rnd.uniform(top + 6, WL - 6))}" width="3" height="4" fill="{rnd.choice([WARM, AMBER, COOL])}" opacity=".45"/>'
    x += w + rnd.uniform(-6, 4)
city += g(shape(far, '#3a3878', '#5f5aa4', 'hFar', 3)) + farwin
city += f'<ellipse cx="800" cy="{WL - 30}" rx="900" ry="120" fill="url(#glowC)" opacity=".7"/>'

clips = ''
mid = ''
glow_tops = ''
refl = []   # (x, màu, rộng)


def tower(x, w, top, fill='#2b3166', stroke='#6c76c0', cols=(WARM, AMBER, COOL), roof=None, crown=None, step=10):
    global mid, clips
    d = f'M{x} {WL + 4}V{top}H{x + w}V{WL + 4}Z' if roof is None else roof
    cid = f'c{len(clips)}'
    clips += f'<clipPath id="{cid}"><path d="{d}"/></clipPath>'
    mid += g(shape(d, fill, stroke, 'hBld', 3))
    mid += windows(x + 3, x + w - 2, top + 12, WL - 2, cols, step, clip=cid)
    if crown: mid += crown
    refl.append((x + w / 2, rnd.choice(cols), w * .5))


# Nhà trung bình hai bên
for (x, w, top, cols) in [(300, 58, 520, (WARM, AMBER)), (360, 44, 470, (COOL, WARM)), (520, 46, 455, (WARM,)), (760, 38, 470, (AMBER, WARM)),
                          (845, 40, 440, (COOL,)), (1060, 52, 470, (WARM, AMBER)), (1120, 44, 430, (COOL, WARM)), (1370, 46, 360, (COOL,)),
                          (1424, 48, 395, (WARM, COOL)), (1480, 54, 430, (AMBER, WARM)), (1545, 66, 470, (WARM,))]:
    tower(x, w, top, cols=cols)

# Saigon Centre: mái vát, đỉnh xanh
SC = 'M440 644V372L476 352L512 372V644Z'
tower(440, 72, 360, fill='#2a3568', roof=SC, cols=(COOL, WARM),
      crown='<path d="M440 372L476 352L512 372" stroke="#7fd6ff" stroke-width="4" fill="none" opacity=".9"/>')
glow_tops += '<ellipse cx="476" cy="360" rx="44" ry="18" fill="url(#glowB)" opacity=".6"/>'
# Times Square: mảnh, dải đèn đỏ hồng trên đỉnh
tower(800, 38, 388, fill='#2c2c62', cols=(WARM,),
      crown=f'<path d="M800 398H838" stroke="{PINK}" stroke-width="5" opacity=".9"/><path d="M819 388V360" stroke="#cfd6f5" stroke-width="3"/><circle cx="819" cy="358" r="3" fill="#ff5a5a"/>')
# Vietcombank Tower: khối chữ nhật, mái gấp khúc
VCB = 'M890 644V352L912 330H948L964 346V644Z'
tower(890, 74, 340, fill='#27365f', roof=VCB, cols=(COOL, COOL, WARM),
      crown='<path d="M890 352L912 330H948L964 346" stroke="#9de8b8" stroke-width="4" fill="none" opacity=".9"/>')
# Deutsches Haus: kính, sọc dọc
tower(980, 60, 410, fill='#2b3b70', cols=(COOL,),
      crown=''.join(f'<path d="M{x} 412V640" stroke="{CYAN}" stroke-width="1.6" opacity=".35"/>' for x in (992, 1004, 1016, 1028)))

# Bitexco: búp sen thon, sân đỗ trực thăng nhô ra, đèn tầng màu vàng
BX = 'M600 644C596 520 606 410 626 320C632 288 636 262 640 244C644 262 648 288 654 320C674 410 684 520 680 644Z'
clips += '<clipPath id="cbx"><path d="' + BX + '"/></clipPath>'
mid += g(shape(BX, '#2a3a74', '#8a9ae6', 'hBld', 3.5))
mid += windows(596, 686, 300, 640, (WARM, AMBER, WARM), 9, clip='cbx', op=.95)
mid += g('<path d="M640 252C636 360 630 480 628 640M640 252C644 360 650 480 652 640" stroke="#a8b6f0" stroke-width="2" fill="none" opacity=".45"/>', 'wobS')
mid += g(shape('M640 336C660 330 690 330 712 334C716 338 714 342 708 344C686 348 660 348 642 344Z', '#3a4888', '#c8d2ff', None, 3), 'wobS')
mid += ''.join(f'<circle cx="{x}" cy="342" r="2" fill="{WARM}"/>' for x in range(650, 710, 9))
mid += '<path d="M640 246V214" stroke="#cfd6f5" stroke-width="3"/><circle cx="640" cy="212" r="3.2" fill="#ff5a5a"/>'
glow_tops += '<ellipse cx="640" cy="300" rx="70" ry="90" fill="url(#glowY)" opacity=".35"/>'
refl.append((640, WARM, 40)); refl.append((660, AMBER, 26))

# Landmark 81: bó ống tre nhiều độ cao, viền đèn LED, chóp nhọn
L81 = [(1196, 18, 268), (1212, 26, 176), (1236, 32, 96), (1266, 26, 156), (1290, 18, 236)]
l81 = ''
for x, w, top in L81:
    d = f'M{x} {WL + 4}V{top}H{x + w}V{WL + 4}Z'
    cid = f'l{x}'
    clips += f'<clipPath id="{cid}"><path d="{d}"/></clipPath>'
    l81 += shape(d, '#262f62', '#7d8ad0', 'hBld', 3)
    mid_w = windows(x + 2, x + w - 1, top + 10, WL - 2, (COOL, WARM, COOL), 9, clip=cid, op=.7)
    l81 += f'<path d="M{x + 1.5} {top + 4}V{WL}M{x + w - 1.5} {top + 4}V{WL}" stroke="{CYAN}" stroke-width="2" opacity=".75"/>' + mid_w
mid += g(l81)
mid += g(shape('M1236 96L1252 34L1268 96Z', '#2c3870', '#bfe3ff', None, 3) + '<path d="M1244 96L1252 66L1260 96M1240 82H1264" stroke="#bfe3ff" stroke-width="1.6" fill="none" opacity=".8"/>', 'wobS')
mid += '<path d="M1252 34V14" stroke="#cfd6f5" stroke-width="2.6"/>'
for x, w, top in L81: refl.append((x + w / 2, CYAN, w * .7))
glow_tops += '<ellipse cx="1252" cy="120" rx="80" ry="140" fill="url(#glowB)" opacity=".25"/>'

city += f'<defs>{clips}</defs>' + glow_tops + mid

# Bờ xa: dải đường Tôn Đức Thắng với hàng đèn
city += g(shape(f'M-20 {WL - 6}H1620V{WL + 10}H-20Z', '#1d1f48', '#3c3f7c', None, 2))
city += f'<path d="M-20 {WL - 2}H1620" stroke="{WARM}" stroke-width="3" stroke-dasharray="2 11" opacity=".9"/>'
city += f'<path d="M-20 {WL + 5}H1620" stroke="{AMBER}" stroke-width="2" stroke-dasharray="1 17" opacity=".6"/>'

# Sông Sài Gòn
river = g(shape(f'M-20 {WL + 8}H1620V{H + 20}H-20Z', 'url(#waterG)', None, 'hW'))
rr = ''
for x, c, w in refl:
    rr += streak(x, c, w=max(10, w), op=.55, y1=WL + rnd.uniform(140, 220))
rr += streak(640, WARM, w=46, op=.7, y1=WL + 240)
rr += streak(1252, CYAN, w=40, op=.6, y1=WL + 250)
rr += f'<path d="M-20 {WL + 14}H1620" stroke="{WARM}" stroke-width="2" stroke-dasharray="2 11" opacity=".35"/>'
river += g(rr, 'wobS')

# Cầu Ba Son: trụ nghiêng màu trắng, dây văng, mặt cầu chéo vào bờ xa
BRIDGE = ''
deck = 'M-30 714C80 690 220 664 430 636L432 646C220 674 82 702 -30 726Z'
PX, PY, TX, TY = 196, 676, 128, 300   # chân trụ, đỉnh trụ
cables = ''.join(f'M{f1(TX + (PX - TX) * t)} {f1(TY + (PY - TY) * t)}L{f1(xx)} {f1(714 - (xx + 30) * .178)}'
                 for t, xx in zip([.04, .1, .16, .22, .28, .34, .4], [420, 380, 340, 300, 262, 228, 210]))
back = ''.join(f'M{f1(TX + (PX - TX) * t)} {f1(TY + (PY - TY) * t)}L{xx} {f1(714 - (xx + 30) * .178 + 6)}'
               for t, xx in zip([.05, .12, .2, .28], [10, 40, 70, 100]))
BRIDGE += f'<path d="{cables}{back}" stroke="#d8ecff" stroke-width="1.8" fill="none" opacity=".8"/>'
BRIDGE += shape(f'M{PX - 9} {PY}L{TX - 6} {TY}L{TX + 6} {TY - 2}L{PX + 9} {PY}Z', '#dfe5fb', '#9aa6d8', None, 3)
BRIDGE += shape(deck, '#2a2c5c', '#8e98d6', None, 3)
BRIDGE += f'<path d="M-30 712C80 688 220 662 430 634" stroke="{WARM}" stroke-width="3.5" stroke-dasharray="2 12" fill="none"/>'
BRIDGE += shape(f'M{PX - 6} 690V760H{PX + 6}V692Z', '#24264f', '#56609c', None, 2)
river += g(BRIDGE, 'wobS')
river += '<ellipse cx="140" cy="330" rx="40" ry="60" fill="url(#glowB)" opacity=".5"/>'
river += g(streak(150, '#d8ecff', y0=730, y1=860, w=22, op=.4), 'wobS')

city += river

# Ánh lấp lánh trên mặt sông (hình chuyển động)
def glint(seed, box, color):
    r2 = random.Random(seed); x0, y0, w, h = box; d = ''
    for _ in range(16):
        x, y, l = r2.uniform(x0, x0 + w - 60), r2.uniform(y0, y0 + h), r2.uniform(18, 60)
        d += f'M{f1(x)} {f1(y)}h{f1(l)}'
    return f'<path d="{d}" stroke="{color}" stroke-width="2.6" stroke-linecap="round" opacity=".8"/>'


GLINTS = [('glint1', (520, 660, 500, 160), WARM), ('glint2', (1050, 670, 400, 170), CYAN), ('glint3', (200, 680, 360, 150), '#ffffff')]

# Tàu du lịch sáng đèn, dây bóng nhiều màu
BOAT = ''
hull = 'M0 40H150L138 58H14Z'
BOAT += shape('M18 22H126V40H18Z', '#f2ead8', '#7c6e8a', None, 2.5)
BOAT += shape('M34 10H104V22H34Z', '#e9e0cc', '#7c6e8a', None, 2.5)
BOAT += ''.join(f'<rect x="{x}" y="27" width="8" height="7" fill="{WARM}"/>' for x in range(24, 120, 12))
BOAT += ''.join(f'<rect x="{x}" y="13" width="7" height="6" fill="{AMBER}"/>' for x in range(40, 100, 11))
BOAT += shape(hull, '#3a2f5c', '#a49ac8', None, 2.5)
BOAT += '<path d="M2 42Q36 52 76 46T148 42" stroke="#ffcf6b" stroke-width="2" fill="none" opacity=".8"/>'
bulbs = ['#ff6b6b', '#ffd36b', '#7bf0a0', '#6bc7ff', '#ff8fd0']
BOAT += '<path d="M4 38Q36 -6 70 4Q104 -6 146 38" stroke="#cfc6e6" stroke-width="1" fill="none"/>'
for i in range(15):
    t = i / 14
    x = 4 + 142 * t
    y = 38 - 34 * math.sin(math.pi * t) * (1 - .25 * math.sin(2 * math.pi * t) ** 2)
    BOAT += f'<circle cx="{f1(x)}" cy="{f1(y)}" r="2.4" fill="{bulbs[i % 5]}"/>'
BOAT += ''.join(f'<path d="M{f1(10 + i * 14 + rnd.uniform(-2, 2))} {62 + j * 7}h{f1(rnd.uniform(6, 12))}" stroke="{WARM}" stroke-width="2.6" opacity="{f1(.6 - j * .12)}"/>'
                for i in range(10) for j in range(4))
BOAT = g(f'<g transform="translate(700 690)">{BOAT}</g>', 'wobS')
BOAT_BOX = (690, 678, 170, 100)

# Thuyền nhỏ chạy ngược chiều
BOAT2 = shape('M0 16H56L50 26H6Z', '#2e2850', '#9a90c0', None, 2) + shape('M14 4H40V16H14Z', '#e8dfca', '#7c6e8a', None, 2)
BOAT2 += ''.join(f'<rect x="{x}" y="8" width="5" height="5" fill="{WARM}"/>' for x in (18, 26, 34))
BOAT2 += '<circle cx="3" cy="14" r="2" fill="#7bf0a0"/><circle cx="53" cy="14" r="2" fill="#ff6b6b"/>'
BOAT2 += ''.join(f'<path d="M{8 + i * 10} {30 + j * 6}h7" stroke="{WARM}" stroke-width="2.2" opacity="{f1(.5 - j * .14)}"/>' for i in range(5) for j in range(3))
BOAT2 = g(f'<g transform="translate(1100 780)">{BOAT2}</g>', 'wobS')
BOAT2_BOX = (1094, 774, 68, 54)

# Đèn chóp Landmark 81 và Bitexco nhấp nháy
L81_GLOW = '<ellipse cx="1252" cy="60" rx="34" ry="54" fill="url(#glowB)"/><circle cx="1252" cy="14" r="3.4" fill="#ff5a5a"/>'
L81_BOX = (1212, 0, 80, 120)
BX_GLOW = '<ellipse cx="676" cy="340" rx="48" ry="16" fill="url(#glowY)"/><circle cx="640" cy="212" r="3.4" fill="#ff5a5a"/>'
BX_BOX = (620, 196, 112, 168)

# ================= TIỀN CẢNH (lớp tĩnh) =================
front = ''
BANK = 'M-20 832C200 818 420 812 640 816C900 820 1200 812 1620 824V920H-20Z'
front += g(shape(BANK, '#1b3333', '#3e6a64', 'hG'))
front += g(shape('M-20 846C300 834 700 832 1000 836C1250 838 1450 834 1620 840V858C1300 852 900 852 600 852C300 854 100 858 -20 862Z', '#2b3550', '#58668f', None, 2.5), 'wobS')
# Lan can
rail = 'M-20 826C200 812 420 806 640 810C900 814 1200 806 1620 818'
front += g(f'<path d="{rail}" stroke="#8b96c8" stroke-width="3" fill="none"/>'
           + ''.join(f'<path d="M{x} {f1(818 - 6 * math.sin(x / 260))}v14" stroke="#8b96c8" stroke-width="2.4"/>' for x in range(0, 1620, 40)), 'wobS')
# Bụi cây
bushes = []
x = -20
while x < W + 20:
    if not (380 < x < 1180) or rnd.random() < .25:
        r = rnd.uniform(16, 28)
        bushes += [(x, 864 - r * .3, r * 1.3, r), (x + r, 870, r, r * .8)]
    x += rnd.uniform(40, 70)
front += g(blob(bushes, '#1f4a40', '#10281f', 'hG', 6))
# Đèn đường: cột, chụp đèn, quầng sáng, vũng sáng trên đất
LAMPS = [140, 560, 1040, 1460]
lamps = ''
for x in LAMPS:
    lamps += f'<circle cx="{x}" cy="704" r="78" fill="url(#glowY)"/><ellipse cx="{x}" cy="872" rx="90" ry="16" fill="url(#glowY)" opacity=".7"/>'
lamps_g = ''
for x in LAMPS:
    lamps_g += f'<path d="M{x} 870V712M{x} 716C{x} 700 {x + 6} 696 {x + 14} 696" stroke="#20243f" stroke-width="5" fill="none"/>'
    lamps_g += shape(f'M{x - 12} 700H{x + 12}L{x + 8} 692H{x - 8}Z', '#2a2e52', '#6a72a8', None, 2)
    lamps_g += f'<ellipse cx="{x}" cy="704" rx="9" ry="5" fill="#fff1c4"/>'
front += lamps + g(lamps_g, 'wobS')


# Dừa (hình chuyển động: lắc nhẹ quanh gốc)
def palm(bx, by, h, lean, seed, scale=1):
    r2 = random.Random(seed)
    tx, ty = bx + lean, by - h
    trunk = f'M{bx - 9 * scale} {by}C{bx - 6} {by - h * .4} {tx - 10} {ty + h * .3} {tx - 4} {ty}L{tx + 4} {ty}C{tx + 4} {ty + h * .3} {bx + 4} {by - h * .4} {bx + 9 * scale} {by}Z'
    s = shape(trunk, '#3b2e2a', '#20171a', 'hB', 3)
    s += ''.join(f'<path d="M{f1(bx + lean * (1 - (by - y) / h) ** .5 - 6)} {y}h12" stroke="#5a4636" stroke-width="2" opacity=".6"/>'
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
    s += shape(leaves, '#163a31', '#0b1f1a', 'hD', 3)
    s += f'<circle cx="{tx}" cy="{ty + 6}" r="7" fill="#3b2e2a" stroke="#20171a" stroke-width="2"/>'
    xs = [bx - 30, tx - h * .6, tx + h * .6, bx + 30]; ys = [ty - h * .35, by + 4]
    box = (min(xs), ys[0], max(xs) - min(xs), ys[1] - ys[0])
    return g(s), box, (bx, by)


PALMS = [('palm-l', *palm(70, 880, 340, 40, 3)), ('palm-l2', *palm(250, 872, 230, -22, 5, .85)),
         ('palm-r', *palm(1540, 884, 360, -46, 9)), ('palm-r2', *palm(1370, 872, 220, 18, 12, .85))]

# ================= GHÉP =================
ART = {
    'sky': doc(sky, (0, 0, W, H)),
    'city': doc(city, (0, 0, W, H)),
    'front': doc(front, (0, 0, W, H)),
}
sprites = []  # (tên, lớp, box, body)
for name, tx, ty, s in clouds: sprites.append((name, 'sky', cloud_box(tx, ty, s), cloud_svg(tx, ty, s)))
sprites.append(('stars1', 'sky', (0, 0, W, 400), twinkle(10, 1)))
sprites.append(('stars2', 'sky', (0, 0, W, 400), twinkle(9, 2)))
sprites.append(('plane', 'sky', (960, 120, 46, 28), f'<g transform="translate(960 120)">{PLANE}</g>'))
sprites.append(('bxglow', 'city', BX_BOX, BX_GLOW))
sprites.append(('l81glow', 'city', L81_BOX, L81_GLOW))
for name, box, c in GLINTS: sprites.append((name, 'city', box, glint(len(name) * 7 + int(name[-1]), box, c)))
sprites.append(('boat', 'city', BOAT_BOX, BOAT))
sprites.append(('boat2', 'city', BOAT2_BOX, BOAT2))
for name, body, box, base in PALMS: sprites.append((name, 'front', box, body))
for name, layer, box, body in sprites: ART[name] = doc(body, box)

# ---------- CSS ----------
pct = lambda v, t: f'{v / t * 100:.3f}%'
pos = lambda b: f'left:{pct(b[0], W)};top:{pct(b[1], H)};width:{pct(b[2], W)};height:{pct(b[3], H)}'
css = ['''  /* BG:START — Nền: trung tâm TP.HCM về đêm, nét bút chì màu như The Actionary. Sinh bằng build_night.py, đừng sửa tay.
     Tranh 1600×900 chia 3 lớp (trời, thành phố, tiền cảnh) và các hình chuyển động; mỗi lớp có .stage phủ kín màn hình kiểu cover,
     neo đáy giữa. SVG nằm trong script "Nền" ở đầu <body>, gắn bằng URL blob: (CSP chỉ cho ảnh blob:). */
  .bg{position:fixed;inset:0;z-index:-1;pointer-events:none;overflow:hidden;
    background:linear-gradient(180deg,#161a42 0,#25285f 30%,#46397c 52%,#8d5390 66%,#d9808a 71%,#2a2a5e 71.5%,#121634 100%)}
  .fl{position:absolute;inset:-48px;container-type:size;animation:fl-drift 34s ease-in-out infinite}
  .fl-sky{--d:.08} .fl-city{--d:.3} .fl-front{--d:1}
  .stage{position:absolute;left:50%;bottom:0;width:max(100cqw,177.7778cqh);aspect-ratio:16/9;transform:translateX(-50%);background:center/100% 100% no-repeat}
  .sp,.path{position:absolute;will-change:transform}
  .sp{background:center/100% 100% no-repeat}
  .path>.sp{inset:0}''']
for name, layer, box, _ in sprites:
    sel = f'.p-{name}' if name in ('plane', 'boat', 'boat2') else f'.s-{name}'
    css.append(f'  {sel}{{{pos(box)}}}')


def cross(name, box, dur, rev=False):
    frm, to = -(box[0] + box[2]) / box[2] * 100, (W - box[0]) / box[2] * 100
    if rev: frm, to = to, frm
    delay = dur * abs(frm) / abs(to - frm) if not rev else dur * (to + 0) / (to - frm) * 0 + dur * .4
    return f'  .{name}{{--from:{frm:.1f}%;--to:{to:.1f}%;animation:cross {dur}s linear -{delay:.1f}s infinite}}'


css.append('''  @keyframes fl-drift{0%,100%{transform:translate(0,0)}25%{transform:translate(calc(var(--d)*9px),calc(var(--d)*-4px))}50%{transform:translate(calc(var(--d)*-3px),calc(var(--d)*5px))}75%{transform:translate(calc(var(--d)*-8px),calc(var(--d)*-2px))}}
  @supports (animation-timeline:scroll()){
    .fl{animation:fl-drift 34s ease-in-out infinite,fl-par linear both;animation-timeline:auto,scroll(root block)}
    @keyframes fl-par{from{translate:0 0}to{translate:0 calc(var(--d)*-32px)}}
  }
  @keyframes cross{from{transform:translateX(var(--from))}to{transform:translateX(var(--to))}}''')
for i, (name, tx, ty, s) in enumerate(clouds):
    css.append(cross(f's-{name}', cloud_box(tx, ty, s), 170 + i * 30))
css.append(cross('p-plane', (960, 120, 46, 28), 70))
css.append(cross('p-boat', BOAT_BOX, 150))
css.append(cross('p-boat2', BOAT2_BOX, 110, rev=True))
css.append('''  .s-boat,.s-boat2{animation:bob 3.2s ease-in-out infinite alternate}
  @keyframes bob{from{transform:translateY(0)}to{transform:translateY(4%)}}
  .s-plane{animation:blink 1.4s steps(2) infinite}
  @keyframes blink{50%{opacity:.55}}
  .s-stars1{animation:twinkle 3.6s ease-in-out infinite alternate}
  .s-stars2{animation:twinkle 4.4s ease-in-out -2s infinite alternate}
  @keyframes twinkle{from{opacity:.1}to{opacity:1}}
  .s-l81glow{animation:pulse 2.8s ease-in-out infinite alternate}
  .s-bxglow{animation:pulse 3.4s ease-in-out -1.2s infinite alternate}
  @keyframes pulse{from{opacity:.35}to{opacity:1}}
  .s-glint1{animation:glint 4.2s ease-in-out infinite alternate}
  .s-glint2{animation:glint 5.1s ease-in-out -2.4s infinite alternate}
  .s-glint3{animation:glint 4.7s ease-in-out -1.1s infinite alternate}
  @keyframes glint{from{opacity:.1;transform:translateX(-8px)}to{opacity:.9;transform:translateX(8px)}}''')
for i, (name, _, box, base) in enumerate(PALMS):
    ox, oy = (base[0] - box[0]) / box[2] * 100, (base[1] - box[1]) / box[3] * 100
    css.append(f'  .s-{name}{{transform-origin:{ox:.2f}% {oy:.2f}%;animation:sway {7 + i * 1.3:.1f}s ease-in-out -{i * 2}s infinite alternate}}')
css.append('''  @keyframes sway{from{transform:rotate(-1deg)}to{transform:rotate(1deg)}}
  @media (prefers-reduced-motion:reduce){.bg,.bg *{animation:none!important}}
  /* BG:END */''')
CSS = '\n'.join(css) + '\n'

# ---------- HTML ----------
layers = {'sky': [], 'city': [], 'front': []}
for name, layer, box, _ in sprites:
    if name in ('plane', 'boat', 'boat2'):
        layers[layer].append(f'<i class="path p-{name}"><i class="sp s-{name}" data-art="{name}"></i></i>')
    else:
        layers[layer].append(f'<i class="sp s-{name}" data-art="{name}"></i>')
HTMLB = ('<!-- BG:START — nền đêm TP.HCM, sinh bằng build_night.py -->\n<div class="bg" id="bg" aria-hidden="true">\n'
         + ''.join(f'  <div class="fl fl-{l}"><div class="stage" data-art="{l}">{"".join(v)}</div></div>\n' for l, v in layers.items())
         + '</div>\n<script>\n/* ===== Nền: trung tâm TP.HCM về đêm (tách khỏi script chính, lỗi ở đây không ảnh hưởng sổ) ===== */\n'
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
# Tranh liền để xem nhanh
whole = ''.join(ART[k][1] for k in ('sky',)) + ''.join(b for n, l, bx, b in sprites if l == 'sky') + ART['city'][1] + ''.join(b for n, l, bx, b in sprites if l == 'city' and not n.startswith('glint')) + ART['front'][1] + ''.join(b for n, l, bx, b in sprites if l == 'front')
open(os.path.join(ROOT, 'design', 'night-preview.svg'), 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs>{DEFS}</defs>{whole}</svg>')
print('art bytes', len(json.dumps(ART, ensure_ascii=False)), 'css', len(CSS))
