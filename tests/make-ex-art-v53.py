#!/usr/bin/env python3
"""
CIRCUIT PICK v53 (Patch 1.0.53 — 피날레) · 상급 마지막 14종목 → 76 / 76 올클리어
===============================================================================
v50~v52 의 '위치·크기 0px 고정' 기준을 그대로 따른다.

  · 모든 세트 머리 크기(√면적) 일치 — 세트마다 목표 head √면적 T 를 정해 컷마다 k = T / √A
  · 세로 서기·스쿼트 컷  : 머리 중심 X 240 · 바닥선 y=450 (head_bottom)
  · 공중 점프 컷        : 머리 중심 X 240 · 머리 꼭대기 y=18 (head_top → 발이 바닥 위로 뜸)
  · 플랭크·픽·다이아몬드 : 왼쪽 발끝 X 공유 + 바닥선 450 (left_bottom · 세트 유니온 가로 중앙)
  · 누운 자세·V자        : bbox 가로 중심 240 · 바닥선 450 (center_bottom)
  · 픽 푸쉬업            : 얼굴이 팔 사이로 숨어 v50.measure 실패 → 머리카락 덩어리(hair)로 √A 추정·일치

입력: build/ex-raw-v53/*.png  (images 명령으로 만든 원본, 흰 배경)
출력: img/ex/*.webp (480×480 RGBA WebP q90)

실행: python3 tests/make-ex-art-v53.py
      python3 tests/make-ex-art-v53.py --drift   # 드리프트 표만 출력
"""
import importlib.util
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v50 = _load("v50", "make-ex-art-v50.py")
v49 = _load("v49", "make-ex-art-v49.py")
v52 = _load("v52", "make-ex-art-v52.py")

RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v53")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
CX = 240.0
FLOOR_Y = 450.0
TOP_Y = 18.0
STAND_H = 432.0
MAX_W = 440.0
MAX_H_TALL = 440.0
QUALITY = 90
HAIR_TO_HEAD = 0.84   # 머리카락 면적 √ ÷ 머리 전체 √ (실측 0.82~0.85)

# (세트 id, [ (출력이름, 원본파일, anchor, measure_mode), ... ], T 상한(다른 카드와 같은 머리 크기 맞춤))
#   anchor: head_bottom | head_top | left_bottom | center_bottom
#   measure_mode: head(기본) | hair(픽 푸쉬업 — 얼굴 숨음)
SETS = [
    ("halfburpee", [
        ("halfburpee_1", "halfburpee_1.png", "head_bottom", "head"),
        ("halfburpee_2", "halfburpee_2.png", "center_bottom", "head"),
    ], 95.0),
    ("spiderclimber", [
        ("spiderclimber_1", "spiderclimber_1.png", "left_bottom", "head"),
        ("spiderclimber_2", "spiderclimber_2.png", "left_bottom", "head"),
    ], 98.0),
    ("starjump", [
        ("starjump_1", "starjump_1.png", "head_bottom", "head"),
        ("starjump_2", "starjump_2.png", "head_top", "head"),
    ], 104.0),
    ("frogjump", [
        ("frogjump_1", "frogjump_1.png", "head_bottom", "head"),
        ("frogjump_2", "frogjump_2b.png", "head_top", "head"),
    ], 95.0),
    ("widejumpsquat", [
        ("widejumpsquat_1", "widejumpsquat_1.png", "head_bottom", "head"),
        ("widejumpsquat_2", "widejumpsquat_2b.png", "head_top", "head"),
    ], 90.0),
    ("jumplunge", [
        ("jumplunge_1", "jumplunge_1.png", "head_bottom", "head"),
        ("jumplunge_2", "jumplunge_2.png", "head_top", "head"),
    ], 94.0),
    ("tuckjump", [
        ("tuckjump_1", "tuckjump_1.png", "head_bottom", "head"),
        ("tuckjump_2", "tuckjump_2.png", "head_top", "head"),
    ], 104.0),
    ("pistolsquat", [
        ("pistolsquat_1", "pistolsquat_1.png", "head_bottom", "head"),
        ("pistolsquat_2", "pistolsquat_2.png", "head_bottom", "head"),
    ], 93.0),
    ("diamondpush", [
        ("diamondpush_1", "diamondpush_1.png", "left_bottom", "head"),
        ("diamondpush_2", "diamondpush_2.png", "left_bottom", "head"),
    ], 126.0),
    ("pikepush", [
        ("pikepush_1", "pikepush_1.png", "left_bottom", "hair"),
        ("pikepush_2", "pikepush_2.png", "left_bottom", "hair"),
    ], 104.0),
    ("slowpush", [
        ("slowpush_1", "slowpush_1.png", "left_bottom", "head"),
        ("slowpush_2", "slowpush_2.png", "left_bottom", "head"),
    ], 88.0),
    ("jackknife", [
        ("jackknife_1", "jackknife_1b.png", "center_bottom", "head"),
        ("jackknife_2", "jackknife_2.png", "center_bottom", "head"),
    ], 82.0),
    ("doublefrontkick", [
        ("doublefrontkick_1", "doublefrontkick_1.png", "head_bottom", "head"),
        ("doublefrontkick_2", "doublefrontkick_2.png", "head_top", "head"),
    ], 98.0),
    ("burpeefrontkick", [
        ("burpeefrontkick_1", "burpeefrontkick_1.png", "head_bottom", "head"),
        ("burpeefrontkick_2", "burpeefrontkick_2.png", "center_bottom", "head"),
        ("burpeefrontkick_3", "burpeefrontkick_3.png", "head_bottom", "head"),
    ], 95.0),
]


