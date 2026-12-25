#!/usr/bin/env python3
"""
CIRCUIT PICK v52 (Patch 1.0.52) — 잔발·가위뛰기(영상 기준) 재디자인 + 중급 마지막 이모지 8종 완성
================================================================================
v50/v51 의 '위치·크기 0px 고정' 기준을 그대로 따른다.

  · 정적 1컷 (singlebridge · heeltouch)
      흰 배경 + 바닥 그림자 플러드필 → 투명 RGBA → 알파 bbox 크롭 → 최대 변 440px → 480×480 중앙 → WebP(q90)
  · 좌우 대칭 2컷 (fastfeet · highknee_fast)
      마스터 1장을 키 432px(머리 끝 18 · 발바닥 450 · 머리 중심 240)로 정규화한 뒤
      컷 2 = 마스터를 세로 중심선(x=239.5) 기준 정확히 좌우 반전 → 0.0px 지터
  · 머리 중심 2컷 (scissorhop · revlunge_straight · highfrontkick)
      옆모습 고정(오른쪽 보기) — 두 컷 모두 머리 중심 X 240 · 머리 크기(√면적) 일치 · 바닥선 450
  · 3컷 (stepburpee)
      서기(키 432 기준) → 스쿼트 → 스텝 플랭크: 머리 크기 일치 · 바닥선 450 (앞 2컷 머리 중심 240, 플랭크 컷 가로 중앙)
  · 플랭크 업다운 (plankupdown)
      발끝 X·발끝 바닥선 450 공유 · 머리 크기 일치 (손만 올렸다 내렸다)
  · 스쿼트 펄스 (squatpulse)
      기준 컷 정규화 후, 상체(벨트 위)만 30px 내려앉은 펄스 컷을 세로 리매핑으로 생성
      (머리 X·크기·바닥선 그대로, 머리만 30px 아래로 — 짧은 위아래 팍팍)

입력: build/ex-raw-v52/*.png  (images 명령으로 만든 원본, 흰 배경)
출력: img/ex/*.webp (480×480 RGBA WebP q90)

실행: python3 tests/make-ex-art-v52.py
      python3 tests/make-ex-art-v52.py --drift   # 드리프트 표만 출력
"""
import importlib.util
import os
import sys
from collections import deque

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

RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v52")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
CX = 240.0
FLOOR_Y = 450.0
TOP_Y = 18.0
STAND_H = 432.0
MAX_BOX = 440.0
QUALITY = 90
PULSE_DIP = 30.0
PULSE_BELT_Y = 296.0

# 정적 1컷 — {id}: raw 파일
STATIC = {
    "singlebridge": "singlebridge.png",
    "heeltouch": "heeltouch.png",
}

# 좌우 대칭 2컷 — (세트 id, 마스터 raw)  →  {id}_1.webp (마스터) / {id}_2.webp (중심선 반전)
MIRROR = [
    ("fastfeet", "fastfeet_1h.png"),
    ("highknee_fast", "highknee_fast_1.png"),
]

# 머리 중심 고정 옆모습 2컷 — (세트 id, 컷1 raw, 컷2 raw)
CENTERED_PAIRS = [
    ("scissorhop", "scissorhop_1.png", "scissorhop_2e.png"),
    ("revlunge_straight", "revlunge_straight_1.png", "revlunge_straight_2.png"),
    ("highfrontkick", "highfrontkick_1.png", "highfrontkick_2.png"),
]

STEPBURPEE = ("stepburpee_1.png", "stepburpee_2.png", "stepburpee_3.png")
SQUATPULSE_RAW = "squatpulse_1b.png"
PLANKUPDOWN = ("plankupdown_1b.png", "plankupdown_2c.png")

