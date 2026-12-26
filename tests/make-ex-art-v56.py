#!/usr/bin/env python3
"""
CIRCUIT PICK v56 (Patch 1.0.56) — 5종목 2컷 → 4컷 순환 업그레이드
=====================================================================
  bicycle    자전거 복근 운동      : ① 중립(무릎 90° 양굽힘·머리 뒤 손) → ② 한쪽 교차 → ① → ④ 반대쪽 교차
  deadbug    누워서 팔다리 교차    : ① 중립(양팔 수직 90°·양무릎 탁상 90°) → ② 오른팔 overhead → ① → ④ 왼팔 overhead
  heeltouch  누워서 발뒤꿈치 터치  : ① 가운데(양손 허리 옆) → ② 한 손 뒤꿈치 터치 → ① → ④ 반대 손 뒤꿈치 터치
  russian    앉아서 허리 비틀기   : ① 정면 중앙(양손 가슴 앞 모음) → ② 오른쪽 비틀기 → ① → ④ 왼쪽 비틀기
  squatelbow 스쿼트 + 팔꿈치 교차  : ① 스쿼트 중앙(양손 머리 뒤·팔꿈치 벌림) → ② 오른팔꿈치→왼무릎 → ① → ④ 왼팔꿈치→오른무릎

  EX_FRAMES.{id} = [id_1(중립), id_2(한쪽 동작), id_1(중립 재사용), id_3(반대쪽 동작)]

  · 모든 세트: 3장의 고유 프레임(_1·_2·_3)을 480×480 RGBA WebP q90 로 저장
  · 고정 기준 — 머리 중심 X · 머리 크기(√면적) T 일치 · 바닥선 y=450 (알파 최저점)
      - 누운 3/4 자세(bicycle·deadbug·heeltouch)는 머리카락 덩어리 중심 X 를 기준선으로 고정
        (좌우로 길게 누운 그림이라 머리가 가운데 X=240 이 아님 — v54 와 같은 자리)
      - 앉은/선 자세(russian·squatelbow)는 v54 머리(머리카락+얼굴) 중심 X 기준
      - 팔이 머리를 일부 가리는 컷(deadbug_2)은 같은 원본 캔버스에서 편집한 형제 컷이라
        스케일·앵커를 중립 컷에서 그대로 승계 (머리카락 너비로 드리프트 재측정)

입력: build/ex-raw-v56/gen_*.png (images 명령으로 만든 흰 배경 원본) + 기존 img/ex/{russian_1,russian_2,squatelbow_1,squatelbow_2}.webp
출력: img/ex/{bicycle,deadbug,heeltouch,russian,squatelbow}_{1,2,3}.webp

실행: python3 tests/make-ex-art-v56.py
      python3 tests/make-ex-art-v56.py --drift   # 드리프트 표만 출력
"""
import importlib.util
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v56")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
CX = 240.0
FLOOR_Y = 450.0
QUALITY = 90


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v50 = _load("v50", "make-ex-art-v50.py")
v54 = _load("v54", "make-ex-art-v54.py")
v52 = _load("v52", "make-ex-art-v52.py")
v49 = _load("v49", "make-ex-art-v49.py")

