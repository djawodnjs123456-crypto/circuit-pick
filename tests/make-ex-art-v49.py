#!/usr/bin/env python3
"""
CIRCUIT PICK v49 (Patch 1.0.49) — 2단계-B: 정적 1컷 홀드 6종 + 동적 2컷 5세트 + jog_1 수정
-------------------------------------------------------------------------------
v47/v48 과 같은 파이프라인:
  · 흰 배경 가장자리 플러드필(도복 흰색 유지) → 투명 RGBA
  · 정적 1컷: 알파 바운딩 박스 크롭 → 최대 변 440px → 480×480 중앙 배치 → WebP(q86)
  · 2컷 세트: 두 프레임의 유니온 바운딩 박스로 같은 크롭 → 같은 배율(최대 변 440px)
              → 480×480 중앙 배치 → WebP(q86)  (머리·도복·벨트 픽셀 고정)

입력: build/ex-raw-v49/*.png   (images 명령으로 만든 원본, 흰 배경)
출력: img/ex/*.webp

실행: python3 tests/make-ex-art-v49.py
"""
import os
from collections import deque

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "build", "ex-raw-v49")
EX = os.path.join(ROOT, "img", "ex")

SIZE = 480
BOX = 440
QUALITY = 86

# 정적 1컷 홀드 (초급) — {id}: (raw 파일, 출력 id)
STATIC = {
    "horsestance": "horsestance.png",
    "kneeplank": "kneeplank.png",
    "onelegbalance": "onelegbalance.png",
    "deephold": "deephold.png",
    "kickhold": "kickhold.png",
    "chestlift": "chestlift.png",
}

# 동적 2컷 (초급) — {id}: (frame1 raw, frame2 raw)
# frame1 = {id}_1.webp, frame2 = {id}_2.webp
PAIRS = {
    "highknee_slow": ("highknee_slow_1.png", "highknee_slow_2.png"),
    "spotpunch": ("spotpunch_1.png", "spotpunch_2.png"),
    "lowblock": ("lowblock_1c.png", "lowblock_2.png"),
    "midblock": ("midblock_1c.png", "midblock_2.png"),
    "highblock": ("highblock_1b.png", "highblock_2.png"),
}

# jog: 기존 jog.webp(512, 투명) 와 새 jog_1.png(반대 발·팔) 를 유니온 크롭해 jog_1.webp(480)
JOG_EXISTING = os.path.join(EX, "jog.webp")
JOG_NEW_RAW = "jog_1.png"


def cutout(im, tol=236):
    """가장자리에서 이어진 흰 배경만 투명하게 (도복의 흰색은 유지)"""
    im = im.convert("RGB")
    w, h = im.size
    px = im.load()
    bg = bytearray(w * h)
    dq = deque()

    def is_bg(x, y):
        r, g, b = px[x, y]
        return r >= tol and g >= tol and b >= tol

    for x in range(w):
        for y in (0, h - 1):
            if not bg[y * w + x] and is_bg(x, y):
                bg[y * w + x] = 1
                dq.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not bg[y * w + x] and is_bg(x, y):
                bg[y * w + x] = 1
                dq.append((x, y))
    while dq:
        x, y = dq.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny * w + nx] and is_bg(nx, ny):
                bg[ny * w + nx] = 1
                dq.append((nx, ny))
    mask = Image.frombytes("L", (w, h), bytes(255 if not v else 0 for v in bg))
    mask = mask.filter(ImageFilter.GaussianBlur(0.8))
    out = im.convert("RGBA")
    out.putalpha(mask)
    return out


def alpha_bbox(im):
    return im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox()


def load_cutout(path):
    """PNG/JPG 원본은 플러드필, 이미 투명 WebP 면 그대로 RGBA 로."""
    im = Image.open(path)
    if im.mode == "RGBA":
        return im.convert("RGBA")
    return cutout(im)


def place(crop, scale, out_path):
    w = max(1, round(crop.width * scale))
    h = max(1, round(crop.height * scale))
    im = crop.resize((w, h), Image.LANCZOS)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(im, ((SIZE - w) // 2, (SIZE - h) // 2), im)
    canvas.save(out_path, "WEBP", quality=QUALITY, method=6)
    return os.path.getsize(out_path), (w, h)


def do_static(ex_id, raw_name):
    im = load_cutout(os.path.join(RAW, raw_name))
    bb = alpha_bbox(im)
    crop = im.crop(bb)
    scale = BOX / max(crop.width, crop.height)
    out = os.path.join(EX, ex_id + ".webp")
    size, wh = place(crop, scale, out)
    print(f"  static {ex_id:14s} {raw_name:20s} -> {size//1024:3d}KB  bbox={bb}  placed={wh}")


def do_pair(ex_id, raw_a, raw_b, out_a, out_b, src_a=None):
    a = load_cutout(src_a or os.path.join(RAW, raw_a))
    b = load_cutout(os.path.join(RAW, raw_b))
    if a.size != b.size:
        raise SystemExit(f"{ex_id}: size mismatch {a.size} vs {b.size}")
    ba, bb = alpha_bbox(a), alpha_bbox(b)
    union = (min(ba[0], bb[0]), min(ba[1], bb[1]), max(ba[2], bb[2]), max(ba[3], bb[3]))
    ca, cb = a.crop(union), b.crop(union)
    scale = BOX / max(union[2] - union[0], union[3] - union[1])
    if out_a:
        pa = os.path.join(EX, out_a)
        sa, wha = place(ca, scale, pa)
    else:
        sa, wha = 0, None
    pb = os.path.join(EX, out_b)
    sb, whb = place(cb, scale, pb)
    print(f"  pair   {ex_id:14s} union={union} scale={scale:.4f} -> {out_a} {sa//1024}KB {wha} / {out_b} {sb//1024}KB {whb}")


if __name__ == "__main__":
    os.makedirs(EX, exist_ok=True)
    print("== 정적 1컷 홀드 6종 ==")
    for eid, raw in STATIC.items():
        do_static(eid, raw)
    print("== 동적 2컷 5세트 ==")
    for eid, (ra, rb) in PAIRS.items():
        do_pair(eid, ra, rb, eid + "_1.webp", eid + "_2.webp")
    print("== jog_1 (기존 jog.webp 와 유니온 크롭) ==")
    do_pair("jog", None, JOG_NEW_RAW, None, "jog_1.webp", src_a=JOG_EXISTING)
    print("done")