# ── 컷아웃 ───────────────────────────────────────────────────────────────────
def load_raw(name):
    im = Image.open(os.path.join(RAW_DIR, name))
    if im.mode == "RGBA":
        return np.array(im.convert("RGBA"))
    arr = np.array(v52.cutout_v52(im))
    ref = np.array(v49.cutout(im))
    if (arr[..., 3] > 8).sum() < (ref[..., 3] > 8).sum() * 0.60:
        print(f"    (fallback cutout for {name})")
        arr = ref
    return arr


def alpha_bbox(arr, thr=40):
    al = arr[..., 3] > thr
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def hair_metrics(arr):
    """픽 푸쉬업처럼 얼굴이 숨은 자세 — 가장 큰 어두운 덩어리(머리카락)로 머리 크기 추정."""
    a = arr.astype(np.int32)
    al = (a[..., 3] > 40).astype(np.uint8)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    L = 0.299 * r + 0.587 * g + 0.114 * b
    dark = ((L < 100) & (al > 0)).astype(np.uint8)
    ho = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(ho, 8)
    best = None
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if best is None or area > best[0]:
            best = (area, i)
    area, i = best
    x, y, w, h = map(int, stats[i, :4])
    return dict(kind="hair", sqrtA=(area ** 0.5) / HAIR_TO_HEAD,
                cx=float(x + w / 2.0), top=int(y), bottom=int(y + h),
                head_area=area)


def measure_frame(arr, mode="head"):
    if mode == "hair":
        return hair_metrics(arr)
    m = v50.measure(arr)
    x0, y0, x1, y1 = alpha_bbox(arr)
    m = dict(m)
    m["kind"] = "head"
    m["cx"] = float(m["head_cx"])
    m["body"] = (x0, y0, x1, y1)
    return m


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


def warp(arr, s, tx, ty):
    return v50.warp_pm(arr, s, tx, ty)


# ── 빌드 ─────────────────────────────────────────────────────────────────────
def compute_T(frames):
    """프레임들이 440px 박스·432px 높이 안에 들어오는 최대 머리 크기 T (세트 상한 적용)."""
    cap = frames[0]["cap"]
    t = cap
    for f in frames:
        m = f["m"]
        x0, y0, x1, y1 = f["bbox"]
        w = x1 - x0 + 1
        h = y1 - y0 + 1
        t = min(t, (MAX_W / w) * m["sqrtA"], (MAX_H_TALL / h) * m["sqrtA"])
        if f["anchor"] in ("head_bottom", "head_top"):
            t = min(t, (STAND_H / h) * m["sqrtA"])
    return t


def place_frames(frames, T):
    """T 로 스케일 배치. left_bottom 세트는 유니온 가로 중앙 정렬."""
    for f in frames:
        m, (x0, y0, x1, y1) = f["m"], f["bbox"]
        s = T / m["sqrtA"]
        f["s"] = s
    # 유니온 폭 확인 (left_bottom 세트)
    is_left = all(f["anchor"] == "left_bottom" for f in frames)
    if is_left:
        for _ in range(4):
            lo = min(f["s"] * f["bbox"][0] for f in frames)
            hi = max(f["s"] * f["bbox"][2] for f in frames)
            union_w = hi - lo
            if union_w <= MAX_W + 0.5:
                break
            shrink = MAX_W / union_w
            T *= shrink
            for f in frames:
                f["s"] *= shrink
    def anchor_xy(f, s):
        m, (x0, y0, x1, y1) = f["m"], f["bbox"]
        if f["anchor"] == "head_bottom":
            return CX - s * m["cx"], FLOOR_Y - s * (y1 + 0.5)
        if f["anchor"] == "head_top":
            return CX - s * m["cx"], TOP_Y - s * (y0 - 0.5)
        if f["anchor"] == "center_bottom":
            return CX - s * (x0 + x1) / 2.0, FLOOR_Y - s * (y1 + 0.5)
        if f["anchor"] == "left_bottom":
            return -s * x0, FLOOR_Y - s * (y1 + 0.5)
        raise ValueError(f["anchor"])

    # 1) 머리 크기(√면적) 목표 T 에 정확히 맞추기 — 저장 래스터에서 재측정해 반복 보정
    for f in frames:
        s = f["s"]
        for _ in range(6):
            tx, ty = anchor_xy(f, s)
            out = warp(f["arr"], s, tx, ty)
            mo = measure_frame(out, f["mode"])
            ratio = T / mo["sqrtA"]
            if abs(ratio - 1.0) < 0.0015:
                break
            s *= ratio
        f["s"] = s
        f["tx"], f["ty"] = anchor_xy(f, s)
    if is_left:
        lo = min(f["s"] * f["bbox"][0] + f["tx"] for f in frames)
        hi = max(f["s"] * f["bbox"][2] + f["tx"] for f in frames)
        shift = CX - (lo + hi) / 2.0
        for f in frames:
            f["tx"] += shift
    # 2) head_bottom / head_top: 머리 중심 X 정확히 240 으로 미세 보정
    for f in frames:
        if f["anchor"] not in ("head_bottom", "head_top") or f["m"]["kind"] != "head":
            continue
        for _ in range(8):
            out = warp(f["arr"], f["s"], f["tx"], f["ty"])
            try:
                mm = v50.measure(out)
            except SystemExit:
                break
            err = CX - mm["head_cx"]
            if abs(err) < 0.25:
                break
            f["tx"] += err
    return T