# ── 세트 정의 ───────────────────────────────────────────────────────────────
#   anchor: 'hair'  → 머리카락 덩어리 bbox 중심 X (누운 자세 · v56 자체 측정)
#           'head'  → v54 머리(머리카락+얼굴) 중심 X (앉은/선 자세)
#   family: True 면 3컷 모두 같은 원본 캔버스에서 편집된 형제 컷 → 스케일은 중립 컷에서 승계
SETS = [
    dict(id="bicycle", T=99.6, head_x=114.5, anchor="hair", family=True, frames=[
        ("bicycle_1", "raw", "gen_bicycle_neutral_a.png"),
        ("bicycle_2", "raw", "gen_bicycle_cross_a.png"),
        ("bicycle_3", "raw", "gen_bicycle_cross_b.png"),
    ]),
    dict(id="deadbug", T=91.5, head_x=80.0, anchor="hair", family=True, frames=[
        ("deadbug_1", "raw", "gen_deadbug_neutral_a.png"),
        ("deadbug_2", "raw", "gen_deadbug_side_c.png"),   # ② 오른팔(아래 팔) overhead
        ("deadbug_3", "raw", "gen_deadbug_side_a.png"),   # ④ 왼팔(위 팔) overhead
    ]),
    dict(id="heeltouch", T=110.9, head_x=90.0, anchor="hair", family=True, frames=[
        ("heeltouch_1", "raw", "gen_heeltouch_neutral_c.png"),
        ("heeltouch_2", "raw", "gen_heeltouch_touch_a_b.png"),
        ("heeltouch_3", "raw", "gen_heeltouch_touch_b_b.png"),
    ]),
    dict(id="russian", T=136.0, head_x=339.0, anchor="head", family=False, frames=[
        ("russian_1", "raw", "gen_russian_neutral_a.png"),
        ("russian_2", "ex", "russian_1"),
        ("russian_3", "ex", "russian_2"),
    ]),
    dict(id="squatelbow", T=127.35, head_x=240.0, anchor="head", family=False, frames=[
        ("squatelbow_1", "raw", "gen_squatelbow_neutral_a.png"),
        ("squatelbow_2", "ex", "squatelbow_1"),
        ("squatelbow_3", "mirror", "squatelbow_2"),   # 저장된 _2 의 x=240 정확 좌우 미러 (v54 방식)
    ]),
]
FRAME_NAMES = [f[0] for s in SETS for f in s["frames"]]
SET_OF = {f[0]: s for s in SETS for f in s["frames"]}


# ── 불러오기 ─────────────────────────────────────────────────────────────────
def load_raw(fname):
    path = os.path.join(RAW_DIR, fname)
    im = Image.open(path)
    if im.mode == "RGBA":
        return np.array(im.convert("RGBA"))
    arr = np.array(v52.cutout_v52(im))
    ref = np.array(v49.cutout(im))
    if (arr[..., 3] > 8).sum() < (ref[..., 3] > 8).sum() * 0.60:
        print(f"    (fallback cutout for {fname})")
        arr = ref
    return arr


ORIG_DIR = os.path.join(RAW_DIR, "orig_v55")   # v55 시절 원본 백업 (재실행해도 소스가 바뀌지 않게)


def load_existing(name):
    p = os.path.join(ORIG_DIR, name + ".webp")
    if not os.path.exists(p):
        p = os.path.join(OUT_DIR, name + ".webp")
    return np.array(Image.open(p).convert("RGBA"))


def alpha_bbox(arr, thr=40):
    al = arr[..., 3] > thr
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


