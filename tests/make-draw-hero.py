#!/usr/bin/env python3
"""
CIRCUIT PICK · 🎟️ 추억의 뽑기 상단 배너 아트 생성 (v20)
------------------------------------------------------------
#viewDraw 상단(타이틀·컨셉 칩·번호 입력·요약)을 감싸는 배너의 배경 그림 3종을
index.html 안의 DRAW-HERO-ART START/END 사이에 넣습니다.

  ⭐ 기본     : 레트로 문방구 간판 — 노랑·하늘 그라데이션 + 별·가랜드·색종이
  🎄 크리스마스: 눈 덮인 언덕·전나무·선물·산타 썰매 + 내리는 눈
  🎃 할로윈   : 밤하늘·보름달·성 실루엣·잭오랜턴·박쥐

가운데 유리판(타이틀·버튼)은 폭 760px까지만 차지하므로,
  · PC/TV 1280×720 → 판 좌우(x 0~250 · 950~1200, y 85~215)에 큰 그림
  · 폰 390×844     → 판 위아래 띠(y 0~55 · 250~300)에 지면·하늘 그림
이 보이도록 배치했습니다.

  python3 tests/make-draw-hero.py          # index.html 갱신
  python3 tests/make-draw-hero.py --print  # 화면에만 출력
"""
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index.html")
VB_W, VB_H = 1200, 300
START = "<!-- DRAW-HERO-ART:START (tests/make-draw-hero.py 로 생성) -->"
END = "<!-- DRAW-HERO-ART:END -->"


def f(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def star_path(cx, cy, r_out, r_in=None, rot=-90, points=5):
    r_in = r_out * 0.42 if r_in is None else r_in
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180.0 / points)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return "M" + " L".join("%s %s" % (f(x), f(y)) for x, y in pts) + " Z"


def sparkle_path(cx, cy, r, k=0.26):
    q = r * k
    return ("M%s %s C%s %s %s %s %s %s C%s %s %s %s %s %s C%s %s %s %s %s %s C%s %s %s %s %s %s Z" % (
        f(cx), f(cy - r), f(cx + q), f(cy - q), f(cx + q), f(cy - q), f(cx + r), f(cy),
        f(cx + q), f(cy + q), f(cx + q), f(cy + q), f(cx), f(cy + r),
        f(cx - q), f(cy + q), f(cx - q), f(cy + q), f(cx - r), f(cy),
        f(cx - q), f(cy - q), f(cx - q), f(cy - q), f(cx), f(cy - r)))


def quad_pt(p0, p1, p2, t):
    x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
    y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
    return x, y


def crown(cx, cy, r, n=16, out=11):
    parts = ['<circle cx="%s" cy="%s" r="%s"/>' % (f(cx), f(cy), f(r))]
    for i in range(n):
        a = 2 * math.pi * i / n
        parts.append('<circle cx="%s" cy="%s" r="%s"/>' % (
            f(cx + (r - 2) * math.cos(a)), f(cy + (r - 2) * math.sin(a)), f(out)))
    return "".join(parts)


def poly(pts, fill, **attrs):
    a = "".join(' %s="%s"' % (k, v) for k, v in attrs.items())
    return '<path d="M%s Z" fill="%s"%s/>' % (
        " L".join("%s %s" % (f(x), f(y)) for x, y in pts), fill, a)


