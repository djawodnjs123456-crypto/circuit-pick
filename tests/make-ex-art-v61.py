#!/usr/bin/env python3
"""
CIRCUIT PICK v61 (Patch 1.0.61) — deadbug_2 (누워서 팔다리 교차 ②번) 다리 겹침 수정
====================================================================================================
사용자 피드백: "2번에 다리 겹쳤다" (cp-v59-sheet.png ③ 누워서 팔다리 교차 ② deadbug_2.webp)

  - 기존 gen_dbg_2_a.png: ② 컷에서 탁상(90°) 굽힌 다리 위에 발이 두 개 겹쳐 그려지고 내려온 다리와
    뒤엉켜 있는 그림 오류.
  - 새 원본 gen_dbg_2_b.png (build/ex-raw-v61): 먼(뒤)다리 탁상 90° 굽힘(발 1개) · 앞(근)다리 바닥 가까이
    일자로 내려옴(발 1개) · 먼팔 머리 위로 뻗기 · 가까운팔 수직 위 — 다리 겹침/중복 발 없음.
  - 배치: v59 DEADBUG 와 똑같은 공유 변환 한 벌(중립 raw ref_dbg_neutral.png 기준 s·tx·ty · ty_adjust 0.5)
    ⇒ 머리카락 중심 X=90.0 · 꼭대기 y=330 · 바닥선 y=451 그대로.

입력: build/ex-raw-v61/gen_dbg_2_b.png · build/ex-raw-v59/ref_dbg_neutral.png
출력: img/ex/deadbug_2.webp (이 1장만 갱신)

실행: python3 tests/make-ex-art-v61.py
      python3 tests/make-ex-art-v61.py --drift
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v61")
RAW_V59 = os.path.join(ROOT, "build", "ex-raw-v59")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
FLOOR_Y = 450.0
QUALITY = 90

# v59 DEADBUG 와 동일한 잠금값
HX = 90.0
T = 86.5
TY_ADJUST = 0.5
NEW_RAW = "gen_dbg_2_b.png"
NEUTRAL_RAW = os.path.join(RAW_V59, "ref_dbg_neutral.png")


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v59 = _load("v59", "make-ex-art-v59.py")
v54 = v59.v54
v56 = v59.v56


def load_cut(path):
    im = Image.open(path)
    if im.mode == "RGBA":
        return np.array(im.convert("RGBA"))
    arr = np.array(v59.v52.cutout_v52(im))
    ref = np.array(v59.v49.cutout(im))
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
    ref_arr = load_cut(NEUTRAL_RAW)          # 1024 좌표계 (2*stored + 32)
    ref_m = measure(ref_arr)
    ref_bbox = alpha_bbox(ref_arr)
    s = T / ref_m["sqrtA"]
    for _ in range(8):
        tx = HX - s * ref_m["hair_cx"]
        ty = FLOOR_Y - s * (ref_bbox[3] + 0.5)
        out = v54.warp(ref_arr, s, tx, ty)
        mo = measure(out)
        ratio = T / mo["sqrtA"]
        if abs(ratio - 1.0) < 0.0015:
            break
        s *= ratio
    tx = HX - s * ref_m["hair_cx"]
    ty = FLOOR_Y - s * (ref_bbox[3] + 0.5)
    for _ in range(10):
        out = v54.warp(ref_arr, s, tx, ty)
        mm = measure(out)
        err = HX - mm["hair_cx"]
        if abs(err) < 0.15:
            break
        tx += err
    for _ in range(6):
        out = v54.warp(ref_arr, s, tx, ty)
        bx = alpha_bbox(out)
        err = FLOOR_Y - bx[3]
        if err == 0:
            break
        ty += err
    ty += TY_ADJUST

    arr = load_cut(os.path.join(RAW_DIR, NEW_RAW))
    out = v54.warp(arr, s, tx, ty)
    save_webp(out, "deadbug_2")
    bx = alpha_bbox(out)
    if log is not None:
        log.append(f"  deadbug_2  src={NEW_RAW}  s={s:.5f} tx={tx:7.2f} ty={ty:6.2f} bbox=({bx[0]},{bx[1]})-({bx[2]},{bx[3]})")
    return s, tx, ty


def print_drift():
    v59.print_drift()


if __name__ == "__main__":
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    log = []
    build(log)
    print("== v61 deadbug_2 재배치 ==")
    for ln in log:
        print(ln)
    d = v59.drift()["deadbug"]
    print(f"\n[deadbug]  Δx={d['dx']:.2f}px  Δscale(√A)={d['dscale']:.2f}%  Δtop={d['dtop']:.2f}px  Δfloor={d['dfloor']:.2f}px")
    for p in d["per"]:
        print(f"   {p['name']:14s} cx={p['cx']:7.2f}  √A={p['sqrtA']:6.2f}  w={p['w']:3d}  top={p['top']:3d}  bottom={p['bottom']:3d}")
