#!/usr/bin/env python3
"""
CIRCUIT PICK v54 (Patch 1.0.54) — 남은 '움직이는' 정적 1컷 21종목 → 2~3컷 애니메이션
===============================================================================
v50/v53 의 '위치·크기 0px 고정' 기준을 그대로 따른다.
  · 모든 세트 머리 크기(√면적) 일치 — 세트마다 목표 head √면적 T 를 정해 컷마다 k = T / √A
  · 고정 옆모습 플랭크 계열 (feet left · head right) : left_bottom — 왼쪽 발끝 X 공유 + 바닥선 450
  · 반대 방향 3/4 (climber — feet right)           : right_bottom — 오른쪽 발끝 X 공유 + 바닥선 450
  · 서기·스쿼트·플랭크 정면 계열                   : head_bottom — 머리 중심 X 240 · 바닥선 450
  · 누운 자세 (bicycle · deadbug · heeltouch)        : center_bottom — bbox 가로 중심 240 · 바닥선 450
  · 좌우 정확 미러 5세트 (reverselunge · squatelbow · shouldertap · russian · crossknee)
        master 를 bbox 중심 240 · 바닥선 450 로 정규화 → 2번 컷 = out[:, ::-1] (x=240 정확 반전)
  · legraise : 얼굴이 다리 사이로 숨고 머리카락이 몸통 위쪽(상위 30%)에 없어 v50.measure 실패
        → 머리카락 덩어리(hair) 로 √A 추정·일치

입력: build/ex-raw-v54/*.png (images 명령으로 만든 원본, 흰 배경) + 기존 img/ex/{id}.webp 재사용
출력: img/ex/{id}_1.webp ... (480×480 RGBA WebP q90)

실행: python3 tests/make-ex-art-v54.py
      python3 tests/make-ex-art-v54.py --drift   # 드리프트 표만 출력
"""
import importlib.util
import os
import sys

import cv2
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
v52 = _load("v52", "make-ex-art-v52.py")
v53 = _load("v53", "make-ex-art-v53.py")

RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v54")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
CX = 240.0
FLOOR_Y = 450.0
TOP_Y = 18.0
STAND_H = 432.0
MAX_W = 440.0
MAX_H_TALL = 440.0
QUALITY = 90

