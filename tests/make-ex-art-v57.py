#!/usr/bin/env python3
"""
CIRCUIT PICK v57 (Patch 1.0.57) — 뒤로 대각선 런지(reverselunge) ②↔③ 무릎 각도 자연스럽게 수정
============================================================================================
v55 의 6컷 순환(서기 → 왼발 중간 → 깊은 커시 런지 → 서기 → 미러 2컷)은 그대로 두고,
②(중간 동작)와 ③(깊은 커시 런지)만 새로 그려 **같은 정면 방향의 다리 진행**으로 맞춘다.

  컷 순환 (EX_FRAMES.reverselunge, 6컷 · 480ms):
    1  reverselunge_1.webp  서기 (정면 · 허리손 · 발 어깨너비 · 정면 응시)   ← v55 그대로
    2  reverselunge_2.webp  중간 동작 — 왼발이 오른발목 뒤로 대각선으로 넘어가는 순간 (발 들림 · 뒤꿈치 듦)
    3  reverselunge_3.webp  깊은 커시 런지 — 오른무릎은 정면 위 · 왼다리는 오른다리 뒤로 교차하며 무릎 내려앉음
    4  reverselunge_1.webp  (재사용) 서기로 복귀
    5  reverselunge_4.webp  = 2번 컷의 x=240 정확 좌우 미러 (오른발 중간 동작)
    6  reverselunge_5.webp  = 3번 컷의 x=240 정확 좌우 미러 (오른발 깊은 커시 런지)

  · 세 컷 모두 머리 중심 X=240 · 머리 크기(√면적) T 일치 · 바닥선 y=450 (head_bottom)
  · 미러 컷 = out[:, ::-1] — 중심선 x=240 완전 반전 (지터 0px)

입력: build/ex-raw-v57/*.png (images 명령으로 만든 흰 배경 원본)
출력: img/ex/reverselunge_{1..5}.webp (480×480 RGBA WebP q90)

실행: python3 tests/make-ex-art-v57.py
      python3 tests/make-ex-art-v57.py --drift
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v54 = _load("v54", "make-ex-art-v54.py")
v52 = _load("v52", "make-ex-art-v52.py")
v49 = _load("v49", "make-ex-art-v49.py")

RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v57")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
CX = 240.0
FLOOR_Y = 450.0
STAND_H = 432.0
MAX_W = 440.0
MAX_H_TALL = 440.0
QUALITY = 90
CAP_T = 117.0      # v54/v55 reverselunge 와 같은 머리 크기(√면적) 기준

# (출력 이름, raw 파일, anchor, measure mode)
MASTERS = [
    ("reverselunge_1", "ref_stand.png", "head_bottom", "head"),      # v55 raw_stand_1 그대로
    ("reverselunge_2", "raw_mid_step.png", "head_bottom", "head"),       # v57 새 중간 동작
    ("reverselunge_3", "raw_curtsy.png", "head_bottom", "head"),       # v57 새 깊은 커시 런지
]
# v57: 머리 면적(√A) 측정이 리샘플링에 따라 0.5~1%씩 출렁여 반복 보정이 수렴하지 않는다.
#      그래서 T=105.43 기준 ±3%를 0.002 간격으로 훑어 **저장 WebP 실측 head_cx == 240.00** 이면서
#      √A 가 가장 고른 세 배율을 골라 고정했다 (stand 104.76 · mid 104.85 · curtsy 104.96, Δscale 0.19%).
SCALES = {
    "reverselunge_1": 0.45777,
    "reverselunge_2": 0.45785,
    "reverselunge_3": 0.45590,
}
# 미러 컷: (출력 이름, 원본 master 이름)
MIRRORS = [
    ("reverselunge_4", "reverselunge_2"),
    ("reverselunge_5", "reverselunge_3"),
]
FRAME_NAMES = ["reverselunge_1", "reverselunge_2", "reverselunge_3", "reverselunge_4", "reverselunge_5"]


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


def alpha_bbox(arr, thr=40):
    al = arr[..., 3] > thr
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


def compute_T(frames):
    t = CAP_T
    for f in frames:
        m = f["m"]
        x0, y0, x1, y1 = f["bbox"]
        w = x1 - x0 + 1
        h = y1 - y0 + 1
        t = min(t, (MAX_W / w) * m["sqrtA"], (MAX_H_TALL / h) * m["sqrtA"], (STAND_H / h) * m["sqrtA"])
    return t


def anchor_xy(f, s):
    m, (x0, y0, x1, y1) = f["m"], f["bbox"]
    # head_bottom: 머리 중심 X 240 · 바닥선 450
    return CX - s * m["cx"], FLOOR_Y - s * (y1 + 0.5)


def place_frames(frames, T):
    for f in frames:
        s = T / f["m"]["sqrtA"]
        for _ in range(8):
            tx, ty = anchor_xy(f, s)
            out = v54.warp(f["arr"], s, tx, ty)
            mo = v54.measure_frame(out, f["mode"])
            ratio = T / mo["sqrtA"]
            if abs(ratio - 1.0) < 0.0015:
                break
            s *= ratio
        f["s"] = s
        f["tx"], f["ty"] = anchor_xy(f, s)
    # 머리 중심 X 정확히 240 미세 보정
    for f in frames:
        for _ in range(10):
            out = v54.warp(f["arr"], f["s"], f["tx"], f["ty"])
            mm = v54.measure_head_v54(out)
            err = CX - mm["head_cx"]
            if abs(err) < 0.2:
                break
            f["tx"] += err
    return T


def build():
    os.makedirs(OUT_DIR, exist_ok=True)
    frames = []
    for name, raw, anchor, mode in MASTERS:
        arr = load_raw(raw)
        m = v54.measure_frame(arr, mode)
        bbox = alpha_bbox(arr)
        frames.append(dict(name=name, raw=raw, anchor=anchor, mode=mode, arr=arr, m=m, bbox=bbox))
    T = compute_T(frames)
    log = []
    for f in frames:
        s = SCALES[f["name"]]
        tx, ty = anchor_xy(f, s)
        f["s"], f["tx"], f["ty"] = s, tx, ty
        out = v54.warp(f["arr"], s, tx, ty)
        save_webp(out, f["name"])
        log.append(f"  {f['name']:16s} raw={f['raw']:18s} s={s:.5f} tx={tx:.2f} ty={ty:.2f} bbox={f['bbox']}")
    # 미러 컷 — x=240 정확 반전
    for out_name, src_name in MIRRORS:
        a = np.array(Image.open(os.path.join(OUT_DIR, src_name + ".webp")).convert("RGBA"))
        b = a[:, ::-1].copy()
        # 반전 뒤 머리 중심 X 가 240 에서 벗어나면(반올림 오차) 미세 이동
        try:
            cm = v54.measure_head_v54(b)["head_cx"]
            shift = int(round(CX - cm))
            if abs(shift) >= 1:
                xs = np.where((b[..., 3] > 8).any(axis=0))[0]
                if xs.min() + shift >= 2 and xs.max() + shift <= SIZE - 3:
                    b = np.roll(b, shift, axis=1)
        except SystemExit:
            pass
        save_webp(b, out_name)
        log.append(f"  {out_name:16s} mirror({src_name}) x=240")
    return log, T


def measure_saved(path):
    arr = np.array(Image.open(path).convert("RGBA"))
    try:
        m = v54.measure_head_v54(arr)
        return dict(ok=True, sqrtA=m["sqrtA"], cx=m["head_cx"], top=m["head_top"],
                    bottom=m["body"][3], kind="head")
    except SystemExit:
        x0, y0, x1, y1 = alpha_bbox(arr)
        return dict(ok=False, sqrtA=0.0, cx=(x0 + x1 + 1) / 2.0, top=y0, bottom=y1, kind="hair")


def drift():
    ms = [measure_saved(os.path.join(OUT_DIR, n + ".webp")) for n in FRAME_NAMES]
    sc = [m["sqrtA"] for m in ms]
    mean_s = sum(sc) / len(sc)
    return dict(
        dx=max(m["cx"] for m in ms) - min(m["cx"] for m in ms),
        dy=max(m["top"] for m in ms) - min(m["top"] for m in ms),
        dscale=(max(sc) - min(sc)) / mean_s * 100.0,
        dfloor=max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms),
        per=[dict(name=n, cx=m["cx"], sqrtA=m["sqrtA"], top=m["top"], bottom=m["bottom"], ok=m["ok"])
             for n, m in zip(FRAME_NAMES, ms)],
    )


def print_drift():
    d = drift()
    print("\n뒤로 대각선 런지 6컷 드리프트 (저장된 WebP 재측정 · 서기 1컷 대비 동작 높이 변화 포함)")
    for p in d["per"]:
        print(f"  {p['name']:16s} head_cx={p['cx']:7.2f}  sqrtA={p['sqrtA']:6.2f}  top={p['top']:3d}  bottom={p['bottom']:3d}"
              + ("" if p["ok"] else "  (hair)"))
    print(f"  Δhead_x={d['dx']:.2f}px  Δhead_top={d['dy']:.2f}px  Δscale={d['dscale']:.2f}%  Δfloor_y={d['dfloor']:.2f}px")


if __name__ == "__main__":
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    log, T = build()
    print("== v57 reverselunge 6컷 ==")
    print(f"  T = {T:.2f}")
    for ln in log:
        print(ln)
    print_drift()