# ---------------------------------------------------------------- ⭐ 기본
def scene_classic(rnd):
    o = []
    # 간판 빛살
    rays = []
    apex = (600, 360)
    for i in range(22):
        a0 = math.radians(182 + i * 7.4)
        a1 = math.radians(182 + i * 7.4 + 3.2)
        R = 820
        rays.append("M%s %s L%s %s L%s %s Z" % (
            f(apex[0]), f(apex[1]),
            f(apex[0] + R * math.cos(a0)), f(apex[1] + R * math.sin(a0)),
            f(apex[0] + R * math.cos(a1)), f(apex[1] + R * math.sin(a1))))
    o.append('<g fill="#ffffff" opacity=".17">%s</g>' % "".join('<path d="%s"/>' % d for d in rays))

    # 가랜드(삼각 깃발) — 배너 안쪽으로 내려서 좌우 끝까지 보이게
    p0, p1, p2 = (-40, 62), (600, 150), (1240, 70)
    o.append('<path d="M%s %s Q%s %s %s %s" fill="none" stroke="#8a4b0a" stroke-opacity=".4" stroke-width="2.4"/>'
             % (f(p0[0]), f(p0[1]), f(p1[0]), f(p1[1]), f(p2[0]), f(p2[1])))
    cols = ["#2f69ea", "#ffffff", "#ef4444", "#ffd93b", "#10b981"]
    flags = []
    for i in range(19):
        t = 0.02 + i * 0.0534
        x, y = quad_pt(p0, p1, p2, t)
        x2, y2 = quad_pt(p0, p1, p2, t + 0.004)
        tilt = math.degrees(math.atan2(y2 - y, x2 - x))
        flags.append('<g transform="translate(%s %s) rotate(%s)">'
                     '<path d="M-15 0 L15 0 L0 32 Z" fill="%s" opacity=".95"/></g>'
                     % (f(x), f(y), f(tilt), cols[i % len(cols)]))
    o.append('<g>%s</g>' % "".join(flags))

    # 양쪽 스캘럽 별 배지
    for cx, cy, rot in ((92, 158, -8), (1108, 152, 9)):
        o.append('<g transform="rotate(%s %s %s)">' % (rot, f(cx), f(cy)))
        o.append('<g fill="#2f69ea" opacity=".95">%s</g>' % crown(cx, cy, 66, 16, 12))
        o.append('<circle cx="%s" cy="%s" r="58" fill="#1e4bd8"/>' % (f(cx), f(cy)))
        o.append('<circle cx="%s" cy="%s" r="58" fill="none" stroke="#ffd93b" stroke-width="4" stroke-opacity=".9"/>'
                 % (f(cx), f(cy)))
        o.append('<path d="%s" fill="#ffffff"/>' % star_path(cx, cy - 2, 38, 17))
        o.append('<path d="%s" fill="#ffd93b" opacity=".9"/>' % star_path(cx + 34, cy - 40, 11, 5))
        o.append("</g>")

    # 별
    stars = []
    spots = [(150, 96, 13), (168, 214, 10), (240, 132, 8), (36, 226, 9), (256, 74, 7),
             (1050, 96, 13), (1036, 214, 10), (962, 132, 8), (1164, 226, 9), (944, 74, 7),
             (430, 30, 9), (770, 34, 8), (330, 268, 8), (868, 270, 9), (600, 286, 7)]
    for x, y, r in spots:
        c = "#1e4bd8" if (x + y) % 3 else "#ffffff"
        stars.append('<path d="%s" fill="%s" opacity=".9"/>' % (star_path(x, y, r, r * 0.42), c))
    o.append('<g>%s</g>' % "".join(stars))

    tw = []
    for x, y, r in [(120, 52, 13), (206, 176, 9), (58, 132, 8), (1080, 200, 10), (1146, 118, 12), (984, 52, 8),
                    (300, 26, 10), (900, 30, 9), (700, 16, 8), (500, 280, 8)]:
        tw.append('<path class="dh-tw" style="--dl:%.1fs" d="%s" fill="#ffffff"/>'
                  % (rnd.uniform(0, 2.4), sparkle_path(x, y, r)))
    o.append('<g opacity=".92">%s</g>' % "".join(tw))

    conf = []
    pcols = ["#ef4444", "#2f69ea", "#ffffff", "#10b981", "#ff9f1c", "#e11d2e"]
    for _ in range(38):
        r = rnd.random()
        x = rnd.uniform(-10, 280) if r < 0.42 else (rnd.uniform(920, 1210) if r < 0.84 else rnd.uniform(300, 900))
        y = rnd.uniform(86, 230)
        c = rnd.choice(pcols)
        rot = rnd.uniform(0, 180)
        if rnd.random() < 0.55:
            conf.append('<rect x="%s" y="%s" width="%s" height="%s" rx="1.6" fill="%s" opacity=".9" '
                        'transform="rotate(%s %s %s)"/>'
                        % (f(x), f(y), f(rnd.uniform(5, 9)), f(rnd.uniform(9, 15)), c, f(rot), f(x), f(y)))
        elif rnd.random() < 0.75:
            conf.append('<circle cx="%s" cy="%s" r="%s" fill="%s" opacity=".9"/>'
                        % (f(x), f(y), f(rnd.uniform(3, 5.4)), c))
        else:
            conf.append('<path d="%s" fill="%s" opacity=".85"/>' % (star_path(x, y, rnd.uniform(6, 9), 2.6), c))
    o.append('<g class="dh-drift">%s</g>' % "".join(conf))
    return "".join(o)


# ---------------------------------------------------------------- 🎄 크리스마스
def pine(x, base, h, w, fill="#0c3a28", dark="#08281c", snow=True, orbs=0):
    o = ['<g>']
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#3b2416"/>'
             % (f(x - w * 0.09), f(base - h * 0.16), f(w * 0.18), f(h * 0.18)))
    tiers = 3
    for i in range(tiers):
        t = i / tiers
        top = base - h * (1 - t * 0.62)
        bot = base - h * 0.12 - (tiers - 1 - i) * h * 0.20 * 0.62
        hw = w * (0.36 + 0.32 * i)
        o.append('<path d="M%s %s L%s %s L%s %s Z" fill="%s"/>'
                 % (f(x), f(top), f(x - hw), f(bot), f(x + hw), f(bot), fill if i % 2 == 0 else dark))
        if snow:
            o.append('<path d="M%s %s L%s %s L%s %s Z" fill="#ffffff" opacity=".92"/>'
                     % (f(x), f(top),
                        f(x - hw * 0.34), f(bot - hw * 0.52),
                        f(x + hw * 0.34), f(bot - hw * 0.52)))
            o.append('<path d="M%s %s L%s %s L%s %s Z" fill="#ffffff" opacity=".55"/>'
                     % (f(x), f(top + (bot - top) * 0.42),
                        f(x - hw * 0.22), f(bot - hw * 0.10),
                        f(x + hw * 0.22), f(bot - hw * 0.10)))
    if orbs:
        for i in range(orbs):
            oy = base - h * (0.30 + 0.18 * i)
            ox = x + (w * 0.24 if i % 2 == 0 else -w * 0.28)
            o.append('<circle cx="%s" cy="%s" r="4.4" fill="#ffd45e"/>' % (f(ox), f(oy)))
            o.append('<circle cx="%s" cy="%s" r="4.4" fill="none" stroke="#fff3c4" stroke-width="1" opacity=".75"/>'
                     % (f(ox), f(oy)))
    o.append('<path d="%s" fill="#ffe066"/>' % star_path(x, base - h + 3, 8.5, 3.6))
    o.append("</g>")
    return "".join(o)