def build_all():
    os.makedirs(OUT_DIR, exist_ok=True)
    log = []
    for sid, flist, cap in SETS:
        frames = []
        for (out_name, raw, anchor, mode) in flist:
            arr = load_raw(raw)
            m = measure_frame(arr, mode)
            bbox = alpha_bbox(arr)
            frames.append(dict(name=out_name, raw=raw, anchor=anchor, mode=mode,
                               arr=arr, m=m, bbox=bbox, cap=cap))
        T = compute_T(frames)
        T = place_frames(frames, T)
        for f in frames:
            out = warp(f["arr"], f["s"], f["tx"], f["ty"])
            save_webp(out, f["name"])
        xs = []
        for f in frames:
            x0, y0, x1, y1 = f["bbox"]
            s, tx, ty = f["s"], f["tx"], f["ty"]
            xs.append((x0 * s + tx, y0 * s + ty, x1 * s + tx, y1 * s + ty))
        log.append(f"  {sid:16s} T={T:6.2f}  " + " | ".join(
            f"{f['name'].replace(sid + '_', '#')}: s={f['s']:.3f} box=({b[0]:.0f},{b[1]:.0f})-({b[2]:.0f},{b[3]:.0f})"
            for f, b in zip(frames, xs)))
    return log


# ── 드리프트 측정 ─────────────────────────────────────────────────────────────
def measure_saved(path, mode="head"):
    arr = np.array(Image.open(path).convert("RGBA"))
    x0, y0, x1, y1 = alpha_bbox(arr)
    if mode == "hair":
        h = hair_metrics(arr)
        return dict(ok=False, sqrtA=h["sqrtA"], cx=h["cx"], top=h["top"], bottom=y1, kind="hair")
    try:
        m = v50.measure(arr)
        return dict(ok=True, sqrtA=m["sqrtA"], cx=m["head_cx"], top=m["head_top"],
                    bottom=m["body"][3], kind="head")
    except SystemExit:
        h = hair_metrics(arr)
        return dict(ok=False, sqrtA=h["sqrtA"], cx=h["cx"], top=h["top"], bottom=y1, kind="hair")


def set_modes(sid):
    for s, flist, cap in SETS:
        if s == sid:
            return {f[0]: f[3] for f in flist}
    return {}


def drift_of(sid):
    modes = set_modes(sid)
    ms = [measure_saved(os.path.join(OUT_DIR, n + ".webp"), modes[n]) for n in modes]
    if len(ms) < 2:
        return None
    sc = [m["sqrtA"] for m in ms]
    mean_s = sum(sc) / len(sc)
    return dict(dx=max(m["cx"] for m in ms) - min(m["cx"] for m in ms),
                dy=max(m["top"] for m in ms) - min(m["top"] for m in ms),
                dscale=(max(sc) - min(sc)) / mean_s * 100.0,
                dfloor=max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms),
                meas="hair" if any(m["kind"] == "hair" for m in ms) else "head")


def print_drift():
    print("\n드리프트 (저장된 WebP 재측정) — Δhead_y 는 동작 높이 변화 포함")
    print(f"{'세트':16s} {'Δhead_x':>8s} {'Δhead_y':>8s} {'Δhead_scale':>11s} {'Δfloor_y':>9s}  측정")
    for sid, flist, cap in SETS:
        d = drift_of(sid)
        if d is None:
            continue
        print(f"{sid:16s} {d['dx']:7.2f}px {d['dy']:7.2f}px {d['dscale']:9.2f}% {d['dfloor']:7.2f}px  {d['meas']}")


if __name__ == "__main__":
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    print("== v53 상급 마지막 14종목 · 29프레임 ==")
    for ln in build_all():
        print(ln)
    print_drift()