# (세트 id, cap T, mirror, [ (출력이름, kind, 원본, anchor, measure_mode) ... ])
#   kind  : 'ex'  → img/ex/{name}.webp (이미 투명 RGBA — 재사용)
#           'raw' → build/ex-raw-v54/{name}.png (흰 배경 → 플러드필 컷아웃)
#   anchor: head_bottom | center_bottom | left_bottom | right_bottom
#   mode  : head | hair
SETS = [
    ("pushup", 132.0, False, [
        ("pushup_1", "ex", "pushup", "left_bottom", "head"),
        ("pushup_2", "raw", "pushup_2", "left_bottom", "head"),
    ]),
    ("clappush", 126.0, False, [
        ("clappush_1", "raw", "pushup_2", "left_bottom", "head"),
        ("clappush_2", "raw", "clappush_2", "left_bottom", "head"),
    ]),
    ("climber", 150.0, False, [
        ("climber_1", "ex", "climber", "right_bottom", "head"),
        ("climber_2", "raw", "climber_2", "right_bottom", "head"),
    ]),
    ("sprinter", 110.0, True, [
        ("sprinter_1", "ex", "sprinter", "center_bottom", "head"),
        ("sprinter_2", "mirror", "sprinter_1", "", ""),
    ]),
    ("sumo", 114.0, False, [
        ("sumo_1", "raw", "sumo_1", "head_bottom", "head"),
        ("sumo_2", "raw", "sumo_2", "head_bottom", "head"),
    ]),
    ("lunge", 118.0, False, [
        ("lunge_1", "raw", "lunge_1", "head_bottom", "head"),
        ("lunge_2", "ex", "lunge", "head_bottom", "head"),
    ]),
    ("reverselunge", 117.0, True, [
        ("reverselunge_1", "ex", "reverselunge", "center_bottom", "head"),
        ("reverselunge_2", "mirror", "reverselunge_1", "", ""),
    ]),
    ("dropsquat", 142.0, False, [
        ("dropsquat_1", "raw", "dropsquat_1", "head_bottom", "head"),
        ("dropsquat_2", "ex", "dropsquat", "head_bottom", "head"),
    ]),
    ("squatelbow", 130.0, True, [
        ("squatelbow_1", "raw", "squatelbow_1", "head_bottom", "head"),
        ("squatelbow_2", "mirror", "squatelbow_1", "", ""),
    ]),
    ("shouldertap", 134.0, False, [
        ("shouldertap_1", "ex", "shouldertap", "left_bottom", "head"),
        ("shouldertap_2", "raw", "shouldertap_2", "left_bottom", "head"),
    ]),
    ("inchworm", 131.0, False, [
        ("inchworm_1", "ex", "inchworm", "left_bottom", "face"),
        ("inchworm_2", "raw", "inchworm_2", "left_bottom", "face"),
    ]),
    ("hindupush", 134.0, False, [
        ("hindupush_1", "raw", "hindupush_1", "left_bottom", "hair"),
        ("hindupush_2", "ex", "hindupush", "left_bottom", "hair"),
    ]),
    ("armcircle", 94.0, False, [
        ("armcircle_1", "ex", "armcircle", "head_bottom", "head"),
        ("armcircle_2", "raw", "armcircle_2", "head_bottom", "head"),
        ("armcircle_3", "raw", "armcircle_3", "head_bottom", "head"),
    ]),
    ("bicycle", 100.0, False, [
        ("bicycle_1", "ex", "bicycle", "center_bottom", "head"),
        ("bicycle_2", "raw", "bicycle_2", "center_bottom", "head"),
    ]),
    ("russian", 137.0, False, [
        ("russian_1", "ex", "russian", "left_bottom", "head"),
        ("russian_2", "raw", "russian_2", "left_bottom", "head"),
    ]),
    ("deadbug", 92.0, False, [
        ("deadbug_1", "ex", "deadbug", "center_bottom", "head"),
        ("deadbug_2", "raw", "deadbug_2", "center_bottom", "head"),
    ]),
    ("crossknee", 112.0, True, [
        ("crossknee_1", "ex", "crossknee", "center_bottom", "head"),
        ("crossknee_2", "mirror", "crossknee_1", "", ""),
    ]),
    ("heeltouch", 111.0, False, [
        ("heeltouch_1", "ex", "heeltouch", "center_bottom", "head"),
        ("heeltouch_2", "raw", "heeltouch_2", "center_bottom", "head"),
    ]),
    ("legraise", 110.0, False, [
        ("legraise_1", "raw", "legraise_1", "head_bottom", "hair"),
        ("legraise_2", "ex", "legraise", "head_bottom", "hair"),
    ]),
    ("plankjack", 126.0, False, [
        ("plankjack_1", "raw", "plankjack_1", "head_bottom", "head"),
        ("plankjack_2", "ex", "plankjack", "head_bottom", "head"),
    ]),
    ("vup", 129.0, False, [
        ("vup_1", "raw", "vup_1", "head_bottom", "head"),
        ("vup_2", "ex", "vup", "head_bottom", "head"),
    ]),
]


# ── 불러오기 ─────────────────────────────────────────────────────────────────
def clean_clap_shadow(arr):
    """기존 clappush.webp 바닥 가운데의 회색 타원 그림자(y≥450/512) 제거."""
    out = arr.copy()
    h = out.shape[0]
    cut = int(h * 0.86)      # 512 → 440 (몸통 최저 379 보다 한참 아래)
    out[cut:, :, 3] = 0
    return out


def load_existing(name):
    return np.array(Image.open(os.path.join(OUT_DIR, name + ".webp")).convert("RGBA"))


def load_raw(name):
    path = os.path.join(RAW_DIR, name + ".png")
    if not os.path.exists(path):
        return None
    im = Image.open(path)
    if im.mode == "RGBA":
        return np.array(im.convert("RGBA"))
    arr = np.array(v52.cutout_v52(im))
    ref = np.array(v49.cutout(im))
    if (arr[..., 3] > 8).sum() < (ref[..., 3] > 8).sum() * 0.60:
        print(f"    (fallback cutout for {name})")
        arr = ref
    return arr