def gift(x, base, w, h, box, ribbon, tilt=0):
    cx = x + w / 2
    o = ['<g transform="rotate(%s %s %s)">' % (tilt, f(cx), f(base))]
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="2.6" fill="%s"/>' % (f(x), f(base - h), f(w), f(h), box))
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#000" opacity=".15"/>'
             % (f(x + w * 0.58), f(base - h), f(w * 0.42), f(h)))
    # 리본(세로·가로) + 뚜껑
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>'
             % (f(cx - w * 0.075), f(base - h), f(w * 0.15), f(h), ribbon))
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="2" fill="%s"/>'
             % (f(x - w * 0.05), f(base - h - h * 0.12), f(w * 1.10), f(h * 0.24), ribbon))
    # 나비 리본 (타원 두 개)
    o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" transform="rotate(-24 %s %s)"/>'
             % (f(cx - w * 0.16), f(base - h - h * 0.16), f(w * 0.20), f(h * 0.13), ribbon,
                f(cx - w * 0.16), f(base - h - h * 0.16)))
    o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" transform="rotate(24 %s %s)"/>'
             % (f(cx + w * 0.16), f(base - h - h * 0.16), f(w * 0.20), f(h * 0.13), ribbon,
                f(cx + w * 0.16), f(base - h - h * 0.16)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(cx), f(base - h - h * 0.14), f(w * 0.07), ribbon))
    o.append("</g>")
    return "".join(o)


def reindeer(x, y, s, body="#a9702f", antler="#f0d08a"):
    """옆모습 순록 실루엣 (오른쪽을 봄)"""
    o = ['<g transform="translate(%s %s) scale(%s)">' % (f(x), f(y), s)]
    o.append('<g fill="%s">' % body)
    o.append('<ellipse cx="0" cy="0" rx="18" ry="8.5"/>')                                        # 몸통
    o.append('<path d="M13 -4 C 19 -8, 22 -15, 24 -21 C 25 -26, 32 -26, 32 -20 C 32 -12, 27 -5, 21 1 Z"/>')  # 목
    o.append('<ellipse cx="33" cy="-22" rx="7.5" ry="5.6"/>')                                    # 머리
    o.append('<ellipse cx="40" cy="-21" rx="4.4" ry="3.4"/>')                                    # 주둥이
    o.append('<path d="M30 -27 l -1 -7 l 6 4 Z"/>')                                              # 귀
    o.append('<path d="M-18 -3 l -7 -3 l 6 5 Z"/>')                                              # 꼬리
    # 다리 네 개
    o.append('<path d="M-12 6 l -2 17 h 4 l 3 -17 Z"/>')
    o.append('<path d="M-4 7 l 1 16 h 4 l 0 -16 Z"/>')
    o.append('<path d="M7 7 l 1 16 h 4 l 0 -16 Z"/>')
    o.append('<path d="M13 6 l 4 17 h 4 l -3 -17 Z"/>')
    o.append("</g>")
    # 뿔
    o.append('<g stroke="%s" stroke-width="1.8" fill="none" stroke-linecap="round">'
             '<path d="M33 -28 C 31 -35, 27 -39, 22 -41"/>'
             '<path d="M28 -34 l -6 -2"/><path d="M24 -39 l 3 -5"/>'
             '<path d="M35 -29 C 38 -36, 42 -39, 47 -40"/>'
             '<path d="M41 -35 l 6 -1"/><path d="M45 -38 l -2 -5"/></g>' % antler)
    o.append('<circle cx="35.5" cy="-23" r="1.3" fill="#ffd45e"/>')                              # 눈
    o.append("</g>")
    return "".join(o)


