#!/usr/bin/env python3
"""
CIRCUIT PICK v62 (Patch 1.0.62) — bicycle (자전거 복근 운동) 진짜 양발 교차 페달링 2컷
=====================================================================================
사용자 피드백 (IMG_3265.jpg): "자전거운동도 발 교차되어야지 위아래 왔다갔다 하면안되지 영상 참조해서해"

  - 기존 v56 bicycle: _1 중립(두 무릎 90° 나란히) → _2(발이 위로 솟음) → _1 → _3(발이 또 비슷하게 위로)
    ⇒ 두 발이 같이 위아래로 까딱거리는 것처럼 보였음.
  - v62: 클래식 bicycle crunch 자세 — 한쪽 무릎은 가슴으로 바싹 접고, 반대 다리는 바닥 위로 길게 쭉 뻗기.
      bicycle_1 (Pose A): 가까운(앞)다리 무릎 가슴으로 접힘(정강이 뒤로 완전히 접혀 발 안 보임)
                           + 먼(뒤)다리 오른쪽으로 길게 쭉 뻗어 바닥 위 낮게
      bicycle_2 (Pose B): 먼(뒤)다리 무릎 가슴으로 접힘 + 가까운(앞)다리 오른쪽으로 길게 쭉 뻗어 바닥 위 낮게
    ⇒ EX_FRAMES.bicycle = [bicycle_1, bicycle_2] 2컷 반복 (480ms) — 무릎 접힘↔쭉 뻗음이 번갈아 교차

  - 고정 기준: v56 bicycle 과 같은 잠금값 (머리카락 중심 X=114.5 · 머리크기 √A T=99.6 · 바닥선 y=450)
    같은 중립 원본에서 다리만 고친 형제 컷 → 공유 스케일 s (family=True).

입력: build/ex-raw-v62/gen_bicycle_v62_A_c.png · gen_bicycle_v62_B_c.png (images 편집 원본, 1024×1024 흰 배경)
출력: img/ex/bicycle_1.webp · img/ex/bicycle_2.webp

실행: python3 tests/make-ex-art-v62.py
      python3 tests/make-ex-art-v62.py --drift
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v62")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
FLOOR_Y = 450.0
QUALITY = 90

# v56 bicycle 과 동일한 잠금값
HX = 114.5
T = 99.6
FRAMES = [
    ("bicycle_1", "gen_bicycle_v62_A_c.png"),   # ① 가까운 다리 무릎 접기 + 먼 다리 쭉
    ("bicycle_2", "gen_bicycle_v62_B_c.png"),   # ② 먼 다리 무릎 접기 + 가까운 다리 위로 쭉
]


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v56 = _load("v56", "make-ex-art-v56.py")
v54 = v56.v54
v52 = v56.v52
v49 = v56.v49


def load_cut(path):
    im = Image.open(path)
    if im.mode == "RGBA":
        return np.array(im.convert("RGBA"))
    arr = np.array(v52.cutout_v52(im))
    ref = np.array(v49.cutout(im))
    if (arr[..., 3] > 8).sum() < (ref[..., 3] > 8).sum() * 0.60:
        arr = ref
    return arr


def alpha_bbox(arr, thr=40):
    al = arr[..., 3] > thr
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


def measure(arr):
    return v56.measure_v56(arr, k=SIZE / 1024.0)


def build(log=None):
    loaded = []
    for out_name, raw in FRAMES:
        arr = load_cut(os.path.join(RAW_DIR, raw))
        loaded.append(dict(name=out_name, raw=raw, arr=arr, m=measure(arr), bbox=alpha_bbox(arr)))

    # 공유 스케일 — 1번 컷(A)에서 T=99.6 으로 보정 (v56 family=True 방식)
    ref = loaded[0]
    s = T / ref["m"]["sqrtA"]
    for _ in range(8):
        tx = HX - s * ref["m"]["hair_cx"]
        ty = FLOOR_Y - s * (ref["bbox"][3] + 0.5)
        mo = measure(v54.warp(ref["arr"], s, tx, ty))
        ratio = T / mo["sqrtA"]
        if abs(ratio - 1.0) < 0.0015:
            break
        s *= ratio

    # 공유 ty — 두 컷 모두 바닥선 y=450
    ty = FLOOR_Y - s * (ref["bbox"][3] + 0.5)
    for _ in range(6):
        err = FLOOR_Y - alpha_bbox(v54.warp(ref["arr"], s, 0.0, ty))[3]
        if err == 0:
            break
        ty += err
    # 공유 tx — 두 컷 모두 머리카락 중심 X=114.5 · 머리크기(√A) 일치 (안티앨리어스 1px 양자화 보정)
    tx0 = HX - s * ref["m"]["hair_cx"]
    best = None
    for i in range(-40, 41):
        tx = tx0 + i * 0.01
        ms = [measure(v54.warp(f["arr"], s, tx, ty)) for f in loaded]
        if any(abs(mm["hair_cx"] - HX) > 0.01 for mm in ms):
            continue
        d = max(mm["sqrtA"] for mm in ms) - min(mm["sqrtA"] for mm in ms)
        if best is None or d < best[0] - 1e-9:
            best = (d, tx)
    tx = best[1] if best is not None else tx0

    for f in loaded:
        img = v54.warp(f["arr"], s, tx, ty)
        save_webp(img, f["name"])
        bx = alpha_bbox(img)
        if log is not None:
            log.append(f"  {f['name']:10s} src={f['raw']:26s} s={s:.5f} tx={tx:7.2f} ty={ty:6.2f} bbox=({bx[0]},{bx[1]})-({bx[2]},{bx[3]})")
    return s


def measure_saved(name):
    arr = np.array(Image.open(os.path.join(OUT_DIR, name + ".webp")).convert("RGBA"))
    bx = alpha_bbox(arr)
    m = measure(arr)
    return dict(name=name, hair_cx=m["hair_cx"], hair_w=m["hair_w"], hair_top=m["hair_top"],
                sqrtA=m["sqrtA"], head_cx=m["head_cx"], top=m["hair_top"],
                bottom=bx[3], bbox=bx, w=bx[2] - bx[0] + 1, h=bx[3] - bx[1] + 1)


def drift():
    ms = [measure_saved(n) for n, _ in FRAMES]
    sc = [m["sqrtA"] for m in ms]
    mean_s = sum(sc) / len(sc)
    xs = [m["hair_cx"] for m in ms]
    return dict(
        dx=max(xs) - min(xs),
        dscale=(max(sc) - min(sc)) / mean_s * 100.0,
        dfloor=max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms),
        dtop=max(m["top"] for m in ms) - min(m["top"] for m in ms),
        per=ms,
    )


def print_drift():
    d = drift()
    print("\n[bicycle] v62 2컷 드리프트 (저장된 WebP 재측정)")
    print(f"  Δhair_x={d['dx']:.2f}px  Δscale(√A)={d['dscale']:.2f}%  Δfloor_y={d['dfloor']:.2f}px  Δhead_top={d['dtop']:.2f}px")
    for p in d["per"]:
        print(f"      {p['name']:12s} hair_x={p['hair_cx']:7.2f} sqrtA={p['sqrtA']:6.2f} hair_w={p['hair_w']:3d} "
              f"top={p['top']:3d} bottom={p['bottom']:3d} bbox_w={p['w']:3d} bbox_h={p['h']:3d}")


if __name__ == "__main__":
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    log = []
    build(log)
    print("== v62 bicycle 2컷 (양발 교차 페달) ==")
    for ln in log:
        print(ln)
    print_drift()