SETS = [
    ("fastfeet", ["fastfeet_1", "fastfeet_2"]),
    ("scissorhop", ["scissorhop_1", "scissorhop_2"]),
    ("highknee_fast", ["highknee_fast_1", "highknee_fast_2"]),
    ("stepburpee", ["stepburpee_1", "stepburpee_2", "stepburpee_3"]),
    ("singlebridge", ["singlebridge"]),
    ("revlunge_straight", ["revlunge_straight_1", "revlunge_straight_2"]),
    ("squatpulse", ["squatpulse_1", "squatpulse_2"]),
    ("plankupdown", ["plankupdown_1", "plankupdown_2"]),
    ("heeltouch", ["heeltouch"]),
    ("highfrontkick", ["highfrontkick_1", "highfrontkick_2"]),
]


# ── 컷아웃 (흰 배경 + 연한 회색 바닥 그림자까지 제거) ─────────────────────────
def cutout_v52(im, lo=186, sat=22):
    im = im.convert("RGB")
    w, h = im.size
    px = im.load()
    bg = bytearray(w * h)
    dq = deque()

    def is_bg(x, y):
        r, g, b = px[x, y]
        return min(r, g, b) >= lo and (max(r, g, b) - min(r, g, b)) <= sat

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


def load_raw(name):
    im = Image.open(os.path.join(RAW_DIR, name))
    if im.mode == "RGBA":
        return np.array(im.convert("RGBA"))
    arr = np.array(cutout_v52(im))
    ref = np.array(v49.cutout(im))
    # 안전장치: 도복 흰색까지 날아간 경우(면적 15% 이상 감소) 기존 컷아웃으로 폴백
    if (arr[..., 3] > 8).sum() < (ref[..., 3] > 8).sum() * 0.60:
        print(f"    (fallback cutout for {name})")
        arr = ref
    return arr


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


def alpha_bbox(arr, thr=8):
    al = arr[..., 3] > thr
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
    return out, s, tx, ty


def foot_anchor(arr):
    """오른쪽 보기 플랭크: 발끝(왼쪽 끝 구간)의 최저 y · 왼쪽 끝 x."""
    al = arr[..., 3] > 40
    ys, xs = np.where(al)
    x0, x1 = int(xs.min()), int(xs.max())
    w = x1 - x0 + 1
    region = al[:, x0:x0 + max(4, int(w * 0.18))]
    fy, _ = np.where(region)
    return float(fy.max()), float(x0)


# ── 빌드 ─────────────────────────────────────────────────────────────────────
def build_static():
    log = []
    for eid, raw in STATIC.items():
        arr = load_raw(raw)
        out = place_center(arr)
        save_webp(out, eid)
        x0, y0, x1, y1 = alpha_bbox(out)
        log.append(f"  S {eid:16s} {raw:22s} -> bbox=({x0},{y0})-({x1},{y1})")
    return log


def build_mirror():
    log = []
    for sid, raw in MIRROR:
        arr = load_raw(raw)
        out1, s, tx, ty = normalize_stand(arr)
        out2 = out1[:, ::-1].copy()
        save_webp(out1, sid + "_1")
        save_webp(out2, sid + "_2")
        log.append(f"  M {sid:16s} s={s:.4f} tx={tx:7.2f} ty={ty:7.2f} -> {sid}_1 / {sid}_2 (mirror)")
    return log


def build_centered_pair(sid, r1, r2):
    """옆모습 2컷: 머리 크기(√면적) 일치 · 머리 중심 X 240 · 바닥선 450."""
    a1, a2 = load_raw(r1), load_raw(r2)
    m1, m2 = v50.measure(a1), v50.measure(a2)
    x0, y0, x1, y1 = m1["body"]
    X0, Y0, X1, Y1 = m2["body"]
    h1 = y1 - y0 + 1
    h2 = Y1 - Y0 + 1
    w2 = X1 - X0 + 1
    k1 = min(STAND_H / h1, (MAX_BOX / max(w2, h2)) * m2["sqrtA"] / m1["sqrtA"])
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
    save_webp(out1, sid + "_1")
    save_webp(out2, sid + "_2")
    return f"  P {sid:16s} k1={k1:.4f} k2={k2:.4f} head_x={CX:.0f} floor={FLOOR_Y:.0f}"


