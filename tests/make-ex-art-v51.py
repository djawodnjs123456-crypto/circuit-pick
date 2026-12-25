#!/usr/bin/env python3
"""
CIRCUIT PICK v51 (Patch 1.0.51) — 초급 마지막 이모지 10종 완성 + 제자리 스텝 터치 '허리손' 재디자인
================================================================================
v50 의 '위치·크기 0px 고정' 기준을 그대로 따른다.

  · 정적 1컷 (birddog · armcircle · lyingkneetuck)
      흰 배경 가장자리 플러드필 → 투명 RGBA → 알파 bbox 크롭 → 최대 변 440px → 480×480 중앙 → WebP(q90)
  · 좌우 대칭 2컷 (buttkick · fastfeet · scissorhop · shouldermarch · changestep)
      마스터 1장을 키 432px(머리 끝 18 · 발바닥 450 · 머리 중심 240)로 정규화한 뒤
      2번 컷 = 마스터를 세로 중심선(x=239.5) 기준 정확히 좌우 반전 → 0.0px 지터
  · 제자리 스텝 터치 (steptouch_1 중앙 · steptouch_2 왼발 옆딛기 · steptouch_3 = steptouch_2 반전)
      중앙 = 기준(서기) 컷: 키 432 · 머리 중심 240 · 발바닥 450
      옆딛기 = 머리 크기(√면적) 일치 + 머리 중심 240 + 발바닥 450
      오른발 옆딛기 = 왼발 옆딛기의 정확한 좌우 반전
  · 옆모습 2컷 (flutterkick · kneepushup)
      머리 크기(√면적) 일치 + 가로 앵커(머리 중심 X) 고정 + 바닥선 450 고정

입력: build/ex-raw-v51/*.png  (images 명령으로 만든 원본, 흰 배경)
출력: img/ex/*.webp (480×480 RGBA WebP q90)

실행: python3 tests/make-ex-art-v51.py
      python3 tests/make-ex-art-v51.py --drift   # 드리프트 표만 출력
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v50 = _load("v50", "make-ex-art-v50.py")
v49 = _load("v49", "make-ex-art-v49.py")

RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v51")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
CX = 240.0
FLOOR_Y = 450.0
TOP_Y = 18.0
STAND_H = 432.0
MAX_BOX = 440.0
QUALITY = 90

# 정적 1컷 — {id}: raw 파일
STATIC = {
    "birddog": "birddog.png",
    "armcircle": "armcircle.png",
    "lyingkneetuck": "lyingkneetuck.png",
}

# 좌우 대칭 2컷 — (세트 id, 마스터 raw)  →  {id}_1.webp (마스터) / {id}_2.webp (중심선 반전)
MIRROR = [
    ("buttkick", "buttkick_1.png"),
    ("fastfeet", "fastfeet_1c.png"),
    ("scissorhop", "scissorhop_1.png"),
    ("shouldermarch", "shouldermarch_1.png"),
    ("changestep", "changestep_1.png"),
]

# 제자리 스텝 터치 — (기준 raw, 옆딛기 raw)
STEPTOUCH = ("steptouch_1.png", "steptouch_2.png")

# 옆모습 2컷 — (앞 컷 raw, 뒤 컷 raw) / 머리 X 앵커 유지 · 바닥선 450 · 머리 크기 일치
SIDE_PAIRS = [
    ("flutterkick", "flutterkick_1.png", "flutterkick_2b.png"),
    ("kneepushup", "kneepushup_1b.png", "kneepushup_2.png"),
]

SETS = [
    ("steptouch", ["steptouch_1", "steptouch_2", "steptouch_3"]),
    ("buttkick", ["buttkick_1", "buttkick_2"]),
    ("fastfeet", ["fastfeet_1", "fastfeet_2"]),
    ("scissorhop", ["scissorhop_1", "scissorhop_2"]),
    ("shouldermarch", ["shouldermarch_1", "shouldermarch_2"]),
    ("changestep", ["changestep_1", "changestep_2"]),
    ("flutterkick", ["flutterkick_1", "flutterkick_2"]),
    ("kneepushup", ["kneepushup_1", "kneepushup_2"]),
]


def load_raw(name):
    im = Image.open(os.path.join(RAW_DIR, name))
    if im.mode == "RGBA":
        return np.array(im.convert("RGBA"))
    return np.array(v49.cutout(im))


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


def alpha_bbox(arr):
    al = arr[..., 3] > 8
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def place_center(arr):
    """정적 1컷: bbox 크롭 → 최대 변 440 → 480 중앙."""
    x0, y0, x1, y1 = alpha_bbox(arr)
    crop = arr[y0:y1 + 1, x0:x1 + 1]
    h, w = crop.shape[:2]
    k = MAX_BOX / max(w, h)
    nw, nh = max(1, round(w * k)), max(1, round(h * k))
    im = Image.fromarray(crop, "RGBA").resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(im, ((SIZE - nw) // 2, (SIZE - nh) // 2), im)
    return np.array(canvas)


def normalize_stand(arr):
    """서기 정규화: 키 432 (머리 끝 18 · 발바닥 450) · 머리 중심 X 240."""
    m = v50.measure(arr)
    x0, y0, x1, y1 = m["body"]
    h = y1 - y0 + 1
    s = STAND_H / h
    ty = TOP_Y - s * (y0 - 0.5)
    tx = CX - s * m["head_cx"]
    for _ in range(6):
        out = v50.warp_pm(arr, s, tx, ty)
        err = CX - v50.measure(out)["head_cx"]
        if abs(err) < 0.4:
            break
        tx += err
    return out, s, tx, ty, m


def build_static():
    log = []
    for eid, raw in STATIC.items():
        arr = load_raw(raw)
        out = place_center(arr)
        save_webp(out, eid)
        x0, y0, x1, y1 = alpha_bbox(out)
        log.append(f"  S {eid:14s} {raw:22s} -> bbox=({x0},{y0})-({x1},{y1})")
    return log


def build_mirror():
    log = []
    for sid, raw in MIRROR:
        arr = load_raw(raw)
        out1, s, tx, ty, m = normalize_stand(arr)
        out2 = out1[:, ::-1].copy()
        save_webp(out1, sid + "_1")
        save_webp(out2, sid + "_2")
        log.append(f"  M {sid:14s} s={s:.4f} tx={tx:7.2f} ty={ty:7.2f} -> {sid}_1 / {sid}_2 (mirror)")
    return log


def build_steptouch():
    log = []
    r1, r2 = STEPTOUCH
    a1, a2 = load_raw(r1), load_raw(r2)
    m1, m2 = v50.measure(a1), v50.measure(a2)
    x0, y0, x1, y1 = m1["body"]
    h1 = y1 - y0 + 1
    X0, Y0, X1, Y1 = m2["body"]
    h2 = Y1 - Y0 + 1
    k1 = min(STAND_H / h1, (MAX_BOX / h2) * m2["sqrtA"] / m1["sqrtA"])
    k2 = k1 * m1["sqrtA"] / m2["sqrtA"]
    tx1 = CX - k1 * m1["head_cx"]
    ty1 = FLOOR_Y - k1 * (y1 + 0.5)
    for _ in range(6):
        out1 = v50.warp_pm(a1, k1, tx1, ty1)
        err = CX - v50.measure(out1)["head_cx"]
        if abs(err) < 0.4:
            break
        tx1 += err
    tx2 = CX - k2 * m2["head_cx"]
    ty2 = FLOOR_Y - k2 * (Y1 + 0.5)
    for _ in range(6):
        out2 = v50.warp_pm(a2, k2, tx2, ty2)
        err = CX - v50.measure(out2)["head_cx"]
        if abs(err) < 0.4:
            break
        tx2 += err
    out3 = out2[:, ::-1].copy()
    save_webp(out1, "steptouch_1")
    save_webp(out2, "steptouch_2")
    save_webp(out3, "steptouch_3")
    log.append(f"  T steptouch_1(중앙)  k={k1:.4f} tx={tx1:6.2f} ty={ty1:6.2f}")
    log.append(f"  T steptouch_2(왼발)  k={k2:.4f} tx={tx2:6.2f} ty={ty2:6.2f}")
    log.append(f"  T steptouch_3(오른발) = steptouch_2 좌우 반전")
    return log


def build_side_pairs():
    log = []
    for sid, r1, r2 in SIDE_PAIRS:
        a1, a2 = load_raw(r1), load_raw(r2)
        m1, m2 = v50.measure(a1), v50.measure(a2)
        x0, y0, x1, y1 = m1["body"]
        X0, Y0, X1, Y1 = m2["body"]
        w1, h1 = x1 - x0 + 1, y1 - y0 + 1
        w2, h2 = X1 - X0 + 1, Y1 - Y0 + 1
        k1 = min(MAX_BOX / max(w1, h1), (MAX_BOX / max(w2, h2)) * m2["sqrtA"] / m1["sqrtA"])
        k2 = k1 * m1["sqrtA"] / m2["sqrtA"]
        # 1번 컷: 가로 바운딩 박스 중심 240 · 바닥선 450
        tx1 = CX - k1 * ((x0 + x1) / 2.0)
        ty1 = FLOOR_Y - k1 * (y1 + 0.5)
        out1 = v50.warp_pm(a1, k1, tx1, ty1)
        # 2번 컷: 머리 중심 X 를 1번 컷과 같게 · 바닥선 450 · 머리 크기 일치
        head1_x = k1 * m1["head_cx"] + tx1
        tx2 = head1_x - k2 * m2["head_cx"]
        ty2 = FLOOR_Y - k2 * (Y1 + 0.5)
        for _ in range(6):
            out2 = v50.warp_pm(a2, k2, tx2, ty2)
            err = (k1 * v50.measure(out1)["head_cx"] + 0) - (0)
            # 1컷 머리 X (배치 후) 기준으로 2컷 머리 X 보정
            err = v50.measure(out1)["head_cx"] - v50.measure(out2)["head_cx"]
            if abs(err) < 0.4:
                break
            tx2 += err
        save_webp(out1, sid + "_1")
        save_webp(out2, sid + "_2")
        log.append(f"  P {sid:14s} k1={k1:.4f} k2={k2:.4f} shared_head_x={head1_x:6.1f} floor={FLOOR_Y:.0f}")
    return log


def drift_of(files, dir_=None):
    cxs, tops, scales, bots = [], [], [], []
    for f in files:
        p = os.path.join(dir_ or OUT_DIR, f + ".webp")
        arr = np.array(Image.open(p).convert("RGBA"))
        m = v50.measure(arr)
        cxs.append(m["head_cx"])
        tops.append(m["head_top"])
        scales.append(m["sqrtA"])
        bots.append(m["body"][3])
    mean_s = sum(scales) / len(scales)
    return dict(dx=max(cxs) - min(cxs), dy=max(tops) - min(tops),
                dscale=(max(scales) - min(scales)) / mean_s * 100.0,
                dfloor=max(bots) - min(bots))


def print_drift():
    print("\n드리프트 (저장된 WebP 재측정)")
    print(f"{'세트':14s} {'Δhead_x':>8s} {'Δhead_y':>8s} {'Δhead_scale':>11s} {'Δfloor_y':>9s}")
    for sid, files in SETS:
        d = drift_of(files)
        print(f"{sid:14s} {d['dx']:7.2f}px {d['dy']:7.2f}px {d['dscale']:9.2f}% {d['dfloor']:7.2f}px")


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    print("== 정적 1컷 3종 ==")
    for ln in build_static():
        print(ln)
    print("== 좌우 대칭 2컷 5세트 ==")
    for ln in build_mirror():
        print(ln)
    print("== 제자리 스텝 터치 (허리손 3컷) ==")
    for ln in build_steptouch():
        print(ln)
    print("== 옆모습 2컷 2세트 ==")
    for ln in build_side_pairs():
        print(ln)
    print_drift()