# ── 머리 측정 (v56) ──────────────────────────────────────────────────────────
def measure_v56(arr, k=1.0):
    """머리카락 덩어리 + 얼굴(피부) 덩어리.
    - v54.measure_head_v54 는 '머리카락이 몸통 위쪽 30% 안' 조건이라
      양팔을 위로 든 deadbug 중립처럼 머리카락이 화면 중간에 있는 컷에서 실패한다.
    - 여기서는 위치 조건 없이 '얼굴 피부가 붙어 있는 가장 큰 검은 덩어리'를 머리카락으로 고른다.
    - hair_cx / hair_top / hair_w  는 팔이 머리를 일부 가려도 안정적(가로 위치·너비).
    - sqrtA = sqrt(머리카락 면적 + 얼굴 면적).
    k = 480/1024 스케일 보정 (작은 이미지에서 최소 면적 문턱용)
    """
    a = arr.astype(np.int32)
    al = (a[..., 3] > 40).astype(np.uint8)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    L = 0.299 * r + 0.587 * g + 0.114 * b
    dark = ((L < 100) & (al > 0)).astype(np.uint8)
    hair_o = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hair_o, 8)
    skin = ((al > 0) & (r > 170) & (r - b > 50) & (g - b > 20) & (r > g + 15)).astype(np.uint8)
    skin_o = cv2.morphologyEx(skin, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n2, lab2, stats2, _ = cv2.connectedComponentsWithStats(skin_o, 8)
    min_hair = max(60, int(500 * k * k))
    min_face = max(50, int(400 * k * k))
    best = None
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area < min_hair:
            continue
        hx, hy, hw, hh = map(int, stats[i, :4])
        hcx, hcy = hx + hw / 2.0, hy + hh / 2.0
        face = None
        for j in range(1, n2):
            area2 = int(stats2[j, cv2.CC_STAT_AREA])
            if area2 < min_face:
                continue
            x, y, w, h = map(int, stats2[j, :4])
            ox = min(hx + hw, x + w) - max(hx, x)
            if ox < 0.35 * min(hw, w):
                continue
            if y < hy - 0.25 * hh or y > hy + 1.25 * hh:
                continue
            cx2, cy2 = x + w / 2.0, y + h / 2.0
            dist = ((cx2 - hcx) ** 2 + (cy2 - hcy) ** 2) ** 0.5
            score = area2 - dist * 8
            if face is None or score > face[0]:
                face = (score, j, area2, x, y, w, h)
        if face is None:
            continue
        _, j, area2, fx, fy, fw, fh = face
        ux0, uy0 = min(hx, fx), min(hy, fy)
        ux1, uy1 = max(hx + hw, fx + fw), max(hy + hh, fy + fh)
        cand = dict(
            hair=(hx, hy, hw, hh), face=(fx, fy, fw, fh),
            hair_cx=float(hx + hw / 2.0), hair_top=int(hy), hair_w=int(hw),
            head_cx=float((ux0 + ux1) / 2.0),
            sqrtA=float((area + area2) ** 0.5),
            head_top=int(uy0),
        )
        if best is None or (area + area2) > best["_area"]:
            cand["_area"] = area + area2
            best = cand
    if best is None:
        raise SystemExit("head not found (v56)")
    best.pop("_area", None)
    return best


def measure_head_dispatch(arr, anchor, k=1.0):
    if anchor == "hair":
        return measure_v56(arr, k=k)
    m = v54.measure_head_v54(arr)
    m = dict(m)
    m["hair_cx"] = m["head_cx"]
    m["hair_w"] = int(m["head"][2])
    m["hair_top"] = int(m["head"][1])
    return m


def warp(arr, s, tx, ty):
    return v50.warp_pm(arr, s, tx, ty)


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


# ── 배치 ─────────────────────────────────────────────────────────────────────
def place_set(sd, log):
    """세트 1개의 3컷을 배치·저장. 반환: 프레임별 배치 로그."""
    anchor = sd["anchor"]
    T, HX = sd["T"], sd["head_x"]
    # 1) 모든 소스를 메모리로 먼저 읽는다 (출력이 기존 파일을 덮어쓰기 전에!)
    loaded = []
    mirrors = []
    for out_name, kind, src in sd["frames"]:
        if kind == "mirror":
            mirrors.append((out_name, src))
            continue
        arr = load_raw(src) if kind == "raw" else load_existing(src)
        m = measure_head_dispatch(arr, anchor, 1.0)
        x0, y0, x1, y1 = alpha_bbox(arr)
        loaded.append(dict(name=out_name, arr=arr, m=m, bbox=(x0, y0, x1, y1)))

    # 2) 스케일 s
    if sd["family"]:
        ref = loaded[0]
        s = T / ref["m"]["sqrtA"]
        # 저장 래스터 재측정 보정 (neutral 컷 기준)
        for _ in range(8):
            tx = HX - s * (ref["m"]["hair_cx"] if anchor == "hair" else ref["m"]["head_cx"])
            ty = FLOOR_Y - s * (ref["bbox"][3] + 0.5)
            mo = measure_v56(warp(ref["arr"], s, tx, ty), k=SIZE / 1024.0)
            ratio = T / mo["sqrtA"]
            if abs(ratio - 1.0) < 0.0015:
                break
            s *= ratio
        for f in loaded:
            f["s"] = s
    else:
        for f in loaded:
            s = T / f["m"]["sqrtA"]
            for _ in range(8):
                tx = HX - s * f["m"]["head_cx"]
                ty = FLOOR_Y - s * (f["bbox"][3] + 0.5)
                mo = measure_head_dispatch(warp(f["arr"], s, tx, ty), anchor, k=SIZE / 1024.0)
                ratio = T / mo["sqrtA"]
                if abs(ratio - 1.0) < 0.0015:
                    break
                s *= ratio
            f["s"] = s

    # 3) 프레임별 tx (머리 중심 X 고정) · ty (바닥 450 고정)
    out = []
    for f in loaded:
        s = f["s"]
        key = "hair_cx" if anchor == "hair" else "head_cx"
        tx = HX - s * f["m"][key]
        ty = FLOOR_Y - s * (f["bbox"][3] + 0.5)
        # 저장 래스터에서 머리 중심 X 미세 보정
        for _ in range(6):
            img = warp(f["arr"], s, tx, ty)
            mm = measure_head_dispatch(img, anchor, k=SIZE / 1024.0)
            err = HX - mm[key]
            if abs(err) < 0.2:
                break
            tx += err
        img = warp(f["arr"], s, tx, ty)
        save_webp(img, f["name"])
        bx = alpha_bbox(img)
        out.append((f["name"], s, tx, ty, bx))
        log.append(f"  {f['name']:14s} s={s:.4f} tx={tx:6.2f} ty={ty:6.2f} bbox=({bx[0]},{bx[1]})-({bx[2]},{bx[3]})")
    # 4) 미러 컷 — 이미 저장된 컷을 x=240 기준 정확히 좌우 반전 (v54/v55 방식)
    for out_name, src_name in mirrors:
        a = np.array(Image.open(os.path.join(OUT_DIR, src_name + ".webp")).convert("RGBA"))
        b = a[:, ::-1].copy()
        try:
            cm = measure_head_dispatch(b, anchor, k=SIZE / 1024.0)["head_cx" if anchor == "head" else "hair_cx"]
            shift = int(round(HX - cm))
            if shift:
                xs = np.where((b[..., 3] > 8).any(axis=0))[0]
                if xs.min() + shift >= 2 and xs.max() + shift <= SIZE - 3:
                    b = np.roll(b, shift, axis=1)
        except SystemExit:
            pass
        save_webp(b, out_name)
        bx = alpha_bbox(b)
        log.append(f"  {out_name:14s} mirror({src_name}) x={HX:.1f} bbox=({bx[0]},{bx[1]})-({bx[2]},{bx[3]})")
    return out


def build():
    os.makedirs(OUT_DIR, exist_ok=True)
    log = []
    for sd in SETS:
        log.append(f"[{sd['id']}] T={sd['T']} head_x={sd['head_x']} anchor={sd['anchor']}")
        place_set(sd, log)
    return log


# ── 드리프트 측정 (저장된 WebP 재측정) ───────────────────────────────────────
def measure_saved(name):
    arr = np.array(Image.open(os.path.join(OUT_DIR, name + ".webp")).convert("RGBA"))
    bx = alpha_bbox(arr)
    m = measure_v56(arr, k=SIZE / 1024.0)
    return dict(name=name, hair_cx=m["hair_cx"], hair_w=m["hair_w"], hair_top=m["hair_top"],
                sqrtA=m["sqrtA"], head_cx=m["head_cx"], top=m["hair_top"],
                bottom=bx[3], bbox=bx, w=bx[2] - bx[0] + 1, h=bx[3] - bx[1] + 1)


def drift_set(sd):
    ms = [measure_saved(f[0]) for f in sd["frames"]]
    sc = [m["sqrtA"] for m in ms]
    ww = [m["hair_w"] for m in ms]
    mean_s = sum(sc) / len(sc)
    key = "hair_cx" if sd["anchor"] == "hair" else "head_cx"
    xs = [m[key] for m in ms]
    # v54 머리(√면적) 측정이 가능한 컷은 별도로
    return dict(
        id=sd["id"], anchor=sd["anchor"],
        dx=max(xs) - min(xs),
        dscale=(max(sc) - min(sc)) / mean_s * 100.0,
        dscale_w=(max(ww) - min(ww)) / (sum(ww) / len(ww)) * 100.0,
        dfloor=max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms),
        dtop=max(m["top"] for m in ms) - min(m["top"] for m in ms),
        per=ms, key=key,
    )


def print_drift():
    print("\n5종목 × 3컷 드리프트 (저장된 WebP 재측정)")
    print(f"{'세트':12s} {'Δhead_x':>8s} {'Δscale':>8s} {'Δhair_w':>8s} {'Δfloor_y':>8s} {'Δhead_top':>9s}  기준")
    for sd in SETS:
        d = drift_set(sd)
        print(f"{d['id']:12s} {d['dx']:7.2f}px {d['dscale']:7.2f}% {d['dscale_w']:7.2f}% {d['dfloor']:7.2f}px {d['dtop']:8.2f}px  {d['anchor']}")
        for p in d["per"]:
            print(f"      {p['name']:14s} x={p[d['key']]:6.2f} sqrtA={p['sqrtA']:6.2f} hair_w={p['hair_w']:3d} "
                  f"top={p['top']:3d} bottom={p['bottom']:3d} bbox_w={p['w']:3d} bbox_h={p['h']:3d}")


if __name__ == "__main__":
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    log = build()
    print("== v56 5종목 4컷 사이클 ==")
    for ln in log:
        print(ln)
    print_drift()
