#!/usr/bin/env python3
"""
CIRCUIT PICK v60 (Patch 1.0.60) — 사범님 실제 영상 기준 막기 3종 4컷 · 드롭 스쿼트 점프 · 플랭크 다리 벌려 뛰기
=====================================================================================================
사용자 지적:
  · 아래막기·몸통막기·얼굴막기는 사범님 실제 시범 영상(downloads/blocks_ref/*.png 6장) 자세와 달랐다
    → 준비동작(prep) → 막기(block) → 반대쪽 미러(prep) → 반대쪽 미러(block) 4컷 순환
  · 드롭 스쿼트는 "발 모았다 벌려 앉으며 바닥 찍고 점프" — 점프 컷이 없었다 → 3컷 [_1 서기 → _2 드롭 스쿼트 → _3 공중 점프]
  · 플랭크 다리 벌려 뛰기는 곧게 선 하이 플랭크라 쪼그려 앉은 개구리 다리 벌리기처럼 보였다
    → plank.webp 와 같은 3/4 팔뚝 플랭크로 다시: _1 다리 모아 ↔ _2 다리 활짝 벌려

  1) lowblock (아래막기) · midblock (몸통막기) · highblock (얼굴막기) — 각 4컷
       · EX_FRAMES.lowblock  = [lowblock_1,  lowblock_2,  lowblock_3,  lowblock_4 ]
       · EX_FRAMES.midblock  = [midblock_1,  midblock_2,  midblock_3,  midblock_4 ]
       · EX_FRAMES.highblock = [highblock_1, highblock_2, highblock_3, highblock_4]
       · _1 예비동작(prep) → _2 막기 완성(block) → _3 = _1 x=240 정확 미러 → _4 = _2 x=240 정확 미러
       · 여섯 장 모두 같은 base_stand.png(스쿼트 서기 정면)에서 팔만 바꾼 형제 컷 + 사범님 영상 6프레임을 자세 참고로
         → 한 벌의 공유 변환(s·tx·ty)으로 배치: 머리 중심 X=240.00 · 머리 √면적 T · 바닥선 y=450 그대로
       · raw 좌표계: 1024×1024, 몸통·머리·발 위치 동일 (bbox y 39~962)
  2) dropsquat (드롭 스쿼트) — 2컷 → 3컷
       · _1 좁게 서기(허리손)          ← build/ex-raw-v54/dropsquat_1.png (v54 원본에서 다시 배치 — T 를 _2 와 일치)
       · _2 넓게 앉아 손 바닥 찍기      ← 기존 img/ex/dropsquat_2.webp 그대로 (손대지 않음)
       · _3 공중으로 힘차게 점프 (양팔 위로 쭉 · 무릎 굽혀 발이 바닥에서 ~50px 떠 있음) ← gen_dropsquat3_b.png (1024)
  3) plankjack (플랭크 다리 벌려 뛰기) — 2컷, plank.webp 와 같은 3/4 팔뚝(전완) 플랭크
       · _1 전완 플랭크 · 두 발 모아   ← gen_plankjack1_a.png (1024)
       · _2 전완 플랭크 · 두 다리 활짝 벌려 ← gen_plankjack2_c.png (1024)
       · 머리 중심 X=376 · 머리 √면적 125 · 바닥선 y=450 — 머리·몸통·팔은 그대로, 다리 영역만 바뀜

입력: build/ex-raw-v60/gen_*.png (images 명령, 흰 배경) · build/ex-raw-v54/dropsquat_1.png · img/ex/dropsquat_2.webp(그대로)
출력: img/ex/{lowblock,midblock,highblock}_{1..4}.webp · dropsquat_1·_3.webp · plankjack_1·_2.webp (480×480 RGBA WebP q90)

실행: python3 tests/make-ex-art-v60.py
      python3 tests/make-ex-art-v60.py --drift
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v60")
RAW54_DIR = os.path.join(ROOT, "build", "ex-raw-v54")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
CX = 240.0
FLOOR_Y = 450.0
STAND_H = 432.0
QUALITY = 90


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v54 = _load("v54", "make-ex-art-v54.py")
v52 = _load("v52", "make-ex-art-v52.py")
v49 = _load("v49", "make-ex-art-v49.py")

# ── 세트 정의 ────────────────────────────────────────────────────────────────
# blocks: (id, [(frame_name, raw_file), ...]) — _1 예비 → _2 완성 → _3 = _1 미러 → _4 = _2 미러
BLOCKS = [
    ("lowblock", [("lowblock_1", "gen_lowprep_b.png"), ("lowblock_2", "gen_lowblock_c.png")]),
    ("midblock", [("midblock_1", "gen_midprep_a.png"), ("midblock_2", "gen_midblock_a.png")]),
    ("highblock", [("highblock_1", "gen_highprep_a.png"), ("highblock_2", "gen_highblock_a.png")]),
]
BLOCK_REF = "gen_lowprep_b.png"          # 6장 공통 좌표 기준 (몸통·머리·발 위치 동일)
DROP_T = None                            # dropsquat_2.webp 의 머리 √면적을 그대로 T 로 사용
DROP_JUMP_T = 102.3                      # 점프 컷 T (102.3 → 머리 bbox 짝수 폭 → 측정 중심 X 240.00 · √A 차 0.22%)
DROP_JUMP_TOP = 12.0                     # 점프 컷 bbox 꼭대기 y (발이 바닥선 450 위로 떠 보이게)
PJ_T = 125.0                             # 플랭크 다리 벌려 뛰기 머리 √면적 (plank 계열 크기)
PJ_LEFT = 23.0                           # 가장 왼쪽(발끝) x — pushup 계열과 같은 여백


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


def load_raw54(fname):
    im = Image.open(os.path.join(RAW54_DIR, fname))
    return np.array(v52.cutout_v52(im))


def alpha_bbox(arr, thr=40):
    al = arr[..., 3] > thr
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


def measure(arr):
    return v54.measure_head_v54(arr)


def warp(arr, s, tx, ty):
    return v54.warp(arr, s, tx, ty)


# ── 배치 ─────────────────────────────────────────────────────────────────────
def fit(arr, T, HX, floor=None, top=None):
    """머리 √면적 = T · 머리 중심 X = HX · (바닥 bbox bottom = floor 또는 bbox top = top) 로 배치."""
    m = measure(arr)
    bbox = alpha_bbox(arr)
    s = T / m["sqrtA"]
    tx = HX - s * m["head_cx"]
    ty = (floor - s * (bbox[3] + 0.5)) if floor is not None else (top - s * bbox[1])
    for _ in range(10):
        out = warp(arr, s, tx, ty)
        mo = measure(out)
        ratio = T / mo["sqrtA"]
        if abs(ratio - 1.0) < 0.0008:
            break
        s *= ratio
        tx = HX - s * m["head_cx"]
        ty = (floor - s * (bbox[3] + 0.5)) if floor is not None else (top - s * bbox[1])
    for _ in range(14):
        out = warp(arr, s, tx, ty)
        mo = measure(out)
        bo = alpha_bbox(out)
        ex = HX - mo["head_cx"]
        ey = (floor - bo[3]) if floor is not None else (top - bo[1])
        if abs(ex) < 0.01 and abs(ey) < 0.01:
            break
        tx += ex
        ty += ey
    # 마지막 스냅 — 측정값이 0.5px 단위로 튀므로 HX·바닥을 정확히 맞는 오프셋을 고른다
    best = None
    for off in (0.0, -0.25, 0.25, -0.5, 0.5, -0.125, 0.125, -0.75, 0.75):
        out = warp(arr, s, tx + off, ty)
        mo = measure(out)
        bo = alpha_bbox(out)
        okx = mo["head_cx"] == HX
        oky = (bo[3] == floor) if floor is not None else (bo[1] == top)
        if okx and oky:
            err = abs(mo["sqrtA"] - T)
            if best is None or err < best[0]:
                best = (err, tx + off)
    if best is not None:
        tx = best[1]
    return s, tx, ty


def mirror_stable(arr, s, tx, ty, HX, floor=FLOOR_Y):
    """미러(_3 = _1[:, ::-1]) 뒤에도 측정 머리 중심 X 가 같도록 tx 미세 탐색."""
    for off in (0.0, 0.5, -0.5, 0.25, -0.25, 0.75, -0.75, 1.0, -1.0, 0.375, -0.375, 0.625, -0.625):
        t = tx + off
        out = warp(arr, s, t, ty)
        c1 = measure(out)["head_cx"]
        c2 = measure(out[:, ::-1].copy())["head_cx"]
        if c1 == c2 and c1 == HX and alpha_bbox(out)[3] == floor:
            return t
    return tx


# ── 1) 막기 3종 4컷 ──────────────────────────────────────────────────────────
def build_blocks(log):
    ref = load_raw(BLOCK_REF)
    m0 = measure(ref)
    b0 = alpha_bbox(ref)
    h = b0[3] - b0[1] + 1
    T = m0["sqrtA"] * (STAND_H / h)                  # standing height 432 → top ≈ 18
    s, tx, ty = fit(ref, T, CX, floor=FLOOR_Y)
    tx = mirror_stable(ref, s, tx, ty, CX)
    out0 = warp(ref, s, tx, ty)
    m1 = measure(out0)
    log.append(f"  shared   T={T:6.2f} s={s:.5f} tx={tx:7.2f} ty={ty:6.2f} ref_cx={m1['head_cx']:.2f} ref_sqrtA={m1['sqrtA']:.2f} bbox={alpha_bbox(out0)}")
    for sid, frames in BLOCKS:
        arrs = {}
        for nm, raw in frames:
            arr = ref if raw == BLOCK_REF else load_raw(raw)
            out = warp(arr, s, tx, ty)
            save_webp(out, nm)
            arrs[nm] = out
            mm = measure(out)
            bx = alpha_bbox(out)
            log.append(f"  {nm:12s} raw={raw:20s} cx={mm['head_cx']:7.2f} sqrtA={mm['sqrtA']:6.2f} top={mm['head_top']:3d} bbox={bx}")
        # 미러 컷: x=240 정확 반전 (480 캔버스 중심선 239.5)
        for nm, src in ((frames[0][0][:-1] + "3", frames[0][0]), (frames[1][0][:-1] + "4", frames[1][0])):
            mir = arrs[src][:, ::-1].copy()
            save_webp(mir, nm)
            mm = measure(mir)
            mm_src = measure(arrs[src])
            bx = alpha_bbox(mir)
            log.append(f"  {nm:12s} = mirror({src})   cx={mm['head_cx']:7.2f} (src {mm_src['head_cx']:.2f}) sqrtA={mm['sqrtA']:6.2f} (src {mm_src['sqrtA']:.2f}) bbox={bx}")
    return T


# ── 2) 드롭 스쿼트 3컷 ───────────────────────────────────────────────────────
def build_dropsquat(log):
    d2 = np.array(Image.open(os.path.join(OUT_DIR, "dropsquat_2.webp")).convert("RGBA"))
    m2 = measure(d2)
    T = m2["sqrtA"]                                   # dropsquat_2 그대로 (102.49)
    # _1: 서기 (v54 원본 raw 에서 다시 배치 — T·바닥선을 _2 와 똑같이)
    r1 = load_raw54("dropsquat_1.png")
    s1, tx1, ty1 = fit(r1, T, CX, floor=FLOOR_Y)
    o1 = warp(r1, s1, tx1, ty1)
    save_webp(o1, "dropsquat_1")
    m1 = measure(o1)
    log.append(f"  dropsquat_1  raw=v54/dropsquat_1.png  s={s1:.5f} tx={tx1:7.2f} ty={ty1:6.2f} cx={m1['head_cx']:.2f} sqrtA={m1['sqrtA']:.2f} top={m1['head_top']} bbox={alpha_bbox(o1)}")
    log.append(f"  dropsquat_2  (그대로 유지)            cx={m2['head_cx']:.2f} sqrtA={m2['sqrtA']:.2f} top={m2['head_top']} bbox={alpha_bbox(d2)}")
    # _3: 공중 점프
    r3 = load_raw("gen_dropsquat3_b.png")
    s3, tx3, ty3 = fit(r3, DROP_JUMP_T, CX, top=DROP_JUMP_TOP)
    o3 = warp(r3, s3, tx3, ty3)
    save_webp(o3, "dropsquat_3")
    m3 = measure(o3)
    b3 = alpha_bbox(o3)
    log.append(f"  dropsquat_3  raw=gen_dropsquat3_b.png   s={s3:.5f} tx={tx3:7.2f} ty={ty3:6.2f} cx={m3['head_cx']:.2f} sqrtA={m3['sqrtA']:.2f} top={m3['head_top']} bbox={b3}  lift={int(FLOOR_Y - b3[3])}px")
    return T


# ── 3) 플랭크 다리 벌려 뛰기 2컷 ─────────────────────────────────────────────
def build_plankjack(log):
    r1 = load_raw("gen_plankjack1_a.png")
    r2 = load_raw("gen_plankjack2_c.png")
    m1 = measure(r1)
    b1 = alpha_bbox(r1)
    # 머리 √면적 T 일 때 가장 왼쪽(발끝) x 가 PJ_LEFT 에 오도록 머리 중심 HX 를 정한다
    s0 = PJ_T / m1["sqrtA"]
    HX = PJ_LEFT - s0 * b1[0] + s0 * m1["head_cx"]
    HX = round(HX * 2) / 2.0
    s1, tx1, ty1 = fit(r1, PJ_T, HX, floor=FLOOR_Y)
    o1 = warp(r1, s1, tx1, ty1)
    save_webp(o1, "plankjack_1")
    mo1 = measure(o1)
    log.append(f"  plankjack_1  raw=gen_plankjack1_a.png  s={s1:.5f} tx={tx1:7.2f} ty={ty1:6.2f} cx={mo1['head_cx']:.2f} sqrtA={mo1['sqrtA']:.2f} top={mo1['head_top']} bbox={alpha_bbox(o1)}")
    # _2: 같은 변환(s·tx·ty) 한 벌 — 머리·몸통·바닥 그대로, 다리만 벌려
    o2 = warp(r2, s1, tx1, ty1)
    for _ in range(8):
        m2 = measure(o2)
        ex = mo1["head_cx"] - m2["head_cx"]
        b2 = alpha_bbox(o2)
        ey = FLOOR_Y - b2[3]
        if abs(ex) < 0.01 and ey == 0:
            break
        tx1 += ex
        ty1 += ey
        o1 = warp(r1, s1, tx1, ty1)
        mo1 = measure(o1)
        o2 = warp(r2, s1, tx1, ty1)
    save_webp(o1, "plankjack_1")
    save_webp(o2, "plankjack_2")
    mo1 = measure(o1)
    mo2 = measure(o2)
    log.append(f"  plankjack_1  (확정)                   s={s1:.5f} tx={tx1:7.2f} ty={ty1:6.2f} cx={mo1['head_cx']:.2f} sqrtA={mo1['sqrtA']:.2f} top={mo1['head_top']} bbox={alpha_bbox(o1)}")
    log.append(f"  plankjack_2  raw=gen_plankjack2_c.png  s={s1:.5f} tx={tx1:7.2f} ty={ty1:6.2f} cx={mo2['head_cx']:.2f} sqrtA={mo2['sqrtA']:.2f} top={mo2['head_top']} bbox={alpha_bbox(o2)}")
    return HX


def build():
    os.makedirs(OUT_DIR, exist_ok=True)
    log = []
    log.append("[blocks]")
    build_blocks(log)
    log.append("[dropsquat]")
    build_dropsquat(log)
    log.append("[plankjack]")
    build_plankjack(log)
    return log


# ── 드리프트 측정 (저장된 WebP 재측정) ───────────────────────────────────────
def saved(name):
    arr = np.array(Image.open(os.path.join(OUT_DIR, name + ".webp")).convert("RGBA"))
    bx = alpha_bbox(arr)
    try:
        m = measure(arr)
        return dict(name=name, cx=m["head_cx"], sqrtA=m["sqrtA"], top=m["head_top"], chin=m["chin"],
                    bottom=bx[3], top_px=bx[1], x0=bx[0], x1=bx[2], ok=True)
    except SystemExit:
        return dict(name=name, cx=float("nan"), sqrtA=float("nan"), top=-1, chin=-1,
                    bottom=bx[3], top_px=bx[1], x0=bx[0], x1=bx[2], ok=False)


def jaw_metrics(arr):
    """팔이 이마를 가린 컷(highblock_2·_4)용 — 얼굴 피부의 아래쪽(턱·입 주변)만의 중심 X."""
    a = arr.astype(np.int32)
    al = (a[..., 3] > 40).astype(np.uint8)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    skin = ((al > 0) & (r > 170) & (r - b > 50) & (g - b > 20) & (r > g + 15)).astype(np.uint8)
    import cv2
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(skin, 8)
    best = None
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        y = int(stats[i, cv2.CC_STAT_TOP])
        if area >= 400 and y < 260:
            if best is None or area > best[0]:
                best = (area, i)
    area, i = best
    x, y, w, h = map(int, stats[i, :4])
    band = skin[y + int(h * 0.55):y + h, :]
    ys, xs = np.where(band > 0)
    return dict(jaw_cx=float((xs.min() + xs.max() + 1) / 2.0), jaw_w=int(xs.max() - xs.min() + 1),
                face_w=int(w), face_h=int(h))


def drift():
    out = {}
    for sid, names in (("lowblock", ["lowblock_1", "lowblock_2", "lowblock_3", "lowblock_4"]),
                       ("midblock", ["midblock_1", "midblock_2", "midblock_3", "midblock_4"]),
                       ("highblock", ["highblock_1", "highblock_2", "highblock_3", "highblock_4"]),
                       ("dropsquat", ["dropsquat_1", "dropsquat_2", "dropsquat_3"]),
                       ("plankjack", ["plankjack_1", "plankjack_2"])):
        ms = [saved(n) for n in names]
        for m in ms:
            arr = np.array(Image.open(os.path.join(OUT_DIR, m["name"] + ".webp")).convert("RGBA"))
            try:
                m.update(jaw_metrics(arr))
            except Exception:
                m.update(jaw_cx=float("nan"), jaw_w=-1, face_w=-1, face_h=-1)
        xs = [m["cx"] for m in ms]
        sc = [m["sqrtA"] for m in ms]
        out[sid] = dict(per=ms,
                        dx=max(xs) - min(xs),
                        dscale=(max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0,
                        dtop=max(m["top"] for m in ms) - min(m["top"] for m in ms),
                        dfloor=max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms))
    return out


def print_drift():
    d = drift()
    for sid in ("lowblock", "midblock", "highblock", "dropsquat", "plankjack"):
        q = d[sid]
        print(f"\n[{sid}]  Δx={q['dx']:.2f}px  Δscale(√A)={q['dscale']:.2f}%  Δtop={q['dtop']:.2f}px  Δfloor={q['dfloor']:.2f}px")
        for p in q["per"]:
            print(f"   {p['name']:14s} cx={p['cx']:7.2f}  √A={p['sqrtA']:6.2f}  top={p['top']:3d}  bottom={p['bottom']:3d}  "
                  f"x={p['x0']:3d}~{p['x1']:3d}  jaw_cx={p['jaw_cx']:6.1f} jaw_w={p['jaw_w']:3d} face_w={p['face_w']:3d}")


if __name__ == "__main__":
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    log = build()
    print("== v60 ==")
    for ln in log:
        print(ln)
    print_drift()