def santa_sleigh(x, y, s, red="#c81b31", gold="#f6d069", skin="#f7d3b3", white="#fffdf6", green="#0b6b3a"):
    """썰매 + 산타 (0,0 = 썰매 밑면 가운데, 오른쪽을 봄)"""
    o = ['<g transform="translate(%s %s) scale(%s)">' % (f(x), f(y), s)]
    # 러너(썰매 날) — 금색
    o.append('<path d="M-44 8 C -54 8, -58 2, -52 -6" fill="none" stroke="%s" stroke-width="3.2" '
             'stroke-linecap="round"/>' % gold)
    o.append('<path d="M-46 8 H 28 C 40 8, 48 2, 46 -8" fill="none" stroke="%s" stroke-width="3.4" '
             'stroke-linecap="round"/>' % gold)
    # 썰매 몸통
    o.append('<path d="M-40 -3 H 26 C 36 -3, 42 -9, 40 -18 L 29 -18 C 29 -11, 25 -9, 17 -9 H -34 '
             'C -45 -9, -46 -3, -40 -3 Z" fill="%s"/>' % red)
    o.append('<path d="M-38 -6 H 24" stroke="%s" stroke-width="1.6" opacity=".85"/>' % gold)
    # 선물 자루
    o.append('<path d="M-30 -8 C -27 -25, -11 -27, -6 -14 C -10 -4, -21 -2, -30 -8 Z" fill="%s"/>' % green)
    o.append('<path d="M-28 -21 q9 -6 18 -1" fill="none" stroke="%s" stroke-width="1.8"/>' % gold)
    # 산타 몸통
    o.append('<path d="M-3 -9 C -8 -24, 0 -32, 11 -32 C 22 -32, 27 -21, 25 -9 Z" fill="%s"/>' % red)
    o.append('<path d="M2 -10 H 24" stroke="%s" stroke-width="1.6" opacity=".8"/>' % gold)
    # 얼굴·수염
    o.append('<circle cx="13" cy="-38" r="7.4" fill="%s"/>' % skin)
    o.append('<path d="M6 -37 C 8 -29, 20 -29, 21 -38 C 17 -33, 10 -33, 6 -37 Z" fill="%s"/>' % white)
    # 모자
    o.append('<path d="M4 -44 C 9 -56, 27 -55, 28 -43 C 21 -47, 11 -47, 4 -44 Z" fill="%s"/>' % red)
    o.append('<path d="M3 -43 q-5 1 -5 -4 q0 -4 4 -4 q4 0 4 4 Z" fill="%s"/>' % white)
    o.append('<circle cx="30" cy="-44" r="4.6" fill="%s"/>' % white)
    # 눈·고삐
    o.append('<circle cx="17" cy="-39" r="1.2" fill="#3b2416"/>')
    o.append('<path d="M25 -28 C 6 -34, -20 -38, -52 -34" fill="none" stroke="%s" stroke-width="1.7" opacity=".95"/>'
             % gold)
    # 속도선
    o.append('<g stroke="%s" stroke-width="2" stroke-linecap="round" opacity=".6">'
             '<path d="M48 -22 h30"/><path d="M46 -12 h44"/><path d="M50 -32 h18"/></g>' % gold)
    o.append("</g>")
    return "".join(o)


def house(x, base, w, h):
    o = ['<g>']
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#7a2b1b"/>' % (f(x), f(base - h), f(w), f(h)))
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#5e1f13"/>'
             % (f(x + w * 0.56), f(base - h), f(w * 0.44), f(h)))
    o.append('<path d="M%s %s L%s %s L%s %s Z" fill="#3b2416"/>'
             % (f(x - w * 0.10), f(base - h), f(x + w / 2), f(base - h - h * 0.72), f(x + w * 1.10), f(base - h)))
    o.append('<path d="M%s %s L%s %s L%s %s q-16 9 -30 2 q-14 9 -28 0 Z" fill="#ffffff"/>'
             % (f(x - w * 0.12), f(base - h - 1), f(x + w / 2), f(base - h - h * 0.74), f(x + w * 1.12), f(base - h - 1)))
    for i in range(2):
        wx = x + w * (0.14 + i * 0.28)
        o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="2" fill="#ffd45e"/>'
                 % (f(wx), f(base - h * 0.74), f(w * 0.17), f(h * 0.26)))
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#3b2416"/>'
             % (f(x + w * 0.64), f(base - h - h * 0.64), f(w * 0.13), f(h * 0.32)))
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#ffffff" opacity=".92"/>'
             % (f(x + w * 0.62), f(base - h - h * 0.68), f(w * 0.17), f(h * 0.09)))
    o.append("</g>")
    return "".join(o)


