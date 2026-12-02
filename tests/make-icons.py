#!/usr/bin/env python3
"""CIRCUIT PICK 앱 아이콘 생성 (icon-192.png / icon-512.png)
사용: python3 tests/make-icons.py
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 1024  # 작업 해상도(다운샘플)


def lerp(c1, c2, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.array(c1)[None, None, :] * (1 - t) + np.array(c2)[None, None, :] * t


def build():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx, cy = S / 2, S * 0.26
    r = np.sqrt(((xx - cx) / (S * 0.9)) ** 2 + ((yy - cy) / (S * 0.9)) ** 2)
    r = np.clip(r, 0, 1)

    # 배경: 아이보리 → 웜 그레이
    bg = lerp((255, 255, 255), (242, 240, 234), r)
    # 하단 보라 기운
    r2 = np.clip(np.sqrt(((xx - S * 0.5) / (S * 0.8)) ** 2 + ((yy - S * 1.1) / (S * 0.8)) ** 2), 0, 1)
    bg = bg * (1 - (1 - r2)[..., None] * 0.35) + np.array([250, 246, 236])[None, None, :] * ((1 - r2)[..., None] * 0.35)

    img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    # 라운드 마스크
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 112 / 512), fill=255)
    img.putalpha(mask)

    # 테두리 (파랑→금→주황 대각 그라데이션)
    rim = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    grad = np.zeros((S, S, 3), dtype=np.float32)
    t = np.clip((xx / S * 0.6 + yy / S * 0.55), 0, 1)
    c1, c2, c3 = np.array([247, 201, 72]), np.array([245, 158, 11]), np.array([217, 119, 6])
    m1 = np.clip(t * 2, 0, 1)[..., None]
    m2 = np.clip(t * 2 - 1, 0, 1)[..., None]
    grad = c1 * (1 - m1) + c2 * m1
    grad = grad * (1 - m2) + c3 * m2
    rim_img = Image.fromarray(grad.astype(np.uint8), "RGB").convert("RGBA")
    rim_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(rim_mask).rounded_rectangle(
        [int(S * 14 / 512), int(S * 14 / 512), S - 1 - int(S * 14 / 512), S - 1 - int(S * 14 / 512)],
        radius=int(S * 100 / 512), outline=255, width=int(S * 7 / 512))
    rim.paste(rim_img, (0, 0), rim_mask)

    # 안쪽 얇은 선
    inner = ImageDraw.Draw(img)
    pad = int(S * 34 / 512)
    inner.rounded_rectangle([pad, pad, S - 1 - pad, S - 1 - pad], radius=int(S * 82 / 512),
                            outline=(148, 163, 184, 90), width=max(1, int(S * 2 / 512)))

    # 카드 모서리 장식
    d = ImageDraw.Draw(img)
    lw = int(S * 9 / 512)
    m = int(S * 78 / 512)
    L = int(S * 36 / 512)
    gold = (217, 178, 90, 220)
    for (x, y, dx, dy) in [(m, m + L, 0, -L), (S - m, m + L, 0, -L), (m, S - m - L, 0, L), (S - m, S - m - L, 0, L)]:
        pass
    def corner(x, y, hx, hy):
        d.line([x, y, x + hx, y], fill=gold, width=lw)
        d.line([x, y, x, y + hy], fill=gold, width=lw)
    corner(m, m, L, L)
    corner(S - m, m, -L, L)
    corner(m, S - m, L, -L)
    corner(S - m, S - m, -L, -L)

    # 번개 폴리곤
    pts = [(300, 74), (168, 292), (244, 292), (214, 442), (348, 212), (272, 212)]
    pts = [(int(x * S / 512), int(y * S / 512)) for x, y in pts]

    bolt_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(bolt_mask).polygon(pts, fill=255)

    # 금색 세로 그라데이션
    tt = np.clip(yy / S, 0, 1)[..., None]
    b1 = np.array([51, 65, 85]); b2 = np.array([17, 24, 39]); b3 = np.array([2, 6, 23])
    u = tt * 2.0
    bolt = b1 * (1 - np.clip(u, 0, 1)) + b2 * np.clip(u, 0, 1)
    bolt = bolt * (1 - np.clip(u - 1, 0, 1)) + b3 * np.clip(u - 1, 0, 1)
    bolt_img = Image.fromarray(bolt.astype(np.uint8), "RGB").convert("RGBA")

    # 글로우
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    glow.paste(bolt_img, (0, 0), bolt_mask)
    glow = glow.filter(ImageFilter.GaussianBlur(int(S * 18 / 512)))
    a = np.array(glow.getchannel("A").point(lambda v: int(v * 0.30)))
    glow.putalpha(Image.fromarray(a))

    img = Image.alpha_composite(img, glow)

    bolt_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bolt_layer.paste(bolt_img, (0, 0), bolt_mask)
    img = Image.alpha_composite(img, bolt_layer)
    img = Image.alpha_composite(img, rim)

    # 살짝 외곽선
    d2 = ImageDraw.Draw(img)
    d2.line(pts + [pts[0]], fill=(245, 158, 11, 120), width=max(2, int(S * 4 / 512)), joint="curve")

    return img


def main():
    img = build()
    for size in (192, 512):
        out = os.path.join(ROOT, f"icon-{size}.png")
        img.resize((size, size), Image.LANCZOS).save(out, "PNG", optimize=True)
        print("saved", out)


if __name__ == "__main__":
    main()