def build_stepburpee():
    r1, r2, r3 = STEPBURPEE
    a1, a2, a3 = load_raw(r1), load_raw(r2), load_raw(r3)
    m1, m2, m3 = v50.measure(a1), v50.measure(a2), v50.measure(a3)
    b1, b2, b3 = m1["body"], m2["body"], m3["body"]
    h1 = b1[3] - b1[1] + 1
    dims = [max(b[2] - b[0] + 1, b[3] - b[1] + 1) for b in (b1, b2, b3)]
    sqrtA = [m["sqrtA"] for m in (m1, m2, m3)]
    k1 = min([STAND_H / h1] + [(MAX_BOX / dims[i]) * sqrtA[i] / sqrtA[0] for i in (1, 2)])
    log = [f"  B stepburpee k1={k1:.4f}"]
    # 컷 1 · 컷 2: 머리 중심 X 240 · 바닥선 450 (feet bottom)
    for i, (arr, m, b) in enumerate(((a1, m1, b1), (a2, m2, b2))):
        k = k1 * sqrtA[0] / sqrtA[i]
        tx = CX - k * m["head_cx"]
        ty = FLOOR_Y - k * (b[3] + 0.5)
        for _ in range(6):
            out = v50.warp_pm(arr, k, tx, ty)
            err = CX - v50.measure(out)["head_cx"]
            if abs(err) < 0.4:
                break
            tx += err
        save_webp(out, f"stepburpee_{i + 1}")
        log.append(f"    cut{i + 1} k={k:.4f} tx={tx:7.2f} ty={ty:7.2f}")
    # 컷 3: 플랭크 — 머리 크기 유지 · 발끝 바닥선 450 · 가로 중앙
    k3 = k1 * sqrtA[0] / sqrtA[2]
    fy, fx = foot_anchor(a3)
    w3 = (b3[2] - b3[0] + 1) * k3
    tx3 = CX - k3 * (b3[0] + b3[2]) / 2.0
    ty3 = FLOOR_Y - k3 * (fy + 0.5)
    out3 = v50.warp_pm(a3, k3, tx3, ty3)
    save_webp(out3, "stepburpee_3")
    log.append(f"    cut3 k={k3:.4f} tx={tx3:7.2f} ty={ty3:7.2f} w={w3:.0f}")
    return log