def snowman(x, base, r):
    o = ['<g>']
    o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#ffffff"/>' % (f(x), f(base - r * 0.9), f(r), f(r * 0.9)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="#ffffff"/>' % (f(x), f(base - r * 2.2), f(r * 0.68)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="#ffffff"/>' % (f(x), f(base - r * 3.25), f(r * 0.48)))
    o.append('<path d="M%s %s l%s -%s l%s %s Z" fill="#f59e0b"/>'
             % (f(x + r * 0.4), f(base - r * 3.30), f(r * 0.52), f(r * 0.12), f(-r * 0.1), f(r * 0.16)))
    o.append('<path d="M%s %s q%s -%s %s 0 Z" fill="#c81b31"/>'
             % (f(x - r * 0.52), f(base - r * 3.62), f(r * 0.50), f(r * 0.55), f(r * 1.05)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="#1f2937"/>' % (f(x - r * 0.20), f(base - r * 3.32), f(r * 0.085)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="#1f2937"/>' % (f(x + r * 0.14), f(base - r * 3.32), f(r * 0.085)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="#1f2937"/>' % (f(x), f(base - r * 2.20), f(r * 0.08)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="#1f2937"/>' % (f(x), f(base - r * 1.98), f(r * 0.08)))
    o.append('<path d="M%s %s q%s -%s %s -%s" stroke="#c81b31" stroke-width="%s" fill="none"/>'
             % (f(x - r * 0.66), f(base - r * 2.34), f(r * 0.1), f(r * 0.5), f(r * 0.66), f(r * 0.28), f(max(1.4, r * 0.12))))
    o.append("</g>")
    return "".join(o)


def scene_christmas(rnd):
    o = []
    # 가운데 위 큰 별 (폰 위쪽 띠에서도 보입니다)
    o.append('<g>'
             '<circle cx="600" cy="34" r="60" fill="#ffe9a8" opacity=".13"/>'
             '<circle cx="600" cy="34" r="34" fill="#ffe9a8" opacity=".18"/>'
             '<path class="dh-glint" d="%s" fill="#ffe066"/></g>' % star_path(600, 34, 26, 11))

    dots = []
    for _ in range(28):
        x, y = rnd.uniform(0, 1200), rnd.uniform(6, 140)
        if 260 < x < 940 and y > 40:
            continue
        dots.append('<circle cx="%s" cy="%s" r="%s" fill="#ffffff" opacity="%s"/>'
                    % (f(x), f(y), f(rnd.uniform(0.9, 2.0)), f(rnd.uniform(0.3, 0.75))))
    o.append('<g>%s</g>' % "".join(dots))

    # 눈 덮인 언덕 두 겹
    o.append('<path d="M0 214 C 130 188, 300 232, 470 210 C 640 188, 800 230, 960 204 C 1090 186, 1150 196, 1200 190 L1200 300 L0 300 Z" fill="#cfe4f7"/>')
    o.append('<path d="M0 244 C 170 224, 330 262, 510 242 C 690 222, 860 258, 1030 238 C 1120 228, 1160 232, 1200 228 L1200 300 L0 300 Z" fill="#ffffff"/>')
    o.append('<path d="M0 244 C 170 224, 330 262, 510 242 C 690 222, 860 258, 1030 238 C 1120 228, 1160 232, 1200 228" '
             'fill="none" stroke="#e2eefc" stroke-width="2"/>')

    # 지평선 너머 작은 나무 (가운데 — 폰 아래 띠)
    o.append(pine(430, 262, 46, 30))
    o.append(pine(520, 266, 34, 22))
    o.append(pine(700, 264, 40, 26))

    # 좌·우 전나무 숲
    o.append(pine(38, 210, 96, 62))
    o.append(pine(104, 216, 66, 46))
    o.append(pine(168, 206, 116, 74, orbs=3))
    o.append(pine(232, 214, 78, 52))
    o.append(pine(958, 212, 88, 58))
    o.append(pine(1020, 206, 120, 76, orbs=3))
    o.append(pine(1088, 214, 72, 48))
    o.append(pine(1148, 210, 96, 62))

    # 집 · 눈사람 · 선물 더미
    o.append(house(1036, 204, 116, 62))
    o.append(snowman(596, 282, 15))
    o.append(gift(930, 214, 34, 26, "#c81b31", "#f6d069", -6))
    o.append(gift(968, 218, 26, 20, "#0b6b3a", "#ffffff", 5))
    o.append(gift(180, 222, 30, 24, "#0b6b3a", "#f6d069", 4))
    o.append(gift(214, 226, 24, 18, "#c81b31", "#ffffff", -5))
    o.append(gift(700, 284, 24, 18, "#c81b31", "#f6d069", 3))

    # 산타 썰매 + 순록 (왼쪽 위 하늘, 왼쪽으로 날아가는 모습)
    o.append('<ellipse cx="132" cy="104" rx="160" ry="46" fill="#ffe9a8" opacity=".12"/>')
    o.append('<g stroke="#ffe9a8" stroke-width="1.6" stroke-linecap="round" opacity=".55">'
             '<path d="M212 106 h34"/><path d="M218 118 h48"/><path d="M210 130 h26"/></g>')
    o.append(santa_sleigh(178, 112, 1.0))
    o.append(reindeer(74, 96, 0.62))
    o.append(reindeer(126, 90, 0.56))

    # 내리는 눈
    flakes = []
    for _ in range(58):
        x, y = rnd.uniform(-20, 1220), rnd.uniform(-40, 300)
        r = rnd.uniform(1.4, 4.0)
        op = rnd.uniform(0.5, 0.95)
        dur = rnd.uniform(7, 15)
        dl = rnd.uniform(-15, 0)
        sw = rnd.uniform(-10, 10)
        if r > 3.1:
            flakes.append('<path class="dh-snow" style="--t:%ss;--dl:%ss;--sw:%spx" d="%s" fill="#ffffff" opacity="%s"/>'
                          % (f(dur), f(dl), f(sw), sparkle_path(x, y, r * 1.5), f(op)))
        else:
            flakes.append('<circle class="dh-snow" style="--t:%ss;--dl:%ss;--sw:%spx" cx="%s" cy="%s" r="%s" fill="#ffffff" opacity="%s"/>'
                          % (f(dur), f(dl), f(sw), f(x), f(y), f(r), f(op)))
    o.append('<g>%s</g>' % "".join(flakes))
    return "".join(o)


# ---------------------------------------------------------------- 🎃 할로윈
def bat(x, y, s, color="#1b0c2e", rot=0, delay=0.0):
    pts = [(0, 0), (-6, -7), (-15, -9), (-13, -3), (-18, 1), (-12, 1), (-10, 6), (-5, 3), (0, 4),
           (5, 3), (10, 6), (12, 1), (18, 1), (13, -3), (15, -9), (6, -7)]
    return ('<g class="dh-bat" style="--dl:%.1fs" transform="translate(%s %s) rotate(%s) scale(%s)">'
            '<path d="M%s Z" fill="%s"/>'
            '<path d="M-3 -6 l-1 -5 l4 3 Z M3 -6 l1 -5 l-4 3 Z" fill="%s"/></g>'
            % (delay, f(x), f(y), rot, s,
               " L".join("%s %s" % (f(px), f(py)) for px, py in pts), color, color))


def pumpkin(cx, base, r, glow=True):
    cy = base - r * 0.92
    o = []
    if glow:
        o.append('<ellipse class="dh-flick" cx="%s" cy="%s" rx="%s" ry="%s" fill="#ff9f1c" opacity=".16"/>'
                 % (f(cx), f(cy), f(r * 2.1), f(r * 1.6)))
    o.append('<path d="M%s %s q%s -%s %s -%s" stroke="#4a5b1e" stroke-width="%s" fill="none" stroke-linecap="round"/>'
             % (f(cx), f(cy - r * 0.82), f(r * 0.06), f(r * 0.30), f(r * 0.34), f(r * 0.36), f(max(1.6, r * 0.14))))
    o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#f97316"/>' % (f(cx), f(cy), f(r), f(r * 0.88)))
    o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#ea6a0a"/>' % (f(cx - r * 0.52), f(cy), f(r * 0.44), f(r * 0.80)))
    o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#ea6a0a"/>' % (f(cx + r * 0.52), f(cy), f(r * 0.44), f(r * 0.80)))
    o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#fb923c" opacity=".55"/>' % (f(cx - r * 0.16), f(cy - r * 0.22), f(r * 0.30), f(r * 0.42)))
    o.append('<g fill="#ffe066">'
             '<path d="M%s %s l%s %s l%s %s Z"/>'
             '<path d="M%s %s l%s %s l%s %s Z"/>'
             '<path d="M%s %s l%s %s l%s -%s l%s %s l%s -%s l%s %s Z"/></g>'
             % (f(cx - r * 0.56), f(cy - r * 0.30), f(r * 0.26), f(-r * 0.34), f(r * 0.02), f(r * 0.34),
                f(cx + r * 0.28), f(cy - r * 0.30), f(r * 0.26), f(-r * 0.34), f(r * 0.02), f(r * 0.34),
                f(cx - r * 0.52), f(cy + r * 0.16), f(r * 0.18), f(r * 0.30), f(r * 0.16), f(r * 0.16),
                f(r * 0.16), f(r * 0.30), f(r * 0.16), f(r * 0.16), f(r * 0.16), f(r * 0.30)))
    return "".join(o)


def castle(x0, base, w, h, wall="#24103b", rim="#a97ce0"):
    o = ['<g fill="%s">' % wall]
    wall_top = base - h * 0.44
    n = 8
    step = w / n
    pts = [(x0, base), (x0, wall_top)]
    x = x0
    for _ in range(n):
        pts.append((x, wall_top - 13))
        pts.append((x + step * 0.58, wall_top - 13))
        pts.append((x + step * 0.58, wall_top))
        x += step
        pts.append((x, wall_top))
    pts.append((x0 + w, base))
    o.append(poly(pts, wall))
    towers = [(x0 + w * 0.17, 0.74, 0.15), (x0 + w * 0.50, 1.0, 0.19), (x0 + w * 0.83, 0.66, 0.14)]
    for tx, th, tw in towers:
        top = base - h * th
        half = w * tw / 2
        o.append('<path d="M%s %s h%s v-%s h-%s Z"/>' % (
            f(tx - half), f(base), f(half * 2), f(h * th * 0.74), f(half * 2)))
        o.append('<path d="M%s %s L%s %s L%s %s Z"/>' % (
            f(tx - half - 5), f(top), f(tx), f(top - h * 0.28), f(tx + half + 5), f(top)))
        o.append('<path d="M%s %s v-%s l%s %s l-%s %s Z"/>' % (
            f(tx), f(top - h * 0.28), f(h * 0.10), f(w * 0.030), f(h * 0.035), f(w * 0.030), f(h * 0.035)))
    o.append("</g>")
    # 달빛이 스치는 성곽 테두리
    o.append('<g fill="none" stroke="%s" stroke-width="2" opacity=".55">' % rim)
    o.append('<path d="M%s %s v-%s"/>' % (f(x0), f(base), f(h * 0.40)))
    o.append('<path d="M%s %s v-%s"/>' % (f(x0 + w), f(base), f(h * 0.40)))
    for tx, th, tw in towers:
        top = base - h * th
        half = w * tw / 2
        o.append('<path d="M%s %s v-%s"/>' % (f(tx - half), f(base), f(h * th * 0.74)))
        o.append('<path d="M%s %s v-%s"/>' % (f(tx + half), f(base), f(h * th * 0.74)))
        o.append('<path d="M%s %s L%s %s L%s %s"/>' % (
            f(tx - half - 4), f(top), f(tx), f(top - h * 0.20), f(tx + half + 4), f(top)))
    o.append("</g>")
    wins = []
    for tx, th, tw in towers:
        for i in range(2):
            wins.append('<rect x="%s" y="%s" width="%s" height="%s" rx="1.6" fill="#ffb03a" opacity="%s"/>'
                        % (f(tx - w * 0.018), f(base - h * th * (0.46 - i * 0.20)),
                           f(w * 0.036), f(h * 0.09), "0.95" if i == 0 else "0.7"))
    o.append('<g class="dh-flick">%s</g>' % "".join(wins))
    return "".join(o)


def dead_tree(x, base, h, s=1.0, color="#150827"):
    o = ['<g fill="none" stroke="%s" stroke-linecap="round">' % color]
    o.append('<path d="M%s %s C %s %s, %s %s, %s %s" stroke-width="%s"/>'
             % (f(x), f(base), f(x - 4 * s), f(base - h * 0.38), f(x + 7 * s), f(base - h * 0.66),
                f(x + 2 * s), f(base - h), f(5.2 * s)))
    o.append('<path d="M%s %s C %s %s, %s %s, %s %s" stroke-width="%s"/>'
             % (f(x + 1 * s), f(base - h * 0.44), f(x + 11 * s), f(base - h * 0.52),
                f(x + 19 * s), f(base - h * 0.62), f(x + 25 * s), f(base - h * 0.76), f(3.4 * s)))
    o.append('<path d="M%s %s C %s %s, %s %s, %s %s" stroke-width="%s"/>'
             % (f(x + 1 * s), f(base - h * 0.60), f(x - 8 * s), f(base - h * 0.66),
                f(x - 15 * s), f(base - h * 0.76), f(x - 20 * s), f(base - h * 0.88), f(3 * s)))
    o.append('<path d="M%s %s C %s %s, %s %s, %s %s" stroke-width="%s"/>'
             % (f(x + 3 * s), f(base - h * 0.80), f(x + 10 * s), f(base - h * 0.85),
                f(x + 14 * s), f(base - h * 0.91), f(x + 17 * s), f(base - h * 0.99), f(2.2 * s)))
    o.append('<path d="M%s %s C %s %s, %s %s, %s %s" stroke-width="%s"/>'
             % (f(x + 14 * s), f(base - h * 0.68), f(x + 16 * s), f(base - h * 0.76),
                f(x + 14 * s), f(base - h * 0.82), f(x + 10 * s), f(base - h * 0.88), f(1.8 * s)))
    o.append("</g>")
    return "".join(o)


def tomb(x, base, w, h):
    return ('<g><path d="M%s %s v-%s a%s %s 0 0 1 %s 0 v%s Z" fill="#2a1440"/>'
            '<path d="M%s %s v-%s" stroke="#4a2a6a" stroke-width="1.6" opacity=".8"/></g>'
            % (f(x - w / 2), f(base), f(h * 0.7), f(w / 2), f(w / 2), f(w), f(h * 0.7),
               f(x + w / 2), f(base), f(h * 0.7)))


def fence(x0, base, w, h, color="#241038", posts=8):
    o = ['<g fill="%s">' % color]
    for i in range(posts):
        px = x0 + i * (w / max(1, posts - 1))
        o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="1.5"/>' % (f(px), f(base - h), f(3.4), f(h)))
        o.append('<path d="M%s %s l%s -%s l%s %s Z"/>' % (f(px - 1), f(base - h), f(2.7), f(h * 0.16), f(2.7), f(h * 0.16)))
    for yy in (0.34, 0.68):
        o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="1.5"/>' % (f(x0 - 2), f(base - h * yy), f(w + 4), f(2.6)))
    o.append("</g>")
    return "".join(o)


def scene_halloween(rnd):
    o = []
    dots = []
    for _ in range(44):
        x, y = rnd.uniform(0, 1200), rnd.uniform(6, 200)
        dots.append('<circle cx="%s" cy="%s" r="%s" fill="#ffffff" opacity="%s"/>'
                    % (f(x), f(y), f(rnd.uniform(0.7, 1.8)), f(rnd.uniform(0.22, 0.78))))
    for x, y, r in [(240, 36, 9), (470, 18, 7), (700, 26, 8), (860, 40, 7), (150, 78, 6), (352, 62, 6)]:
        dots.append('<path class="dh-tw" style="--dl:%.1fs" d="%s" fill="#ffffff" opacity=".85"/>'
                    % (rnd.uniform(0, 2.2), sparkle_path(x, y, r)))
    o.append('<g>%s</g>' % "".join(dots))

    # 보름달
    o.append('<g>'
             '<circle cx="1080" cy="94" r="116" fill="#ffe9b0" opacity=".13"/>'
             '<circle cx="1080" cy="94" r="70" fill="#ffe9b0" opacity=".16"/>'
             '<circle cx="1080" cy="94" r="43" fill="#ffeec2"/>'
             '<circle cx="1066" cy="84" r="9.5" fill="#f3dfa4" opacity=".75"/>'
             '<circle cx="1091" cy="106" r="6" fill="#f3dfa4" opacity=".7"/>'
             '<circle cx="1086" cy="78" r="4.2" fill="#f3dfa4" opacity=".6"/>'
             '</g>')

    # 박쥐 — 달 주변(PC) + 가운데 위(폰)
    o.append(bat(926, 74, 1.05, delay=0.0))
    o.append(bat(1148, 92, 0.9, rot=-12, delay=0.6))
    o.append(bat(1004, 40, 0.72, delay=1.1))
    o.append(bat(596, 22, 0.95, delay=0.3))
    o.append(bat(664, 44, 0.68, rot=8, delay=0.9))
    o.append(bat(520, 50, 0.62, rot=-8, delay=1.4))
    o.append(bat(744, 16, 0.55, rot=6, delay=0.5))

    # 땅
    o.append('<path d="M0 206 C 150 190, 300 216, 460 202 C 620 188, 780 214, 940 198 C 1080 186, 1150 194, 1200 190 L1200 300 L0 300 Z" fill="#3a1a5c"/>')
    o.append('<path d="M0 232 C 160 210, 340 244, 520 228 C 700 214, 880 248, 1060 230 C 1120 224, 1170 228, 1200 226 L1200 300 L0 300 Z" fill="#2a1046"/>')
    o.append('<path d="M0 266 C 200 250, 380 280, 600 264 C 820 248, 1000 278, 1200 262 L1200 300 L0 300 Z" fill="#1b0a2e"/>')
    o.append('<ellipse cx="1030" cy="248" rx="190" ry="26" fill="#6b3aa8" opacity=".20"/>')

    # 마귀의 성 (오른쪽)
    o.append(castle(992, 228, 208, 88))
    # 험한 나무 (왼쪽)
    o.append(dead_tree(52, 240, 100, 1.15))
    o.append(dead_tree(150, 244, 72, 0.85))
    # 묘지 (가운데 — 폰 아래 띠에서 보입니다)
    o.append(tomb(452, 292, 26, 34))
    o.append(tomb(492, 296, 20, 26))
    o.append(tomb(742, 294, 24, 30))
    o.append(fence(520, 296, 190, 34))
    # 잭오랜턴
    o.append(pumpkin(96, 240, 22))
    o.append(pumpkin(178, 246, 16))
    o.append(pumpkin(566, 296, 21))
    o.append(pumpkin(640, 292, 14))
    o.append(pumpkin(946, 240, 17))
    o.append(pumpkin(1160, 244, 13))
    return "".join(o)


def build():
    rnd = random.Random(20261210)
    scenes = [
        ("classic", "⭐ 기본 (레트로 문방구)", scene_classic(rnd)),
        ("christmas", "🎄 크리스마스", scene_christmas(rnd)),
        ("halloween", "🎃 할로윈", scene_halloween(rnd)),
    ]
    out = [START]
    for key, label, body in scenes:
        out.append('        <svg class="dh-scene" data-scene="%s" viewBox="0 0 %d %d" '
                   'preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">'
                   '<!-- %s -->%s</svg>' % (key, VB_W, VB_H, label, body))
    out.append("        " + END)
    return "\n".join(out)


def main():
    art = build()
    if "--print" in sys.argv:
        print(art)
        return
    html = open(IDX, encoding="utf-8").read()
    i = html.find(START)
    j = html.find(END)
    if i < 0 or j < 0:
        raise SystemExit("index.html 안에 DRAW-HERO-ART 표시가 없습니다")
    html = html[:i] + art + html[j + len(END):]
    open(IDX, "w", encoding="utf-8").write(html)
    print("index.html 갱신 완료 · %.1f KB" % (len(art) / 1024))


if __name__ == "__main__":
    main()