def load_frame(kind, name):
    if kind == "ex":
        return load_existing(name)
    if kind == "ex_clap":
        return clean_clap_shadow(load_existing(name))
    if kind == "raw":
        return load_raw(name)
    raise ValueError(kind)


def alpha_bbox(arr, thr=40):
    al = arr[..., 3] > thr
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


FACE_HEAD_MULT = 2.73   # 머리 전체 ≈ 얼굴(피부) 면적 × 2.73 (머리카락 ≈ 1.73 × 얼굴 — 실측 vup/inchworm)


def measure_head_v54(arr):
    """v50.measure 와 같되, 얼굴(피부) 후보가 머리카락 bbox 와 '가로로 겹치는' 덩어리만 고른다.
    v50 은 세로 겹침(oy)을 반대로 계산해(always 0) 발·다리 피부가 얼굴보다 크면 잘못 선택됨 — vup_2 실패 원인."""
    a = arr.astype(np.int32)
    al = (a[..., 3] > 40).astype(np.uint8)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    L = 0.299 * r + 0.587 * g + 0.114 * b
    ys, xs = np.where(al > 0)
    bx0, bx1, by0, by1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    H = by1 - by0 + 1

    dark = ((L < 100) & (al > 0)).astype(np.uint8)
    hair_o = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hair_o, 8)
    cands = []
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        x, y, w, h = map(int, stats[i, :4])
        if area >= 500 and y <= by0 + 0.30 * H:
            cands.append((area, i))
    if not cands:
        raise SystemExit("head hair not found")
    area, hi = max(cands)
    hx, hy, hw, hh = map(int, stats[hi, :4])
    hair_marker = (lab == hi).astype(np.uint8)

    skin = ((al > 0) & (r > 170) & (r - b > 50) & (g - b > 20) & (r > g + 15)).astype(np.uint8)
    skin_o = cv2.morphologyEx(skin, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n2, lab2, stats2, _ = cv2.connectedComponentsWithStats(skin_o, 8)
    hcx, hcy = hx + hw / 2.0, hy + hh / 2.0
    best = None
    for i in range(1, n2):
        area2 = int(stats2[i, cv2.CC_STAT_AREA])
        if area2 < 400:
            continue
        x, y, w, h = map(int, stats2[i, :4])
        ox = min(hx + hw, x + w) - max(hx, x)
        if ox < 0.35 * min(hw, w):
            continue
        if y < hy - 0.25 * hh or y > hy + 1.25 * hh:
            continue
        cx2, cy2 = x + w / 2.0, y + h / 2.0
        dist = ((cx2 - hcx) ** 2 + (cy2 - hcy) ** 2) ** 0.5
        score = area2 - dist * 8
        if best is None or score > best[0]:
            best = (score, i)
    if best is None:
        raise SystemExit("face not found")
    fi = best[1]
    fx, fy, fw, fh = map(int, stats2[fi, :4])
    fa = int(stats2[fi, cv2.CC_STAT_AREA])
    ux0, uy0 = min(hx, fx), min(hy, fy)
    ux1, uy1 = max(hx + hw, fx + fw), max(hy + hh, fy + fh)
    return dict(
        size=(arr.shape[1], arr.shape[0]),
        body=(bx0, by0, bx1, by1),
        head=(ux0, uy0, ux1 - ux0, uy1 - uy0),
        hair=(hx, hy, hw, hh), face=(fx, fy, fw, fh),
        head_area=int(area + fa),
        sqrtA=float((area + fa) ** 0.5),
        head_cx=float((ux0 + ux1) / 2.0),
        head_top=int(uy0), chin=int(uy1),
    )


def face_metrics(arr):
    """머리카락 덩어리가 검은 띠·깃과 붙어 합쳐지는 카드(inchworm) — 얼굴(피부) 면적으로 머리 크기 추정."""
    a = arr.astype(np.int32)
    al = (a[..., 3] > 40).astype(np.uint8)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    skin = ((al > 0) & (r > 170) & (r - b > 50) & (g - b > 20) & (r > g + 15)).astype(np.uint8)
    so = cv2.morphologyEx(skin, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n2, lab2, stats2, _ = cv2.connectedComponentsWithStats(so, 8)
    best = None
    for i in range(1, n2):
        area = int(stats2[i, cv2.CC_STAT_AREA])
        if area >= 400 and (best is None or area > best[0]):
            best = (area, i)
    if best is None:
        raise SystemExit("face not found")
    area, i = best
    x, y, w, h = map(int, stats2[i, :4])
    return dict(kind="face", sqrtA=float((area * FACE_HEAD_MULT) ** 0.5),
                cx=float(x + w / 2.0), top=int(y), bottom=int(y + h), head_area=area)


def measure_frame(arr, mode="head"):
    if mode == "hair":
        return v53.hair_metrics(arr)
    if mode == "face":
        return face_metrics(arr)
    m = measure_head_v54(arr)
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


# ── 배치 계산 ─────────────────────────────────────────────────────────────────
def compute_T(frames):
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


def anchor_xy(f, s):
    m, (x0, y0, x1, y1) = f["m"], f["bbox"]
    if f["anchor"] == "head_bottom":
        return CX - s * m["cx"], FLOOR_Y - s * (y1 + 0.5)
    if f["anchor"] == "center_bottom":
        return CX - s * (x0 + x1 + 1) / 2.0, FLOOR_Y - s * (y1 + 0.5)
    if f["anchor"] == "left_bottom":
        return -s * x0, FLOOR_Y - s * (y1 + 0.5)
    if f["anchor"] == "right_bottom":
        return CX * 2 - s * (x1 + 1), FLOOR_Y - s * (y1 + 0.5)
    raise ValueError(f["anchor"])


def place_frames(frames, T):
    for f in frames:
        f["s"] = T / f["m"]["sqrtA"]
    is_edge = all(f["anchor"] in ("left_bottom", "right_bottom") for f in frames)
    if is_edge:
        for _ in range(4):
            lo = min(f["s"] * f["bbox"][0] for f in frames)
            hi = max(f["s"] * (f["bbox"][2] + 1) for f in frames)
            union_w = hi - lo
            if union_w <= MAX_W + 0.5:
                break
            shrink = MAX_W / union_w
            T *= shrink
            for f in frames:
                f["s"] *= shrink
    # 1) 머리 크기(√면적) T 정확히 — 저장 래스터 재측정 반복 보정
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
    # 2) edge 앵커 세트는 유니온 가로 중앙 240 정렬, 발끝 X 는 그대로 공유
    if is_edge:
        lo = min(f["s"] * f["bbox"][0] + f["tx"] for f in frames)
        hi = max(f["s"] * (f["bbox"][2] + 1) + f["tx"] for f in frames)
        shift = CX - (lo + hi) / 2.0
        for f in frames:
            f["tx"] += shift
    # 3) head_bottom + head 모드: 머리 중심 X 정확히 240 미세 보정
    for f in frames:
        if f["anchor"] != "head_bottom" or f["m"]["kind"] != "head":
            continue
        for _ in range(8):
            out = warp(f["arr"], f["s"], f["tx"], f["ty"])
            try:
                mm = measure_head_v54(out)
            except SystemExit:
                break
            err = CX - mm["head_cx"]
            if abs(err) < 0.25:
                break
            f["tx"] += err
    return T


def build_all(only=None):
    os.makedirs(OUT_DIR, exist_ok=True)
    log = []
    missing = []
    for sid, cap, mirror, flist in SETS:
        if only and sid not in only:
            continue
        frames = []
        skip = False
        for (out_name, kind, raw, anchor, mode) in flist:
            if kind == "mirror":
                continue
            arr = load_frame(kind, raw)
            if arr is None:
                missing.append((sid, raw))
                skip = True
                break
            m = measure_frame(arr, mode)
            bbox = alpha_bbox(arr)
            frames.append(dict(name=out_name, kind=kind, raw=raw, anchor=anchor, mode=mode,
                               arr=arr, m=m, bbox=bbox, cap=cap))
        if skip:
            continue
        T = compute_T(frames)
        T = place_frames(frames, T)
        for f in frames:
            out = warp(f["arr"], f["s"], f["tx"], f["ty"])
            save_webp(out, f["name"])
        if mirror:
            base = frames[0]["name"]
            a1 = np.array(Image.open(os.path.join(OUT_DIR, base + ".webp")).convert("RGBA"))
            a2 = a1[:, ::-1].copy()
            # 반전 컷의 머리 중심 X 가 1번 컷과 어긋나면(머리가 중심선 밖) 머리 기준으로 미세 이동
            mmode = flist[0][4]
            try:
                c1 = measure_frame(a1, mmode)["cx"]
                c2 = measure_frame(a2, mmode)["cx"]
                shift = int(round(c1 - c2))
                if shift:
                    xs = np.where((a2[..., 3] > 8).any(axis=0))[0]
                    if xs.min() + shift >= 2 and xs.max() + shift <= SIZE - 3:
                        a2 = np.roll(a2, shift, axis=1)
            except SystemExit:
                pass
            save_webp(a2, flist[1][0])
        log.append(f"  {sid:14s} T={T:6.2f}  " + " | ".join(
            f"{f['name'].split('_')[-1]}: s={f['s']:.3f} tx={f['tx']:.1f} ty={f['ty']:.1f}"
            for f in frames))
    return log, missing


# ── 드리프트 측정 ─────────────────────────────────────────────────────────────
def measure_saved(path, mode="head"):
    arr = np.array(Image.open(path).convert("RGBA"))
    x0, y0, x1, y1 = alpha_bbox(arr)
    if mode == "hair":
        h = v53.hair_metrics(arr)
        return dict(ok=False, sqrtA=h["sqrtA"], cx=h["cx"], top=h["top"], bottom=y1, kind="hair")
    if mode == "face":
        h = face_metrics(arr)
        return dict(ok=False, sqrtA=h["sqrtA"], cx=h["cx"], top=h["top"], bottom=y1, kind="face")
    try:
        m = measure_head_v54(arr)
        return dict(ok=True, sqrtA=m["sqrtA"], cx=m["head_cx"], top=m["head_top"],
                    bottom=m["body"][3], kind="head")
    except SystemExit:
        h = v53.hair_metrics(arr)
        return dict(ok=False, sqrtA=h["sqrtA"], cx=h["cx"], top=h["top"], bottom=y1, kind="hair")


def set_def(sid):
    for s in SETS:
        if s[0] == sid:
            return s
    return None


def drift_of(sid):
    sd = set_def(sid)
    cap, mirror, flist = sd[1], sd[2], sd[3]
    modes = {f[0]: f[4] for f in flist}
    if any(not os.path.exists(os.path.join(OUT_DIR, n + ".webp")) for n in modes):
        return None
    ms = [measure_saved(os.path.join(OUT_DIR, n + ".webp"), modes[n]) for n in modes]
    if len(ms) < 2:
        return None
    sc = [m["sqrtA"] for m in ms]
    mean_s = sum(sc) / len(sc)
    return dict(dx=max(m["cx"] for m in ms) - min(m["cx"] for m in ms),
                dy=max(m["top"] for m in ms) - min(m["top"] for m in ms),
                dscale=(max(sc) - min(sc)) / mean_s * 100.0,
                dfloor=max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms),
                meas=("hair" if any(m["kind"] == "hair" for m in ms)
                      else "face" if any(m["kind"] == "face" for m in ms) else "head"),
                mirror=mirror)


def print_drift(only=None):
    print("\n드리프트 (저장된 WebP 재측정) — Δhead_y 는 동작 높이 변화 포함")
    print(f"{'세트':14s} {'Δhead_x':>8s} {'Δhead_y':>8s} {'Δhead_scale':>11s} {'Δfloor_y':>9s}  측정")
    for sid, cap, mirror, flist in SETS:
        if only and sid not in only:
            continue
        d = drift_of(sid)
        if d is None:
            continue
        print(f"{sid:14s} {d['dx']:7.2f}px {d['dy']:7.2f}px {d['dscale']:9.2f}% {d['dfloor']:7.2f}px  "
              f"{d['meas']}{'  (mirror)' if d['mirror'] else ''}")


if __name__ == "__main__":
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    if "--drift" in sys.argv:
        print_drift(only)
        sys.exit(0)
    log, missing = build_all(only)
    print("== v54 21종목 애니메이션 ==")
    for ln in log:
        print(ln)
    if missing:
        print("\n아직 생성 안 된 원본:", missing)
    print_drift(only)