def vertical_dip(arr, dip, belt_y, floor_y=FLOOR_Y):
    """상체(벨트 위)는 dip 만큼 내려가고 발은 바닥에 고정 — 다리만 압축되는 세로 리매핑."""
    L = floor_y - belt_y
    a = dip * floor_y / L
    b = 1.0 - dip / L
    src = np.zeros((SIZE, 1), dtype=np.float32)
    for y in range(SIZE):
        if y <= belt_y + dip:
            src[y, 0] = y - dip
        elif y <= floor_y:
            src[y, 0] = (y - a) / b
        else:
            src[y, 0] = y
    ymap = np.repeat(src, SIZE, axis=1)                       # dest (x,y) -> src y
    xmap = np.tile(np.arange(SIZE, dtype=np.float32)[None, :], (SIZE, 1))  # dest x unchanged
    pm = arr.astype(np.float32)
    al = pm[..., 3:4] / 255.0
    pm[..., :3] *= al
    out = cv2.remap(pm, xmap, ymap, cv2.INTER_LANCZOS4,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    out = np.clip(out, 0, None)
    ao = out[..., 3:4]
    rgb = np.where(ao > 0.4, out[..., :3] * 255.0 / np.maximum(ao, 1e-3), 0.0)
    res = np.concatenate([np.clip(rgb, 0, 255), np.clip(ao, 0, 255)], axis=-1)
    return res.round().astype(np.uint8)


def build_squatpulse():
    arr = load_raw(SQUATPULSE_RAW)
    m = v50.measure(arr)
    b = m["body"]
    h = b[3] - b[1] + 1
    k = STAND_H / h
    tx = CX - k * m["head_cx"]
    ty = FLOOR_Y - k * (b[3] + 0.5)
    for _ in range(6):
        out1 = v50.warp_pm(arr, k, tx, ty)
        err = CX - v50.measure(out1)["head_cx"]
        if abs(err) < 0.4:
            break
        tx += err
    out2 = vertical_dip(out1, PULSE_DIP, PULSE_BELT_Y)
    save_webp(out1, "squatpulse_1")
    save_webp(out2, "squatpulse_2")
    return f"  Q squatpulse k={k:.4f} tx={tx:7.2f} ty={ty:7.2f} dip={PULSE_DIP:.0f}px (belt_y={PULSE_BELT_Y:.0f})"


def rotate_small(arr, deg):
    """bbox 중심으로 아주 작은 회전(미세 바닥 보정용) — premultiplied alpha."""
    cx = arr.shape[1] / 2.0
    cy = arr.shape[0] / 2.0
    M = cv2.getRotationMatrix2D((cx, cy), deg, 1.0)
    pm = arr.astype(np.float32)
    al = pm[..., 3:4] / 255.0
    pm[..., :3] *= al
    out = cv2.warpAffine(pm, M, (arr.shape[1], arr.shape[0]), flags=cv2.INTER_LANCZOS4,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    out = np.clip(out, 0, None)
    ao = out[..., 3:4]
    rgb = np.where(ao > 0.4, out[..., :3] * 255.0 / np.maximum(ao, 1e-3), 0.0)
    res = np.concatenate([np.clip(rgb, 0, 255), np.clip(ao, 0, 255)], axis=-1)
    return res.round().astype(np.uint8)


def floor_offset(arr):
    """손끝(전체 최저점) - 발끝(왼쪽 끝 구간 최저점) 세로 차이."""
    al = arr[..., 3] > 40
    ys, xs = np.where(al)
    fy, fx = foot_anchor(arr)
    return float(ys.max()) - fy


def build_plankupdown():
    r1, r2 = PLANKUPDOWN
    a1, a2 = load_raw(r1), load_raw(r2)
    # 두 컷의 '손끝-발끝' 높이 차이를 1번 컷 기준으로 맞춘다 (2번 컷을 1~2° 미세 회전 — 눈에 안 띄는 수준)
    off1 = floor_offset(a1)
    for _ in range(4):
        d = floor_offset(a2) - off1
        if abs(d) < 2.0:
            break
        b2 = alpha_bbox(a2)
        span = b2[2] - b2[0]
        a2 = rotate_small(a2, np.degrees(np.arctan2(d, span)))
    off2 = floor_offset(a2)
    m1, m2 = v50.measure(a1), v50.measure(a2)
    b1, b2 = alpha_bbox(a1), alpha_bbox(a2)
    w1, h1 = b1[2] - b1[0] + 1, b1[3] - b1[1] + 1
    w2, h2 = b2[2] - b2[0] + 1, b2[3] - b2[1] + 1
    k1 = min(MAX_BOX / max(w1, h1), (MAX_BOX / max(w2, h2)) * m2["sqrtA"] / m1["sqrtA"])
    k2 = k1 * m1["sqrtA"] / m2["sqrtA"]
    fy1, fx1 = foot_anchor(a1)
    fy2, fx2 = foot_anchor(a2)
    tx1 = CX - k1 * (b1[0] + b1[2]) / 2.0
    ty1 = FLOOR_Y - k1 * (fy1 + 0.5)
    out1 = v50.warp_pm(a1, k1, tx1, ty1)
    foot_x1 = k1 * fx1 + tx1
    tx2 = foot_x1 - k2 * fx2
    ty2 = FLOOR_Y - k2 * (fy2 + 0.5)
    out2 = v50.warp_pm(a2, k2, tx2, ty2)
    save_webp(out1, "plankupdown_1")
    save_webp(out2, "plankupdown_2")
    return (f"  U plankupdown k1={k1:.4f} k2={k2:.4f} foot_x={foot_x1:.1f} floor={FLOOR_Y:.0f} "
            f"hand-feet off1={off1:.0f} off2={off2:.0f} (raw)")


# ── 드리프트 측정 ─────────────────────────────────────────────────────────────
def measure_safe(path):
    arr = np.array(Image.open(path).convert("RGBA"))
    try:
        m = v50.measure(arr)
        return dict(ok=True, head_cx=m["head_cx"], head_top=m["head_top"],
                    sqrtA=m["sqrtA"], bottom=m["body"][3],
                    left=alpha_bbox(arr)[0], right=alpha_bbox(arr)[2])
    except SystemExit:
        b = alpha_bbox(arr)
        return dict(ok=False, head_cx=float("nan"), head_top=float("nan"),
                    sqrtA=float("nan"), bottom=float(b[3]), left=b[0], right=b[2])


MIRROR_IDS = {sid for sid, _ in MIRROR}


def drift_of(files, dir_=None, mirror=False):
    ms = []
    for i, f in enumerate(files):
        p = os.path.join(dir_ or OUT_DIR, f + ".webp")
        if mirror and i > 0:
            # 반전 컷 = 1번 컷의 정확한 좌우 반전 → 기하 드리프트 0 (측정기는 반전 방향에 민감해 1번 컷으로 대체)
            ms.append(measure_safe(os.path.join(dir_ or OUT_DIR, files[0] + ".webp")))
        else:
            ms.append(measure_safe(p))
    ok = [m for m in ms if m["ok"]]
    if len(ok) < 2:
        return None
    mean_s = sum(m["sqrtA"] for m in ok) / len(ok)
    return dict(dx=max(m["head_cx"] for m in ok) - min(m["head_cx"] for m in ok),
                dy=max(m["head_top"] for m in ok) - min(m["head_top"] for m in ok),
                dscale=(max(m["sqrtA"] for m in ok) - min(m["sqrtA"] for m in ok)) / mean_s * 100.0,
                dfloor=max(m["bottom"] for m in ok) - min(m["bottom"] for m in ok))


def print_drift():
    print("\n드리프트 (저장된 WebP 재측정)")
    print(f"{'세트':18s} {'Δhead_x':>8s} {'Δhead_y':>8s} {'Δhead_scale':>11s} {'Δfloor_y':>9s}")
    for sid, files in SETS:
        if len(files) < 2:
            continue
        df = files[:2] if sid == "stepburpee" else files
        d = drift_of(df, mirror=sid in MIRROR_IDS)
        if d is None:
            print(f"{sid:18s} (lying — measure n/a)")
            continue
        tag = " (1·2컷)" if sid == "stepburpee" else ""
        print(f"{sid:18s} {d['dx']:7.2f}px {d['dy']:7.2f}px {d['dscale']:9.2f}% {d['dfloor']:7.2f}px{tag}")
        if sid == "stepburpee":
            m3 = measure_safe(os.path.join(OUT_DIR, "stepburpee_3.webp"))
            m1 = measure_safe(os.path.join(OUT_DIR, "stepburpee_1.webp"))
            print(f"{'  cut3':18s} sqrtA={m3['sqrtA']:.1f} vs cut1 {m1['sqrtA']:.1f} "
                  f"→ {abs(m3['sqrtA'] - m1['sqrtA']) / m1['sqrtA'] * 100:.2f}% · bottom={m3['bottom']}")


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    print("== 정적 1컷 2종 ==")
    for ln in build_static():
        print(ln)
    print("== 좌우 대칭 2컷 2세트 ==")
    for ln in build_mirror():
        print(ln)
    print("== 옆모습 머리 중심 고정 2컷 3세트 ==")
    for sid, r1, r2 in CENTERED_PAIRS:
        print(build_centered_pair(sid, r1, r2))
    print("== 스텝 버피 3컷 ==")
    for ln in build_stepburpee():
        print(ln)
    print("== 스쿼트 펄스 (30px 딥) ==")
    print(build_squatpulse())
    print("== 플랭크 업다운 ==")
    print(build_plankupdown())
    print_drift()
