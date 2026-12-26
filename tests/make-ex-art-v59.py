#!/usr/bin/env python3
"""
CIRCUIT PICK v59 (Patch 1.0.59) — 와이드 스쿼트 · 플랭크 어깨 터치 4컷 · 누워서 팔다리 교차 4컷
====================================================================================================
사용자 피드백: "와이드스쿼트는 일어나는게 잘 안보이고 플랭크 어깨터치도 양 손이 내려왔다가 가야해
              누워서 팔다리 교차도 앞에 다리는 안내려오네 그리고 팔도 이상해보여"

  1) sumo (와이드 스쿼트) — 2컷, 높이 대비 확실한 「서기 ↔ 깊은 앉기」
       · sumo_1.webp ① 서기 (넓게 서기 · 허리손 · 다리 쭉 펴고 키 큼)  ← gen_sumo_wide_b.png
       · sumo_2.webp ② 깊은 수모 스쿼트 (넓게 앉기 · 허리손 · 엉덩이 바닥 가까이) ← gen_sumo_deep_g.png
       · 머리 중심 X=240 · 머리 크기(√면적) T 일치 · 바닥선 y=450 · Δhead_top ≈ 87px (서기↔앉기, 의도)

  2) shouldertap (플랭크 어깨 터치) — 2컷 → 4컷 순환 (중간에 양 손 바닥!)
       · EX_FRAMES.shouldertap = [_1, _2, _1, _3]
       · _1 ①/③ 중립 — 두 손 모두 바닥에 (하이 플랭크)     ← gen_st_neutral_a.png
       · _2 ② 오른손이 왼쪽 어깨 터치 (왼손 짚음)           ← gen_st_tapright_a.png
       · _3 ④ 왼손이 오른쪽 어깨 터치 (오른손 짚음)         ← gen_st_tapleft_a.png
       · 세 컷 모두 같은 원본 캔버스에서 편집된 형제 컷 → 공유 변환(s·tx·ty) 한 벌로 배치
         ⇒ 머리 중심 X=335.0 · 머리 꼭대기 Y 그대로(0px) · 머리 크기 그대로 · 짚은 손 접점 그대로 (몸 흔들림 0)

  3) deadbug (누워서 팔다리 교차) — 4컷 순환, 앞다리·뒷다리 번갈아 확실히 내려옴 + 팔 반듯하게
       · EX_FRAMES.deadbug = [_1, _2, _1, _3]
       · _1 ①/③ 중립 — 양팔 수직 위 · 양 무릎 탁상 90°         ← orig_v58/deadbug_1.webp (그림 그대로)
       · _2 ② 먼(위)팔 머리 위로 뻗기 + 앞(근)다리 바닥 가까이 일자로 내려옴 · 뒷다리 탁상 ← gen_dbg_2_a.png
       · _3 ④ 가까운(아래)팔 머리 위로 뻗기 + 뒷(먼)다리 바닥 가까이 일자로 내려옴 · 앞다리 탁상 ← gen_dbg_3_a.png
       · 공유 변환 한 벌로 배치 (형제 컷) ⇒ 머리카락 중심 X=90.0 · 머리카락 너비 90px·Δ0.00% · 바닥선 y=450

입력: build/ex-raw-v59/gen_*.png (images 명령으로 만든 흰 배경 원본) · build/ex-raw-v59/orig_v58/deadbug_1.webp
출력: img/ex/{sumo_1,sumo_2,shouldertap_1,shouldertap_2,shouldertap_3,deadbug_1,deadbug_2,deadbug_3}.webp

실행: python3 tests/make-ex-art-v59.py
      python3 tests/make-ex-art-v59.py --drift
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "build", "ex-raw-v59")
ORIG_DIR = os.path.join(RAW_DIR, "orig_v58")
OUT_DIR = os.path.join(ROOT, "img", "ex")

SIZE = 480
CX = 240.0
FLOOR_Y = 450.0
STAND_H = 432.0
MAX_W = 440.0
QUALITY = 90


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tests", fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v54 = _load("v54", "make-ex-art-v54.py")
v56 = _load("v56", "make-ex-art-v56.py")
v52 = _load("v52", "make-ex-art-v52.py")
v49 = _load("v49", "make-ex-art-v49.py")

# ── 세트 정의 ────────────────────────────────────────────────────────────────
SUMO = dict(
    id="sumo", anchor="head", HX=CX, T=107.0,       # 서기 높이 4.03·T ≤ 432 → T 107.0 (서기 꼭대기 ~19)
    frames=[("sumo_1", "gen_sumo_wide_b.png"), ("sumo_2", "gen_sumo_deep_g.png")],
)
SHOULDERTAP = dict(
    id="shouldertap", anchor="head", HX=335.0, T=128.5,   # 공유 변환 (중립 기준)
    neutral="gen_st_neutral_a.png",
    frames=[("shouldertap_1", "gen_st_neutral_a.png"),
            ("shouldertap_2", "gen_st_tapright_a.png"),
            ("shouldertap_3", "gen_st_tapleft_a.png")],
)
DEADBUG = dict(
    id="deadbug", anchor="hair", HX=90.0, T=86.5,          # 공유 변환 (raw 좌표계)
    ty_adjust=0.5,                                          # 세 컷 bbox bottom 모두 450 으로 맞추는 미세 보정
    # 중립은 저장해 둔 480 그림(orig_v58/deadbug_1.webp)을 그대로 사용 — raw(1024) = 2*stored + 32
    neutral_stored="deadbug_1",
    neutral_raw="ref_dbg_neutral.png",
    frames=[("deadbug_1", "stored", "deadbug_1"),
            ("deadbug_2", "raw", "gen_dbg_2_a.png"),
            ("deadbug_3", "raw", "gen_dbg_3_a.png")],
)


# ── 불러오기 ─────────────────────────────────────────────────────────────────
def load_raw(fname):
    im = Image.open(os.path.join(RAW_DIR, fname))
    if im.mode == "RGBA":
        return np.array(im.convert("RGBA"))
    arr = np.array(v52.cutout_v52(im))
    ref = np.array(v49.cutout(im))
    if (arr[..., 3] > 8).sum() < (ref[..., 3] > 8).sum() * 0.60:
        print(f"    (fallback cutout for {fname})")
        arr = ref
    return arr


def load_orig(name):
    return np.array(Image.open(os.path.join(ORIG_DIR, name + ".webp")).convert("RGBA"))


def alpha_bbox(arr, thr=40):
    al = arr[..., 3] > thr
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def save_webp(arr, name):
    path = os.path.join(OUT_DIR, name + ".webp")
    Image.fromarray(arr, "RGBA").save(path, "WEBP", quality=QUALITY, method=6)
    return path


def measure(arr, anchor):
    if anchor == "hair":
        return v56.measure_v56(arr, k=SIZE / 1024.0)
    return v54.measure_head_v54(arr)


def key_of(anchor):
    return "hair_cx" if anchor == "hair" else "head_cx"


# ── 1) sumo — 컷별 독립 스케일 (머리 크기 T 일치 · 머리 X 240 · 바닥 450) ──────
def build_sumo(log):
    anchor, HX, T = SUMO["anchor"], SUMO["HX"], SUMO["T"]
    loaded = []
    for out_name, raw in SUMO["frames"]:
        arr = load_raw(raw)
        m = measure(arr, anchor)
        loaded.append(dict(name=out_name, raw=raw, arr=arr, m=m, bbox=alpha_bbox(arr)))
    for f in loaded:
        s = T / f["m"]["sqrtA"]
        for _ in range(8):
            tx = HX - s * f["m"][key_of(anchor)]
            ty = FLOOR_Y - s * (f["bbox"][3] + 0.5)
            out = v54.warp(f["arr"], s, tx, ty)
            mo = measure(out, anchor)
            ratio = T / mo["sqrtA"]
            if abs(ratio - 1.0) < 0.0015:
                break
            s *= ratio
        tx = HX - s * f["m"][key_of(anchor)]
        ty = FLOOR_Y - s * (f["bbox"][3] + 0.5)
        for _ in range(8):
            out = v54.warp(f["arr"], s, tx, ty)
            mm = measure(out, anchor)
            err = HX - mm[key_of(anchor)]
            if abs(err) < 0.2:
                break
            tx += err
        out = v54.warp(f["arr"], s, tx, ty)
        save_webp(out, f["name"])
        bx = alpha_bbox(out)
        log.append(f"  {f['name']:14s} raw={f['raw']:22s} s={s:.5f} tx={tx:7.2f} ty={ty:6.2f} bbox=({bx[0]},{bx[1]})-({bx[2]},{bx[3]})")


# ── 2) 공유 변환 세트 (shouldertap · deadbug) ─────────────────────────────────
def place_shared(anchor, HX, T, ref_arr, ref_bbox, ref_m, frames, stored_scale=None, stored_ref=None, log=None, ty_adjust=0.0):
    """ref_arr/raw 좌표계에서 (s, tx, ty) 한 벌을 구하고 모든 컷에 같은 변환을 적용.
    stored_scale: (2, 32) 이면 480 저장 그림은 p480 = 2s*pst + (32s + tx) 로 매핑."""
    s = T / ref_m["sqrtA"]
    for _ in range(8):
        tx = HX - s * ref_m[key_of(anchor)]
        ty = FLOOR_Y - s * (ref_bbox[3] + 0.5)
        out = v54.warp(ref_arr, s, tx, ty)
        mo = measure(out, anchor)
        ratio = T / mo["sqrtA"]
        if abs(ratio - 1.0) < 0.0015:
            break
        s *= ratio
    tx = HX - s * ref_m[key_of(anchor)]
    ty = FLOOR_Y - s * (ref_bbox[3] + 0.5)
    for _ in range(10):
        out = v54.warp(ref_arr, s, tx, ty)
        mm = measure(out, anchor)
        err = HX - mm[key_of(anchor)]
        if abs(err) < 0.15:
            break
        tx += err
    # 바닥(bbox bottom) 정확 보정
    for _ in range(6):
        out = v54.warp(ref_arr, s, tx, ty)
        bx = alpha_bbox(out)
        err = FLOOR_Y - bx[3]
        if err == 0:
            break
        ty += err
    ty += ty_adjust
    for out_name, kind, src in frames:
        if kind == "stored" and stored_scale:
            k, off = stored_scale
            s2 = k * s
            tx2 = off * s + tx
            ty2 = off * s + ty
            arr = load_orig(src)
            out = v54.warp(arr, s2, tx2, ty2)
        else:
            arr = load_raw(src)
            out = v54.warp(arr, s, tx, ty)
        save_webp(out, out_name)
        bx = alpha_bbox(out)
        if log is not None:
            log.append(f"  {out_name:14s} src={src:22s} s={s:.5f} tx={tx:7.2f} ty={ty:6.2f} bbox=({bx[0]},{bx[1]})-({bx[2]},{bx[3]})")
    return s, tx, ty


def build_shouldertap(log):
    anchor, HX, T = SHOULDERTAP["anchor"], SHOULDERTAP["HX"], SHOULDERTAP["T"]
    ref_arr = load_raw(SHOULDERTAP["neutral"])
    ref_m = measure(ref_arr, anchor)
    ref_bbox = alpha_bbox(ref_arr)
    return place_shared(anchor, HX, T, ref_arr, ref_bbox, ref_m,
                        [(n, "raw", r) for n, r in SHOULDERTAP["frames"]], log=log)


def build_deadbug(log):
    anchor, HX, T = DEADBUG["anchor"], DEADBUG["HX"], DEADBUG["T"]
    ref_arr = load_raw(DEADBUG["neutral_raw"])     # 1024 좌표계 (2*stored + 32)
    ref_m = measure(ref_arr, anchor)
    ref_bbox = alpha_bbox(ref_arr)
    return place_shared(anchor, HX, T, ref_arr, ref_bbox, ref_m,
                        DEADBUG["frames"], stored_scale=(2.0, 32.0), log=log, ty_adjust=DEADBUG["ty_adjust"])


def build():
    os.makedirs(OUT_DIR, exist_ok=True)
    log = []
    log.append("[sumo]")
    build_sumo(log)
    log.append("[shouldertap]")
    build_shouldertap(log)
    log.append("[deadbug]")
    build_deadbug(log)
    return log


# ── 드리프트 측정 (저장된 WebP 재측정) ───────────────────────────────────────
def saved(name):
    arr = np.array(Image.open(os.path.join(OUT_DIR, name + ".webp")).convert("RGBA"))
    bx = alpha_bbox(arr)
    if name.startswith("deadbug"):
        m = v56.measure_v56(arr, k=SIZE / 1024.0)
        return dict(name=name, cx=m["hair_cx"], sqrtA=m["sqrtA"], w=int(m["hair_w"]), top=m["head_top"],
                    bottom=bx[3], bbox=bx, ok=True)
    m = v54.measure_head_v54(arr)
    return dict(name=name, cx=m["head_cx"], sqrtA=m["sqrtA"], w=int(m["head"][2]), top=m["head_top"],
                bottom=bx[3], bbox=bx, ok=True)


def drift():
    out = {}
    for sid, names, keyname in [
        ("sumo", ["sumo_1", "sumo_2"], "head"),
        ("shouldertap", ["shouldertap_1", "shouldertap_2", "shouldertap_3"], "head"),
        ("deadbug", ["deadbug_1", "deadbug_2", "deadbug_3"], "hair"),
    ]:
        ms = [saved(n) for n in names]
        xs = [m["cx"] for m in ms]
        sc = [m["sqrtA"] for m in ms]
        out[sid] = dict(
            per=ms,
            dx=max(xs) - min(xs),
            dscale=(max(sc) - min(sc)) / (sum(sc) / len(sc)) * 100.0,
            dw=(max(m["w"] for m in ms) - min(m["w"] for m in ms)) / (sum(m["w"] for m in ms) / len(ms)) * 100.0,
            dtop=max(m["top"] for m in ms) - min(m["top"] for m in ms),
            dfloor=max(m["bottom"] for m in ms) - min(m["bottom"] for m in ms),
        )
    return out


def print_drift():
    d = drift()
    for sid in ["sumo", "shouldertap", "deadbug"]:
        q = d[sid]
        print(f"\n[{sid}]  Δx={q['dx']:.2f}px  Δscale(√A)={q['dscale']:.2f}%  Δwidth={q['dw']:.2f}%  Δtop={q['dtop']:.2f}px  Δfloor={q['dfloor']:.2f}px")
        for p in q["per"]:
            print(f"   {p['name']:14s} cx={p['cx']:7.2f}  √A={p['sqrtA']:6.2f}  w={p['w']:3d}  top={p['top']:3d}  bottom={p['bottom']:3d}")


if __name__ == "__main__":
    if "--drift" in sys.argv:
        print_drift()
        sys.exit(0)
    log = build()
    print("== v59 3종목 == ")
    for ln in log:
        print(ln)
    print_drift()
